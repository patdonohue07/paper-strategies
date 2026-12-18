"""C486F forward log of the C486 T1 lead: do three-down dips under an inverted VIX curve (VIX >= VIX3M) revert more the next day?

Frozen rule (research_lab reports/c486/prereg/C486_frozen_slate.md, T1; forward prereg claude/c486f-preregistration.md):
- Signal day t: close(t) < close(t-1) < close(t-2) < close(t-3). Primary index ^GSPC; ^NDX and ^RUT logged as information only.
- State at the close of t: R = VIX(t) / VIX3M(t); inverted (B) when R >= 1.0.
- Outcome: next session's close-to-close return, minus 1 bp cost. Backtest 2015-26: inverted +56.6 bp vs +14.5 bp otherwise
  (D +42.1 bp, permutation p 0.030, n_B 53), which failed the slate's multiple-test correction: this log is the confirmation.
Public Yahoo daily data only, no keys, no orders. Events from 2026-12-18 (the day the rule was frozen, before that day's close).
Usage: python3 logger.py STATE_DIR | python3 logger.py --selftest
"""
import csv, json, os, sys, urllib.request
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York"); START = date(2026, 12, 18); COST_BP = 1.0
IDX = ["^GSPC", "^NDX", "^RUT"]; PRIMARY = "^GSPC"
COLS = ["index", "date", "close", "vix", "vix3m", "ratio", "inverted", "next_date", "next_close", "ret_bp_net", "logged_at"]


def yahoo(sym, rng="3mo"):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.request.quote(sym)}?range={rng}&interval=1d"
    j = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client/1.0"}), timeout=30).read())
    r = j["chart"]["result"][0]
    return {datetime.fromtimestamp(t, ET).date(): c for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c}


def complete(series, now):
    """Drop today's bar until 17:00 ET (closes final, VIX settles after 16:15)."""
    return {d: c for d, c in series.items() if d < now.date() or now.hour >= 17}


def update(rows, px, vix, vix3m, now):
    """rows: existing event rows (dicts). Adds new signal days from START and fills next-day outcomes. Returns rows."""
    have = {(r["index"], r["date"]) for r in rows}
    for s in IDX:
        days = sorted(px[s])
        for i in range(3, len(days)):
            d = days[i]
            if d < START or (s, d.isoformat()) in have:
                continue
            c = [px[s][days[i - k]] for k in range(4)]
            if not (c[0] < c[1] < c[2] < c[3]):
                continue
            if d not in vix or d not in vix3m:
                continue                                    # state unknown: wait for the data rather than guess
            ratio = vix[d] / vix3m[d]
            rows.append(dict(index=s, date=d.isoformat(), close=round(c[0], 2), vix=round(vix[d], 2), vix3m=round(vix3m[d], 2),
                             ratio=round(ratio, 4), inverted=int(ratio >= 1.0), next_date="", next_close="", ret_bp_net="",
                             logged_at=now.isoformat(timespec="minutes")))
    for r in rows:
        if r["ret_bp_net"] in ("", None):
            days = sorted(px[r["index"]]); d = date.fromisoformat(r["date"])
            later = [x for x in days if x > d]
            if later and d in px[r["index"]]:
                n = later[0]; ret = (px[r["index"]][n] / px[r["index"]][d] - 1) * 1e4 - COST_BP
                r.update(next_date=n.isoformat(), next_close=round(px[r["index"]][n], 2), ret_bp_net=round(ret, 2))
    return sorted(rows, key=lambda r: (r["date"], r["index"]))


def summary(rows, now):
    out = [f"# C486F: three-down x inverted VIX curve, forward log", f"Updated {now:%Y-%m-%d %H:%M} ET. Events from {START}. Primary {PRIMARY}.", ""]
    for s in IDX:
        done = [r for r in rows if r["index"] == s and r["ret_bp_net"] not in ("", None)]
        B = [float(r["ret_bp_net"]) for r in done if int(r["inverted"])]; N = [float(r["ret_bp_net"]) for r in done if not int(r["inverted"])]
        m = lambda x: f"{sum(x) / len(x):+.1f} bp (n {len(x)})" if x else "none yet"  # noqa: E731
        d = f"{sum(B) / len(B) - sum(N) / len(N):+.1f} bp" if B and N else "n/a"
        out.append(f"- {s}{' (primary)' if s == PRIMARY else ''}: inverted {m(B)}; normal {m(N)}; D {d}; pending {sum(1 for r in rows if r['index'] == s and r['ret_bp_net'] in ('', None))}")
    out += ["", "Backtest 2015-26 (^GSPC): inverted +56.6 bp, normal +14.5 bp, D +42.1 bp (n_B 53). About 5 inverted dips a year: years, not weeks."]
    return "\n".join(out) + "\n"


def main(stdir):
    os.makedirs(stdir, exist_ok=True); now = datetime.now(ET); p = os.path.join(stdir, "events.csv")
    rows = list(csv.DictReader(open(p))) if os.path.exists(p) else []
    px = {s: complete(yahoo(s), now) for s in IDX}
    vix, vix3m = complete(yahoo("^VIX"), now), complete(yahoo("^VIX3M"), now)
    rows = update(rows, px, vix, vix3m, now)
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS); w.writeheader(); w.writerows(rows)
    s = summary(rows, now); open(os.path.join(stdir, "summary.md"), "w").write(s)
    json.dump(dict(last_run=now.isoformat(timespec="minutes"), events=len(rows)), open(os.path.join(stdir, "state.json"), "w"))
    print(s)


def selftest():
    from datetime import timedelta
    now = datetime(2027, 1, 8, 18, 0, tzinfo=ET); d0 = date(2026, 12, 14)
    days = [d0 + timedelta(days=k) for k in range(25) if (d0 + timedelta(days=k)).weekday() < 5]
    path = [100, 101, 102, 101, 100, 99, 98, 99, 100, 101, 100, 99, 98, 97, 96, 98, 99]
    px = {s: dict(zip(days, path)) for s in IDX}
    vix = {d: 20.0 for d in days}; vix3m = {d: (19.0 if d.day % 2 else 21.0) for d in days}
    rows = update([], px, vix, vix3m, now)
    assert all(date.fromisoformat(r["date"]) >= START for r in rows) and rows, rows
    g = [r for r in rows if r["index"] == PRIMARY]
    for r in g:
        i = days.index(date.fromisoformat(r["date"]))
        assert px[PRIMARY][days[i]] < px[PRIMARY][days[i - 1]] < px[PRIMARY][days[i - 2]] < px[PRIMARY][days[i - 3]]
        assert r["inverted"] == int(20.0 / vix3m[days[i]] >= 1.0)
        if r["ret_bp_net"] != "":
            assert abs(r["ret_bp_net"] - ((px[PRIMARY][days[i + 1]] / px[PRIMARY][days[i]] - 1) * 1e4 - 1)) < 0.01
    again = update([dict(r) for r in rows], px, vix, vix3m, now)
    assert len(again) == len(rows)                                      # idempotent: no duplicate events
    late = complete({now.date(): 1.0, date(2027, 1, 7): 1.0}, datetime(2027, 1, 8, 15, 0, tzinfo=ET))
    assert now.date() not in late                                       # today's bar ignored before 17:00 ET
    print("selftest OK", len(rows), "events")


if __name__ == "__main__":
    selftest() if "--selftest" in sys.argv else main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "state"))
