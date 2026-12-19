"""C500F forward log of the C500 H2 lead: after a mega-cap earnings release outside regular hours, follow QQQ's first 15-minute move
to the next regular-session close (research_lab reports/c500; prereg claude/c500f-preregistration.md).

Companies: AAPL MSFT NVDA AMZN GOOGL META TSLA. Releases: SEC EDGAR 8-K filings with Item 2.02, accepted outside 09:30-16:00 ET.
M0 = QQQ price at acceptance+15 min vs acceptance+1 min (last 1-min close at or before each time, extended hours included).
Trade: direction of M0, entered at acceptance+15 min, exited at the next regular close (16:00 ET bar) after acceptance.
Net = gross - 5 bp (assumed extended-hours spread and slippage, round trip). Yahoo 1-min bars (with pre/post) cover ~7 days, so the
job runs every weekday. Paper only: public data, no keys, no orders.
"""
import csv, json, os, sys, time, urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York"); START = "2026-12-19"; COST = 0.0005
CIKS = {"AAPL": 320193, "MSFT": 789019, "NVDA": 1045810, "AMZN": 1018724, "GOOGL": 1652044, "META": 1326801, "TSLA": 1318605}
SEC_UA = "research-client/1.0 research@example.com"; UA = "research-client/1.0"


def get(url, ua=UA, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": ua}), timeout=60) as r:
                return r.read()
        except Exception:  # noqa: BLE001
            if i == tries - 1:
                raise
            time.sleep(3 * (i + 1))


def releases():
    """[(sym, accession, accepted_utc)] for Item 2.02 8-Ks filed on or after START."""
    out = []
    for sym, cik in CIKS.items():
        r = json.loads(get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json", ua=SEC_UA))["filings"]["recent"]
        time.sleep(0.3)
        for i, f in enumerate(r["form"]):
            if f == "8-K" and "2.02" in (r["items"][i] or "") and r["filingDate"][i] >= START:
                out.append((sym, r["accessionNumber"][i], r["acceptanceDateTime"][i]))
    return out


def outside_hours(t_et):
    return t_et.weekday() >= 5 or not (t_et.replace(hour=9, minute=30, second=0) <= t_et < t_et.replace(hour=16, minute=0, second=0))


def qqq_bars():
    j = json.loads(get("https://query1.finance.yahoo.com/v8/finance/chart/QQQ?range=7d&interval=1m&includePrePost=true"))["chart"]["result"][0]
    c = j["indicators"]["quote"][0]["close"]
    return sorted((datetime.fromtimestamp(t, timezone.utc), x) for t, x in zip(j["timestamp"], c) if x is not None)


def price_at(bars, t):
    """Close of the last 1-min bar that has finished by t (bar stamped s covers s..s+1min)."""
    p = None
    for s, x in bars:
        if s + timedelta(minutes=1) <= t:
            p = x
        else:
            break
    return p


def next_close(bars, acc_et):
    """(time, price) of the 16:00 regular close of the first session ending after acceptance."""
    for s, x in bars:
        e = s.astimezone(ET)
        if e.hour == 15 and e.minute == 59 and e.weekday() < 5 and s + timedelta(minutes=1) > acc_et.astimezone(timezone.utc):
            return s + timedelta(minutes=1), x
    return None, None


def score(acc_utc, bars):
    a = acc_utc
    p1, p15 = price_at(bars, a + timedelta(minutes=1)), price_at(bars, a + timedelta(minutes=15))
    tc, pc = next_close(bars, a.astimezone(ET))
    if not (p1 and p15 and pc) or tc <= a + timedelta(minutes=15):
        return None
    m0 = p15 / p1 - 1
    if m0 == 0:
        return dict(m0=0.0, skipped="flat first move")
    d = 1 if m0 > 0 else -1; c = pc / p15 - 1
    return dict(m0=round(m0, 6), dir=d, entry=round(p15, 4), exit=round(pc, 4), exit_at=tc.isoformat(),
                gross=round(d * c, 6), net=round(d * c - COST, 6))


def summary(rows):
    done = [r for r in rows if r.get("net") is not None]
    L = ["# C500F: follow QQQ's first 15-minute move after mega-cap earnings", "",
         "AAPL MSFT NVDA AMZN GOOGL META TSLA releases outside regular hours; trade = direction of QQQ's first 15 min, held to the next "
         "regular close, net of 5 bp. Paper only. Research holdout 2022-26: 60.4% same direction, +31.5 bp gross (t 2.21).", "",
         f"Scored events: {len(done)} (verdict at 40; early stop at 20 if mean net < 0)"]
    if done:
        x = [r["net"] for r in done]; mu = sum(x) / len(x)
        sd = (sum((v - mu) ** 2 for v in x) / (len(x) - 1)) ** 0.5 if len(x) > 1 else 0
        L += [f"Mean net: {mu * 1e4:+.1f} bp" + (f" (t {mu / (sd / len(x) ** 0.5):.2f})" if sd > 0 else ""),
              f"Same direction: {sum(r['gross'] > 0 for r in done)}/{len(done)}", "",
              "| Release (ET) | Co | First 15 min | Gross | Net |", "|---|---|---|---|---|"]
        L += [f"| {r['accepted_et']} | {r['sym']} | {r['m0'] * 1e4:+.1f} bp | {r['gross'] * 1e4:+.1f} bp | {r['net'] * 1e4:+.1f} bp |" for r in done]
    pend = [r for r in rows if r.get("net") is None and not r.get("skipped")]
    if pend:
        L += ["", "Waiting for the next close: " + ", ".join(f"{r['sym']} {r['accepted_et']}" for r in pend)]
    return "\n".join(L) + "\n"


def run(stdir, rels, bars, now):
    os.makedirs(stdir, exist_ok=True); p = os.path.join(stdir, "state.json")
    st = json.load(open(p)) if os.path.exists(p) else {"events": {}}
    for sym, acc, accepted in rels:
        a = datetime.fromisoformat(accepted.replace("Z", "+00:00")); ae = a.astimezone(ET)
        if not outside_hours(ae):
            st["events"].setdefault(acc, dict(sym=sym, accepted_et=ae.strftime("%Y-%m-%d %H:%M"), skipped="released in regular hours"))
            continue
        ev = st["events"].setdefault(acc, dict(sym=sym, accepted_et=ae.strftime("%Y-%m-%d %H:%M")))
        if ev.get("net") is not None or ev.get("skipped"):
            continue
        s = score(a, bars)
        if s:
            ev.update(s)
        elif now - a > timedelta(days=6):
            ev["skipped"] = "no bars before Yahoo's 7-day window closed"
    st["updated"] = now.isoformat(timespec="seconds")
    json.dump(st, open(p, "w"), indent=1)
    rows = sorted(st["events"].values(), key=lambda r: r["accepted_et"])
    with open(os.path.join(stdir, "events.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["accepted_et", "sym", "m0", "dir", "entry", "exit", "exit_at", "gross", "net", "skipped"], extrasaction="ignore")
        w.writeheader(); [w.writerow(r) for r in rows]
    open(os.path.join(stdir, "summary.md"), "w").write(summary(rows))
    return st


def selftest():
    import tempfile
    t0 = datetime(2027, 1, 28, 21, 30, tzinfo=timezone.utc)            # 16:30 ET, after the close
    bars = [(t0 + timedelta(minutes=i), 500 + (0.1 * i if i <= 15 else 1.5)) for i in range(0, 120)]
    nxt = datetime(2027, 1, 29, 20, 59, tzinfo=timezone.utc)            # 15:59 ET next day
    bars += [(nxt - timedelta(minutes=1), 503.0), (nxt, 505.0)]
    s = score(t0, bars)
    assert s["dir"] == 1 and abs(s["m0"] - (501.4 / 500.0 - 1)) < 1e-6 and abs(s["gross"] - (505 / 501.4 - 1)) < 1e-6, s
    assert abs(s["net"] - (s["gross"] - COST)) < 1e-9
    assert outside_hours(datetime(2027, 1, 28, 16, 30, tzinfo=ET)) and not outside_hours(datetime(2027, 1, 28, 10, 0, tzinfo=ET))
    assert outside_hours(datetime(2027, 1, 28, 7, 0, tzinfo=ET))
    with tempfile.TemporaryDirectory() as d:
        rels = [("AAPL", "a1", "2027-01-28T21:30:00.000Z"), ("MSFT", "m1", "2027-01-28T15:00:00.000Z")]
        st = run(d, rels, bars, datetime(2027, 1, 30, tzinfo=timezone.utc))
        assert st["events"]["a1"]["net"] is not None and st["events"]["m1"]["skipped"]
        st2 = run(d, rels, bars, datetime(2027, 1, 30, tzinfo=timezone.utc)); assert st2["events"]["a1"] == st["events"]["a1"]
    print("selftest ok")


def main(stdir):
    now = datetime.now(timezone.utc)
    st = run(stdir, releases(), qqq_bars(), now)
    print(open(os.path.join(stdir, "summary.md")).read())


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        selftest()
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else "c500f/state")
