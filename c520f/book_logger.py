"""C520F forward paper log of two small prop-account books, $3,000 and $5,000 (registration: c520f/README.md). Log only: no orders, no logins,
nothing is bought.

Everything that can change is in c520f/book.json: the two ordered account lists, plan rules and prices, buying rule, firm limits, start date.
Day streams and the account step are C450F's code, imported unchanged (C450F's own files are neither read nor written):
- trend accounts (E8, HyroTrader): BTC + ETH trend ensemble decided at 00:00 UTC, perpetual prices with fees and funding, sized so that a normal
  day's swing is .1875 x the funded loss limit x the plan's multiplier;
- FTMO US Swing: C450F stream E05 (US index swing rule without Russell + BTC, losing trades closed and reopened at the reset), scaled.
- E8 funded: closed profit above 2% of the account in a day is removed; a whole trade's profit counts on the day it closes (strict reading).
Buying rule, every 15 days from day 0: add the payouts that are due, then walk the list in order and buy each account that is not held while
cash - price >= floor. Floor: on day 0 budget x (1 - day_one_share), later keep x min(budget, payouts received). Day-one prices on day 0, list
prices later, no purchase after block last_block. A payout earned in 15-day block b can be spent from the start of block b + 2 (16 to 30 days
later, as in the simulation). An account that ends leaves its slot empty and is bought again under the same rule.
State folder: books.csv, accounts.csv, events.csv, signals.csv, streams.csv, summary.md, state.json.
Usage: python3 c520f/book_logger.py [STATE_DIR]      (C520F_START=YYYY-MM-DD replays another start date)
"""
import csv, hashlib, importlib.util, json, math, os, sys
from datetime import date, datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("c450f_for_c520f", os.path.join(HERE, "..", "c450f", "book_logger.py"))
c450 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(c450); base = c450.base
CFG = json.load(open(os.path.join(HERE, "book.json"))); PLANS, BOOKS, LIMITS = CFG["plans"], CFG["books"], CFG["firm_limits"]
START = date.fromisoformat(os.environ.get("C520F_START") or CFG["start"]); HORIZON = CFG["horizon_days"]
BLK, LAG = CFG["buying_rule"]["every_days"], CFG["buying_rule"]["payout_lag_blocks"]
c450.ENT = CFG["streams"]; c450.RULES = CFG["close_at_target"]                    # frozen copies in book.json, used in this process only
SHA = hashlib.sha256(json.dumps({k: v for k, v in CFG.items() if k not in ("amendments", "research", "sim_range")}, sort_keys=True).encode()).hexdigest()[:16]
LATE = 3                                                                            # the job fails when a day is still incomplete this many days later
INST = {"BTC-USD": "BTC", "ETH-USD": "ETH", "^GSPC": "SPX", "^NDX": "NDX", "^RUT": "RUT", "^DJI": "DJI"}


# ---------------------------------------------------------------- day streams
def closed_trades(px, POS):
    """{date: [profit of whole BTC / ETH trades closed at that day's 00:00 UTC, open profit after the 00:00 trade]} at $1,000 daily swing, with
    an exact coin count and average cost (research c517 realized.py)."""
    out = {}
    for c in base.CRY:
        days = list(POS[c]); q = avg = idea = 0.0
        for t in range(1, len(days)):
            p = px[c][days[t - 1]][2]; qn = 1000.0 * POS[c][days[t]] / p; o = out.setdefault(days[t], [0.0, 0.0]); new = qn == 0 or q == 0 or (q > 0) != (qn > 0)
            idea += (q if new else math.copysign(max(abs(q) - abs(qn), 0.0), q)) * (p - avg)
            if new:
                o[0] += idea; idea = 0.0; avg = p if qn else 0.0
            elif abs(qn) > abs(q):
                avg = (abs(q) * avg + (abs(qn) - abs(q)) * p) / abs(qn)
            q = qn; o[1] += q * (p - avg)
    return out


def index_open(K5, s, D):
    """the index trade that is open at the start of UTC day D (after the last US close before D), or None (C450F k5_positions, exits checked at the close)."""
    days, C, seq = K5[s]; h = [x for x in seq if x[0] < D]; last = max(d for d in days if d < D)
    if not h or h[-1][0] != last:
        return None
    d, i, kind, p = h[-1]; r = p["sg"] * (C[i] / p["e"] - 1)
    if kind != "entry" and (r <= -p["u"] or r >= 2 * p["u"] or i - p["i0"] >= 7):
        return None
    return dict(side=p["sg"], n=p["n"], entry=p["e"], entry_date=days[p["i0"]].isoformat(), stop=p["e"] * (1 - p["sg"] * p["u"]), target=p["e"] * (1 + 2 * p["sg"] * p["u"]), left=7 - (i - p["i0"]))


class Live:
    """public data for the complete UTC days first..last (rows) and the positions to hold on a day (positions)."""
    def __init__(s, first, last, today):
        try:
            data, f5 = base.fetch()
        except Exception as e:
            raise SystemExit(f"::error::C520F: price download failed, nothing logged: {type(e).__name__}: {e}")
        for c in data:                                                              # drop every still-forming bar of today, the US indices at 09:40 ET too
            data[c] = {d: v for d, v in data[c].items() if d < today}
        rows, s.why = c450.compute(data, f5, {}, first, last, live_today=today, wait=True) if last >= first else ([], "")
        s.data = data; s.px = {c: dict(data[c]) for c in base.CRY}
        for c in base.CRY:                                                          # positions of the next day use closes up to the day before only
            d = max(s.px[c]); s.px[c][d + timedelta(days=1)] = s.px[c][d]
        s.POS = {c: base.ens_positions(s.px[c]) for c in base.CRY}; closed = closed_trades(s.px, s.POS); reset = c450.crypto_offsets(s.px, s.POS, base.CRY, False)
        g = lambda k: {d: v[2] for d, v in data[k].items()}; vix, spx, rut = g("^VIX"), g("^GSPC"), g("^RUT")
        s.K5 = c450.k5_positions({x: base.us_votes(data[x], vix, spx, rut, list(data[x])) for x in c450.US4}, data, c450.US4); s.rows = {}
        for r in rows:
            d = r["date"]; P = c450.add3(*[r["cr"][c][1] for c in base.CRY]); E, _, Lo, _ = base.perp_stream(P, 1000.0, 0.0)
            s.rows[d] = (dict(E=E, Lo=Lo, Fa=1000.0 * max(P[0]), idea=closed[d][0], open=closed[d][1], reset=reset.get(d, (0.0, 0.0))[0], note="; ".join(r["events"])), r["E"])

    def positions(s, D):
        y = D - timedelta(days=1); us = s.data["^GSPC"]
        if any(D not in s.POS[c] or y not in s.data[c] for c in base.CRY):
            s.why = s.why or f"BTC / ETH close of {y} not published"; return None
        if y.weekday() < 5 and y not in base.HOLIDAYS and any(y not in s.data[x] for x in c450.US4) and not any(x > y for x in us):
            s.why = s.why or f"US index close of {y} not published"; return None
        px = {x: s.data[x][max(d for d in s.data[x] if d < D)][2] for x in c450.US4 + base.CRY}
        return dict(coin={c: s.POS[c][D] for c in base.CRY}, idx={x: index_open(s.K5, x, D) for x in c450.US4}, px=px)


def entry(p):
    """plan p in the shape C450F's step() reads."""
    return dict(plan=p["plan"], engine=p["engine"], stream={}, lock_target=True)


def plan_streams(p, U, X):
    """(evaluation stream, funded stream or None) of plan p for one day; a stream = (P&L, active, worst, note, offset at the reset[, best hourly
    close]) in account $. U: BTC / ETH trend at $1,000 daily swing; X: {entry: C450F streams}."""
    s = p["source"]
    if s["kind"] == "c450f":
        k = s["scale"]                                                              # open profit at the reset never adds room to a daily limit (C519)
        f = lambda S: None if S is None else (S[0] * k, S[1], S[2] * k, S[3], None if S[4] is None else min(S[4], 0.0) * k) + tuple(None if v is None else v * k for v in S[5:])
        return tuple(f(S) for S in X[s["entry"]])
    g = s["swing"] / 1000.0; E = U["E"] * g; lo = min(U["Lo"] * g, E, 0.0); off = min(U[s["offset"]], 0.0) * g if s.get("offset") else None
    S = (E, U["E"] != 0, lo, "", off, U["Fa"] * g); b = p["engine"]["fm"]
    return S, ((E - max(U["idea"] * g * b - s["cap2"], 0.0) / b, S[1], lo, "", off) if s.get("cap2") else None)


# ---------------------------------------------------------------- book engine
def new_book(b):
    return dict(cash=float(b["budget"]), got=0.0, fees=0.0, buys=0, pend=[], path=[], slots=[dict(acc=None, n=0) for _ in b["accounts"]])


def in_eval(p, a):
    return a["st"] < len(p["plan"]["phases"])


def open_day(bk, b, t):
    """start of day t (0 = first day): every 15 days add the payouts that are due and walk the list. Returns [(slot, event, $, note)]."""
    if t % BLK:
        return []
    q = t // BLK; ev = [(k, "payout received", y, f"purchase {n}") for u, k, y, n in bk["pend"] if u <= q]
    for _, _, y, _ in ev:
        bk["cash"] += y; bk["got"] += y
    bk["pend"] = [x for x in bk["pend"] if x[0] > q]; r = b["rule"]
    if t < HORIZON and q <= r["last_block"]:
        floor = b["budget"] * (1 - r["day_one_share"]) if q == 0 else r["keep"] * min(b["budget"], bk["got"])
        for k, name in enumerate(b["accounts"]):
            p, sl = PLANS[name], bk["slots"][k]; price = p["price_day_one"] if q == 0 else p["price_list"]; n_max, all_max, eval_max = LIMITS[p["firm"]]
            if sl["acc"] or bk["cash"] - price < max(floor, 0.0) - 1e-9:
                continue
            same = [(PLANS[m], x["acc"]) for m, x in zip(b["accounts"], bk["slots"]) if x["acc"] and PLANS[m]["firm"] == p["firm"]]
            if len(same) + 1 > n_max or sum(m["size"] for m, _ in same) + p["size"] > all_max + 1 or sum(m["size"] for m, a in same if in_eval(m, a)) + p["size"] > eval_max + 1:
                continue
            bk["cash"] -= price; bk["fees"] += price; bk["buys"] += 1; sl["n"] += 1; sl["acc"] = c450.new_account(entry(p)); ev.append((k, "buy", price, f"purchase {sl['n']}"))
    bk["path"].append(round(bk["cash"], 2)); return ev


EVENT = (("BREACH", "fail"), ("evaluation expired", "fail"), ("passed", "pass"), ("payout", "payout request"), ("fee refund", "refund"), ("closed at the target", "close at target"), ("personal stop", "day stop"), ("stop", "day stop"), ("gap stop", "day stop"))


def close_day(bk, b, t, d, U, X):
    """run day t on every held account. Returns ([(slot, account, P&L)], [(slot, event, $, note)])."""
    rows, ev = [], []
    for k, name in enumerate(b["accounts"]):
        sl = bk["slots"][k]; a = sl["acc"]
        if a is None:
            continue
        p = PLANS[name]; e = entry(p); c0, p0 = a["cash"], a["payouts"]; pnl, notes = c450.step(a, e, *plan_streams(p, U, X), t=d, rules_on=True); y = a["cash"] - c0
        if y > 0:
            bk["pend"].append([t // BLK + LAG, k, y, sl["n"]])                                # payout, and the fee refund that comes with it
        for x in notes:
            w = next((v for h, v in EVENT if x.startswith(h)), "note"); ev.append((k, w, a["payouts"] - p0 if w == "payout request" else y - a["payouts"] + p0 if w == "refund" else None, x))
        if a["restart"]:
            sl["acc"] = None                                                        # ended: the slot is free for the next purchase date
        rows.append((k, a, pnl))
    return rows, ev


# ---------------------------------------------------------------- what the files show
def distances(p, a):
    """$ to the profit target (evaluation) or to the next payout request (funded), and $ to the maximum-loss limit."""
    r = c450.rules(p["plan"])[a["st"]]; F = p["plan"]["funded"]; fl = a["hw"] - r["mll"] if r["eod"] else -r["mll"]; fl = min(fl, r["lka"]) if r["lock"] else fl; fl = max(fl, r["lka"]) if a["fz"] else fl
    if in_eval(p, a):
        return (max(r["tgt"], a["best"] / r["cons"]) if r["cons"] > 0 else r["tgt"]) - a["bal"], a["bal"] - fl
    least = max(F.get("min_pay") or 0.0, 1.0) / F.get("max_frac", 1.0) + F.get("buffer", 0.0) + (p["engine"].get("cushion") or 0.0) * F["mll"]
    return max(F.get("min_cycle", 0.0) - a["cyc"], least - a["bal"], 0.0), a["bal"] - fl


def signal_rows(p, a, pos):
    """[instrument, side, units, $ notional, price, entry date, entry, stop, target, sessions left, day stop, daily limit, close-at profit] of one account."""
    s = p["source"]; E = p["engine"]; ev = in_eval(p, a); m = (E["phase_mult"][a["st"]] if E.get("phase_mult") else E["cm"]) if ev else E["fm"]; r = c450.rules(p["plan"])[a["st"]]; legs = []; stop = E.get("guard")
    if s["kind"] == "trend":
        legs = [(c, s["swing"] * m * pos["coin"][c], None) for c in base.CRY]
    else:
        st = CFG["streams"][s["entry"]]["stream"]; z = st["size"] * s["scale"] * m; kc = c450.capk(st.get("crypto_cap"), {"pos": pos["coin"]}, st["vc"]); stop = stop or st["g"] * z
        legs = [(c, st["vc"] * 1000.0 * kc * z * pos["coin"][c], None) for c in (["BTC-USD"] if st["crypto"] == "BTC" else base.CRY)]
        for x in getattr(c450, st["us"]):
            o = pos["idx"][x]; legs.append((x, o["side"] * o["n"] * st["ru"] * z * pos["px"][x] / o["entry"] if o else 0.0, o))
    need = distances(p, a)[0]; lock = ev and a["td"] + 1 >= r["mind"] and need > 0 and (r["cons"] <= 0 or need <= a["best"])
    f = lambda v, n=2: "" if v is None or v == float("inf") else round(v, n)
    return [[INST[x], "long" if v > 0 else "short" if v < 0 else "flat", f(v / pos["px"][x], 6), f(v), f(pos["px"][x])] + ([o["entry_date"], f(o["entry"]), f(o["stop"]), f(o["target"]), o["left"]] if o else [""] * 5) + [f(stop), f(r["dll"]), f(need) if lock else ""] for x, v, o in legs]


HEAD = {"books": "date day budget cash payouts_received payouts_pending fees_paid accounts_held accounts_funded purchases note",
        "accounts": "date day budget slot plan purchase phase day_pnl balance to_target to_loss_limit payouts_requested",
        "events": "date time_utc day budget slot plan purchase event amount note",
        "signals": "date day budget slot plan purchase phase instrument side units notional_usd price entry_date entry stop target sessions_left day_stop_usd daily_limit_usd close_at_profit_usd",
        "streams": "date day trend_pnl trend_low trend_best trend_closed trend_open " + " ".join(f"{i}_{x}" for i in CFG["streams"] for x in ("pnl", "low", "offset", "best")) + " note"}
WHEN = {"signals": "00:00", "books": "24:00", "accounts": "24:00", "streams": "24:00"}


def book_row(d, day, b, bk, note=""):
    held = [(PLANS[n], s["acc"]) for n, s in zip(b["accounts"], bk["slots"]) if s["acc"]]
    return [d, day, b["budget"], round(bk["cash"], 2), round(bk["got"], 2), round(sum(x[2] for x in bk["pend"]), 2), round(bk["fees"], 2), len(held), sum(not in_eval(p, a) for p, a in held), bk["buys"], note]


def summary(S):
    """plain status page: both books now, and the monthly comparison with the simulated range."""
    o = ["# C520F: two small prop-account books, paper only", "", f"Days logged: {min(S['next'], HORIZON)} of {HORIZON} (first day {S['start']}). No orders, nothing bought.", "", "| Book | Cash | Payouts received | Payouts pending | Fees paid | Accounts held | Funded |", "|---|---|---|---|---|---|---|"]
    for b in BOOKS:
        r = book_row("", 0, b, S["books"][str(b["budget"])]); o.append(f"| ${b['budget']:,} | ${r[3]:,.2f} | ${r[4]:,.2f} | ${r[5]:,.2f} | ${r[6]:,.2f} | {r[7]} of {len(b['accounts'])} | {r[8]} |")
    o += ["", "## Monthly comparison with the simulation", "", "Cash after that day's purchases, against the simulated 10% / 50% / 90% levels (years 2021-26, which the lists were chosen on, and no firm failures, so a little kind). One path cannot prove or disprove the odds.", "", "| Day | Book | Cash | Simulated 10% / 50% / 90% | Place |", "|---|---|---|---|---|"]
    for q in range(2, HORIZON // BLK + 1, 2):
        for b in BOOKS:
            pa, sr = S["books"][str(b["budget"])]["path"], CFG["sim_range"]["cash"][str(b["budget"])].get(str(q * BLK))
            if len(pa) > q and sr:
                lo, mid, hi = sr["10"], sr["50"], sr["90"]; o.append(f"| {q * BLK} | ${b['budget']:,} | ${pa[q]:,.0f} | ${lo:,.0f} / ${mid:,.0f} / ${hi:,.0f} | {'below' if round(pa[q]) < lo else 'above' if round(pa[q]) > hi else 'inside'} |")
    return "\n".join(o) + "\n"


def put(path, text):
    with open(path + ".tmp", "w", newline="") as f:
        f.write(text)
    os.replace(path + ".tmp", path)


def put_csv(stdir, name, rows, k0):
    """keep the rows before k0 = (date, time) of this run's first new step, then add the new ones; an interrupted run leaves no duplicates."""
    path = os.path.join(stdir, name + ".csv"); old = []
    if os.path.exists(path):
        with open(path, newline="") as f:
            old = list(csv.reader(f))[1:]
    out = [r for r in old if (r[0], r[1] if name == "events" else WHEN[name]) < k0] + rows
    if out or not os.path.exists(path):
        with open(path + ".tmp", "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n"); w.writerow(HEAD[name].split()); w.writerows(out)
        os.replace(path + ".tmp", path)


# ---------------------------------------------------------------- run
def run(stdir, feed, today):
    os.makedirs(stdir, exist_ok=True); sp = os.path.join(stdir, "state.json"); T = (today - START).days; na = len(CFG["amendments"])
    if T < 0:
        print(f"the log starts {START}"); return
    for f, h in CFG["borrowed"].items():                                            # the C450F / C348F code used here is frozen too
        if hashlib.sha256(open(os.path.join(HERE, "..", f), "rb").read()).hexdigest()[:16] != h:
            raise SystemExit(f"::error::C520F: {f} changed since the registration; nothing logged (check it, then a dated amendment)")
    S = json.load(open(sp)) if os.path.exists(sp) else dict(start=str(START), config=SHA, amendments=na, next=0, opened=-1, books={str(b["budget"]): new_book(b) for b in BOOKS})
    if (S["config"], S["start"]) != (SHA, str(START)):
        if na <= S["amendments"]:
            raise SystemExit("::error::C520F: book.json changed after the start without a dated amendment; nothing logged")
        S.update(config=SHA, amendments=na)
    if S["next"] > HORIZON or S["opened"] >= T:
        print("the 360 days are over" if S["next"] > HORIZON else "nothing new to log"); return
    day = lambda t: START + timedelta(days=t); last = min(T, HORIZON) - 1; F = feed(day(S["next"]), day(last), today); out = {k: [] for k in HEAD}; k0 = None
    while S["next"] <= min(T, HORIZON):
        t = S["next"]; d = day(t); iso = d.isoformat()
        if S["opened"] < t:
            pos = F.positions(d) if t < HORIZON else {}
            if pos is None:
                break
            k0 = k0 or (iso, "00:00")
            for b in BOOKS:
                B = b["budget"]; bk = S["books"][str(B)]
                for k, w, amt, note in open_day(bk, b, t):
                    out["events"].append([iso, "00:00", t + 1, B, k + 1, b["accounts"][k], int(note.split()[-1]), w, "" if amt is None else round(amt, 2), note])
                    print(iso, f"${B:,} book:", w, b["accounts"][k], "" if amt is None else f"${amt:,.2f}", flush=True)
                for k, (name, sl) in enumerate(zip(b["accounts"], bk["slots"])):
                    if sl["acc"] and pos:
                        out["signals"] += [[iso, t + 1, B, k + 1, name, sl["n"], c450.stage(sl["acc"], entry(PLANS[name]))] + x for x in signal_rows(PLANS[name], sl["acc"], pos)]
                if t == HORIZON:
                    out["books"].append(book_row(iso, HORIZON, b, bk, "final: payouts due by day 360 added"))
            S["opened"] = t
        if t == HORIZON:
            S["next"] = t + 1; break
        if d not in F.rows:
            break
        k0 = k0 or (iso, "24:00"); U, X = F.rows[d]; f = lambda v: "" if v is None else round(v, 4)
        out["streams"].append([iso, t + 1] + [f(U[k]) for k in ("E", "Lo", "Fa", "idea", "open")] + [f(v) for i in CFG["streams"] for v in (X[i][0][0], X[i][0][2], X[i][0][4], X[i][0][5])] + [U.get("note", "")])
        for b in BOOKS:
            B = b["budget"]; bk = S["books"][str(B)]; rows, ev = close_day(bk, b, t, d, U, X)
            for k, a, pnl in rows:
                p = PLANS[b["accounts"][k]]; tg, ls = distances(p, a); gone = bk["slots"][k]["acc"] is None
                out["accounts"].append([iso, t + 1, B, k + 1, b["accounts"][k], bk["slots"][k]["n"], "ended" if gone else c450.stage(a, entry(p)), "" if gone else round(pnl, 2), round(a["bal"], 2), "" if gone else round(tg, 2), "" if gone else round(ls, 2), round(a["payouts"], 2)])
            for k, w, amt, note in ev:
                out["events"].append([iso, "24:00", t + 1, B, k + 1, b["accounts"][k], bk["slots"][k]["n"], w, "" if amt is None else round(amt, 2), note]); print(iso, f"${B:,} book:", b["accounts"][k], note, flush=True)
            out["books"].append(book_row(iso, t + 1, b, bk))
        S["next"] = t + 1
    if k0:
        for k in HEAD:
            put_csv(stdir, k, out[k], k0)
        put(os.path.join(stdir, "summary.md"), summary(S)); put(sp, json.dumps(S, indent=1) + "\n")
        for b in BOOKS:
            r = book_row("", 0, b, S["books"][str(b["budget"])]); print(f"${b['budget']:,} book after {min(S['next'], HORIZON)} days: cash ${r[3]:,.2f}, payouts received ${r[4]:,.2f}, pending ${r[5]:,.2f}, fees ${r[6]:,.2f}, held {r[7]}, funded {r[8]}")
    if S["next"] < min(T, HORIZON):
        late = T - S["next"]; msg = f"{day(S['next'])} is not complete ({F.why or 'prices not published yet'})"
        if late >= LATE:
            raise SystemExit(f"::error::C520F: data missing: {msg}, {late} days later")
        print("waiting for data:", msg)


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "state"), Live, datetime.now(timezone.utc).date())
