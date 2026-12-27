"""C527F forward paper log of the prop-account books of studies C527 to C529 (registration: c527f/README.md). Log only: no orders, no logins, nothing is bought.

Everything that can change is in c527f/book.json, filled by freeze.py from the research lab: accounts, plan rules, prices, books, strategy
constants, start date. Three steps a day:
1. Strategy days ("tape"), one row per calendar date and strategy at size 1: return, amounts traded and held, share of yesterday's position that
   is still open, and the hours of the day in order, each as (open, worst, best) profit since the day began.
   - X: BTC + ETH trend (C348F ens_positions on Yahoo closes), changed at 01:00 UTC; UTC day, Binance perpetual hours and funding;
   - I: S&P 500 + Nasdaq 100 swing (C450F k5_positions), changed at the US close; UTC day, the cash index while New York trades and the
     future's change since the last cash close outside those hours;
   - XI: both added; 06_*: trends in oil, gas, silver, gold, copper and four currencies, decided at the close of one trading day, held over the
     next, settlement to settlement, contract changes handled as in the simulator (research C527 team 06, lib6.py);
   - mixes: several of these in one account, added hour by hour. I~06_gold_trend*0.5 holds the index swing and half a unit of gold, I>06_gold_trend*1
     holds gold only while the index rule is flat.
2. Accounts: the simulator's acct9.c (research C529) for one path with saved state: all accounts of a book at one firm share the firm's limits on funded money, evaluation
   money and both together. Differences, because real days are known: stop and target are checked hour by hour, the worst point of an hour first; a
   stop fills at the worse of its level and that hour's open; a payout arrives a fixed number of days after the request; on a day without trading
   hours (weekend, holiday) a position only costs its holding fee. No firm failures, no refused payouts, no payout haircut (shown beside the
   result), and none of the daily shifts the simulator uses to set a strategy's edge.
3. Books: sums over accounts. Every book has accounts of its own.
Every market of an account keeps its own open result, its own charges and the day it was opened (amendment A4): what is closed in one market is that
market's own result, never a share of the others.
State folder: books.csv, accounts.csv, events.csv, signals.csv, tape.csv, legs.csv (the strategy days market by market), summary.md, state.json.
Usage: python3 c527f/book_logger.py [STATE_DIR]      (C527F_START=YYYY-MM-DD replays another start date)
"""
import csv, hashlib, importlib.util, json, os, sys, time
from bisect import bisect_left, bisect_right
from datetime import date, datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("c450f_for_c527f", os.path.join(HERE, "..", "c450f", "book_logger.py"))
c450 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(c450); base = c450.base; ET = base.ET
CFG = json.load(open(os.path.join(HERE, "book.json"))); ACC, FUT, TREND, BOOKS, CLS = (CFG[k] for k in ("accounts", "futures", "trends", "books", "classes"))
START = date.fromisoformat(os.environ.get("C527F_START") or CFG["start"]); HORIZON, PAY_DAYS = CFG["horizon_days"], CFG["payout_days"]
digest = lambda cfg: hashlib.sha256(json.dumps({k: v for k, v in cfg.items() if k != "amendments"}, sort_keys=True).encode()).hexdigest()[:16]; SHA = digest(CFG)      # lists, rules, pass marks (sim_range) and where the lists come from
dated = lambda x: str(x)[:10].count("-") == 2 and date.fromisoformat(str(x)[:10])
LATE, INF, DAY, TOL = 3, float("inf"), timedelta(days=1), CFG["hours_tolerance"]     # the job fails when a day is still incomplete LATE days later
# Keep one immutable, serializable copy per revision before runtime fields are added.
REGISTERED_BOOK = json.loads(json.dumps(CFG))
for _a in ACC:
    _a["p"] = {**dict.fromkeys(CFG["rule_names"], 0.0), **_a["rules"]}               # rules that are not listed are off
COIN = {"BTC-USD": "BTC", "ETH-USD": "ETH"}; IDX = {"^GSPC": ("ES=F", "S&P 500"), "^NDX": ("NQ=F", "Nasdaq 100")}
IDLE = sorted({k for q in CFG["parts"].values() for k in q if k[:5] == "idle|"})    # idle|06_gold_trend: the gold trend, held only while the index rule is flat
NAME = {**COIN, **{k: v[1] for k, v in IDX.items()}, **{k: v["name"] for k, v in FUT.items()}}
KIND = {**dict.fromkeys(COIN, "crypto"), **dict.fromkeys(IDX, "index"), **{k: v["cls"] for k, v in FUT.items()}}      # class of every market
_get = base.get


def paced(*a, **k):
    time.sleep(.2); return _get(*a, **k)


base.get = paced                                                                    # at most a few public requests a second, in this process only


# ---------------------------------------------------------------- strategy days
def chart(sym, query):
    """[(start of the bar in New York time, open, high, low, close)] of one public Yahoo chart reply; bars with holes are left out."""
    r = base.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{base.urllib.request.quote(sym)}?{query}")["chart"]["result"][0]; q = r["indicators"]["quote"][0]
    return [(datetime.fromtimestamp(t, ET), *v) for t, *v in zip(r.get("timestamp", []), q["open"], q["high"], q["low"], q["close"]) if None not in v]


def session(t):
    """trading day a New York time belongs to: futures trade from 18:00 the evening before."""
    return (t + timedelta(hours=6)).date()


def roll_days(kind, days):
    """first trading day of every new contract (lib6.rolls). After the last bar every weekday without a New York holiday counts as a trading
    day, so the running month has its roll day in the right place."""
    ix = days + [x for x in (days[-1] + DAY * i for i in range(1, 63)) if x.weekday() < 5 and x not in base.HOLIDAYS]; at = lambda d: bisect_right(ix, d) - 1; out = []
    for y, m in sorted({(d.year, d.month) for d in ix}):
        a = date(y, m, 1); end = (a + DAY * 31).replace(day=1) - DAY; p = at(date(y, m, 25)) - 2 if kind == "CL" else at(end) - 1 if kind == "NG" else at(a + DAY * ((2 - a.weekday()) % 7 + 14)) - 1
        if p > 0 and (ix[p].year, ix[p].month) == (y, m):
            out += [ix[p - 1], ix[p]] if kind == "NG" else [ix[p]]                   # gas: the day before counts too
    return set(out)


def clean_returns(x, D, usd):
    """{trading day: (return without the jump to the next contract, symbol whose hours show that day or None)} of future x (lib6.market)."""
    kind, days = FUT[x]["roll"], list(D[x]); R = roll_days(kind, days) if kind else (); out = {}
    for y, d in zip(days, days[1:]):
        r, src = D[x][d][3] / D[x][y][3] - 1, x
        if d in R and kind == "NG":
            r, src = 0.0, None
        elif d in R and kind == "CL":                                               # crude's own change holds the jump: Brent's change instead
            b = D["BZ=F"]; z = [q for q in b if q < d]; r, src = (b[d][3] / b[z[-1]][3] - 1, "BZ=F") if d in b and z else (0.0, None)
        elif d in R:                                                                # currencies: a month of the interest difference
            T = CFG["rates"]; i = (d.year - T["from"][0]) * 12 + d.month - T["from"][1]; r -= ((T["USD"][i] if i < len(T["USD"]) else usd(d)) - T[x][min(i, len(T[x]) - 1)]) / 1200
        out[d] = (r, src)
    return out


def track(R):
    """{trading day: weight decided at its close} of one future at 1% a day of movement: average sign of the 21, 63 and 252-day change over
    volatility, changed only when it turns, goes flat or is off by more than a fifth (lib6 sig, unit, trend, track)."""
    px, p, h, s, w, out = [], 1.0, 0.0, [0.0, 0.0], [0.0, 0.0], {}
    for i, (d, (r, _)) in enumerate(R.items()):
        p *= 1 + r; px.append(p)
        for j, span in enumerate((30, 250)):
            a = 1 - 2 / (span + 1); s[j], w[j] = s[j] * a + r * r, w[j] * a + 1
        u = .01 / max((s[0] / w[0]) ** .5, .5 * (s[1] / w[1]) ** .5, 1e-9); t = u * sum(base.sgn(p / px[i - n] - 1) for n in (21, 63, 252)) / 3 if i >= 252 else 0.0
        if t == 0 or t * h < 0 or abs(t - h) > .2 * u:
            h = t
        out[d] = h
    return out


def index_line(cash, fut, C):
    """([(time in s, open, high, low, close)], {session: time of its close}): one price line in cash-index points. While New York trades it is the
    cash index, outside those hours the future's change since the last cash close; every session ends at its official close C."""
    sec = lambda t: int(t.timestamp()); S, ends, L = {}, {}, []; first = min((b[0].date() for b in cash + fut), default=date.max)
    for b in cash:
        if b[0].hour < 16 and b[0].date() in C:
            S.setdefault(b[0].date(), []).append(b)
    for d in C:
        if d >= first:
            v = S.get(d, []); ends[d] = v[-1][0] + timedelta(minutes=30) if v else datetime(d.year, d.month, d.day, 16, tzinfo=ET)
            L += [(sec(t), o, h, l, c) if t != v[-1][0] else (sec(t), o, max(h, C[d]), min(l, C[d]), C[d]) for t, o, h, l, c in v]
    z = sorted(ends); k = [b[0] for b in fut]
    for t, o, h, l, c in fut:
        d = t.date(); y = [q for q in z if ends[q] <= t]; i = bisect_left(k, ends[y[-1]]) - 1 if y else -1
        if i >= 0 and not (d in S and S[d][0][0] <= t < ends[d]):
            f = C[y[-1]] / fut[i][4]; L.append((sec(t), o * f, h * f, l * f, c * f))
    return sorted(L), {d: sec(t) for d, t in ends.items()}


def part(cls, ret, old, new, fund=0.0, late=False, dead=False, after=0.0):
    """one market of a strategy day at size 1. old, new: signed position before and after the day's trade at the same price, as a share of the account; carried: what
    stays open, closed: what is closed. late: traded at the US close (index), after: the part of the
    result that comes after that trade, it belongs to the position held from then on; dead: cannot be traded at a price of that day."""
    k = round(min(abs(old), abs(new)) if old * new > 0 else 0.0, 7); h = round(abs(new), 7)
    return dict(cls=cls, ret=round(ret, 8) + 0.0, carried=k, closed=max(0.0, round(abs(old) - k, 7)), traded=round(abs(new - old), 7), held=h, fund=round(fund, 8) + 0.0, after=round(after, 8) + 0.0, late=bool(late), dead=bool(dead))


def row(ret, hours, traded, held, fund=0.0, kept=0.0, note="", shut=False, opened=False, legs=None):
    """one strategy day at size 1, rounded exactly as tape.csv shows it, so that every account can be recomputed from the files. hours in basis
    points, none when the market is closed all day; traded, held: share of the account per market class; fund: financing and extra cost of the
    day; kept: share of yesterday's position that is still open; active: counts as a trading day, which needs a price for at least one market of the position; legs: every market by itself, see part(), the totals are their sums; shut: part of the
    position cannot be closed at a price of that day; opened: a new trade is opened in a market with a price."""
    f = lambda q: {c: round(v, 7) for c, v in q.items() if round(v, 7)}; traded, held = f(traded), f(held)
    if legs is None:                                                                 # one market, for the made-up days of the tests
        h = sum(held.values()); legs = {"all": dict(part(next(iter(held), "crypto"), ret, h, h, fund, dead=not hours), carried=kept * h, closed=(1 - kept) * h, traded=sum(traded.values()))}
    else:
        both = lambda k: f({c: sum(q[k] for q in legs.values() if q["cls"] == c) for c in CLS}); add = ret, fund, traded, held; ret, fund = (sum(q[k] for q in legs.values()) for k in ("ret", "fund")); traded, held = both("traded"), both("held"); opened = any(q["held"] - q["carried"] > 1e-6 and q["traded"] > 1e-6 and not q["dead"] for q in legs.values())
        if abs(ret - add[0]) > 1e-6 or abs(fund - add[1]) > 1e-6 or any(abs(a.get(c, 0.0) - b.get(c, 0.0)) > 1e-6 for a, b in ((traded, add[2]), (held, add[3])) for c in CLS):
            raise SystemExit("C527F the markets of a strategy day do not add up to the day")
    return dict(ret=round(ret, 8), hours=[[round(v * 1e4, 2) + 0.0 for v in h] for h in hours], traded=traded, held=held, fund=round(fund, 8), kept=round(kept, 6), note=note, shut=bool(shut and hours), opened=bool(opened and hours), active=bool(hours and any((q["held"] or q["traded"]) and not q["dead"] for q in legs.values())), legs=legs)


def still_open(old, new):
    """(amount of yesterday's position that is still open, yesterday's position), both added over instruments"""
    return sum(min(abs(old[x]), abs(new[x])) for x in old if old[x] * new[x] > 0), sum(map(abs, old.values()))


def mixed(d, parts, T):
    """one day of several strategies in one account, {strategy: share}. Every UTC hour adds the parts: worst points of the same hour add up in full,
    the last price counts as the best. Markets without a price that day are left out, what they earn is booked market by market. What a future did before midnight UTC belongs to the first hour, a closed market keeps its last price."""
    q = [(w, T[k]) for k, w in parts.items()]; live = [(w, r, {}) for w, r in q if r["hours"] and any(not v["dead"] for v in r["legs"].values())]; t0 = datetime.combine(d, datetime.min.time(), timezone.utc); H, last = [], [0.0] * len(live)
    for _, r, box in live:
        for i, h in enumerate(r["hours"]):
            t = r["at"][i] if "at" in r else i; n = t if "at" not in r else 0 if not t else min(max(int((t - t0).total_seconds() // 3600), 0), 23); box.setdefault(n, []).append((*h[:2], r["end"][i] * 1e4 if "at" in r else h[2]))
    for n in range(24 if live else 0):
        o = lo = c = 0.0
        for j, (w, _, box) in enumerate(live):
            b = box.get(n) or [(last[j],) * 3]; o += w * b[0][0]; lo += w * min(min(v) for v in b); last[j] = b[-1][2]; c += w * last[j]
        H.append((o / 1e4, lo / 1e4, c / 1e4))
    add = lambda f: {c: sum(w * r[f].get(c, 0.0) for w, r in q) for c in CLS}; o, y = (sum(w * r["open"][i] for w, r in q) for i in (0, 1)); rest = d.weekday() > 4 and not add("held")["crypto"]; legs = [r for _, r in q if r["held"] or r["traded"]]; H = [] if legs and not any(r["hours"] for r in legs) else H      # a flat part does not lend its hours to a closed market
    m = row(sum(w * r["ret"] for w, r in q), H, add("traded"), add("held"), sum(w * r["fund"] for w, r in q), 1.0 if rest else o / y if y else 0.0, "; ".join(r["note"] for _, r in q if r["note"]), any(r["shut"] or not r["hours"] or any(v["dead"] and v["held"] + v["traded"] > 0 for v in r["legs"].values()) for r in legs), any(r["opened"] for r in legs),
            {x: {**v, **{f: round(w * v[f], 8) for f in ("ret", "carried", "closed", "traded", "held", "fund", "after")}} for w, r in q for x, v in r["legs"].items()}); assert len(m["legs"]) == sum(len(r["legs"]) for _, r in q), "a market in two parts of one strategy"; return m


def index_and_coin(d, c, i):
    """Build the standalone and combined tapes from tradable hours and all market marks."""
    z = dict(legs={}, H=[[0.0] * 3] * 24, turn=0.0, held=0.0, fund=0.0, open=(0.0, 0.0)); T = {}
    for k, a, b in (("X", c, z), ("I", z, i), ("XI", c, i)):
        H = [[p + q for p, q in zip(*h)] for h in zip(a["H"], b["H"])]; o, y = (p + q for p, q in zip(a["open"], b["open"]))
        markets = {**a["legs"], **b["legs"]}
        unavailable = any(v["dead"] and (v["held"] or v["traded"]) for v in markets.values())
        T[k] = row(sum(v["ret"] for v in markets.values()), [] if k == "I" and i["quiet"] else H, dict(crypto=a["turn"], index=b["turn"]), dict(crypto=a["held"], index=b["held"]), a["fund"] + b["fund"], 1.0 if k == "I" and d.weekday() > 4 else o / y if y else 0.0, "", unavailable, a["held"] - a["open"][0] > 1e-6 and a["turn"] > 1e-6 or b["held"] - b["open"][0] > 1e-6 and b["turn"] > 1e-6, markets)
        T[k]["open"] = (o, y)
    return T


class Live:
    """public data for the complete UTC days first..last: positions(D) to hold on a day, day(d, ...) = that day's strategy rows."""
    def __init__(s, first, last, now):
        today, s.why = now.astimezone(timezone.utc).date(), ""; a, e = base.epoch(first - DAY * 8), int(now.timestamp())
        try:
            s.px = {x: {d: v for d, v in base.yahoo(x).items() if d < today} for x in ("^GSPC", "^NDX", "^RUT", "^VIX", *COIN)}                # (high, low, close)
            s.D = {x: {session(t): v for t, *v in chart(x, f"period1={base.epoch(date.fromisoformat(CFG['history_from']))}&period2={e}&interval=1d")} for x in (*FUT, "^IRX")}
            s.D = {x: {d: v for d, v in sorted(q.items()) if d.weekday() < 5 and d < today} for x, q in s.D.items()}                          # [open, high, low, close]
            H = {x: chart(x, f"period1={a}&period2={e}&interval=60m") for x in (*FUT, *IDX, *(v[0] for v in IDX.values()))}
        except Exception as x:
            raise SystemExit(f"::error::C527F: price download failed, nothing logged: {type(x).__name__}: {x}")
        irx = s.D["^IRX"]; k = list(irx); s.usd = lambda d: irx[k[max(bisect_left(k, d) - 1, 0)]][3]                                         # 3-month bill, last close before d
        s.R = {x: clean_returns(x, s.D, s.usd) for x in FUT if x != "BZ=F"}; s.W = {x: track(R) for x, R in s.R.items()}; s.H = {}
        for x in FUT:                                                               # hours of each future and the bar in which each day settles
            b = [q for q in H[x] if q[0].hour != 17]; s.H[x] = (b, {q[0].date(): i for i, q in enumerate(b) if q[0].hour <= FUT[x]["settle"]})
        s.C = {k: {d: v[2] for d, v in s.px[k].items()} for k in ("^VIX", "^GSPC", "^RUT", "^NDX")}; s.ens = {}
        s.K5 = c450.k5_positions({x: base.us_votes(s.px[x], s.C["^VIX"], s.C["^GSPC"], s.C["^RUT"], list(s.px[x])) for x in IDX}, s.px, list(IDX))
        s.line = {x: index_line(H[x], [q for q in H[IDX[x][0]] if q[0].hour != 17], s.C[x]) for x in IDX}
        for c in COIN:                                                              # the next day's position uses closes up to the day before only
            q = dict(s.px[c]); d = max(q); q[d + DAY] = q[d]; s.ens[c] = base.ens_positions(q)

    def missing(s, d):
        """True when the US or futures close of weekday d should be there and is not. A later bar proves that d was a holiday."""
        if d.weekday() > 4 or d in base.HOLIDAYS:
            return False
        m = [x for x, q in [(x, s.px[x]) for x in s.C] + [(x, s.D[x]) for x in FUT] if d not in q and max(q) < d]
        s.why = f"close of {d} not published for {', '.join(m)}" if m else s.why; return bool(m)

    def coins(s, D):
        v = {c: s.ens[c][D] * CFG["coin"]["scale"] for c in COIN}; f = min(1.0, CFG["coin"]["cap"] / max(sum(map(abs, v.values())), 1e-12)); return {c: q * f for c, q in v.items()}

    def index(s, D):
        """index units per $1 of account held after the last US close before D"""
        out = {}
        for x in IDX:
            days, C, seq = s.K5[x]; y = days[bisect_left(days, D) - 1]; q = [z for z in seq if z[0] == y]; out[x] = 0.0
            if q:
                _, i, kind, p = q[-1]; r = p["sg"] * (C[i] / p["e"] - 1)
                if kind == "entry" or not (r <= -p["u"] or r >= 2 * p["u"] or i - p["i0"] >= 7):
                    out[x] = p["sg"] * p["n"] / 1e5 / p["e"]
        return out

    def trend(s, k, D):
        """share of the account in each future on day D, decided at the last settlement before D, within the class limit"""
        P = {}; g = {}
        for x, w in TREND[k]["legs"].items():
            days = list(s.W[x]); P[x] = TREND[k]["k"] * w * s.W[x][days[bisect_left(days, D) - 1]]; g[FUT[x]["cls"]] = g.get(FUT[x]["cls"], 0.0) + abs(P[x])
        return {x: p * min(1.0, CFG["class_cap"][FUT[x]["cls"]] / max(g[FUT[x]["cls"]], 1e-12)) for x, p in P.items()}

    def positions(s, D):
        """({strategy: {instrument: amount}} to hold during day D at size 1, {instrument: last price}), from closes before D only. Coins and futures
        as a share of the account, index trades as units per $1. None when a close is not published yet."""
        if any(D not in s.ens[c] for c in COIN):
            s.why = f"coin close of {D - DAY} not published"; return None
        if s.missing(D - DAY):
            return None
        px = {x: q[max(d for d in q if d < D)][-1] for x, q in [(x, s.px[x]) for x in (*COIN, *IDX)] + [(x, s.D[x]) for x in FUT]}
        return dict(X=s.coins(D), I=s.index(D), **s.trends(D)), px

    def trends(s, D):
        """every trend on day D, and those held only while the index rule is flat. A trend is chosen at the settlement of the last US trading day before D,
        hours before the US close of that day, so it knows the index position after the close before that one (research C528, amendment A7)"""
        days = s.K5["^GSPC"][0]; f = 0.0 if any(s.index(days[bisect_left(days, D) - 1]).values()) else 1.0; q = {k: s.trend(k, D) for k in TREND}
        return {**q, **{k: {x: v * f for x, v in q[k[5:]].items()} for k in IDLE}}

    def before(s, D):
        """what was held just before day D: coin units per $1, index units per $1 and the futures of the weekday before"""
        y = D - DAY; w = y - DAY * max(y.weekday() - 4, 0); q = s.coins(y); o = {}
        for c in COIN:
            base.binance_hourly(base.BIN[c], y, y); r = (base.KL[(base.BIN[c], y)] or {}).get(base.epoch(y) + 3600)
            if r is None:
                s.why = f"Binance hours of {y} not published"; return None
            o[c] = q[c] / float(r[1])
        return dict(X=o, I=s.index(D), **s.trends(w))

    def coin_day(s, d, pos, old):
        """UTC day of the coins: yesterday's units until 01:00, today's from then on"""
        T = base.epoch(d); H = [[0.0] * 3 for _ in range(24)]; turn = fund = 0.0; new, at, legs = {}, {}, {}
        for c in COIN:
            b = base.binance_hourly(base.BIN[c], d, d); F = base.funding_day(base.BIN[c], d); k = base.KL[(base.BIN[c], d)]
            if F is None or any(T + 3600 * h not in b for h in range(-1, 24)):
                s.why = f"Binance files of {d} not published"; return None
            prev = b[T - 3600][2]; o = [float(k[T + 3600 * h][1]) for h in range(24)]; q0 = old[c]; new[c] = q1 = pos[c] / o[1]; at[c] = o[1]; a = q0 * (o[1] - prev)
            for h in range(24):
                hi, lo, cl = b[T + 3600 * h]; q, f = (q1, lambda p: a + q1 * (p - o[1])) if h else (q0, lambda p: q0 * (p - prev))
                for j, p in enumerate((o[h], lo if q > 0 else hi, cl)):
                    H[h][j] += f(p)
            turn += abs(pos[c] - q0 * o[1]); fund += F * (2 * pos[c] + q0 * prev) / 3; legs[c] = part("crypto", a + q1 * (cl - o[1]), q0 * o[1], pos[c], F * (2 * pos[c] + q0 * prev) / 3)
        return dict(legs=legs, H=H, turn=turn, held=sum(map(abs, pos.values())), fund=fund, new=new, open=still_open({c: old[c] * at[c] for c in COIN}, pos))

    def index_day(s, d, u0, u1):
        """UTC day of the index trades: yesterday's units until the US close, the new ones from then on"""
        T = base.epoch(d); H = [[0.0] * 3 for _ in range(24)]; turn = fund = 0.0; at, legs = {}, {}
        for x in IDX:
            L, ends = s.line[x]; n = bisect_left(L, (T,)); b = L[n:bisect_left(L, (T + 86400,))]; last = prev = L[n - 1][4]; tc = ends.get(d); a, p0, u = 0.0, prev, u0[x]
            if n == 0 or d in s.C[x] and not [q for q in b if tc - 7200 <= q[0] < tc]:
                s.why = f"hours of {x} on {d} missing"; return None
            # A Sunday futures mark changes the retained index lot. It cannot trigger a live stop.
            unavailable = d.weekday() > 4 or not b
            for h in range(24):
                if T + 3600 * h == tc:                                              # the US close: old units out, new ones in
                    C = s.C[x][d]; a, p0, u, last = u * (C - prev), C, u1[x], C
                q = [z for z in b if (z[0] - T) // 3600 == h]; o, hi, lo, cl = (q[0][1], max(z[2] for z in q), min(z[3] for z in q), q[-1][4]) if q else (last,) * 4
                for j, p in enumerate((o, lo if u > 0 else hi, cl)):
                    if not unavailable:
                        H[h][j] += a + u * (p - p0)
                last = cl
            at[x] = p0 if tc in range(T, T + 86400) else last; turn += abs(u1[x] - u0[x]) * at[x]; night = max(u1[x], 0.0) * at[x] * CFG["index"]["night_long"]; fund += night
            legs[x] = part("index", a + u * (last - p0), u0[x] * at[x], u1[x] * at[x], night, True, unavailable, u * (last - p0) if tc in range(T, T + 86400) else 0.0)
        return dict(legs=legs, H=H, quiet=all(v["dead"] for v in legs.values()), turn=turn, held=sum(abs(u1[x]) * at[x] for x in IDX), fund=fund, new=u1, open=still_open({x: u0[x] * at[x] for x in IDX}, {x: u1[x] * at[x] for x in IDX}))

    def leg(s, x, d, hourly):
        """{hour: (open, high, low, close)} of future x on trading day d as a change since the last settlement. Yahoo's hours are often on another
        contract than its daily closes, so they are measured against themselves; None when they are thin or change contract that day."""
        src = s.R[x][d][1]
        if src is None:
            return {}
        D = s.D[src]; y = max(q for q in D if q < d); p, c = D[y][3], D[d][3]
        if not hourly:
            o, *v = D[d]; return {0: [FUT[src]["open_share"] * (o / p - 1)] + [q / p - 1 for q in v]}
        b, at = s.H[src]; i, j = at.get(y), at.get(d); ref = lambda n, v: v if b[n][3] <= v <= b[n][2] else (b[n][2] + b[n][3]) / 2
        if i is None or j is None or j - i < 15 or abs(ref(j, c) / ref(i, p) - c / p) > TOL:
            return None
        q = ref(i, p); return {z[0]: [v / q - 1 for v in z[1:]] for z in b[i + 1:j + 1]}

    def trend_day(s, k, d, P, old):
        """one calendar day of a futures strategy at size 1. Trades are booked on weekdays, as in the simulator; weekends and holidays have no hours."""
        cls = lambda q: {c: sum(abs(v) for x, v in q.items() if FUT[x]["cls"] == c) for c in CLS}; extra = lambda q: sum(abs(v) * FUT[x]["extra"] for x, v in q.items()); hold = [x for x in P if P[x]]
        if d.weekday() > 4:
            return dict(row(0.0, [], {}, cls(P), 0.0, 1.0, legs={x: part(FUT[x]["cls"], 0.0, v, v, dead=True) for x, v in P.items()}), open=(sum(map(abs, P.values())),) * 2)
        turn = {x: P[x] - old[x] for x in P}; a, b = still_open(old, P); H, at, end, note = [], [], [], ""; bare = any(d not in s.R[x] or s.R[x][d][1] is None for x in P if P[x] or old[x])      # a market without a price of that day
        ret = -sum(P[x] for x in hold if FUT[x]["cls"] == "metal") * s.usd(d) / 36500 * (3 if d.weekday() == 0 else 1)       # metals: longs pay interest, shorts earn it
        if any(d in s.R[x] for x in P):                                             # a market without a bar that day has its change in the next one
            hold = [x for x in hold if d in s.R[x]]; ret += sum(P[x] * s.R[x][d][0] for x in hold); L = {x: s.leg(x, d, True) for x in hold}; last = dict.fromkeys(hold, 0.0); note = "; ".join(f"{NAME[x]}: contract change" for x in hold if s.R[x][d][1] != x); day = None in L.values()
            if day:
                L = {x: s.leg(x, d, False) for x in hold}; note += "; " * bool(note) + "one daily bar"
            for t in sorted({t for v in L.values() for t in v}):
                h = [0.0] * 3; dip = 0.0
                for x in hold:
                    o, hi, lo, cl = L[x].get(t, [last[x]] * 4); p = P[x]; last[x] = cl; w = min(p * hi, p * lo); h[0] += p * o; h[1] += w; h[2] += p * cl if len(hold) > 1 else max(p * hi, p * lo); dip += (min(p * cl, 0.0) - w) ** 2
                H.append([h[0], min(h[0], h[2], 0.0) - dip ** .5, h[2]] if day and len(hold) > 1 else h); at.append(t); end.append(sum(P[x] * last[x] for x in hold))      # whole-day dips of several markets do not add up in full
            H, at, end = H or [[0.0] * 3], at or [0], end or [0.0]                  # open, but flat or in the days around a gas contract change
        legs = {}
        for x in P:                                                                  # every market by itself
            on = d in s.R[x]; cash = P[x] * s.usd(d) / 36500 * (3 if d.weekday() == 0 else 1) if FUT[x]["cls"] == "metal" else 0.0
            legs[x] = part(FUT[x]["cls"], (P[x] * s.R[x][d][0] if on else 0.0) - cash, old[x], P[x], abs(turn[x]) * FUT[x]["extra"], False, not on or s.R[x][d][1] is None)
        return dict(row(ret, H, cls(turn), cls(P), extra(turn), a / b if b else 0.0, note, bare, sum(map(abs, P.values())) - a > 1e-6 and sum(map(abs, turn.values())) > 1e-6, legs), at=at, end=end, open=(a, b))

    def day(s, d, pos, old):
        """({strategy: row}, what is held at the end of day d) or None when data are missing. pos = the logged positions, old = held before."""
        if s.missing(d):
            return None
        c = s.coin_day(d, pos["X"], old["X"]); i = s.index_day(d, old["I"], s.index(d + DAY)) if c else None
        if i is None:
            return None
        T = index_and_coin(d, c, i)
        T.update({k: s.trend_day(k, d, pos[k], old[k]) for k in (*TREND, *IDLE)}); T.update({k: mixed(d, q, T) for k, q in CFG["parts"].items() if k != "XI"})
        return {k: v for k, v in T.items() if k not in IDLE}, dict(X=c["new"], I=i["new"], **{k: pos[k] if d.weekday() < 5 else old[k] for k in (*TREND, *IDLE)})


# ---------------------------------------------------------------- accounts: acct9.c (research C529) for one path with saved state, money as a share of the account
STEP = dict(ph=0, bal=0.0, peak=0.0, best=0.0, worst=0.0, base=0.0, days=0, good=0, npay=0, taken=0.0, due=-1, flat=True, strikes=0, lock=False, df=0.0)


def new_state():
    """act: open; ch: charges of the open position that no closed trade has carried yet; lots: {market: [[open result, charges, day it was opened], ...]}, op and ch are their sums;
    exit: what closing each market costs since the last evening; tally: closed result by opening day (AquaFunded); df: result of an exit that fell on a day without a price, filled at the next open and counted on the first day on which every market has a price; next: day of the next purchase; floor: lowest result allowed; op, age: open result of the position and its days; froz: no trading before this day; since: start of the step or payout cycle; asked: payout on its way; hold: passed,
    but the firm's funded money is used up, so it waits; waited: days of that; lock: the target of the evaluation is reached and everything is closed, only
    trading days or good days are missing"""
    return dict(STEP, hold=False, held=0, waited=0, act=False, next=0, tries=0, floor=0.0, op=0.0, ch=0.0, lots={}, tally={}, exit={}, age=0, asked=0.0, froz=0, since=0, begun=0, fee=0.0, paid=0.0, first=-1, breaches=0, funded=0, extra=0)


def place(S, A, funded):
    """is there room at the firm of account A for its money: funded, or in one more evaluation? Firms limit funded money, evaluations and both together.
    Every book has accounts of its own, so only the accounts of the same book count."""
    L = CFG["limits"].get(A["firm"])
    if not L:
        return True
    on = [(Q["account"], a, a["ph"] >= Q["p"]["steps"] and not a["hold"]) for Q in ACC if Q["firm"] == A["firm"] and Q["books"] == A["books"] and Q is not A for a in [S["acc"][str(Q["id"])]] if a["act"]]; f, e = (sum(B for B, _, g in on if g == w) for w in (True, False)); B = A["account"]
    return (f + B <= (L[0] or INF) if funded else e + B <= (L[1] or INF)) and e + f + B <= (L[2] or INF)


def opening(a, A, d, room=lambda A, funded: True):
    """start of day d (0 = the first): purchase, monthly fee, payout that arrives, a free place for an account that passed and waited. A purchase
    without room at the firm is tried again the next day. Returns [(event, share of the account, note)]."""
    p, ev = A["p"], []
    if not a["act"] and d == a["next"] and d <= p["last_day"] and a["tries"] < p["tries"]:
        if not room(A, not p["steps"]):
            a["next"] = d + 1; return ev
        a.update(STEP, act=True, tries=a["tries"] + 1, fee=a["fee"] + p["fee"], floor=-(p["loss_eval"] if p["steps"] else p["loss_funded"]), froz=d, since=d, begun=d, op=0.0, ch=0.0, lots={}, tally={}, age=0, funded=a["funded"] if p["steps"] else 1); ev.append(("purchase", -p["fee"], f"try {a['tries']} of {p['tries']:.0f}"))
    if a["act"] and a["hold"] and A["firm"] in CFG.get("queue", []):
        return ev                                                                    # let in by queue()
    if a["act"] and a["hold"]:
        if not room(A, True):
            a["waited"] += 1; return ev
        a.update(hold=False, froz=d + 3, since=d + 3, funded=1, fee=a["fee"] + p["activation"]); ev.append(("funded place free", None, f"{a['waited']} days waited so far")); return ev
    if a["act"] and a["ph"] < p["steps"] and p["monthly"] > 0 and d > a["begun"] and (d - a["begun"]) % 30 == 0:
        a["fee"] += p["monthly"]; ev.append(("monthly fee", -p["monthly"], ""))
    if a["act"] and a["due"] == d:
        a.update(due=-1, paid=a["paid"] + a["asked"], first=d if a["first"] < 0 else a["first"], npay=a["npay"] + 1, since=d, good=0, best=a["best"] if p["best_for_life"] > 0 else 0.0, worst=0.0, base=a["bal"], floor=0.0 if p["floor_to_start"] > 0 and a["floor"] < 0 else a["floor"]); ev.append(("payout received", a["asked"], f"number {a['npay']}"))
        if a["npay"] >= p["max_payouts"]:
            a.update(act=False, next=d + int(p["breach_wait"])); ev.append(("ended", None, "last payout this plan allows"))      # bought again like a lost one
    return ev


def trades(a, d):
    return a["act"] and not a["hold"] and a["due"] < 0 and d >= a["froz"]


def size(a, A):
    return A["p"]["size_eval" if a["ph"] < A["p"]["steps"] else "size_funded"]


def playing(a, A):
    """the strategy the account trades in its present stage"""
    return A["trade"][a["ph"] >= A["p"]["steps"]]


def leverage(A, held, z):
    """part of the wanted position the firm's leverage limits allow. All classes share one margin, so their use of it is added up"""
    return 1.0 / max(1.0, sum(z * held.get(c, 0.0) / m for c, m in A["leverage"].items()))


def lived(A, R, z):
    """the strategy day as this account has it, per unit of size: return, hours, slippage when a stop closes the day, cost of opening the
    whole position, and every market by itself. Costs per side and per day held are the firm's table; profit above the firm's daily cap does not count. The margin of a day is
    that of the larger position, before or after its orders."""
    f = leverage(A, R.get("margin", R["held"]), z); side, night = A["costs"]; add = lambda q, w: sum(v * w[CLS.index(c)] for c, v in q.items()); top = A["daycap"] / z if A["daycap"] else INF; g = f / 1e4; legs = {}
    for x, q in R["legs"].items():                                                  # every market: result, share still open, charges of the day, of these for closing, of opening what was carried, of closing all of it
        c = CLS.index(q["cls"]); old = q["carried"] + q["closed"]; k = q["carried"] / old if old > 1e-12 else -1.0      # -1: nothing was held yesterday
        # The tape includes the exchange surcharge in fund for scheduled trades.
        # Costs of real sales, missing trades and re-entry need the full per-side rate.
        per_side = side[c] + FUT.get(x, {}).get("extra", 0.)
        legs[x] = dict(ret=q["ret"] * f, after=q["after"] * f, kept=0.0 if 0 <= k < 1e-6 else k, cost=(q["traded"] * side[c] + q["held"] * night[c] + q["fund"]) * f, close=q["closed"] * per_side * f, carry=q["carried"] * per_side * f, entry=q["held"] * per_side * f, on=q["held"] > 1e-9, day=q["held"] > 1e-9 or q["late"] and old > 1e-9, late=q["late"], dead=q["dead"])
    live = {x: q for x, q in R["legs"].items() if not (R["shut"] and q["dead"])}; ret = sum(q["ret"] for q in live.values()) if R["shut"] else R["ret"]; held = {c: sum(q["held"] for q in live.values() if q["cls"] == c) for c in CLS} if R["shut"] else R["held"]      # a market without a price is not part of the day's path
    if ret * f > top:
        legs[max(live, key=lambda x: legs[x]["ret"])]["ret"] -= ret * f - top
    return min(ret * f, top), [(o * g, w * g, min(b * g, top)) for o, w, b in R["hours"]], add(held, CFG["slip"]) * f, sum(q["entry"] for q in legs.values()), legs


def levels(a, p, op, base=None):
    """(result at which the program closes everything, result at which the firm's own daily limit is broken, stop distance), from the state at the
    start of the day. base: closed balance at the firm's midnight. The firm counts from equity (0), balance (1) or the higher of both (2). The limit is never measured on more than the starting money."""
    bal, closed = a["bal"], a["bal"] - op; top = max(closed, bal); ev = a["ph"] < p["steps"]; lim = (p["daily_funded"] if not ev and p["daily_funded"] > 0 else p["daily_limit"]) * min(1.0, 1 + bal); G = (p["stop_share"] if ev or p["stop_share_funded"] <= 0 else p["stop_share_funded"]) * lim if lim > 0 else 1e9
    stop = (top if p["limit_from"] > 0 else bal) - G; hard = (bal if p["limit_from"] <= 0 else closed if p["limit_from"] < 2 else top) - lim if lim > 0 else -1e9; raw = p["daily_funded"] if not ev and p["daily_funded"] > 0 else p["daily_limit"]
    if p["day_rule"] > 0 and raw > 0:                                                # Atlas: from the equity at the reset, minus a fixed amount (1) or a share of that equity (2)
        hard = (closed if base is None else base) - raw if p["day_rule"] > 2 else bal - raw * (1 + bal if p["day_rule"] > 1 else 1)      # FTMO US (3): from the closed balance at its midnight
        stop = max(stop, hard) if p["day_rule"] > 2 else stop
    return max(stop, closed - p["stop_open_loss"]) if (not ev or p["strikes_eval"] > 0) and p["stop_open_loss"] > 0 else stop, max(hard, bal - p["ruin_jump"]) if p["ruin_jump"] > 0 else hard, G


def needed(a, p):
    """good days needed before the target (evaluation) or a payout (funded) counts"""
    return int(p["good_eval"] if a["ph"] < p["steps"] else 0 if p["good_first"] > 0 and a["npay"] > 0 else p["good_days"])


def total(a):
    q = [v for w in a["lots"].values() for v in w]; a["op"], a["ch"] = sum(v[0] for v in q) + 0.0, sum(v[1] for v in q) + 0.0; a["age"] = a["age"] if q else 0


def wipe(a):
    a.update(op=0.0, ch=0.0, lots={}, tally={}, age=0)


def lots(a, x, n, day):
    """the open parts of market x, opened today where they are missing. AquaFunded positions have three, everything else one"""
    q = a["lots"].get(x, []); q += [[0.0, 0.0, day] for _ in range(n - len(q))]
    if q:
        a["lots"][x] = q
    return q


def charges(a, legs, u):
    """charges of the day market by market. What the account does not hold has nothing to close and is bought at the start of the day, except in a market
    without a price: that opening waits. Returns ({market: charge}, whether something the strategy already held is bought today)"""
    fee, buy = {}, False
    for x, q in legs.items():
        old = q["carry"] + (q["close"] if q["late"] else 0.0)
        if a["lots"].get(x):
            fee[x] = u * q["cost"]
        elif q["dead"]:
            fee[x] = 0.0
        else:
            fee[x] = u * (q["cost"] + (old if q["late"] else old - q["close"])); buy = buy or old > 0
    return fee, buy


def sell(a, mode, x, k, fee):
    """share 1 - k of market x is closed: its own result less its own charges so far, never a share of another market. fee: charge of that trade, for the
    result by opening day only. Returns the result before that charge"""
    won, q = 0.0, a["lots"].get(x, [])
    for v in q:
        z = (1 - k) * (v[0] - v[1]); won += z; v[0] *= k; v[1] *= k
        if mode == 1:
            a["tally"][str(v[2])] = a["tally"].get(str(v[2]), 0.0) + z - fee / len(q)
    if k <= 0:
        a["lots"].pop(x, None)
    return won


def early(a, mode, legs, u, fee):
    """the trades of futures and coins, which come before the day's result. An exit on a day without a price is booked at the last price before the closure
    and counts on the first day with all prices (df). Returns (closed result, charges of closing, those of markets without a price included)"""
    won = cut = paid = 0.0
    for x, q in legs.items():
        if not a["lots"].get(x) or q["kept"] >= 1 or q["late"] and q["kept"] >= 0:
            continue
        c = u * q["close"] if q["kept"] >= 0 else a["exit"].get(x, 0.0); v = sell(a, mode, x, max(q["kept"], 0.0), c); fee[x] -= c * (q["kept"] >= 0); paid += c
        if q["dead"]:
            a["df"] += v - c; fee[x] = fee[x] if a["lots"].get(x) else 0.0
        else:
            won += v; cut += c
    total(a); return won, cut, paid


def mark(a, mode, legs, n, d, z, u, fee):
    """the day's result and charges go to the market they belong to; index positions are then closed at the US close. z: size, n: parts. Returns
    (closed result, charges of closing)"""
    won = paid = 0.0
    for x, q in legs.items():
        if q["dead"]:
            continue
        g, cut, c = z * q["ret"], u * q["close"], fee[x]
        if not q["day"] and not a["lots"].get(x):
            won += g - c; continue
        now = q["late"] and 0 <= q["kept"] < 1; after = z * q["after"] if now and q["on"] else 0.0; w = lots(a, x, n if q["day"] else 0, d)
        for v in w:
            v[0] += (g - after) / len(w)
        if now:
            won += sell(a, mode, x, q["kept"], cut if q["on"] else c); c -= cut; paid += cut
        if q["on"]:
            w = lots(a, x, n, d)
            for v in w:
                v[1] += c / len(w); v[0] += after / len(w)
        else:
            won -= c
    total(a); return won, paid


def rest(a, mode, legs, z, fee, every=False):
    """markets without a price (every: all): what is open keeps its own result of the day, like the first hour of an index on Sunday evening, and its own
    charges. Returns that result"""
    g = 0.0
    for x, q in legs.items():
        w = a["lots"].get(x)
        if w and (every or q["dead"]):
            y = z * (len(w) / 3 if mode == 1 else 1) * q["ret"]; g += y
            for v in w:
                v[0] += y / len(w); v[1] += fee[x] / len(w)
    total(a); return g


def halt(a, mode, legs, n, d, y, fee):
    """a stop closes everything that has a price today, for y after all charges of the day; the charges of what stays open are not part of it. Returns
    what the stop closed"""
    w = []
    for x, q in legs.items():
        if q["dead"]:
            y += fee[x]
        else:
            w += lots(a, x, n if q["day"] else 0, d)
    won = sum(v[0] - v[1] + y / len(w) for v in w) if w else y
    for v in w if mode == 1 else []:
        a["tally"][str(v[2])] = a["tally"].get(str(v[2]), 0.0) + v[0] - v[1] + y / len(w)
    a["lots"] = {x: v for x, v in a["lots"].items() if legs[x]["dead"]}; total(a); return won


def reached(a, legs, n, d, q, gs):
    """AquaFunded: everything is closed now with a gain of q. How many opening days reach the size of a good day, those included on which everything was
    already closed; what was opened today counts for today"""
    for x, v in legs.items():
        lots(a, x, n if v["day"] else 0, d)
    w = [v for u in a["lots"].values() for v in u]; t = {int(k): v for k, v in a["tally"].items()}
    if not w:
        t[d] = t.get(d, 0.0) + q
    for v in w:
        t[v[2]] = t.get(v[2], 0.0) + v[0] - v[1] + q / len(w)
    return sum(v >= gs for v in t.values())


def settle(a, gs, need, defer=None):
    """AquaFunded counts a good day by the day a trade was opened: an opening day counts once, when everything opened on it is closed and made the size"""
    on = {str(v[2]) for w in a["lots"].values() for v in w}
    for t in [t for t in a["tally"] if t not in on and t != str(defer)]:
        a["good"] += a["good"] < need and a["tally"][t] >= gs; del a["tally"][t]


def by_day(a, legs, u, gs, need, d):
    """AquaFunded, while good days are missing: the best opening day is closed and opened again. Returns the charges of that, None when nothing was done"""
    # A replacement could still join today's opening group.
    settle(a, gs, need, defer=d); q = [(x, v) for x in legs for v in a["lots"].get(x, [])]
    if a["good"] >= need or not q:
        settle(a, gs, need)
        return None
    fee = lambda x: u * legs[x]["entry"] / len(a["lots"][x]); best = None
    for t in dict.fromkeys(v[2] for _, v in q):
        c = sum(fee(x) for x, v in q if v[2] == t); v = a["tally"].get(str(t), 0.0) + sum(v[0] - v[1] for _, v in q if v[2] == t) - 2 * c
        if best is None or v > best[0] + 1e-15:
            best = v, t, c
    v, t, c = best
    if v < gs:
        settle(a, gs, need)
        return None
    for x, w in q:
        if w[2] == t:
            w[:] = [0.0, fee(x), d]
    a["bal"] -= 2 * c; a["extra"] += 1
    # Only the sale fee belongs to the closed total. The new lot carries the entry fee.
    a["tally"][str(t)] = v + c
    settle(a, gs, need)
    total(a); return 2 * c


def morning(a, p, legs, u, mode, closed):
    """the position as it stands before the first price of the day: what the strategy closed at the start of it, and a carried loss that would eat the day's room
    is closed and opened again (not while a market is closed): closed just before the firm's day ends, opened again just after. Only what is really open is closed.
    The loss counts against the new day in every case, the strict reading. Returns (closed result, charges of closing, the same with markets without a price, charges of the day by market,
    whether something is bought back, charges of closing and opening again or None, closed balance at the firm's midnight)."""
    base = a["bal"] - a["op"]; th = p["reopen_eval" if a["ph"] < p["steps"] else "reopen_funded"]; fee, buy = charges(a, legs, u); won, cut, paid = early(a, mode, legs, u, fee); again = None
    if not closed and p["limit_from"] > 0 and th > 0 and -a["op"] >= th:
        again = 0.0
        for x in list(a["lots"]):
            q = legs[x]; c = u * (q["carry"] + q["late"] * q["close"]); paid += c; cut += c; again += 2 * c; won += sell(a, mode, x, 0.0, c); fee[x] = u * (q["cost"] + q["carry"] + (q["close"] if q["late"] else -q["close"]))
        total(a); a["extra"] += 1; base = a["bal"]
    a["exit"] = {x: u * q["entry"] for x, q in legs.items()}
    return won, cut, paid, fee, buy, again, base


def parts_open(a, p, need):
    """thirds of the position that are open today: AquaFunded counts a good day by the day a trade was opened, so while good days are needed the
    position is opened in three parts on three days"""
    return min(a["age"] + 1, 3) if p["good_mode"] == 1 and a["good"] < need else 3


def small_loss(a, p):
    """most a small position may lose while only good days are missing: 2%, or the open loss the firm allows in the evaluation, but never the loss limit"""
    return a["bal"] - max(a["floor"], a["bal"] - (p["stop_open_loss"] if p["strikes_eval"] > 0 and p["stop_open_loss"] > 0 else .02))


def margin(R, before, d):
    """completes a strategy day with what its accounts need: the larger position of yesterday and today per class, and whether it is a weekday. Returns today's position"""
    R["margin"] = {c: max(R["held"].get(c, 0.0), (before or R["held"]).get(c, 0.0)) for c in CLS}; R["weekday"] = d.weekday() < 5; return R["held"]


def queue(S, t):
    """firms where free funded money goes to the account that has waited longest (Atlas); accounts that passed on the same day come in the order of the
    list. While it does not fit, the others wait too. Returns [(account, event)]"""
    out = []
    for f, b in dict.fromkeys((A["firm"], tuple(A["books"])) for A in ACC if A["firm"] in CFG.get("queue", [])):
        w = sorted(((a["held"], i, A, a) for i, A in enumerate(ACC) if (A["firm"], tuple(A["books"])) == (f, b) for a in [S["acc"][str(A["id"])]] if a["act"] and a["hold"]), key=lambda q: q[:2])
        while w and place(S, w[0][2], True):
            _, _, A, a = w.pop(0); a.update(hold=False, froz=t + 3, since=t + 3, funded=1, fee=a["fee"] + A["p"]["activation"]); out.append((A, ("funded place free", None, f"{a['waited']} days waited so far")))
        for q in w:
            q[3]["waited"] += 1
    return out


def in_use(S, A):
    """[funded money in use at the firm of account A when the day's trading begins, 0 dollars of profit booked today, accounts that wait where the oldest is next], for the accounts of one book. A place that is
    lost during the day is free from the next morning; a place given today counts at once"""
    return [float(sum(Q["account"] for Q in ACC if Q["firm"] == A["firm"] and Q["books"] == A["books"] for a in [S["acc"][str(Q["id"])]] if a["act"] and a["ph"] >= Q["p"]["steps"] and not a["hold"])), 0.0,
            sum(S["acc"][str(Q["id"])]["act"] and S["acc"][str(Q["id"])]["hold"] for Q in ACC if Q["firm"] == A["firm"] and Q["books"] == A["books"]) if A["firm"] in CFG.get("queue", []) else 0]


def closing(a, A, d, R, lag=PAY_DAYS, firm=None):
    """day d of one account. Returns (P&L as a share of the account, [(event, share, note)]). firm: in_use() of its firm, shared by the accounts of the book there."""
    p, out, B = A["p"], [], A["account"]; firm = [0.0, 0.0, 0] if firm is None else firm; L = CFG["limits"].get(A["firm"]) or [0] * 4
    if not trades(a, d):
        return 0.0, out
    ev, s, need, gs, mode = a["ph"] < p["steps"], size(a, A), needed(a, p), p["good_size"], p["good_mode"]; loss, kind, lock = (p[f"{k}_{'eval' if ev else 'funded'}"] for k in ("loss", "type", "lock"))
    ret, hours, slip, entry, legs = lived(A, R, s); m = p["cost_multiple"]; u = s * m; whole, bal, y, dg = u * entry, a["bal"], 0.0, 0.0; stopped = False; goal = p[f"target{a['ph'] + 1}"] if ev else INF; flatten = dict(op=0.0, ch=0.0, lots={}, tally={}, age=0, flat=True)
    cap = max(0.0, L[3] - firm[1]) / B if L[3] else INF                              # what one person may still earn at this firm today
    def lost(g, note):
        a.update(act=False, bal=bal + g, breaches=a["breaches"] + 1, next=d + int(p["breach_wait"])); firm[1] += g * B; out.append(("account lost", None, note)); return g, out
    def passed(q, at):
        """the step is passed; q: the last gain that counts"""
        firm[1] += q * B; a.update(ph=a["ph"] + 1, bal=0.0, peak=0.0, best=0.0, worst=0.0, base=0.0, days=0, good=0, strikes=0, flat=True, lock=False, df=0.0, op=0.0, ch=0.0, lots={}, tally={}, age=0, froz=d + 3, since=d + 3); a["floor"] = -(p["loss_eval"] if a["ph"] < p["steps"] else p["loss_funded"]); out.append(("step passed", None, f"step {a['ph']}, {at}"))
        if a["ph"] == p["steps"] and p["award"] > 0:                                 # passing pays one fixed sum, then the account ends
            a.update(funded=1, asked=p["award"], due=d + lag); out.append(("payout request", a["asked"], "one fixed sum for passing"))
        elif a["ph"] == p["steps"] and L[0] and (firm[0] + B > L[0] + 1 or firm[2]):
            a.update(hold=True, held=d); firm[2] += A["firm"] in CFG.get("queue", []); out.append(("waits for a funded place", None, "the firm's funded money is used up"))
        elif a["ph"] == p["steps"]:
            firm[0] += B; a.update(funded=1, fee=a["fee"] + p["activation"])
        return q, out
    if ev and a["lock"]:  # target reached, only good days or trading days are missing
        reset_floor = levels(a, p, a["op"], bal - a["op"])[1]
        if a["good"] < need and bal >= goal - .02:                                   # a small position, closed at the size of a good day
            z = min(s, p["coast"]); k = z * m; fee, _ = charges(a, legs, k); won, _, paid = early(a, 0, legs, k, fee); a["exit"] = {x: k * q["entry"] for x, q in legs.items()}
            if not R["active"] or not hours or R["shut"]:                            # nothing is opened or counted; what is open keeps its result
                paid += sum(fee[x] for x in a["lots"]); y = rest(a, 0, legs, z, fee, True) - paid; a["bal"] += y
                if a["bal"] <= max(a["floor"], reset_floor):
                    return lost(y, "loss limit with the small position")
                firm[1] += y * B
                return y, out
            cc, co = paid + sum(fee.values()), k * entry; u = max(gs - (won + a["op"] - a["ch"]) + cc + co, 1e-4)
            x = small_loss(a, p); a["days"] += 1; y = None
            for i, (o, w, b) in enumerate(hours):
                if z * min(w, o) <= -x:
                    y = min(-x, z * o) - cc - co; a.update(flatten, bal=bal + y); out.append(("small position stopped", y, f"hour {i + 1} of {len(hours)}")); break
                if z * b >= u:
                    y = u - cc - co; a.update(flatten, bal=bal + y, good=a["good"] + 1); out.append(("good day", y, f"good day {a['good']} of {need}, hour {i + 1} of {len(hours)}")); break
            if y is None:
                y = z * ret - cc; a.update(bal=bal + y, flat=False); mark(a, 0, legs, 1, d, z, k, fee)
            if a["bal"] <= max(a["floor"], reset_floor):
                return lost(y, "loss limit with the small position")
            firm[1] += y * B
            if a["good"] >= need and a["days"] >= p["min_days"] and a["bal"] >= goal:
                passed(goal - a["bal"], "all good days complete")
            return y, out
        if a["good"] >= need and bal >= goal - 1e-9:                                 # token trades until the minimum of trading days
            a["days"] += bool(R.get("weekday", True) and hours and not R["shut"]); return passed(goal - bal, "all trading days complete") if a["days"] >= p["min_days"] else (0.0, out)
        a.update(lock=False, flat=True); wipe(a)
    if not hours or not any(not q["dead"] and (q["day"] or a["lots"].get(x) or q["cost"] > 0) for x, q in legs.items()):      # closed all day: what is open costs its fee and keeps its own result
        reset_floor = levels(a, p, a["op"], bal - a["op"])[1]
        fee, _ = charges(a, legs, u); _, _, paid = early(a, mode, legs, u, fee); paid += sum(fee[x] for x in a["lots"]); y = rest(a, mode, legs, s, fee, True) - paid; a["exit"] = {x: u * q["entry"] for x, q in legs.items()}; a["bal"] += y; firm[1] += y * B
        a["best"], a["worst"] = max(a["best"], y), min(a["worst"], y)
        if a["bal"] <= max(a["floor"], reset_floor):
            firm[1] -= y * B; return lost(y, "loss limit while markets closed")
        return y, out
    was_flat, today, net, shut = a["flat"], False, 0.0, R["shut"]; late = 0.0 if shut else a["df"]; a["df"] -= late
    won, paid, c, fee, buy, again, base = morning(a, p, legs, u, mode, shut); won += late; sold_cost = c; c += sum(fee.values())      # won: closed today, each market by itself; paid: today's charges of closing; c: all charges of the day
    if again is not None:
        out.append(("reopened", -again, "carried loss closed and reopened at the reset"))
    closed = bal - a["op"]; stop, hard, G = levels(a, p, a["op"], base); a["days"] += R["active"] and (p["open_days"] <= 0 or was_flat or buy or again is not None or R["opened"]); n = parts_open(a, p, need); full, z = s * ret, s * n / 3; cap = min(cap, max(0.0, L[3] / B - a["op"])) if L[3] else cap
    for i, (o, w, b) in enumerate(hours):                                           # the worst point of an hour before its best
        top = min(z * b, cap)
        if kind == 2:
            a["peak"] = max(a["peak"], bal + top); a["floor"] = max(a["floor"], min(a["peak"] - loss, lock))
        first, at = bal + z * o, f"hour {i + 1} of {len(hours)}"                     # first price of the hour: a jump fills there
        if bal + z * min(w, o) <= max(stop, a["floor"]):
            if a["floor"] >= stop:
                return lost(min(a["floor"], first) - bal, f"maximum loss, {at}")
            if o < 0 and first <= hard:
                return lost(first - bal, f"price jumped through the firm's daily limit, {at}")
            if (not ev or p["strikes_eval"] > 0) and p["firm_open_loss"] > 0 and o < 0 and first <= closed - p["firm_open_loss"]:
                a["strikes"] += 1; out.append(("strike", None, f"open loss limit of the firm, {at}"))
                if a["strikes"] >= p["strikes_eval" if ev else "strikes"]:
                    return lost(min(stop, first) - bal, f"strike {a['strikes']}, {at}")
            y = min(stop, first) - bal - .03 * (G if G < 1e8 else 0) - c - z * slip
            net = won + halt(a, mode, legs, n if mode == 1 else 1, d, y + (sold_cost if mode == 1 else 0.), fee); y += rest(a, mode, legs, s, fee) if shut else 0.0      # a market without a price today stays open
            a.update(bal=bal + y, flat=True); firm[1] += y * B; stopped = True; out.append(("day stop", y, at + (", still open: " + ", ".join(NAME.get(x, x) for x in a["lots"])) * bool(a["lots"])))
            if a["bal"] <= max(a["floor"], hard):
                firm[1] -= y * B; return lost(y, f"maximum loss after a day stop, {at}")
            break
        if ev and not shut and bal + top - c - whole >= goal and (p["cons_eval"] <= 0 or max(a["best"], goal - bal) <= p["cons_eval"] * goal + 1e-9):
            q = goal - bal
            if a["days"] >= p["min_days"] and a["good"] >= need:
                return passed(q, at)
            if p["lock_target"] > 0:                                                 # everything is closed at the target; the missing days follow with small trades
                firm[1] += q * B
                if a["good"] < need:
                    a["good"] += q >= gs if mode == 0 else reached(a, legs, n, d, q + sold_cost, gs) if mode == 1 else won + a["op"] - a["ch"] + q >= gs
                a.update(flatten, bal=goal, lock=True); out.append(("target reached", q, f"{a['days']:.0f} of {p['min_days']:.0f} trading days, {a['good']} of {need} good days, {at}"))
                if a["days"] >= p["min_days"] and a["good"] >= need:
                    passed(0.0, at)
                return q, out
    if not stopped:
        g = z * ret; cut = g > cap; g = min(g, cap); y = min(g - c, p["daycap_funded"]) if not ev and p["daycap_funded"] > 0 else g - c; dg = rest(a, mode, legs, s, fee) if shut else 0.0; y += dg
        a["age"] += 1
        q = mark(a, mode, legs, n if mode == 1 else 1, d, z, u, fee); won += q[0]; paid += q[1]
        if cut:
            y -= u * sum(q["entry"] for x, q in legs.items() if not q["dead"] and a["lots"].get(x)) if shut else whole
            stay = {x: v for x, v in a["lots"].items() if shut and legs[x]["dead"]}; wipe(a); a["lots"] = stay; total(a)
        a["bal"] += y; a["flat"] = cut; firm[1] += y * B
    if mode == 0:
        a["good"] += y >= gs and y > 0
    elif mode == 2 and a["good"] < need and not shut:                                # a good day needs that much closed profit after all charges of the day, losses closed that day included
        free = {x: a["lots"][x][0][0] - a["lots"][x][0][1] - u * legs[x]["entry"] for x in legs if a["lots"].get(x)}; net = net if stopped else won - paid + sum(free.values()); miss, cuts = gs - won + paid, {}      # free: what closing a market would realise
        if stopped or miss <= 0:
            today = net >= gs if stopped else True; a["good"] += today
        else:                                                                       # the markets with the largest open profit are closed, whole or in part, and opened again, so that the closed trades of the day reach the size
            for x in sorted(free, key=lambda x: -free[x]):
                if miss <= 1e-12 or free[x] <= 0:
                    break
                cuts[x] = min(1.0, miss / free[x]); miss -= cuts[x] * free[x]
            if miss <= 1e-12:
                q = 0.0; today = True; a["good"] += 1; a["extra"] += 1
                for x, k in cuts.items():
                    v, fee = a["lots"][x][0], u * legs[x]["entry"] * k; q += 2 * fee; v[0] *= 1 - k; v[1] = v[1] * (1 - k) + fee
                net -= q; a["bal"] -= q; y -= q; firm[1] -= q * B; total(a); out.append(("profit realised", -q, f"good day {a['good']} of {need}: " + ", ".join(f"{k:.0%} of {NAME.get(x, x)}" for x, k in cuts.items())))
    elif mode == 1 and stopped and not shut:
        settle(a, gs, need)
    elif mode == 1 and not stopped and not shut and not cut:
        prior_good = a["good"]
        q = by_day(a, legs, u, gs, need, d)
        if q is not None:
            y -= q; firm[1] -= q * B
            out.append(("profit realised", -q, "opening day pending" if a["good"] == prior_good else f"good day {a['good']} of {need}"))
    a["best"], a["worst"] = max(a["best"], y), min(a["worst"], y)
    if kind == 1:
        a["peak"] = max(a["peak"], a["bal"]); a["floor"] = max(a["floor"], min(a["peak"] - loss, lock))
    if a["bal"] <= max(a["floor"], hard):
        y = a["bal"] - bal; a["bal"] = bal; firm[1] -= y * B; return lost(y, "maximum loss at the end of the day")
    nb = a["bal"] - (0.0 if a["flat"] else whole)                                    # what is left once everything is closed: the request, its conditions and its amount use this
    if a["ph"] == p["steps"] and not shut and not (mode == 2 and today and net < gs - 1e-12) and nb >= p["keep"] + p["ask"] and d - a["since"] >= p["cycle_wait" if a["npay"] else "first_wait"] and a["good"] >= need and (p["cons_funded"] <= 0 or a["best"] <= p["cons_funded"] * (nb - a["base"]) + 1e-9) and a["taken"] < p["total_cap"] and (p["min_new"] <= 0 or nb - a["base"] >= p["min_new"] - 1e-12) and (p["win_ge_loss"] <= 0 or a["best"] >= -a["worst"]) and (p["weekdays"] <= 0 or R.get("weekday", True)):
        most, split = p["cap"] + a["npay"] * p["cap_step"] if p["cap_first"] <= 0 or a["npay"] < p["cap_first"] else 1e9, p["strike_split"] if p["strike_split"] > 0 and a["strikes"] else p["split"]; most = min(most, p["cap_max"]) if p["cap_max"] > 0 else most
        if p["payout_steps"] > 0:
            k = 3 if a["good"] >= 13 else 2 if a["good"] >= 8 else 1; most, split = p["cap"] * k / 3, p["split"] * (1, .8, .9, 1)[k]
        want = (nb - p["keep"]) * p["take"]; q = min(want, most, p["total_cap"] - a["taken"]); refund = p["refund_at"] > 0 and a["npay"] == p["refund_at"] - 1; left = nb - (want if p["forfeit"] > 0 and want > most else q)
        if p["reanchor"] > 0:
            a.update(peak=left, floor=left - p["loss_funded"])
        # The transfer is not trading P&L. The cost of liquidating the position is.
        if not a["flat"]:
            y -= whole
            firm[1] -= whole * B
        a.update(taken=a["taken"] + q, asked=max(0.0, split * q - p["pay_fee"]) + (p["fee"] if refund else 0.0), bal=left, due=d + lag, flat=True); wipe(a); out.append(("payout request", a["asked"], f"profit share of {split:.0%}" + " with the fee refund" * refund))
    return y, out


# ---------------------------------------------------------------- what the files show
HEAD = {"books": "date day book gain fees_paid payouts_received payouts_on_the_way gain_after_haircut gain_no_edge_haircut fees_at_sale_prices accounts trading funded lost purchases",
        "accounts": "date day account slot strategy try stage day_pnl result open_result to_target to_loss_limit trading_days good_days fees_paid payouts_received payout_on_the_way open_by_market",
        "events": "date time_utc day account slot strategy try event amount note",
        "signals": "date day account slot firm strategy stage instrument side units notional_usd price close_all_at_loss_usd close_all_at_profit_usd note",
        "tape": "date day strategy return active kept financing traded held hours note shut opened",
        "legs": "date day strategy market return carried closed traded held financing after_close trades_at_us_close no_price"}
WHEN = {"signals": "00:00"}                                                         # everything else is written when the day is over
money = lambda v: round(v + 0.0, 2)
usd = lambda v, n=0: f"-${-v:,.{n}f}" if round(v, n) < 0 else f"${v + 0.0:,.{n}f}"


def stage(a, A, t):
    """what account a is doing on day t (0 = the first)"""
    p = A["p"]
    if not a["act"]:
        return f"waits for {'the next try' if a['tries'] else 'room at the firm'}" if t <= a["next"] <= p["last_day"] and a["tries"] < p["tries"] else "ended"
    return f"step {a['ph'] + 1} of {p['steps']:.0f}" + ", target reached" * a["lock"] if a["ph"] < p["steps"] else "passed, waits for a funded place" if a["hold"] else "payout on its way" if a["due"] >= 0 else "funded"


def signal_rows(a, A, t, pos, px, old, gross=None):
    """[stage, instrument, side, units, $ notional, last price, stop $, target $, note] of one account for day t, known before the day starts"""
    p, B, day = A["p"], A["account"], lambda n: (START + DAY * n).isoformat(); st = stage(a, A, t)
    if not trades(a, t):
        n = "" if st == "ended" or a["hold"] else f"next try {day(a['next'])}" if not a["act"] else f"payout due {day(a['due'])}" if a["due"] >= 0 else f"starts {day(a['froz'])}"
        return [[st, "", "flat", "", "", "", "", "", n]]
    share = {}; H = {}; before = {}
    for k, w in CFG["parts"].get(playing(a, A), {playing(a, A): 1.0}).items():      # XI = X and I
        for x, v in pos[k].items():
            c = "crypto" if x in COIN else "index" if x in IDX else FUT[x]["cls"]; u = w * (v * px[x] if x in IDX else v); share[x] = share.get(x, 0.0) + u; before[x] = before.get(x, 0.0) + w * old[k][x] * (1 if x in FUT else px[x]); H[c] = H.get(c, 0.0) + abs(u)
    rest = (START + DAY * t).weekday() > 4 and all(x in FUT for x in share); a, need = dict(a, lots={x: [list(v) for v in w] for x, w in a["lots"].items()}, tally=dict(a["tally"])), needed(a, p)
    legs = {x: dict(kept=1.0 if rest or x in IDX else -1.0 if not before[x] else min(1.0, v / before[x]) if v * before[x] > 0 else 0.0, late=x in IDX, dead=False, cost=0.0, close=0.0, carry=0.0, entry=0.0) for x, v in share.items()}; *_, again, base = morning(a, p, legs, 0.0, p["good_mode"], rest); again = again is not None; k = parts_open(a, p, need)
    small = a["lock"] and a["good"] < need and a["bal"] >= p[f"target{a['ph'] + 1}"] - .02; gross = (gross or {}).get(playing(a, A), {})
    if a["lock"] and a["good"] >= need and a["bal"] >= p[f"target{a['ph'] + 1}"] - 1e-9:
        return [[st, "", "flat", "", "", "", "", "", "target reached: one token trade a day until the minimum of trading days"]]
    z = size(a, A); f = (min(z, p["coast"]) if small else z) * leverage(A, {c: max(H.get(c, 0.0), gross.get(c, 0.0)) for c in CLS}, z) * (1 if small else k / 3); note = "; ".join(["market closed, changes at the next open"] * rest + [f"{k} of 3 parts open"] * (k < 3) + ["close and reopen at the reset"] * again + ["target reached: small position until the good days are complete"] * small)
    stop = a["bal"] - small_loss(a, p) if small else max(levels(a, p, a["op"], base)[0], a["floor"]); goal = p["good_size"] - (0.0 if a["flat"] else a["op"]) if small else p[f"target{a['ph'] + 1}"] - a["bal"] if a["ph"] < p["steps"] and a["days"] + 1 >= p["min_days"] and a["good"] >= need else None; tail = [money((a["bal"] - stop) * B), "" if goal is None else money(goal * B), note]
    return [[st, NAME[x], "long" if v > 0 else "short", round(v * f * B / px[x], 6), money(v * f * B), round(px[x], 6)] + tail for x, v in share.items() if abs(v) > 1e-9] or [[st, "", "flat", "", "", ""] + tail]


def book_row(d, day, b, S):
    """one book: what was paid and received so far, and the same result with the payouts cut by the simulator's haircuts"""
    q = [(A, S["acc"][str(A["id"])]) for A in ACC if b in A["books"]]; add = lambda f: money(sum(f(A, a) * A["account"] for A, a in q)); on = [(A, a) for A, a in q if a["act"]]
    return [d, day, b, add(lambda A, a: a["paid"] - a["fee"]), add(lambda A, a: a["fee"]), add(lambda A, a: a["paid"]), add(lambda A, a: a["asked"] if a["due"] >= 0 else 0.0), add(lambda A, a: a["paid"] * A["haircut"]["base"] - a["fee"]), add(lambda A, a: a["paid"] * A["haircut"]["zero"] - a["fee"]),
            money(sum(a["tries"] * A["sale_price"] for A, a in q)), len(q), sum(not a["hold"] for _, a in on), sum(a["ph"] >= A["p"]["steps"] and not a["hold"] for A, a in on), sum(a["breaches"] for _, a in q), sum(a["tries"] for _, a in q)]


def account_row(a, A, t, y):
    B, p = A["account"], A["p"]; on = a["act"]; goal = p[f"target{a['ph'] + 1}"] if a["ph"] < p["steps"] else p["keep"] + p["ask"]
    return [A["id"], A["slot"], A["strategy"], a["tries"], stage(a, A, t + 1), money(y * B), money(a["bal"] * B), money(a["op"] * B) if on else 0.0, money((goal - a["bal"]) * B) if on else "", money((a["bal"] - a["floor"]) * B) if on else "", a["days"], a["good"], money(a["fee"] * B), money(a["paid"] * B), money(a["asked"] * B) if on and a["due"] >= 0 else 0.0, "; ".join(f"{NAME.get(x, x)} {money(sum(v[0] for v in w) * B)}" for x, w in a["lots"].items()) if on else ""]


def text(q):
    """a tape cell: 'crypto 0.37 index 1.2' or the hours as open/worst/best in basis points"""
    return " ".join(f"{k} {v!r}" for k, v in q.items()) if isinstance(q, dict) else " ".join("/".join(f"{v:.2f}".rstrip("0").rstrip(".") for v in h) for h in q)


def tape_row(r):
    return [repr(r["ret"]), int(r["active"]), repr(r["kept"]), repr(r["fund"]), text(r["traded"]), text(r["held"]), text(r["hours"]), r["note"], int(r["shut"]), int(r["opened"])]


def leg_rows(r):
    """the markets of a strategy day, one row each: with them every account can be recomputed market by market"""
    return [[x] + [repr(q[f]) for f in ("ret", "carried", "closed", "traded", "held", "fund", "after")] + [int(q["late"]), int(q["dead"])] for x, q in r["legs"].items()]


def leg_of(r):
    """a row of legs.csv as (market, part)"""
    return r[3], dict(cls=KIND[r[3]], **dict(zip(("ret", "carried", "closed", "traded", "held", "fund", "after"), map(float, r[4:11]))), late=r[11] == "1", dead=r[12] == "1")




def trading_state_digest(state):
    """Catch accidental edits to inventory, lot fees, timing and the inputs for a restart."""
    fields = ("next", "opened", "acc", "old", "held", "gross")
    payload = json.dumps({k: state.get(k) for k in fields}, sort_keys=True, allow_nan=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def range_source(state, day):
    for rev in state.get("revision_history", []):
        if rev.get("closed_through", rev["completed_days"]) >= day:
            return rev["before"]
    return state["config"]


def reconcile_snapshot(folder, state, expected_days=None):
    """Compare committed cash and 30-day state with the ledger before accepting new data.
    During restart, allow an uncommitted CSV suffix. The logger rewrites it from the checkpoint.
    """
    from math import isclose
    n = state["next"]
    def require(ok, field):
        if not ok:
            raise ValueError("C527F state disagrees with " + field)
    require(0 <= n <= HORIZON and state["opened"] in (n - 1, n), "day counter")
    require(expected_days is None or n == expected_days, "tape length")
    require(state.get("trading_digest") == trading_state_digest(state), "saved account and position state")
    def read(name):
        with open(os.path.join(folder, name + ".csv"), newline="") as f:
            rows = csv.reader(f)
            require(next(rows, None) == HEAD[name].split(), name + " header")
            yield from rows
    first = date.fromisoformat(state["start"])
    blocks = {b: [] for b in BOOKS}
    closed = {}
    k = 0
    order = list(BOOKS)
    for r in read("books"):
        if k == n * len(order):
            break
        t, j = divmod(k, len(order))
        require(r[:3] == [str(first + DAY * t), str(t + 1), order[j]], "book calendar")
        if (t + 1) % 30 == 0:
            blocks[r[2]].append(float(r[7]))
        if t + 1 == n:
            closed[r[2]] = float(r[3])
        k += 1
    require(k == n * len(order) and blocks == state["blocks"], "monthly cash checkpoints")
    if "completed_cash" in state:
        require(closed == state["completed_cash"], "last close")
    if n >= 30:
        # Bind each completed checkpoint to its own effective revision.
        # A later amendment must never reclassify an earlier check.
        versions = state.get("range_sources", {})
        require(len(state["monthly_ranges"]) == n // 30, "checkpoint count")
        for i, observed in enumerate(state["monthly_ranges"]):
            effective = range_source(state, 30 * (i + 1))
            source = versions.get(effective, REGISTERED_BOOK)
            require(digest(source) == effective, "archived range source")
            reference = {b: {case: data[i] for case, data in slots.items()}
                         for b, slots in source["sim_range"].items()}
            require(observed == reference, f"reference ranges at day {30 * (i + 1)}")
        require(registered_result(state) == state.get("economic_check"), "economic verdict")

    roster = {str(a["id"]): a for a in ACC}
    balances = {} if n else {i: [0., 0.] for i in roster}
    for row in read("accounts"):
        if n and int(row[1]) == n:
            i = row[2]
            require(i in roster and i not in balances and row[0] == str(first + DAY * (n - 1)), "account closing rows")
            balances[i] = [float(row[14]), float(row[15])]
    require(set(balances) == set(roster) == set(state["acc"]), "account IDs")
    if state["opened"] == n:
        for row in read("events"):
            if int(row[2]) != n + 1 or row[1] != "00:00":
                continue
            i, kind = row[3], row[7]
            require(row[0] == str(first + DAY * n) and i in roster, "opening event")
            if kind in ("purchase", "monthly fee"):
                balances[i][0] -= float(row[8])
            elif kind == "payout received":
                balances[i][1] += float(row[8])
            elif kind == "funded place free":
                balances[i][0] += roster[i]["p"]["activation"] * roster[i]["account"]
    for i, a in roster.items():
        for key, expected in zip(("fee", "paid"), balances[i]):
            # The last close and the opening event are individually rounded to cents.
            actual = state["acc"][i][key] * a["account"]
            require(isclose(actual, expected, rel_tol=0., abs_tol=.010001), f"account {i} {key}")


def revision_guard(S, resumed, elapsed):
    """Validate the ordered identity and consume amendment notes even if only the text changed."""
    identity = [[a[key] for key in ("id", "slot", "firm", "account", "strategy", "size", "ask", "tries", "books")] for a in ACC]
    ids = [str(a["id"]) for a in ACC]
    if S["start"] != str(START) or len(set(ids)) != len(ids) or set(S["acc"]) != set(ids):
        raise SystemExit("C527F start or account IDs changed, use a new log")
    if resumed and "identity" not in S:
        # A legacy state has no evidence for any unrecorded earlier revision.
        if S["config"] != SHA or S["amendments"] or S["next"] >= 30:
            raise SystemExit("C527F legacy state needs explicit reconciliation")
    if S.get("identity", identity) != identity:
        raise SystemExit("C527F account identity or order changed, use a new log")
    notes = CFG["amendments"]
    prior = S.get("amendment_log", [])
    if resumed and (S["amendments"] != len(prior) or notes[:len(prior)] != prior):
        raise SystemExit("C527F earlier amendment history changed")
    added = notes[len(prior):]
    try:
        ok = all(isinstance(note, str) and dated(note) for note in added)
    except ValueError:
        ok = False
    if not ok or len(set(notes)) != len(notes) or (S["config"] != SHA and not added):
        raise SystemExit("C527F book.json changed without a dated amendment")
    # An amendment first seen today cannot reprice a UTC close that already passed.
    versions = S.setdefault("range_sources", {})
    if added:
        if S["config"] != SHA and elapsed // 30 > S["next"] // 30:
            old = versions.get(S["config"])
            if old is None or digest(old) != S["config"] or digest(dict(old, sim_range=REGISTERED_BOOK["sim_range"])) != SHA:
                raise SystemExit("C527F catch up closed checkpoints on the prior registered book before changing rules")
        S.setdefault("revision_history", []).append(dict(before=S["config"], after=SHA, closed_through=elapsed,
            prior_count=len(prior), count=len(notes), completed_days=S["next"]))
    versions.setdefault(SHA, REGISTERED_BOOK)
    S.update(config=SHA, amendments=len(notes), amendment_log=list(notes), identity=identity)
    S.setdefault("monthly_ranges", [])
    if any(len(S["blocks"][b]) != S["next"] // 30 for b in BOOKS) or len(S["monthly_ranges"]) != S["next"] // 30:
        raise SystemExit("C527F missing monthly checkpoints")
    return bool(added)


def comparison(S, i, b):
    # Real checkpoints are saved when each month closes. They never move
    # when a later revision adjusts a future boundary.
    return S["monthly_ranges"][i][b]


def registered_result(S):
    """The economic checks from README. Operational and data checks remain separate."""
    count = S["next"] // 30
    if len(S["monthly_ranges"]) != count or any(len(S["blocks"][b]) != count for b in BOOKS):
        raise ValueError("incomplete 30-day checkpoints")
    previous = False
    for i, gain in enumerate(S["blocks"]["F"]):
        below = gain < comparison(S, i, "F")["base"][0]
        if previous and below:
            return f"Range FAILED at day {30 * (i + 1)}. Two consecutive F checks fell below the lower bound."
        previous = below
    if S["next"] < HORIZON:
        return "Economic checks pending."
    if S["blocks"][CFG["main_book"]][-1] <= 0:
        return f"Bad result. P after haircut was zero or negative on day {HORIZON}."
    return f"Good result on the economic checks at day {HORIZON}. Review operations and file checks separately."


def cash_time(S):
    if S["opened"] == S["next"]:
        return f"as of the opening of day {S['opened'] + 1} ({START + DAY * S['opened']} 00:00 UTC)"
    return f"as of the close of day {S['next']} ({START + DAY * S['next']} 00:00 UTC)"

def summary(S):
    """plain status page: every book now, the 30-day comparison with the simulated range, and every account"""
    n = S["next"]; o = ["# C527F: paper log of the prop-account books of studies C527 to C529", "", f"Days logged: {n} of {HORIZON} (first day {S['start']}). Paper only: no orders, nothing bought. Main number: gain of book {CFG['main_book']} after {HORIZON} days.", "",
                        registered_result(S), "",
                        f"Book and account balances {cash_time(S)}. Monthly comparisons always use completed days.", "",
                        "| Book | Gain | Fees paid | Payouts received | On the way | Gain after the simulator's haircut | Accounts trading | Funded | Lost |", "|---|---|---|---|---|---|---|---|---|"]
    for b in BOOKS:
        r = book_row("", n, b, S); o.append(f"| {b} | {usd(r[3])} | {usd(r[4])} | {usd(r[5])} | {usd(r[6])} | {usd(r[7])} | {r[11]} of {r[10]} | {r[12]} | {r[13]} |")
    if S["opened"] == n and n and "completed_cash" in S:
        last = ", ".join(f"{b} {usd(value, 2)}" for b, value in S["completed_cash"].items())
        o += ["", f"Completed day {n} gain before the next opening — {last}."]
    o += ["", "## Every 30 days against the simulation", "Boundaries and gains are compared to the cent.", "", "Gain after the haircut, against the simulated 10% / 50% / 90% levels with the measured edge and with no edge. The simulation also lets firms fail and refuse to pay, the log cannot. One path does not prove or disprove the odds.", "", "| Day | Book | Gain after haircut | Measured edge | No edge | Place |", "|---|---|---|---|---|---|"]
    for q in range(1, HORIZON // 30 + 1):
        for b in BOOKS:
            if len(S["blocks"][b]) < q:
                continue
            r = comparison(S, q - 1, b)
            gain = S["blocks"][b][q - 1]
            lo, _, hi = r["base"]
            place = "below" if gain < lo else "above" if gain > hi else "inside"
            def show(key):
                return " / ".join(usd(x, 2) for x in r[key])
            o.append(f"| {30*q} | {b} | {usd(gain, 2)} | {show('base')} | {show('zero')} | {place} |")
    o += ["", "## Accounts", "", "| No. | Account | Strategy | Book | Now | Result | Fees | Payouts |", "|---|---|---|---|---|---|---|---|"]
    for A in ACC:
        a = S["acc"][str(A["id"])]; B = A["account"]; o.append(f"| {A['id']} | {A['slot']} | {A['strategy']} | {', '.join(A['books'])} | {stage(a, A, n)} | {a['bal']:+.1%} | {usd(a['fee'] * B)} | {usd(a['paid'] * B)} |")
    return "\n".join(o) + "\n"


def put(path, s):
    with open(path + ".tmp", "w", newline="") as f:
        f.write(s)
    os.replace(path + ".tmp", path)


def put_csv(stdir, name, rows, k0):
    """keep the rows before k0 = (date, time) of this run's first new step, then add the new ones; an interrupted run leaves no duplicates."""
    path = os.path.join(stdir, name + ".csv"); old = []
    if os.path.exists(path):
        with open(path, newline="") as f:
            old = list(csv.reader(f))[1:]
    out = [r for r in old if (r[0], r[1] if name == "events" else WHEN.get(name, "24:00")) < k0] + rows
    with open(path + ".tmp", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(HEAD[name].split()); w.writerows(out)
    os.replace(path + ".tmp", path)


# ---------------------------------------------------------------- run
def set_aside(stdir):
    """A list that was replaced (book.json, "replaced": first day and reason) may have been logged already. Its files are kept in a folder of their own, and
    the new list starts with an empty log. Anything else that does not fit book.json is an error further down."""
    sp = os.path.join(stdir, "state.json"); old = json.load(open(sp))["start"] if os.path.exists(sp) else None
    if old is None or old == str(START) or old not in CFG.get("replaced", {}):
        return None
    to = os.path.join(stdir, "replaced_" + old); os.makedirs(to, exist_ok=True)
    for f in sorted(x for x in os.listdir(stdir) if not x.startswith(("replaced_", ".")) and x != "state.json") + ["state.json"]:      # state.json last: a run that stops half way starts here again
        os.replace(os.path.join(stdir, f), os.path.join(to, f))
    print(f"the log of the list that started {old} is kept in {os.path.basename(to)}: {CFG['replaced'][old]}"); return to


def run(stdir, feed, now):
    os.makedirs(stdir, exist_ok=True); sp = os.path.join(stdir, "state.json"); T = (now.astimezone(timezone.utc).date() - START).days; na = len(CFG["amendments"])
    if T < 0:
        print(f"the log starts {START}"); return
    set_aside(stdir)
    for f, h in CFG["borrowed"].items():                                            # the C450F / C348F code used here is frozen too
        if hashlib.sha256(open(os.path.join(HERE, "..", f), "rb").read()).hexdigest()[:16] != h:
            raise SystemExit(f"::error::C527F: {f} changed since the registration; nothing logged (check it, then a dated amendment)")
    S = json.load(open(sp)) if os.path.exists(sp) else dict(start=str(START), config=SHA, trading_digest=None, amendments=na, next=0, opened=-1, held=None, old=None, blocks={b: [] for b in BOOKS}, acc={str(A["id"]): new_state() for A in ACC})
    resumed = os.path.exists(sp)
    if resumed:
        try:
            reconcile_snapshot(stdir, S)
        except (ValueError, KeyError, OSError, TypeError, IndexError) as error:
            raise SystemExit(f"C527F cannot reconcile checkpoint: {error}") from error
    if revision_guard(S, resumed, min(T, HORIZON)) and resumed:
        # Consume the note even on a repeat invocation with no new day.
        put(sp, json.dumps(S, indent=1) + "\n")
    if S["next"] >= HORIZON or S["opened"] >= T:
        print(f"the {HORIZON} days are over" if S["next"] >= HORIZON else "nothing new to log"); return
    S.setdefault("gross", {}); room = lambda A, funded: place(S, A, funded); day = lambda t: START + DAY * t; F = feed(day(S["next"]), day(min(T, HORIZON) - 1), now); out = {k: [] for k in HEAD}; k0 = None
    def note(t, time_, A, ev):
        for w, v, n in ev:
            a = S["acc"][str(A["id"])]; out["events"].append([str(day(t)), time_, t + 1, A["id"], A["slot"], A["strategy"], a["tries"], w, "" if v is None else money(v * A["account"]), n]); print(day(t), f"account {A['id']} {A['slot']} {A['strategy']}:", w, "" if v is None else usd(v * A["account"], 2), n, flush=True)
    while S["next"] < HORIZON and S["next"] <= T:
        t = S["next"]; d = day(t); iso = str(d)
        if S["opened"] < t:                                                         # before the day: purchases, payouts that arrive, positions to hold
            q = F.positions(d); S["old"] = S["old"] or (F.before(d) if q else None)
            if not q or not S["old"]:
                break
            S["held"], px = q; S["held"]["I"] = S["old"]["I"]; k0 = k0 or (iso, "00:00")      # index: what is held overnight; it changes at the next US close
            for A in ACC:
                note(t, "00:00", A, opening(S["acc"][str(A["id"])], A, t, room))
            for A, e in queue(S, t):
                note(t, "00:00", A, [e])
            for A in ACC:
                a = S["acc"][str(A["id"])]; out["signals"] += [[iso, t + 1, A["id"], A["slot"], A["firm"], A["strategy"]] + r for r in signal_rows(a, A, t, S["held"], px, S["old"], S["gross"])]
            S["opened"] = t
        r = F.day(d, S["held"], S["old"]) if t < T else None
        if not r:
            break
        k0 = k0 or (iso, "24:00"); R, S["old"] = r; out["tape"] += [[iso, t + 1, k] + tape_row(v) for k, v in R.items()]; out["legs"] += [[iso, t + 1, k] + q for k, v in R.items() for q in leg_rows(v)]
        for k, v in R.items():
            S["gross"][k] = margin(v, S["gross"].get(k), d)
        use = {}
        for A in ACC:
            use.setdefault((A["books"][0], A["firm"]), in_use(S, A))                 # before the first account trades
        for A in ACC:
            a = S["acc"][str(A["id"])]; y, ev = closing(a, A, t, R[playing(a, A)], firm=use[A["books"][0], A["firm"]]); note(t, "24:00", A, ev); out["accounts"].append([iso, t + 1] + account_row(a, A, t, y))
        S["completed_cash"] = {}
        for b in BOOKS:
            q = book_row(iso, t + 1, b, S); out["books"].append(q); S["blocks"][b] += [q[7]] if (t + 1) % 30 == 0 else []
            S["completed_cash"][b] = q[3]
        if (t + 1) % 30 == 0:
            effective = range_source(S, t + 1)
            source = S["range_sources"].get(effective)
            if source is None or digest(source) != effective:
                raise SystemExit("C527F missing archived checkpoint source")
            S["monthly_ranges"].append({b: {case: list(values[t // 30]) for case, values in cfg.items()}
                                          for b, cfg in source["sim_range"].items()})
        S["next"] = t + 1
        if (t + 1) % 30 == 0:
            S["economic_check"] = registered_result(S)
    if k0:
        S["trading_digest"] = trading_state_digest(S)
        for k in HEAD:
            put_csv(stdir, k, out[k], k0)
        put(os.path.join(stdir, "summary.md"), summary(S)); put(sp, json.dumps(S, indent=1) + "\n")
        for b in BOOKS:
            r = book_row("", 0, b, S); print(f"book {b} {cash_time(S)}: gain {usd(r[3], 2)}, fees {usd(r[4], 2)}, payouts {usd(r[5], 2)}, on the way {usd(r[6], 2)}, trading {r[11]} of {r[10]}, funded {r[12]}, lost {r[13]}")
    if S["next"] < min(T, HORIZON):
        late = T - S["next"]; msg = f"{day(S['next'])} is not complete ({F.why or 'prices not published yet'})"
        if late >= LATE:
            raise SystemExit(f"::error::C527F: data missing: {msg}, {late} days later")
        print("waiting for data:", msg)


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "state"), Live, datetime.now(timezone.utc))
