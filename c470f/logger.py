"""C470F forward paper test: price every NEW Kalshi price-linked series in its first 14 days (prereg research_lab
claude/c470f-preregistration.md, sha 8f19dd4c... + addendum 1 9439485c...). Public data only (Kalshi, Yahoo): no keys, no orders.

Each run (every 2 hours at :40 ET via ci/scheduler.py):
1. Lists every Kalshi series; tickers in Crypto / Financials / Commodities / Economics that are not in known.json are new. The first run
   only records the known list. New series are tracked for 14 days (tracked.json).
2. For each tracked series, maps its underlying to a Yahoo symbol (with currency conversion when the rules settle in USD), prices every
   open market (Student-t digital or driftless barrier) and snapshots the live order book: snapshots/<YYYY-MM>.jsonl.
Scored offline by research_lab code/c470f_score.py. No new snapshots after 2027-06-30.
Usage: python3 logger.py STATE_DIR | python3 logger.py --selftest"""
import json, math, os, re, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone
from statistics import NormalDist
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York"); N = NormalDist(); UA = {"User-Agent": "research-client/1.0"}
API = "https://api.elections.kalshi.com/trade-api/v2"; YH = "https://query1.finance.yahoo.com/v8/finance/chart/"
CATS = ("Crypto", "Financials", "Commodities", "Economics"); TRACK_DAYS = 14; END = datetime(2027, 7, 1, tzinfo=ET)
REF_SD = 0.01; C_EWMA = 1.2; C_IV = 0.7; DF = 5
COINS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "ADA", "BNB", "AVAX", "LINK", "LTC", "DOT", "SUI", "TON", "ZEC", "NEAR", "SHIB", "BCH", "XLM",
         "TRX", "HBAR", "UNI", "AAVE", "APT", "ARB", "OP", "ATOM", "ETC", "FIL", "ICP", "XMR"]
COIN_NAMES = {"Bitcoin": "BTC", "Ethereum": "ETH", "Solana": "SOL", "Ripple": "XRP", "Dogecoin": "DOGE", "Cardano": "ADA", "Litecoin": "LTC",
              "Chainlink": "LINK", "Avalanche": "AVAX", "Polkadot": "DOT", "Zcash": "ZEC"}
YAHOO = [(r"\bTTF\b|Dutch TTF", "TTF=F"), (r"BRENT", "BZ=F"), (r"\bWTI\b|CRUDE OIL|CRUDE", "CL=F"), (r"NATURAL GAS|NATGAS|HENRY HUB", "NG=F"),
         (r"\bGOLD\b", "GC=F"), (r"\bSILVER\b", "SI=F"), (r"\bCOPPER\b", "HG=F"), (r"PLATINUM", "PL=F"), (r"PALLADIUM", "PA=F"),
         (r"HEATING OIL", "HO=F"), (r"\bCORN\b", "ZC=F"), (r"\bWHEAT\b", "ZW=F"), (r"SOYBEAN", "ZS=F"), (r"COFFEE", "KC=F"), (r"\bSUGAR\b", "SB=F"),
         (r"\bCOCOA\b", "CC=F"), (r"LIVE CATTLE", "LE=F"),
         (r"EUR.?USD", "EURUSD=X"), (r"GBP.?USD", "GBPUSD=X"), (r"USD.?JPY", "JPY=X"), (r"AUD.?USD", "AUDUSD=X"), (r"NZD.?USD", "NZDUSD=X"),
         (r"USD.?CAD", "CAD=X"), (r"USD.?MXN", "MXN=X"), (r"USD.?CHF", "CHF=X"), (r"USD.?CNY|USD.?CNH", "CNY=X"), (r"USD.?INR", "INR=X"),
         (r"USD.?BRL", "BRL=X"),
         (r"NASDAQ|\bNDX\b", "^NDX"), (r"S&P ?500|\bINX\b|\bSPX\b", "^GSPC"), (r"\bDOW\b|DJIA", "^DJI"), (r"RUSSELL", "^RUT"), (r"\bVIX\b", "^VIX"),
         (r"30.?Y(EA)?R?.{0,20}(YIELD|TREASURY)", "^TYX"), (r"10.?Y(EA)?R?.{0,20}(YIELD|TREASURY)", "^TNX"), (r"5.?Y(EA)?R?.{0,20}(YIELD|TREASURY)", "^FVX")]
IV = {"^GSPC": "^VIX", "^DJI": "^VIX", "^NDX": "^VXN"}
NOT_PRICE = re.compile(r"export|import|inventor|production|stockpile|rig count|refinery|demand|supply|volume|downloads|subscribers|jobs|claims|"
                       r"\bAAA\b|retail|CPI|inflation|menu|Big Mac|Whopper|foot traffic|spend|revenue|earnings|market cap|ETF flows|hashrate|difficulty", re.I)


# ---------------------------------------------------------------- network
def get(url, tries=4, timeout=40):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
                return json.loads(r.read())
        except Exception:  # noqa: BLE001
            time.sleep(2 + 3 * k)
    return None


_YC = {}


def yahoo(sym):
    """(currency, current price, list of daily closes) or None."""
    if sym in _YC:
        return _YC[sym]
    d = get(YH + urllib.parse.quote(sym) + "?range=6mo&interval=1d")
    try:
        r = d["chart"]["result"][0]; m = r["meta"]; c = [x for x in r["indicators"]["quote"][0]["close"] if x is not None]
        out = (m.get("currency") or "USD", float(m["regularMarketPrice"]), c) if c and m.get("regularMarketPrice") else None
    except Exception:  # noqa: BLE001
        out = None
    _YC[sym] = out; return out


def book(ticker):
    d = get(f"{API}/markets/{ticker}/orderbook")
    try:
        o = d["orderbook_fp"]
        yb = sorted(((float(p), float(q)) for p, q in o.get("yes_dollars") or []), reverse=True)
        nb = sorted(((float(p), float(q)) for p, q in o.get("no_dollars") or []), reverse=True)
    except Exception:  # noqa: BLE001
        return None
    return dict(bid=yb[0][0] if yb else None, ask=round(1 - nb[0][0], 4) if nb else None, bid_size=yb[0][1] if yb else 0.0,
                ask_size=nb[0][1] if nb else 0.0)


# ---------------------------------------------------------------- mapping and model
def underlying(series, title, rules):
    """Yahoo symbol of the underlying, or None if the series is not a plain market price."""
    text = f"{series} {title} {rules}"
    if NOT_PRICE.search(text) or not re.search(r"price|rate|yield|close|index|value|level|trade", rules, re.I):
        return None
    for name, c in COIN_NAMES.items():
        if re.search(rf"\b{name}\b", text):
            return f"{c}-USD"
    for c in COINS:
        if re.search(rf"\b{c}\b", text):
            return f"{c}-USD"
    for pat, sym in YAHOO:
        if re.search(pat, text, re.I):
            return sym
    return None


def ewma_vol(closes):
    v = None
    for a, b in zip(closes, closes[1:]):
        if a and b and a > 0 and b > 0:
            r = math.log(b / a); v = r * r if v is None else 0.94 * v + 0.06 * r * r
    return math.sqrt(v) if v else None


def reference(sym, rules):
    """(S in the settlement's units, daily sigma, info) or None."""
    y = yahoo(sym)
    if not y:
        return None
    cur, S, closes = y; conv = 1.0; info = dict(sym=sym, currency=cur, raw=S)
    if cur == "GBp":
        conv, cur = 0.01, "GBP"
    if cur != "USD" and re.search(r"\bUSD\b|U\.S\. dollars?|US dollars?", rules, re.I) and not sym.endswith("=X"):
        fx = yahoo(f"{cur}USD=X")
        if not fx:
            return None
        conv *= fx[1]; info["fx"] = fx[1]
    S *= conv; closes = [c * conv for c in closes]
    if sym in IV:
        iv = yahoo(IV[sym])
        if not iv:
            return None
        sig = C_IV * iv[1] / 100 / math.sqrt(252); info["iv"] = iv[1]
    else:
        e = ewma_vol(closes)
        if not e:
            return None
        sig = C_EWMA * e
    info.update(S=S, sigma_daily=sig); return S, sig, info


def tcdf(x, df=DF):
    """Student-t CDF via the regularized incomplete beta (series); accurate enough for pricing."""
    t = x * x / (x * x + df)
    ib = betainc(0.5, df / 2, t)
    return 0.5 + 0.5 * ib if x > 0 else 0.5 - 0.5 * ib


def _betacf(a, b, x):
    """Continued fraction for the incomplete beta (Numerical Recipes betacf)."""
    qab, qap, qam = a + b, a + 1, a - 1; c = 1.0; d = 1 - qab * x / qap
    d = 1 / (d if abs(d) > 1e-30 else 1e-30); h = d
    for m in range(1, 300):
        m2 = 2 * m; aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1 + aa * d; d = 1 / (d if abs(d) > 1e-30 else 1e-30); c = 1 + aa / c; c = c if abs(c) > 1e-30 else 1e-30; h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1 + aa * d; d = 1 / (d if abs(d) > 1e-30 else 1e-30); c = 1 + aa / c; c = c if abs(c) > 1e-30 else 1e-30; de = d * c; h *= de
        if abs(de - 1) < 3e-12:
            break
    return h


def betainc(a, b, x):
    """Regularized incomplete beta I_x(a, b)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lb = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)
    if x < (a + 1) / (a + b + 2):
        return math.exp(lb) * _betacf(a, b, x) / a
    return 1 - math.exp(lb) * _betacf(b, a, 1 - x) / b


def tdist_cdf(z):
    """CDF of a Student-t(df 5) scaled to unit sd."""
    return tcdf(z * math.sqrt(DF / (DF - 2)))


def is_barrier(m):
    """One-touch contract: the rules say it resolves if the level is reached at any point, or the event is a MAX / MIN / HIGH / LOW ladder
    (prereg addendum 2, 2026-12-13: Kalshi's "any one-minute closing price" wording and the HIGH / LOW tickers)."""
    if re.search(r"at any point|at least once|any time|any (one|1)[- ]minute|\breach(es)?\b|\bhits?\b", m.get("rules_primary") or "", re.I):
        return True
    return bool(re.search(r"MAX|MIN|(HIGH|LOW)[MWDY]?$", (m.get("event_ticker") or "").split("-")[0]))


def price(m, S, sig, now, crypto):
    """P(YES) or None."""
    try:
        exp = datetime.fromisoformat((m.get("expected_expiration_time") or m["close_time"]).replace("Z", "+00:00"))
    except Exception:  # noqa: BLE001
        return None
    days = (exp - now).total_seconds() / 86400
    if days <= 0:
        return None
    T = days if crypto else days * 5 / 7
    sd = math.sqrt(sig * sig * T + REF_SD ** 2); st = m.get("strike_type"); lo, hi = m.get("floor_strike"), m.get("cap_strike")
    if is_barrier(m):
        K = lo if st in ("greater", "greater_or_equal") else hi
        if not K or K <= 0:
            return None
        up = st in ("greater", "greater_or_equal")
        if (up and S >= K) or (not up and S <= K):
            return 1.0
        return min(1.0, 2 * (1 - N.cdf(abs(math.log(K / S)) / sd)))
    z = lambda k: (math.log(k) - math.log(S)) / sd  # noqa: E731
    if st in ("greater", "greater_or_equal") and lo and lo > 0:
        return 1 - tdist_cdf(z(lo))
    if st in ("less", "less_or_equal") and hi and hi > 0:
        return tdist_cdf(z(hi))
    if st == "between" and lo and hi and lo > 0:
        return tdist_cdf(z(hi)) - tdist_cdf(z(lo))
    return None


# ---------------------------------------------------------------- run
def log(sd, msg):
    s = datetime.now(ET).strftime("%Y-%m-%d %H:%M:%S ET ") + msg; print(s, flush=True)
    os.makedirs(f"{sd}/logs", exist_ok=True)
    with open(f"{sd}/logs/{datetime.now(ET):%Y-%m}.log", "a") as fh:
        fh.write(s + "\n")


def main(sd):
    now = datetime.now(timezone.utc)
    if now >= END:
        log(sd, "window over; nothing to do"); return
    os.makedirs(f"{sd}/snapshots", exist_ok=True)
    cur = {}
    for cat in CATS:                                # per-category lists also include series whose secondary category matches
        d = get(f"{API}/series?category={cat}&limit=10000")
        if not d or not d.get("series") or d.get("cursor"):
            log(sd, f"series list for {cat} unavailable or paged; nothing done (a partial list would mark old series as new)"); return
        for s in d["series"]:
            cur.setdefault(s["ticker"], dict(s, category=cat))
    kp, tp = f"{sd}/known.json", f"{sd}/tracked.json"
    known = set(json.load(open(kp))) if os.path.exists(kp) else None
    tracked = json.load(open(tp)) if os.path.exists(tp) else {}
    if known is None:
        json.dump(sorted(cur), open(kp, "w")); json.dump({}, open(tp, "w"))
        log(sd, f"first run: recorded {len(cur)} known series; nothing tracked yet"); return
    for t in sorted(set(cur) - known):
        tracked[t] = dict(first_seen=now.isoformat(timespec="seconds"), title=cur[t].get("title"), category=cur[t].get("category"),
                          sources=[x.get("name") for x in cur[t].get("settlement_sources") or []])
        log(sd, f"new series {t}: {cur[t].get('title')} ({cur[t].get('category')})")
    known |= set(cur); json.dump(sorted(known), open(kp, "w")); json.dump(tracked, open(tp, "w"), indent=1)
    recs, n_priced = [], 0
    for t, info in tracked.items():
        age = (now - datetime.fromisoformat(info["first_seen"])).total_seconds() / 86400
        if age > TRACK_DAYS:
            continue
        ms = (get(f"{API}/markets?series_ticker={t}&status=open&limit=1000") or {}).get("markets") or []
        if not ms:
            continue
        sym = underlying(t, info.get("title") or "", ms[0].get("rules_primary") or "")
        ref = reference(sym, ms[0].get("rules_primary") or "") if sym else None
        for m in ms:
            b = book(m["ticker"]); p = None
            if ref:
                p = price(m, ref[0], ref[1], now, sym.endswith("-USD") and sym[:-4] in COINS)
                p = None if p is None else round(min(1.0, max(0.0, p)), 4)
            n_priced += p is not None
            recs.append(dict(t=round(time.time(), 1), series=t, age_days=round(age, 2), ticker=m["ticker"], event=m["event_ticker"],
                             strike_type=m.get("strike_type"), floor=m.get("floor_strike"), cap=m.get("cap_strike"), barrier=is_barrier(m),
                             close=m.get("close_time"), exp=m.get("expected_expiration_time"), book=b, p=p, ref=ref[2] if ref else None,
                             sym=sym, volume=m.get("volume_fp"), oi=m.get("open_interest_fp"),
                             rules=(m.get("rules_primary") or "")[:300] if m is ms[0] else None))
    if recs:
        with open(f"{sd}/snapshots/{datetime.now(ET):%Y-%m}.jsonl", "a") as fh:
            for r in recs:
                fh.write(json.dumps(r, separators=(",", ":")) + "\n")
    active = [t for t, i in tracked.items() if (now - datetime.fromisoformat(i["first_seen"])).total_seconds() / 86400 <= TRACK_DAYS]
    gaps = [r for r in recs if r["p"] is not None and r["book"] and r["book"]["bid"] is not None and r["book"]["ask"] is not None
            and max(r["p"] - r["book"]["ask"], r["book"]["bid"] - r["p"]) >= 0.05]
    json.dump(dict(updated=datetime.now(ET).isoformat(timespec="seconds"), known=len(known), tracked_total=len(tracked), active=len(active),
                   markets=len(recs), priced=n_priced, gaps_5c_before_fee=len(gaps),
                   gap_series=sorted({r["series"] for r in gaps})), open(f"{sd}/status.json", "w"), indent=1)
    log(sd, f"snapshot: {len(active)} active new series, {len(recs)} markets, {n_priced} priced, {len(gaps)} with a 5c+ gap")


def selftest():
    assert underlying("KXTTFD", "Dutch TTF gas daily", "If the USD price of Dutch TTF is above 100.000 U.S. dollars at 4:59 PM") == "TTF=F"
    assert underlying("KXETHX", "Ethereum price", "If the price of Ethereum is above $3000 at 5 PM") == "ETH-USD"
    assert underlying("KXAAAGASD", "US gas price", "If average regular gas prices ... according to AAA") is None
    assert underlying("KXINXMAXMON", "Inx Max Monthly", "If the S&P 500 value is above 7400 at any point") == "^GSPC"
    assert abs(tdist_cdf(0.0) - 0.5) < 1e-9 and abs(tdist_cdf(1.0) - 0.8734) < 0.002 and tdist_cdf(-3) < 0.02
    now = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
    m = dict(strike_type="greater", floor_strike=100.0, expected_expiration_time="2026-12-09T22:00:00Z", rules_primary="above $100 at 5 PM",
             event_ticker="KXTEST-26DEC09")
    p = price(m, 100.0, 0.02, now, False); assert 0.45 < p < 0.55, p
    assert price(dict(m, floor_strike=90.0), 100.0, 0.02, now, False) > 0.99
    mb = dict(m, rules_primary="above $110 at any point before", floor_strike=110.0); pb = price(mb, 100.0, 0.02, now, False)
    assert 0 < pb < 0.05 and is_barrier(mb)
    mt = dict(m, rules_primary="If any one-minute closing price for gold published by Pyth - Gold is strictly above $110 per ounce after 5:20 PM ET", floor_strike=110.0)
    assert is_barrier(mt) and price(mt, 100.0, 0.02, now, False) == pb and is_barrier(dict(m, event_ticker="KXGOLDLOWM-31DEC26")) and not is_barrier(m)
    print("selftest OK")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--selftest":
        selftest()
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else "state")
