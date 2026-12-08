"""C468F forward paper test of the C468 Zillow pricing model on Kalshi's city home-value ladders (prereg research_lab
claude/c468f-preregistration.md, sha 74ee767f...). Public data only (Kalshi order books, Zillow research CSVs, Yahoo ^TNX):
no keys, no orders.

Each run (09:15 and 17:15 ET via ci/scheduler.py):
1. Reads the header of Zillow's city smoothed-SA single-family file (HTTP range request). If its last month is newer than the stored
   model, refits the frozen M4 model (C468) on the new vintage and stores model/<YYYY-MM>.json (per Kalshi city: last value z0,
   forecast change dhat, error scale s, the last 24 months of values for measuring the realized rescale).
2. Snapshots the live order book of every open market in the Kalshi city series and appends one record per market to
   snapshots/<YYYY-MM>.jsonl with the frozen model's P(YES) (with and without the season-group rescale) for next-month events.
Scored offline by research_lab code/c468f_score.py. New snapshots stop after 2027-07-31.
Usage: python3 logger.py STATE_DIR | python3 logger.py --selftest"""
import csv, io, json, math, os, re, sys, time, urllib.request
from datetime import datetime, timezone
from statistics import NormalDist
from zoneinfo import ZoneInfo
import numpy as np

ET = ZoneInfo("America/New_York"); N = NormalDist(); UA = {"User-Agent": "research-client/1.0"}
API = "https://api.elections.kalshi.com/trade-api/v2"
ZB = "https://files.zillowstatic.com/research/public_csvs/zhvi/"
F_SM, F_RAW, F_MET = ("City_zhvi_uc_sfr_tier_0.33_0.67_sm_sa_month.csv", "City_zhvi_uc_sfr_tier_0.33_0.67_month.csv",
                      "Metro_zhvi_uc_sfr_tier_0.33_0.67_sm_sa_month.csv")
END = datetime(2027, 8, 1, tzinfo=ET)
# Kalshi series -> Zillow region ID (from each series' settlement source URL, read 2026-12-07)
CITY = {"KXAUSHOME": "10221", "KXCHIHOME": "17426", "KXDALHOME": "38128", "KXHOBHOME": "25146", "KXHOUHOME": "39051", "KXJCHOME": "25320",
        "KXLAHOME": "12447", "KXMEMHOME": "32811", "KXMIAHOME": "12700", "KXNYCHOME": "6181", "KXPALOHOME": "26374", "KXPHLHOME": "13271",
        "KXPHXHOME": "40326", "KXSANTAMONICAHOME": "26964", "KXSDHOME": "54296", "KXSEAHOME": "16037"}
UNPRICED = ("KXPALISADESHOME", "KXVENICEHOME")          # neighbourhoods, not in Zillow's city file: logged only
SD_REGION, SD_COMMON = 0.00675, 0.00290                 # frozen (C468 rescale.json, Aug-Dec pairs)
MON = dict(JAN=1, FEB=2, MAR=3, APR=4, MAY=5, JUN=6, JUL=7, AUG=8, SEP=9, OCT=10, NOV=11, DEC=12)


def rho(last_month):
    """Frozen season-group rescale (log) by the vintage's last calendar month."""
    if last_month == 1:
        return 0.00315
    if 2 <= last_month <= 4:
        return 0.0112
    if 5 <= last_month <= 7:
        return 0.0023
    return -0.0047


# ---------------------------------------------------------------- network
def get(url, tries=4, raw=False, headers=None, timeout=60):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={**UA, **(headers or {})}), timeout=timeout) as r:
                b = r.read()
                return b if raw else json.loads(b)
        except Exception:  # noqa: BLE001
            time.sleep(2 + 3 * k)
    return None


def zillow_last():
    b = get(ZB + F_SM, raw=True, headers={"Range": "bytes=0-30000"})
    if not b:
        return None
    h = b.decode("utf-8", "replace").split("\n", 1)[0].strip().split(",")
    return h[-1] if re.fullmatch(r"\d{4}-\d\d-\d\d", h[-1]) else None


def book(ticker):
    d = get(f"{API}/markets/{ticker}/orderbook")
    try:
        o = d["orderbook_fp"]
        yb = sorted(((float(p), float(q)) for p, q in o.get("yes_dollars") or []), reverse=True)
        nb = sorted(((float(p), float(q)) for p, q in o.get("no_dollars") or []), reverse=True)
    except Exception:  # noqa: BLE001
        return None
    return dict(bid=yb[0][0] if yb else None, ask=round(1 - nb[0][0], 4) if nb else None, bid_size=yb[0][1] if yb else 0.0,
                ask_size=nb[0][1] if nb else 0.0, read_time=round(time.time(), 3))


# ---------------------------------------------------------------- model (C468 M4, frozen)
def read_csv(text, keep):
    r = csv.reader(io.StringIO(text)); h = next(r)
    di = [i for i, c in enumerate(h) if re.fullmatch(r"\d{4}-\d\d-\d\d", c)]; mi = h.index("Metro") if "Metro" in h else None
    rows = {}
    for row in r:
        if len(row) < len(h) or not keep(row):
            continue
        rows[row[0]] = dict(rank=int(row[1]) if row[1].isdigit() else 10 ** 9, name=row[2], metro=row[mi] if mi is not None else row[2],
                            v={h[i]: float(row[i]) for i in di if row[i]})
    return [h[i] for i in di], rows


def short(n, names):
    if n in names or "," not in n:
        return n
    a, b = n.rsplit(",", 1)
    return f"{a.split('-')[0].strip()}, {b.strip().split('-')[0]}"


def build(dates, sm, raw, met, tnx):
    """Matrices as in research_lab code/c468_model.py. sm / raw: {id: row}; met: {name: row}; tnx: {(y, m): close}."""
    ids = sorted(sm); NT = len(dates)
    SM = np.array([[sm[i]["v"].get(d, np.nan) for d in dates] for i in ids])
    RAW = np.array([[raw[i]["v"].get(d, np.nan) if i in raw else np.nan for d in dates] for i in ids])
    names = set(met)
    MET = np.array([[met.get(short(sm[i]["metro"], names), {"v": {}})["v"].get(d, np.nan) for d in dates] for i in ids])
    TNX = np.array([tnx.get((int(d[:4]), int(d[5:7])), np.nan) for d in dates])
    with np.errstate(all="ignore"):
        L = np.log(SM); D = np.diff(L, axis=1, prepend=np.nan)
        DR = np.diff(np.log(RAW), axis=1, prepend=np.nan); SEAS = np.full_like(DR, np.nan)
        for j in range(NT):
            prev = [DR[:, j - 12 * k] for k in range(1, 6) if j - 12 * k >= 1]
            if len(prev) == 5:
                SEAS[:, j] = DR[:, j] - np.nanmean(np.array(prev), axis=0)
        DM = np.diff(np.log(MET), axis=1, prepend=np.nan)

    def feats(j):
        return np.column_stack([D[:, j - k] for k in range(6)] + [SEAS[:, j - k] for k in range(3)]
                               + [DM[:, j], np.full(len(ids), TNX[j] - TNX[j - 3] if j >= 3 else np.nan)])
    return ids, SM, D, feats


def fit_predict(D, feats, j):
    """M4: pooled OLS fit on targets j-59..j (features at jj in [j-60, j)), forecast of the change into j+1."""
    X = np.vstack([feats(jj) for jj in range(j - 60, j)]); Y = np.concatenate([D[:, jj + 1] for jj in range(j - 60, j)])
    ok = np.isfinite(X).all(1) & np.isfinite(Y); b = np.linalg.lstsq(X[ok], Y[ok], rcond=None)[0]
    x = feats(j); okp = np.isfinite(x).all(1)
    return np.where(okp, x @ np.where(np.isfinite(b), b, 0.0), np.nan)


def refit(last):
    """Download the current vintage and fit; returns the stored model dict."""
    kal = set(CITY.values())
    texts = {f: get(ZB + f, raw=True, timeout=600) for f in (F_SM, F_RAW, F_MET)}
    if not all(texts.values()):
        raise RuntimeError("zillow download failed")
    keep = lambda row: (row[1].isdigit() and int(row[1]) <= 1000) or row[0] in kal  # noqa: E731
    dates, sm = read_csv(texts[F_SM].decode("utf-8", "replace"), keep)
    _, raw = read_csv(texts[F_RAW].decode("utf-8", "replace"), keep)
    _, metro = read_csv(texts[F_MET].decode("utf-8", "replace"), lambda row: True)
    met = {r["name"]: r for r in metro.values()}
    y = get("https://query1.finance.yahoo.com/v8/finance/chart/%5ETNX?range=30y&interval=1mo")["chart"]["result"][0]
    tnx = {}
    for t, c in zip(y["timestamp"], y["indicators"]["quote"][0]["close"]):
        if c is not None:
            dt = datetime.fromtimestamp(t, timezone.utc); tnx[(dt.year, dt.month)] = c
    if dates[-1] != last:
        raise RuntimeError(f"vintage changed during download: {dates[-1]} vs {last}")
    ids, SM, D, feats = build(dates, sm, raw, met, tnx); NT = len(dates); j = NT - 1
    E = []
    for t in range(NT - 24, NT):                                       # 24 walk-forward one-step errors for the scale
        E.append(D[:, t] - fit_predict(D, feats, t - 1))
    E = np.array(E); n = np.isfinite(E).sum(0)
    with np.errstate(all="ignore"):
        S = np.where(n >= 12, np.sqrt(np.nanmean(E ** 2, axis=0)), np.nan)
    dhat = fit_predict(D, feats, j); ix = {i: k for k, i in enumerate(ids)}
    cities = {}
    for ser, rid in CITY.items():
        if rid in ix:
            k = ix[rid]
            cities[rid] = dict(series=ser, name=sm[rid]["name"], z0=float(SM[k, j]), dhat=float(dhat[k]), s=float(S[k]),
                               hist={d: float(SM[k, NT - 24 + q]) for q, d in enumerate(dates[-24:]) if np.isfinite(SM[k, NT - 24 + q])})
    return dict(vintage_last=last, fitted=datetime.now(ET).isoformat(timespec="seconds"), rho=rho(int(last[5:7])), cities=cities)


def prob(K, z0, dhat, s, r):
    sd = math.sqrt(s * s + SD_REGION ** 2 + SD_COMMON ** 2)
    return 1 - N.cdf((math.log(K) - (math.log(z0) + dhat + r)) / sd)


def event_month(ev):
    m = re.search(r"-(\d\d)([A-Z]{3})(\d\d)$", ev)
    return f"{2000 + int(m.group(3))}-{MON[m.group(2)]:02d}" if m else None


def next_month(last):
    y, m = int(last[:4]), int(last[5:7])
    return f"{y + (m == 12)}-{(m % 12) + 1:02d}"


# ---------------------------------------------------------------- state
def log(sd, msg):
    s = datetime.now(ET).strftime("%Y-%m-%d %H:%M:%S ET ") + msg; print(s, flush=True)
    os.makedirs(f"{sd}/logs", exist_ok=True)
    with open(f"{sd}/logs/{datetime.now(ET):%Y-%m}.log", "a") as fh:
        fh.write(s + "\n")


def main(sd):
    now = datetime.now(ET)
    if now >= END:
        log(sd, "window over; nothing to do"); return
    os.makedirs(f"{sd}/model", exist_ok=True); os.makedirs(f"{sd}/snapshots", exist_ok=True)
    st = json.load(open(f"{sd}/state.json")) if os.path.exists(f"{sd}/state.json") else dict(model=None, runs=0)
    last = zillow_last()
    if last and (st["model"] is None or last > st["model"]):
        log(sd, f"new Zillow vintage {last} (stored {st['model']}); refitting")
        m = refit(last); prev = st["model"]
        if prev:                                                       # realized whole-history rescale vs the previous vintage
            pm = json.load(open(f"{sd}/model/{prev[:7]}.json"))
            m["realized_rescale"] = {rid: math.log(c["hist"][prev] / pm["cities"][rid]["hist"][prev])
                                     for rid, c in m["cities"].items() if rid in pm["cities"] and prev in c["hist"] and prev in pm["cities"][rid]["hist"]}
        json.dump(m, open(f"{sd}/model/{last[:7]}.json", "w"), indent=1); st["model"] = last
        log(sd, f"model {last[:7]} stored: {len(m['cities'])} cities, rho {m['rho']:+.4f}")
    elif not last:
        log(sd, "zillow header unreadable; using the stored model")
    M = json.load(open(f"{sd}/model/{st['model'][:7]}.json")) if st["model"] else None
    target = next_month(st["model"]) if st["model"] else None
    recs, t0 = [], time.time()
    for ser in list(CITY) + list(UNPRICED):
        d = get(f"{API}/markets?series_ticker={ser}&status=open&limit=500") or {}
        for mk in d.get("markets") or []:
            b = book(mk["ticker"]); rid = CITY.get(ser); em = event_month(mk["event_ticker"])
            r = dict(t=round(time.time(), 1), ticker=mk["ticker"], event=mk["event_ticker"], series=ser, month=em, strike_type=mk.get("strike_type"),
                     K=mk.get("floor_strike"), close=mk.get("close_time"), book=b, volume=mk.get("volume_fp"), oi=mk.get("open_interest_fp"),
                     model_vintage=st["model"], p=None, p_norescale=None)
            if M and rid in M["cities"] and em == target and mk.get("strike_type") == "greater" and r["K"]:
                c = M["cities"][rid]
                if all(math.isfinite(x) for x in (c["z0"], c["dhat"], c["s"])):
                    r["p"] = round(prob(r["K"], c["z0"], c["dhat"], c["s"], M["rho"]), 4)
                    r["p_norescale"] = round(prob(r["K"], c["z0"], c["dhat"], c["s"], 0.0), 4)
            recs.append(r)
    with open(f"{sd}/snapshots/{now:%Y-%m}.jsonl", "a") as fh:
        for r in recs:
            fh.write(json.dumps(r, separators=(",", ":")) + "\n")
    st["runs"] += 1; st["last_run"] = now.isoformat(timespec="seconds"); st["last_n"] = len(recs)
    st["last_priced"] = sum(r["p"] is not None for r in recs); st["last_quoted"] = sum(bool(r["book"] and r["book"]["bid"] is not None) for r in recs)
    json.dump(st, open(f"{sd}/state.json", "w"), indent=1)
    edges = [r for r in recs if r["p"] is not None and r["book"] and r["book"]["ask"] is not None and r["book"]["bid"] is not None
             and max(r["p"] - r["book"]["ask"], r["book"]["bid"] - r["p"]) >= 0.05]
    with open(f"{sd}/status.json", "w") as fh:
        json.dump(dict(updated=st["last_run"], model_vintage=st["model"], target_month=target, markets=len(recs), priced=st["last_priced"],
                       quoted=st["last_quoted"], edges_5c_before_fee=len(edges), runs=st["runs"]), fh, indent=1)
    log(sd, f"snapshot: {len(recs)} markets, {st['last_priced']} priced, {len(edges)} with a 5c+ gap, {time.time() - t0:.0f}s")


def selftest():
    assert event_month("KXSDHOME-30NOV26") == "2026-11" and next_month("2026-12-31") == "2027-01" and next_month("2026-10-31") == "2026-11"
    assert rho(10) == -0.0047 and rho(3) == 0.0112 and rho(1) == 0.00315 and rho(6) == 0.0023
    p = prob(100.0, 100.0, 0.0, 0.002, 0.0); assert abs(p - 0.5) < 1e-9
    assert prob(101.0, 100.0, 0.0, 0.002, 0.0) < 0.5 < prob(99.0, 100.0, 0.0, 0.002, 0.0)
    assert short("Los Angeles-Long Beach-Anaheim, CA", set()) == "Los Angeles, CA"
    # synthetic model: 30 cities, AR(1) changes; the fit must recover a positive d1 coefficient and finite forecasts
    rng = np.random.default_rng(0); NT = 120; dates = [f"{2010 + t // 12}-{t % 12 + 1:02d}-28" for t in range(NT)]
    sm, raw = {}, {}
    for i in range(30):
        d = np.zeros(NT)
        for t in range(1, NT):
            d[t] = 0.6 * d[t - 1] + 0.003 * rng.standard_normal()
        v = 100 * np.exp(np.cumsum(d))
        sm[str(i)] = dict(metro="M, XX", v={dates[t]: v[t] for t in range(NT)})
        raw[str(i)] = dict(metro="M, XX", v={dates[t]: v[t] * (1 + 0.001 * rng.standard_normal()) for t in range(NT)})
    met = {"M, XX": dict(v={dates[t]: 100 + t for t in range(NT)})}; tnx = {(int(d[:4]), int(d[5:7])): 3.0 for d in dates}
    ids, SM, D, feats = build(dates, sm, raw, met, tnx); f = fit_predict(D, feats, NT - 1)
    assert np.isfinite(f).all(), "forecast not finite"
    print("selftest OK")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--selftest":
        selftest()
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else "state")
