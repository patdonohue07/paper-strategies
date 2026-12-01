"""C459F forward paper test of the C459 late-day dry rule on Kalshi daily rain markets (research_lab claude/c459f-preregistration.md).

Markets: Kalshi KXRAIN ("Where will it rain daily"), one market per city per day. YES if the city's NWS daily climate report shows
more than 0 inches; a trace (T) or a missing value counts as 0. The climate day runs midnight to midnight local standard time.
C459 (backtest, Jul 15-Nov 29, 2026) failed its preregistered trace rule, but its preregistered secondary passed strongly: at
9 PM standard time, with the station dry so far, buy NO at 1 - YES bid made +2.46c per contract (t 3.51, 490 trades, 127 days).
This job runs that frozen rule forward, and the same rule at 3 PM and 6 PM as secondaries (exploratory in C459):
- ci/scheduler.py starts this job hourly at :11 ET. For each of the 39 cities, the checkpoints are P0 + 15, 18 and 21 h (P0 =
  midnight local standard time). The first run within 90 minutes after a checkpoint processes it; a checkpoint that no run
  processed in time is logged as missed.
- A processed checkpoint:
  - reads the station's routine hourly METARs since P0 from the Iowa Environmental Mesonet (the C459 source) and computes C459's
    state: MEAS if the hourly precipitation sums to 0.01 in or more, TRACE if any hour logged a trace, else DRY;
  - reads the city's live Kalshi order book;
  - logs a paper trade if the state is DRY and 0 < YES bid < 1: buy NO at 1 - bid, 10 contracts, Kalshi's quadratic taker fee with
    multiplier 1 (frozen), held to settlement; also the contracts resting at that bid and the next levels (capacity).
  - A station with no METAR in the window, or whose latest METAR is more than 2 h old, is logged without a trade (C459 had no such
    case to guard against; disclosed in the preregistration).
- After a climate day ends: Kalshi's results for every city logged that day, the METAR end-of-day state, and the paper P&L.
Public data only: no keys, no account, no orders. Scored offline by research_lab code/c459f_score.py (hashed before launch).
State (branch state-c459f): checkpoints/YYYY-MM.jsonl, missed.jsonl, settlements.jsonl, state.json, status.json, logs/YYYY-MM.log.
Usage: python3 logger.py STATE_DIR | python3 logger.py --selftest"""
import bisect, csv, glob, io, json, math, os, re, sys, time, traceback, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York"); HERE = os.path.dirname(os.path.abspath(__file__))
API = "https://api.elections.kalshi.com/trade-api/v2"; UA = {"User-Agent": "research-client/1.0"}; S = "KXRAIN"
IEM = ("https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?{st}&data=p01i&data=wxcodes&year1={a:%Y}&month1={a:%m}&day1={a:%d}"
       "&hour1={a:%H}&minute1=0&year2={b:%Y}&month2={b:%m}&day2={b:%d}&hour2={b:%H}&minute2=0&tz=Etc/UTC&format=onlycomma&latlon=no"
       "&elev=no&missing=M&trace=T&direct=no&report_type=3")
LST = {s: -5 for s in "ATL BOS CLE CMH DCA DJT DTW EWR IND LEX MIA NYC PHL PIT PVD SDF TPA TTN".split()}   # standard UTC offsets
LST.update({s: -6 for s in "AUS CLL DFW HOU IAH MKE MSP MSY OKC ORD SAT SGF STL".split()})
LST.update({s: -7 for s in "ABQ DEN PHX".split()}); LST.update({s: -8 for s in "LAS LAX SAN SEA SFO".split()})
HOURS = (15, 18, 21); PRIMARY_H = 21; LOTS, MULT, MAXLAG, STALE_OBS = 10, 1.0, 90 * 60, 2 * 3600
END = datetime(2027, 3, 31, tzinfo=ET).timestamp()                     # no new checkpoints from here on; settlements continue
GIVE_UP = 10 * 86400                                                    # a day still unsettled 10 days after it ends is recorded as incomplete
MON = {m: i + 1 for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])}
PRECIP_WX = re.compile(r"RA|DZ|SN|PL|GR|GS|UP|SH|TS")
STATE = None


# ---------------------------------------------------------------- the frozen C459 rule (research_lab code/c459_analysis.py)
def fee(p, mult=MULT):
    """Kalshi taker fee per contract for a 10-contract order: ceil(0.07 x mult x 10 x p x (1 - p) in cents) spread over 10."""
    return math.ceil(round(0.07 * mult * LOTS * p * (1 - p) * 100, 6)) / 100 / LOTS


def parse_market(rules):
    """(station, date) from the rules text, e.g. 'at CLIDJT in West Palm Beach in Dec 1, 2026' (C459 parse_market)."""
    m = re.search(r"at (?:CLI|K)([A-Z]{3}) in .+? (?:in|on) ([A-Z][a-z]{2})[a-z]* (\d{1,2}), (\d{4})", rules)
    return m.group(1), datetime(int(m.group(4)), MON[m.group(2)], int(m.group(3)))


def climate_day(station, date):
    """(P0, P1) epoch s: midnight to midnight local standard time (C459 climate_day)."""
    P0 = datetime(date.year, date.month, date.day, tzinfo=timezone(timedelta(hours=LST[station]))).timestamp()
    return P0, P0 + 86400


def utc(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc).timestamp()


def parse_obs(text):
    """IEM CSV -> {station: (times, values, wx)} with C459's value rule: 'T' = trace, a number, or None for missing."""
    rows = {}
    for r in csv.DictReader(io.StringIO(text)):
        p = r["p01i"]
        rows.setdefault(r["station"], []).append((utc(r["valid"]), "T" if p == "T" else (float(p) if p not in ("M", "", None) else None),
                                                  r.get("wxcodes") or ""))
    out = {}
    for s, rs in rows.items():
        rs.sort(key=lambda x: x[0]); out[s] = ([x[0] for x in rs], [x[1] for x in rs], [x[2] for x in rs])
    return out


def state(obs, P0, t):
    """C459 state from the obs in [P0, t): (state, measurable inches, trace hours, precip in the latest obs, hours since the
    latest precip obs, obs count)."""
    T, V, W = obs
    i, j = bisect.bisect_left(T, P0), bisect.bisect_left(T, t)
    meas = sum(v for v in V[i:j] if isinstance(v, float)); ntr = sum(v == "T" for v in V[i:j])
    now = bool(j > i and (V[j - 1] == "T" or (isinstance(V[j - 1], float) and V[j - 1] > 0) or PRECIP_WX.search(W[j - 1])))
    last = None
    for k in range(j - 1, max(i, j - 48) - 1, -1):
        if V[k] == "T" or (isinstance(V[k], float) and V[k] > 0):
            last = (t - T[k]) / 3600; break
    st = "MEAS" if meas >= 0.0095 else ("TRACE" if ntr else "DRY")
    return st, round(meas, 2), ntr, now, last, j - i


def decide(st, bid):
    """The frozen rule: (side, price) or None. DRY and 0 < YES bid < 1 -> buy NO at 1 - bid."""
    if st == "DRY" and bid is not None and 0 < bid < 1:
        return "no", round(1 - bid, 4)
    return None


def pnl(side, px, result):
    """Paper P&L per contract at settlement, after the fee."""
    y = 1.0 if result == "yes" else 0.0
    return (y if side == "yes" else 1.0 - y) - px - fee(px)


def event_ticker(date):
    return f"{S}-{date:%y%b%d}".upper()


def checkpoints(now, launch, processed):
    """(due, missed) lists of (station, date string, hour, P0, t) for the climate days that contain now or ended within a day."""
    due, missed = [], []
    for s, off in sorted(LST.items()):
        local = datetime.fromtimestamp(now, timezone(timedelta(hours=off)))
        for back in (1, 0):
            d = (local - timedelta(days=back)).replace(tzinfo=None, hour=0, minute=0, second=0, microsecond=0)
            P0, _ = climate_day(s, d)
            for h in HOURS:
                t = P0 + h * 3600; key = (s, d.strftime("%Y-%m-%d"), h)
                if key in processed or t > now:
                    continue
                if now - t <= MAXLAG:
                    due.append(key + (P0, t))
                elif t >= launch:
                    missed.append(key + (P0, t))
    return due, missed


# ---------------------------------------------------------------- public data
def get(url):
    """Kalshi JSON, or None after three failed tries."""
    for k in range(3):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20).read())
        except urllib.error.HTTPError as e:
            if e.code in (400, 404):
                return None
            time.sleep(1 + 2 * k)
        except Exception:  # noqa: BLE001
            time.sleep(1 + 2 * k)
    return None


def fetch_obs(stations, a, b):
    """Routine METARs for the stations from a to b (epoch s, rounded out to whole hours), or None if IEM did not answer."""
    A = datetime.fromtimestamp(a, timezone.utc).replace(minute=0, second=0, microsecond=0)
    B = datetime.fromtimestamp(b, timezone.utc).replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    url = IEM.format(st="&".join(f"station={s}" for s in sorted(stations)), a=A, b=B)
    for k in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                text = r.read().decode("utf-8", "replace")
            if text.startswith("station,"):
                return parse_obs(text)
        except Exception:  # noqa: BLE001
            pass
        time.sleep(20 * (k + 1))
    return None


def day_markets(date):
    """{station: market} for one climate day's event, or None if Kalshi did not answer."""
    d = get(f"{API}/markets?event_ticker={event_ticker(date)}&limit=1000")
    if d is None:
        return None
    out = {}
    for m in d.get("markets") or []:
        try:
            s, md = parse_market(m["rules_primary"])
        except Exception:  # noqa: BLE001
            log(f"cannot parse {m.get('ticker')}: {str(m.get('rules_primary'))[:120]}"); continue
        if md.date() == date.date() and s in LST:
            out[s] = m
    return out


def book(ticker):
    """Live order book: best bid / ask, their sizes, and all levels best first (the /markets list is a ~15-s cache)."""
    d = get(f"{API}/markets/{ticker}/orderbook")
    try:
        o = d["orderbook_fp"]
        yb = sorted(((float(p), float(q)) for p, q in o.get("yes_dollars") or []), reverse=True)
        nb = sorted(((float(p), float(q)) for p, q in o.get("no_dollars") or []), reverse=True)
    except Exception:  # noqa: BLE001  (no answer, or a format this parser does not know: no quote)
        return None
    return dict(bid=yb[0][0] if yb else None, ask=round(1 - nb[0][0], 4) if nb else None, bid_size=yb[0][1] if yb else 0.0,
                ask_size=nb[0][1] if nb else 0.0, yes=yb, no=nb, read_time=round(time.time(), 3))


# ---------------------------------------------------------------- state files
def path(*a):
    return os.path.join(STATE, *a)


def log(msg):
    line = f"{datetime.now(ET):%Y-%m-%d %H:%M:%S} ET {msg}"; print(line, flush=True)
    if STATE:
        os.makedirs(path("logs"), exist_ok=True)
        with open(path("logs", datetime.now(ET).strftime("%Y-%m") + ".log"), "a") as f:
            f.write(line + "\n")


def jsonl(p):
    if not os.path.exists(p):
        return []
    return [json.loads(x) for x in open(p) if x.strip()]


def append(rel, recs):
    p = path(rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "a") as f:
        for rec in recs:
            f.write(json.dumps(rec, separators=(",", ":")) + "\n")


def write_json(rel, obj):
    tmp = path(rel + ".tmp")
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=1)
    os.replace(tmp, path(rel))


def month(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m")


# ---------------------------------------------------------------- one run
def process(due, now):
    """Process due checkpoints. Returns the records written (empty if IEM or Kalshi did not answer: the run after retries)."""
    dates = sorted({d for _, d, _, _, _ in due})
    mk = {}
    for d in dates:
        m = day_markets(datetime.strptime(d, "%Y-%m-%d"))
        if m is None:
            log(f"{event_ticker(datetime.strptime(d, '%Y-%m-%d'))}: Kalshi market list unavailable; {len(due)} checkpoint(s) wait"); return []
        mk[d] = m
    obs = fetch_obs({s for s, _, _, _, _ in due}, min(P0 for *_, P0, _ in due), now)
    if obs is None:
        log(f"IEM METARs unavailable; {len(due)} checkpoint(s) wait"); return []
    tickers = sorted({mk[d][s]["ticker"] for s, d, _, _, _ in due if s in mk[d]})
    with ThreadPoolExecutor(max_workers=6) as pool:
        books = dict(zip(tickers, pool.map(book, tickers)))
    ser = (get(f"{API}/series/{S}") or {}).get("series") or {}
    recs = []
    for s, d, h, P0, t in sorted(due, key=lambda x: (x[1], x[2], x[0])):
        m = mk[d].get(s); rec = dict(kind="checkpoint", station=s, date=d, h=h, P0=P0, t=t, run=round(time.time(), 3),
                                    lag_s=round(time.time() - t, 1), fee_type=ser.get("fee_type"), fee_multiplier=ser.get("fee_multiplier"))
        o = obs.get(s, ([], [], []))
        st, meas, ntr, wx_now, last, nobs = state(o, P0, t)
        i = bisect.bisect_left(o[0], t); last_obs = o[0][i - 1] if i > 0 and o[0][i - 1] >= P0 else None
        rec.update(state=st, meas=meas, trace_hours=ntr, precip_now=wx_now, hours_since_precip=None if last is None else round(last, 2),
                   nobs=nobs, last_obs_age_s=None if last_obs is None else round(t - last_obs))
        skip = None
        if m is None:
            skip = "no market"
        elif nobs == 0:
            skip = "no METAR in window"
        elif last_obs is None or t - last_obs > STALE_OBS:
            skip = "latest METAR older than 2 h"
        b = books.get(m["ticker"]) if m else None
        rec.update(ticker=m["ticker"] if m else None, market_status=m.get("status") if m else None)
        if m and b is None:
            skip = skip or "no order book"
        if b:
            rec.update(bid=b["bid"], ask=b["ask"], bid_size=b["bid_size"], ask_size=b["ask_size"], yes=b["yes"][:10], no=b["no"][:10],
                       read_time=b["read_time"])
        trade = None if skip else decide(st, b["bid"])
        rec.update(skip=skip, trade=None if trade is None else dict(side=trade[0], px=trade[1], fee=round(fee(trade[1]), 6), lots=LOTS,
                                                                       top_size=b["bid_size"], primary=h == PRIMARY_H))
        recs.append(rec)
    append(f"checkpoints/{month(now)}.jsonl", recs)
    for d in dates:
        for h in HOURS:
            rs = [r for r in recs if r["date"] == d and r["h"] == h]
            if rs:
                log(f"{d} {h}h: {len(rs)} cities ({sum(r['state'] == 'DRY' for r in rs)} dry), trades {sum(r['trade'] is not None for r in rs)}, "
                    f"skipped {sum(r['skip'] is not None for r in rs)}, lag {min(r['lag_s'] for r in rs):.0f}-{max(r['lag_s'] for r in rs):.0f} s")
    return recs


def settle(d, recs, now):
    """Kalshi's results for one climate day, the METAR end-of-day state of each logged city, and the paper P&L."""
    date = datetime.strptime(d, "%Y-%m-%d"); M = day_markets(date) or {}
    res = {s: (m.get("result") or "") for s, m in M.items()}
    stations = sorted({r["station"] for r in recs}); days = {s: climate_day(s, date) for s in stations}
    obs = fetch_obs(stations, min(a for a, _ in days.values()), max(b for _, b in days.values()))
    end = {s: state(obs.get(s, ([], [], [])), *days[s])[0] for s in stations} if obs is not None else None
    tr = []
    for r in recs:
        if r["trade"]:
            x = dict(r["trade"], station=r["station"], h=r["h"], ticker=r["ticker"], result=res.get(r["station"], ""))
            x["pnl"] = round(pnl(x["side"], x["px"], x["result"]), 6) if x["result"] in ("yes", "no") else None
            tr.append(x)
    rec = dict(kind="settlement", date=d, checked=round(now, 3), complete=all(res.get(s) in ("yes", "no") for s in stations),
               results={s: res.get(s, "") for s in stations}, metar_end_state=end, trades=tr)
    append("settlements.jsonl", [rec])
    done = [x["pnl"] for x in tr if x["pnl"] is not None and x["primary"]]
    log(f"{d} settled: {sum(v == 'yes' for v in rec['results'].values())}/{len(stations)} cities rained, trades {len(tr)}, "
        f"21h P&L {100 * sum(done):+.1f}c per contract-set ({len(done)} trades)")
    return rec


def status(st, recs, missed, setts, now):
    tr = [x for s in setts for x in s["trades"] if x["pnl"] is not None]
    write_json("status.json", dict(
        updated=datetime.fromtimestamp(now, ET).isoformat(timespec="seconds"),
        launch=datetime.fromtimestamp(st["launch"], ET).isoformat(timespec="seconds"),
        checkpoints={str(h): sum(r["h"] == h for r in recs) for h in HOURS},
        trades={str(h): sum(r["h"] == h and r["trade"] is not None for r in recs) for h in HOURS},
        skipped=sum(r["skip"] is not None for r in recs), missed=len(missed), settled_days=len(setts),
        settled_trades={str(h): sum(x["h"] == h for x in tr) for h in HOURS},
        settled_mean_c={str(h): (round(100 * sum(x["pnl"] for x in tr if x["h"] == h) / sum(x["h"] == h for x in tr), 2)
                                 if any(x["h"] == h for x in tr) else None) for h in HOURS}))


def main(state_dir):
    global STATE
    STATE = state_dir; os.makedirs(state_dir, exist_ok=True); now = time.time()
    st = json.load(open(path("state.json"))) if os.path.exists(path("state.json")) else {}
    if "launch" not in st:
        st["launch"] = round(now, 3); write_json("state.json", st); log("first run: launch time recorded")
    recs = [r for f in sorted(glob.glob(path("checkpoints", "*.jsonl"))) for r in jsonl(f)]
    missed, setts = jsonl(path("missed.jsonl")), jsonl(path("settlements.jsonl"))
    processed = {(r["station"], r["date"], r["h"]) for r in recs} | {(r["station"], r["date"], r["h"]) for r in missed}
    due = []
    if now < END:
        due, miss = checkpoints(now, st["launch"], processed)
        if miss:
            new = [dict(kind="missed", station=s, date=d, h=h, t=t, noticed=round(now, 3)) for s, d, h, P0, t in miss]
            append("missed.jsonl", new); missed += new
            log(f"missed {len(new)} checkpoint(s): {sorted({(d, h) for s, d, h, _, _ in miss})}")
        if due:
            recs += process(due, now)
    settled = {s["date"] for s in setts}; ready = []
    for d in sorted({r["date"] for r in recs} - settled):
        rs = [r for r in recs if r["date"] == d]
        P1 = max(climate_day(s, datetime.strptime(d, "%Y-%m-%d"))[1] for s in {r["station"] for r in rs})
        if now < P1:
            continue
        M = day_markets(datetime.strptime(d, "%Y-%m-%d"))
        if M is None:
            continue
        logged = {r["station"] for r in rs}
        if all((M.get(s) or {}).get("result") in ("yes", "no") for s in logged if s in M) or now > P1 + GIVE_UP:
            ready.append((d, rs))
    for d, rs in ready:
        setts.append(settle(d, rs, time.time()))
    status(st, recs, missed, setts, time.time())
    log(f"run done: due {len(due)}, settled {len(ready)}")


# ---------------------------------------------------------------- self-test (no network)
def selftest():
    assert fee(0.95) == 0.004 and fee(0.99) == 0.001 and fee(0.5) == 0.018 and fee(0.912) == 0.006 and fee(0.85) == 0.009
    s, d = parse_market("If the total precipitation at CLIDJT in West Palm Beach in Dec 1, 2026 is strictly greater than 0 inches, then")
    assert (s, d) == ("DJT", datetime(2026, 12, 1)) and parse_market("at KPVD in Providence in Sep 16, 2026 is")[0] == "PVD"
    assert len(LST) == 39 and event_ticker(datetime(2026, 12, 1)) == "KXRAIN-26DEC01" and event_ticker(datetime(2026, 11, 29)) == "KXRAIN-26NOV29"
    P0, P1 = climate_day("NYC", datetime(2026, 7, 20))
    assert datetime.fromtimestamp(P0, timezone.utc) == datetime(2026, 7, 20, 5, tzinfo=timezone.utc) and P1 - P0 == 86400
    assert datetime.fromtimestamp(climate_day("SEA", datetime(2027, 1, 5))[0], timezone.utc).hour == 8
    assert datetime.fromtimestamp(climate_day("PHX", datetime(2026, 7, 5))[0], timezone.utc).hour == 7
    text = ("station,valid,p01i,wxcodes\nNYC,2026-12-01 05:51,0.00,M\nNYC,2026-12-01 06:51,T,-DZ\nNYC,2026-12-01 07:51,M,M\n"
            "NYC,2026-12-01 08:51,0.02,-RA\nDJT,2026-12-01 05:53,0.00,M\n")
    o = parse_obs(text); base = climate_day("NYC", datetime(2026, 12, 1))[0]
    assert o["NYC"][1] == [0.0, "T", None, 0.02] and o["DJT"][1] == [0.0]
    assert state(o["NYC"], base, base + 3600)[0] == "DRY" and state(o["NYC"], base, base + 3 * 3600)[:3] == ("TRACE", 0.0, 1)
    assert state(o["NYC"], base, base + 4 * 3600)[:2] == ("MEAS", 0.02) and state(o["NYC"], base, base + 3 * 3600)[5] == 3
    assert state(([], [], []), base, base + 3600) == ("DRY", 0, 0, False, None, 0)
    assert decide("DRY", 0.07) == ("no", 0.93) and decide("DRY", 0.0) is None and decide("DRY", None) is None
    assert decide("TRACE", 0.07) is None and decide("MEAS", 0.5) is None and decide("DRY", 1.0) is None
    close = lambda a, b: abs(a - b) < 1e-12
    assert close(pnl("no", 0.93, "no"), 0.07 - fee(0.93)) and close(pnl("no", 0.93, "yes"), -0.93 - fee(0.93))
    # checkpoints at 2026-12-02 02:20 UTC = 21:20 EST / 20:20 CST / 18:20 PST on Dec 1:
    # NYC 21h due (20 min late), 18h missed; Chicago 18h missed, 21h not yet; Denver 18h due (80 min late);
    # Los Angeles 18h due, 15h missed, 21h not yet. Due: 18 Eastern 21h + 3 Mountain 18h + 5 Pacific 18h.
    now = datetime(2026, 12, 2, 2, 20, tzinfo=timezone.utc).timestamp()
    due, missed = checkpoints(now, 0.0, set())
    dk = {(s, d, h) for s, d, h, _, _ in due}; mk = {(s, d, h) for s, d, h, _, _ in missed}
    assert ("NYC", "2026-12-01", 21) in dk and ("NYC", "2026-12-01", 18) in mk and ("ORD", "2026-12-01", 18) in mk
    assert ("ORD", "2026-12-01", 21) not in dk | mk and ("LAX", "2026-12-01", 18) in dk and ("LAX", "2026-12-01", 15) in mk
    assert ("DEN", "2026-12-01", 18) in dk and ("LAX", "2026-12-01", 21) not in dk | mk and len(dk) == 18 + 3 + 5 and not dk & mk
    due2, missed2 = checkpoints(now, now - 600, {("NYC", "2026-12-01", 21)})
    assert ("NYC", "2026-12-01", 21) not in {(s, d, h) for s, d, h, _, _ in due2} and not missed2   # launch filter: nothing missed
    for s, d, h, P0, t in due:
        assert t == P0 + h * 3600 and 0 <= now - t <= MAXLAG
    print("selftest OK")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--selftest":
        selftest()
    else:
        try:
            main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "state"))
        except Exception:  # noqa: BLE001
            log("ERROR " + traceback.format_exc().replace("\n", " | ")); sys.exit(1)
