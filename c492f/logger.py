"""C492F forward log of the C492 S1 accruals lead (research_lab reports/c492; prereg claude/c492f-preregistration.md).

Each completed calendar month-end d (last SPY trading day of the month), from 2026-12:
  universe = current S&P 500 constituents (public CSV) minus Financials and Real Estate;
  accruals = (TTM NetIncomeLoss - TTM operating cash flow) / average total assets, SEC XBRL facts filed on or before d-1 day;
  long the lowest-accrual quintile, short the highest, equal weight, held to the next month-end close.
When the next month-end completes, the month's long-short return is filled from Yahoo adjusted closes (one fetch per name),
minus 10 bp x turnover per leg (drifted weights) and 0.5%/yr borrow on the short leg. Paper only: no keys, no orders.
"""
import csv, io, json, math, os, sys, time, urllib.request
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York"); START = "2026-12"; COST = 0.0010; BORROW = 0.005 / 12; MIN_NAMES = 25
SEC_UA = "research-client/1.0 research@example.com"; UA = "research-client/1.0"
CONST = "https://raw.githubusercontent.com/datasets/s-and-p-500-companies/main/data/constituents.csv"
EXCL = {"Financials", "Real Estate"}
_last = [0.0]


def get(url, ua=UA, sec=False, tries=4):
    for i in range(tries):
        if sec:
            w = 0.25 - (time.time() - _last[0])
            if w > 0:
                time.sleep(w)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": ua}), timeout=90) as r:
                _last[0] = time.time(); return r.read()
        except Exception as e:  # noqa: BLE001
            _last[0] = time.time()
            if i == tries - 1 or getattr(e, "code", 0) == 404:
                raise
            time.sleep(3 * (i + 1))


def yahoo(sym, p1, p2):
    """Daily adjusted closes {date: adjclose} between unix p1 and p2."""
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?period1={p1}&period2={p2}&interval=1d&events=div,split"
    j = json.loads(get(u))["chart"]["result"][0]
    ts = j.get("timestamp") or []
    ac = (j["indicators"].get("adjclose") or [{}])[0].get("adjclose") or j["indicators"]["quote"][0]["close"]
    tz = ZoneInfo(j["meta"].get("exchangeTimezoneName", "America/New_York"))
    return {datetime.fromtimestamp(t, tz).date().isoformat(): c for t, c in zip(ts, ac) if c is not None}


# ---------- SEC XBRL point-in-time (same rules as research_lab code/c490/pit.py and code/c492/signals.py) ----------
def facts_from(cf, concept, asof):
    node = cf.get("facts", {}).get("us-gaap", {}).get(concept)
    if not node:
        return []
    best = {}
    for units in node["units"].values():
        for f in units:
            if f["filed"] > asof:
                continue
            k = (f.get("start"), f["end"])
            if k not in best or f["filed"] >= best[k]["filed"]:
                best[k] = f
    return sorted(best.values(), key=lambda f: (f["end"], f.get("start") or ""))


def D(s): return date.fromisoformat(s)
def dur(f): return (D(f["end"]) - D(f["start"])).days


def ttm(cf, concept, asof):
    fs = [f for f in facts_from(cf, concept, asof) if f.get("start")]
    if not fs:
        return None
    latest = max(f["end"] for f in fs); cur = [f for f in fs if f["end"] == latest]
    ann = [f for f in cur if 350 <= dur(f) <= 380]
    if ann:
        return latest, ann[0]["val"]
    ytd = [f for f in cur if 70 <= dur(f) <= 290]
    if not ytd:
        return None
    y = max(ytd, key=dur); S, E = D(y["start"]), D(y["end"])
    fy = [f for f in fs if 350 <= dur(f) <= 380 and abs((D(f["end"]) - (S - timedelta(days=1))).days) <= 10]
    py = [f for f in fs if abs((D(f["start"]) - (S - timedelta(days=365))).days) <= 10
          and abs((D(f["end"]) - (E - timedelta(days=365))).days) <= 10 and abs(dur(f) - dur(y)) <= 10]
    if not fy or not py:
        return None
    fy = max(fy, key=lambda f: f["end"]); py = max(py, key=lambda f: f["end"])
    return latest, fy["val"] + y["val"] - py["val"]


def assets_pair(cf, asof, d):
    fs = [f for f in facts_from(cf, "Assets", asof) if not f.get("start") and f["val"] > 0]
    if not fs:
        return None
    f = max(fs, key=lambda f: f["end"])
    if f["end"] < (d - timedelta(days=200)).isoformat():
        return None
    tgt = D(f["end"]) - timedelta(days=365)
    c = [g for g in fs if abs((D(g["end"]) - tgt).days) <= 20]
    if not c:
        return None
    g = min(c, key=lambda g: abs((D(g["end"]) - tgt).days))
    return f["val"], g["val"]


def accruals(cf, d):
    asof = (d - timedelta(days=1)).isoformat()
    p = assets_pair(cf, asof, d)
    ni, cfo = ttm(cf, "NetIncomeLoss", asof), ttm(cf, "NetCashProvidedByUsedInOperatingActivities", asof)
    if not p or not ni or not cfo or ni[0] != cfo[0] or ni[0] < (d - timedelta(days=200)).isoformat():
        return None
    return (ni[1] - cfo[1]) / ((p[0] + p[1]) / 2)


def legs(sig):
    """sig {sym: accrual} -> (long, short): lowest-accrual quintile long, highest short; ties by ticker."""
    order = sorted(sig, key=lambda s: (sig[s], s)); k = max(1, round(0.2 * len(order)))
    return order[:k], order[-k:]


def leg_turnover(prev, new):
    """prev: drifted weights {sym: w} of the old leg; new: equal-weight list. Sum |dw|."""
    w = {s: 1 / len(new) for s in new}
    return sum(abs(w.get(s, 0) - prev.get(s, 0)) for s in set(w) | set(prev))


def drift(names, rets):
    v = {s: (1 / len(names)) * (1 + rets[s]) for s in names}; t = sum(v.values())
    return {s: x / t for s, x in v.items()}


# ---------- calendar ----------
def month_ends(now):
    """Completed month-ends (last SPY bar of each month that has a later bar), months >= START."""
    p2 = int(now.timestamp()); p1 = p2 - 200 * 86400
    days = sorted(yahoo("SPY", p1, p2))
    if now.hour < 17 and days and days[-1] == now.date().isoformat():
        days = days[:-1]
    out = []
    for i, x in enumerate(days[:-1]):
        if days[i + 1][:7] != x[:7] and x[:7] >= START:
            out.append(x)
    return out


def ysym(s): return s.replace(".", "-")


# ---------- state ----------
def load(stdir):
    st = json.load(open(os.path.join(stdir, "state.json"))) if os.path.exists(os.path.join(stdir, "state.json")) else {}
    st.setdefault("decisions", {}); st.setdefault("months", []); st.setdefault("prev", {"long": {}, "short": {}})
    return st


def decide(d, fetch_cf, rows):
    """Compute picks at month-end d (str). rows: [(sym, cik, sector)]."""
    dd = D(d); sig = {}; miss = 0
    for sym, cik, sec in rows:
        if sec in EXCL:
            continue
        try:
            a = accruals(fetch_cf(cik), dd)
        except Exception:  # noqa: BLE001
            a = None
        if a is None or not math.isfinite(a):
            miss += 1; continue
        sig[sym] = a
    if len(sig) < MIN_NAMES:
        return dict(d=d, n=len(sig), missing=miss, long=[], short=[], skipped=True)
    lo, sh = legs(sig)
    return dict(d=d, n=len(sig), missing=miss, long=lo, short=sh, skipped=False, accr={s: round(sig[s], 5) for s in lo + sh})


def fill(dec, d2, prices, prev):
    """prices(sym) -> {date: adjclose}. Returns month row and new drifted prev weights."""
    rets = {}
    for s in dec["long"] + dec["short"]:
        try:
            px = prices(ysym(s))
            if dec["d"] in px and d2 in px and px[dec["d"]] > 0:
                rets[s] = px[d2] / px[dec["d"]] - 1
        except Exception:  # noqa: BLE001
            pass
    lo = [s for s in dec["long"] if s in rets]; sh = [s for s in dec["short"] if s in rets]
    if not lo or not sh:
        return None, prev
    cost = COST * (leg_turnover(prev.get("long", {}), lo) + leg_turnover(prev.get("short", {}), sh))
    rl = sum(rets[s] for s in lo) / len(lo); rs = sum(rets[s] for s in sh) / len(sh)
    row = dict(decision=dec["d"], end=d2, n_signal=dec["n"], n_long=len(lo), n_short=len(sh), long_ret=round(rl, 6),
               short_ret=round(rs, 6), cost=round(cost, 6), borrow=round(BORROW, 6), ls_net=round(rl - rs - cost - BORROW, 6))
    return row, {"long": drift(lo, rets), "short": drift(sh, rets)}


def summary(st):
    m = st["months"]; x = [r["ls_net"] for r in m]
    L = ["# C492F accruals forward log", "", "Long lowest-accrual fifth, short highest, S&P 500 ex-financials; monthly; net of 10 bp turnover "
         "cost and 0.5%/yr borrow. Paper only. Research holdout 2021-26: +5.8%/yr, t 1.29 (a lead, not proven).", "",
         f"Months filled: {len(x)}"]
    if x:
        mu = sum(x) / len(x); sd = (sum((v - mu) ** 2 for v in x) / (len(x) - 1)) ** 0.5 if len(x) > 1 else float("nan")
        cum = 1.0
        for v in x:
            cum *= 1 + v
        L += [f"Mean per month: {mu * 100:+.2f}% (annualized {mu * 1200:+.1f}%); cumulative {(cum - 1) * 100:+.1f}%",
              f"t: {mu / (sd / len(x) ** 0.5):.2f}" if len(x) > 1 and sd > 0 else "t: n/a", "",
              "| Month (decision -> end) | Long | Short | Cost | Net L/S | Names |", "|---|---|---|---|---|---|"]
        L += [f"| {r['decision']} -> {r['end']} | {r['long_ret'] * 100:+.2f}% | {r['short_ret'] * 100:+.2f}% | "
              f"{r['cost'] * 1e4:.1f} bp | {r['ls_net'] * 100:+.2f}% | {r['n_long']}/{r['n_short']} of {r['n_signal']} |" for r in m]
    pend = [d for d in sorted(st["decisions"]) if d not in {r["decision"] for r in m}]
    if pend:
        dc = st["decisions"][pend[-1]]
        L += ["", f"Open position from {pend[-1]}: {len(dc['long'])} long / {len(dc['short'])} short of {dc['n']} names"
              + (" (skipped: too few names)" if dc.get("skipped") else ""),
              "Long: " + ", ".join(dc["long"]), "Short: " + ", ".join(dc["short"])]
    return "\n".join(L) + "\n"


def run(stdir, now, ends, fetch_cf, rows_fn, prices):
    st = load(stdir); done = {r["decision"] for r in st["months"]}
    for i, d in enumerate(ends):
        if d not in st["decisions"]:
            st["decisions"][d] = decide(d, fetch_cf, rows_fn())
        if i + 1 < len(ends) and d not in done:
            dec = st["decisions"][d]
            if dec.get("skipped"):
                st["months"].append(dict(decision=d, end=ends[i + 1], skipped=True, ls_net=0.0, long_ret=0, short_ret=0, cost=0,
                                         borrow=0, n_signal=dec["n"], n_long=0, n_short=0)); continue
            row, prev = fill(dec, ends[i + 1], prices, st["prev"])
            if row:
                st["months"].append(row); st["prev"] = prev
    st["months"].sort(key=lambda r: r["decision"]); st["updated"] = now.isoformat(timespec="seconds")
    os.makedirs(stdir, exist_ok=True)
    json.dump(st, open(os.path.join(stdir, "state.json"), "w"), indent=1)
    with open(os.path.join(stdir, "months.csv"), "w", newline="") as f:
        cols = ["decision", "end", "n_signal", "n_long", "n_short", "long_ret", "short_ret", "cost", "borrow", "ls_net"]
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); w.writeheader(); [w.writerow(r) for r in st["months"]]
    open(os.path.join(stdir, "summary.md"), "w").write(summary(st))
    return st


def main(stdir):
    now = datetime.now(ET); ends = month_ends(now)
    cache = {}

    def fetch_cf(cik):
        if cik not in cache:
            cache[cik] = json.loads(get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json", ua=SEC_UA, sec=True))
        return cache[cik]

    def rows_fn():
        r = list(csv.DictReader(io.StringIO(get(CONST).decode())))
        return [(x["Symbol"], int(x["CIK"]), x["GICS Sector"]) for x in r]

    p2 = int(now.timestamp()); p1 = p2 - 120 * 86400
    pc = {}

    def prices(s):
        if s not in pc:
            pc[s] = yahoo(s, p1, p2); time.sleep(0.2)
        return pc[s]

    st = load(stdir)
    need = [d for d in ends if d not in st["decisions"]] or [d for i, d in enumerate(ends[:-1])
                                                              if d not in {r["decision"] for r in st["months"]}]
    if not need:
        print("C492F: nothing to do; completed month-ends", ends); return
    st = run(stdir, now, ends, fetch_cf, rows_fn, prices)
    print(summary(st))


def selftest():
    import tempfile
    # TTM: annual fact wins; YTD path FY + YTD - prior YTD
    def F(s, e, v, filed): return dict(start=s, end=e, val=v, filed=filed)
    cf = {"facts": {"us-gaap": {
        "NetIncomeLoss": {"units": {"USD": [F("2025-01-01", "2025-12-31", 100, "2026-02-10"), F("2026-01-01", "2026-06-30", 60, "2026-08-01"),
                                            F("2025-01-01", "2025-06-30", 40, "2025-08-01"), F("2026-01-01", "2026-09-30", 999, "2026-12-30")]}},
        "NetCashProvidedByUsedInOperatingActivities": {"units": {"USD": [F("2025-01-01", "2025-12-31", 80, "2026-02-10"),
                                                                        F("2026-01-01", "2026-06-30", 50, "2026-08-01"), F("2025-01-01", "2025-06-30", 30, "2025-08-01")]}},
        "Assets": {"units": {"USD": [dict(end="2026-06-30", val=1000, filed="2026-08-01"), dict(end="2025-06-30", val=800, filed="2025-08-01")]}}}}}
    assert ttm(cf, "NetIncomeLoss", "2026-12-01") == ("2026-06-30", 120)            # 100 + 60 - 40; the 999 filed later is ignored
    a = accruals(cf, date(2026, 12, 31))                                            # asof 12-30 includes the 999 Q3 fact (filed 12-30)
    assert a is None                                                                # NI latest end 09-30 != CFO latest end 06-30
    assert abs(accruals(cf, date(2026, 12, 15)) - (120 - 100) / 900) < 1e-12        # filed strictly before d: Q3 excluded
    sig = {f"S{i:02d}": i / 100 for i in range(50)}
    lo, sh = legs(sig); assert lo == [f"S{i:02d}" for i in range(10)] and sh == [f"S{i:02d}" for i in range(40, 50)]
    assert abs(leg_turnover({}, ["A", "B"]) - 1.0) < 1e-12 and abs(leg_turnover({"A": .5, "B": .5}, ["A", "B"])) < 1e-12
    px = {s: {"2026-12-31": 100.0, "2027-01-29": 100.0 * (1.02 if s in lo else 0.99)} for s in sig}
    dec = dict(d="2026-12-31", n=50, long=lo, short=sh)
    row, prev = fill(dec, "2027-01-29", lambda s: px[s], {"long": {}, "short": {}})
    assert abs(row["ls_net"] - (0.02 + 0.01 - 0.002 - BORROW)) < 1e-6, row
    with tempfile.TemporaryDirectory() as t:
        rows = [(s, i, "Industrials") for i, s in enumerate(sig)] + [("BANK", 99, "Financials")]
        cfs = {i: {"facts": {"us-gaap": {}}} for i in range(100)}
        fake = lambda cik: cfs[cik]  # noqa: E731
        st = run(t, datetime(2027, 2, 2, 18, tzinfo=ET), ["2026-12-31", "2027-01-29"], fake, lambda: rows, lambda s: px[s])
        assert st["decisions"]["2026-12-31"]["skipped"] and st["months"][0].get("skipped")       # no facts -> too few names
        st2 = run(t, datetime(2027, 2, 2, 18, tzinfo=ET), ["2026-12-31", "2027-01-29"], fake, lambda: rows, lambda s: px[s])
        assert len(st2["months"]) == 1                                                                # idempotent
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        selftest()
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else "c492f/state")
