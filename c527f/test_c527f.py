"""C527F tests, plain asserts, standard library only.
python3 c527f/test_c527f.py               offline: account engine against the simulator (fixture.json), hourly stops, files, missed days, gaps
python3 c527f/test_c527f.py --live        also replays from 2026-10-01 with live public data, twice, into a temporary folder (C527F_KEEP=DIR keeps it)
python3 c527f/test_c527f.py --files DIR   recomputes every account and book of a state folder from its tape.csv (the day-21 check)"""
import csv, json, math, multiprocessing, os, random, shutil, subprocess, sys, tempfile
from datetime import date, datetime, timedelta, timezone
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); os.environ.pop("C527F_START", None)
import book_logger as B
FX = json.load(open(os.path.join(HERE, "fixture.json"))); NEAR = lambda x, y, e=.02: abs(x - y) < e


def fixture_day(k, i, A=None, jump=0.0, stage="size_eval"):
    """day i of strategy k as the simulator has it: one long hour. jump: loss of account A at the first price of the day, per unit of size; the simulator
    has already cut it by the firm's leverage limit, the log does that later"""
    q = FX["days"][k]; at = lambda f: {c: v[i] for c, v in q[f].items()}; jump /= B.leverage(A, at("margin"), A["p"][stage]) if jump else 1.0
    return dict(ret=q["ret"][i], hours=[] if q["flag"][i] & 2 else [(-jump * 1e4, q["low"][i] * 1e4, q["high"][i] * 1e4)], shut=q["flag"][i] & 8 > 0, opened=q["flag"][i] & 4 > 0, fund=q["fund"][i], kept=q["kept"][i], active=bool(q["active"][i]), weekday=bool(q["weekday"][i]), traded=at("traded"), held=at("held"), margin=at("margin"), note="",
                legs={x: dict(cls=v["cls"], late=v["late"], dead=v["dead"][i] > 0, after=v["after"][i] if "after" in v else 0.0, **{f: v[f][i] for f in ("ret", "carried", "closed", "traded", "held", "fund")}) for x, v in q["legs"].items()})


def test_engine(part=0, parts=1):
    """every kind of account of the books on 100 random years equals the simulator (acct9.c): money, purchases and passes, without and with price
    jumps; and all accounts of a book at one firm together, with the firm's limits: who waits, how long, what it earns."""
    rnd = random.Random(FX["seed"]); D = len(next(iter(FX["days"].values()))["ret"]); paths = [[int(rnd.random() * D) for _ in range(B.HORIZON)] for _ in range(len(FX["accounts"][0]["plain"]["net"]))]; ACC = {A["id"]: A for A in B.ACC}; n = funded = paid = 0; types = set(); kind = lambda A: json.dumps([A[k] for k in ("slot", "strategy", "size", "ask", "tries")]); jump = {}
    assert {kind(A) for A in B.ACC} == {kind(ACC[q["id"]]) for q in FX["accounts"]}, "fixture.json does not fit book.json: run freeze.py"
    for i, q in enumerate(FX["accounts"]):
        A = ACC[q["id"]]; k = A["strategy"]; types.add(A["slot"]); plain = [[fixture_day(x, i) for i in range(D)] for x in A["trade"]]; jump[kind(A)] = [[fixture_day(x, i, A, v, "size_" + j) for i, v in enumerate(q["jump_" + j])] for x, j in zip(A["trade"], ("eval", "funded"))]
        if i % parts != part:
            continue
        for name in ("plain", "jumps"):
            E = plain if name == "plain" else jump[kind(A)]; tot = [0] * 2
            for ix, net in zip(paths, q[name]["net"]):
                a = B.new_state()
                for t, i in enumerate(ix):
                    B.opening(a, A, t); B.closing(a, A, t, E[a["ph"] >= A["p"]["steps"]][i])
                got = (a["paid"] - a["fee"]) * A["account"]; assert NEAR(got, net), (A["id"], A["slot"], k, name, got, net); n += 1; paid += a["paid"] > 0; tot = [tot[0] + a["tries"], tot[1] + a["funded"]]
            assert tot == [q[name][v] for v in ("tries", "funded")], (A["slot"], k, name, tot, q[name]); funded += tot[1]
    m = waited = 0
    for q in FX["firms"][part::parts]:
        mine = [ACC[i] for i in q["ids"]]; w = f = 0
        for y, ix in enumerate(paths):
            S = dict(acc={str(A["id"]): B.new_state() for A in B.ACC}); room = lambda A, g: B.place(S, A, g)
            for t, i in enumerate(ix):
                for A in mine:                                                      # all purchases and payouts of the morning first, then the accounts one after the other
                    B.opening(S["acc"][str(A["id"])], A, t, room)
                B.queue(S, t); use = B.in_use(S, mine[0])
                for A in mine:
                    a = S["acc"][str(A["id"])]; B.closing(a, A, t, jump[kind(A)][a["ph"] >= A["p"]["steps"]][i], firm=use)
            for A, v in zip(mine, q["net"]):
                a = S["acc"][str(A["id"])]; got = (a["paid"] - a["fee"]) * A["account"]; assert NEAR(got, v[y]), (q["book"], q["firm"], A["id"], got, v[y]); m += 1; w += a["waited"]; f += a["funded"]
        assert (w, f) == (q["waited"], q["funded"]), (q["book"], q["firm"], w, f, q["waited"], q["funded"]); waited += w
    return n, funded, paid, m, waited, len(types)


def engine_part(k):
    return test_engine(k, 6)


def test_engine_all():
    """the same in six processes"""
    with multiprocessing.get_context("spawn").Pool(6) as pool:
        n, funded, paid, m, waited = (sum(v) for v in list(zip(*pool.map(engine_part, range(6))))[:5])
    print(f"ok engine: {len(FX['accounts'])} kinds of accounts, {n} years, {funded} funded, {paid} with payouts; {len(FX['firms'])} groups at one firm, {m} account years, {waited} days waited for a funded place; final per-account net cash within $0.02 of acct9.c and aggregate counts matched")


def account(**rules):
    """a made-up account for the small rule tests: $100,000, one step to +10%, 10% loss limit, 5% daily limit, stop at 60% of it, no costs"""
    r = dict(fee=.005, steps=1, target1=.1, loss_eval=.1, loss_funded=.1, lock_eval=9, lock_funded=9, daily_limit=.05, split=.8, ask=.03, cap=1e9, tries=2, size_eval=1, size_funded=1, cost_multiple=1, stop_share=.6, breach_wait=30, max_payouts=1e9, last_day=225, total_cap=1e9, take=1, limit_from=1); r.update(rules)
    return dict(id=1, slot="test", strategy="X", trade=["X", "X"], account=1e5, firm="test", books=["P"], costs=[[0.0] * 6] * 2, leverage={}, daycap=0, haircut=dict(base=1, zero=1), p={**dict.fromkeys(B.CFG["rule_names"], 0.0), **r})


def live_day(A, *days, **start):
    """state and events after these days, each (return, hours in basis points)"""
    a = B.new_state(); ev = []
    for t, (ret, hours) in enumerate(days):
        ev += B.opening(a, A, t)
        if t == 0:
            a.update(start)
            if start.get("flat") is False:                                            # a position is open
                a["lots"] = {"all": [[start.get("op", 0.0), 0.0, 0]]}
        ev += B.closing(a, A, t, B.row(ret, [[v / 1e4 for v in h] for h in hours], {}, {"crypto": 1.0} if hours else {}, 0.0, 1.0))[1]
    return a, [e[0] for e in ev]


def test_hours():
    """stops and targets follow the hours of the day: a stop before a later rise, the worst point of an hour first, a jump fills at the first
    price, a target before a later fall, nothing happens while the market is closed."""
    A = account(); slip = B.CFG["slip"][0]; stop = -.03 - .03 * .03 - slip
    a, ev = live_day(A, (.12, [(0, -350, 0), (0, 0, 1200)])); assert ev == ["purchase", "day stop"] and NEAR(a["bal"], stop, 1e-9) and a["ph"] == 0, (ev, a["bal"])
    a, ev = live_day(A, (.12, [(0, -350, 1200)])); assert ev[1] == "day stop"
    a, ev = live_day(A, (-.02, [(0, 0, 1200), (0, -900, -200)])); assert ev == ["purchase", "step passed"] and a["bal"] == 0 and a["froz"] == 3
    a, ev = live_day(A, (-.02, [(-400, -400, -200)])); assert ev[1] == "day stop" and NEAR(a["bal"], stop - .01, 1e-9), "a stop fills at the open when that is worse"
    a, ev = live_day(A, (-.06, [(-600, -600, -500)])); assert ev == ["purchase", "account lost"] and a["next"] == 30, "a jump through the firm's own daily limit ends the account"
    a, ev = live_day(A, (-.02, [(0, -200, -200)]), bal=-.085); assert ev[-1] == "account lost" and NEAR(a["bal"], -.1, 1e-9)
    a, ev = live_day(A, (.01, [(0, 0, 100)]), (0.0, []), (0.0, [])); assert a["days"] == 1 and NEAR(a["bal"], .01, 1e-9) and not a["flat"]
    a, ev = live_day(A, (.11, [(0, 0, 1100)]), *[(.01, [(0, 0, 100)])] * 6); assert ev[-1] == "payout request" and a["due"] == 5 + B.PAY_DAYS and NEAR(a["asked"], .8 * .03, 1e-9), (ev, a)
    print("ok hours: stop, jump, target, closed market, payout request")


def test_payout_rules():
    """rules of amendment A1: a payout is asked for and sized by what is left after closing the position; a fixed fee per payout; no payout while the worst
    day since the last one is larger than the best; a best day that counts for the life of the account; the last allowed payout ends the account and it is
    bought again like a lost one; a plan that pays one fixed sum for passing."""
    up = lambda r: (r, [(0, min(r, 0) * 1e4, max(r, 0) * 1e4)]); on = dict(ph=1, funded=1, floor=-.1); pay = lambda ev: ev.count("payout request")
    A = account(); A["costs"] = [[.001] + [0.0] * 5, [0.0] * 6]; a, ev = live_day(A, up(.0005), bal=.0302, flat=False, **on); assert not pay(ev) and NEAR(a["bal"], .0307, 1e-9), "3.07% before and 2.97% after closing costs is no payout yet"
    a, ev = live_day(A, up(.0015), bal=.0302, flat=False, **on); assert pay(ev) == 1 and NEAR(a["asked"], .8 * .0307, 1e-9) and NEAR(a["bal"], 0, 1e-9), (ev, a)
    a, ev = live_day(account(pay_fee=.0004), up(.04), **on); assert pay(ev) == 1 and NEAR(a["asked"], .8 * .04 - .0004, 1e-9)
    a, ev = live_day(account(win_ge_loss=1), up(-.02), up(.015), bal=.04, **on); assert not pay(ev), ev
    a, ev = live_day(account(win_ge_loss=1), up(-.02), up(.015), up(.021), bal=.04, **on); assert pay(ev) == 1 and ev[-1] == "payout request"
    for life, best in ((0, 0.0), (1, .04)):
        a, ev = live_day(account(best_for_life=life), up(.04), *[(0.0, [])] * B.PAY_DAYS, bal=0.0, **on); assert "payout received" in ev and a["best"] == best and a["worst"] == 0, (life, a)
    a, ev = live_day(account(max_payouts=1, breach_wait=5), up(.04), *[(0.0, [])] * (B.PAY_DAYS + 5), **on); assert ev[-3:] == ["payout received", "ended", "purchase"] and a["tries"] == 2 and a["ph"] == 0, (ev, a)
    a, ev = live_day(account(award=.08, max_payouts=1, breach_wait=5), up(.12), *[(0.0, [])] * (B.PAY_DAYS + 5)); assert ev == ["purchase", "step passed", "payout request", "payout received", "ended", "purchase"] and NEAR(a["paid"], .08, 1e-9) and a["tries"] == 2, (ev, a)
    for weekday in (False, True):                                                    # Atlas takes requests from Monday to Friday
        A = account(weekdays=1); a = B.new_state(); B.opening(a, A, 0); a.update(on); r, h = up(.04)
        ev = B.closing(a, A, 0, {**B.row(r, [[v / 1e4 for v in x] for x in h], {}, {"crypto": 1.0}, 0.0, 1.0), "weekday": weekday})[1]; assert pay([e[0] for e in ev]) == weekday, (weekday, ev)
    print("ok payout rules: closing cost, fixed fee, worst day against best day, best day for life, last payout, one sum for passing, requests on weekdays")


def test_good_days():
    """amendment A3 (cases of the audit of 25 December 2026). A good day needs that much closed profit after all charges, losses closed that day included; a
    closed market closes nothing; Atlas counts its daily limit from the equity at the reset, FTMO US from the closed balance at its midnight."""
    def go(ret, hours, rules=None, R=None, **start):
        A = account(**{**dict(good_days=5, good_mode=2, good_size=.005, limit_from=2, reopen_funded=.016), **(rules or {})}); A["costs"] = [[1e-4] * 6, [0.0] * 6]; a = B.new_state(); B.opening(a, A, 0)
        a.update(dict(ph=1, funded=1, floor=-.1, flat=False, good=4, bal=.029), **start); a["lots"] = {} if a["flat"] else {"all": [[a["op"], 0.0, 1]]}; r = {**B.row(ret, hours, {}, {"crypto": 1.0}, 0.0, (R or {}).get("kept", 1.0)), **(R or {})}; ev = [e[0] for e in B.closing(a, A, 5, r)[1]]; return a, ev
    up = lambda v: (v, [(0, min(v, 0), max(v, 0))])
    a, ev = go(*up(.012), rules=dict(reopen_funded=.005), op=-.007); assert a["good"] == 4 and "payout request" not in ev and "reopened" in ev, ("a loss closed at the reset is part of the day", ev, a)
    a, ev = go(*up(.012)); assert a["good"] == 5 and "payout request" in ev, ("the same day without the carried loss counts", ev)
    a, ev = go(*up(.00515)); assert a["good"] == 5 and "payout request" not in ev, ("one more round trip to close everything would spoil the day", ev, a)
    a, ev = go(0.0, [], op=.012); assert a["good"] == 4 and not ev and a["op"] == .012, "nothing is closed in a closed market"
    a, ev = go(0.0, [], op=-.007, R=dict(kept=0.0)); assert NEAR(a["df"], -.0071, 1e-9) and a["op"] == 0.0 and a["good"] == 4; r = {**B.row(.012, [(0, 0, .012)], {}, {"crypto": 1.0}, 0.0, 0.0)}      # an exit in a closed market is booked at the last price, after its charge, and spoils the first open day
    A = account(good_days=5, good_mode=2, good_size=.005, limit_from=2, reopen_funded=.016); A["costs"] = [[1e-4] * 6, [0.0] * 6]; B.closing(a, A, 6, r); assert a["good"] == 4 and a["df"] == 0.0, a
    for carry, n in ((-.007, 4), (.007, 5)):                                       # closed market, then one market still without a price, then open: the postponed result waits for the open day
        a, ev = go(0.0, [], op=carry, R=dict(kept=0.0)); one = lambda v, shut: {**B.row(v, [(0, min(v, 0), max(v, 0))], {}, {"crypto": 1.0}, 0.0, 0.0), "shut": shut}
        B.closing(a, A, 6, one(0.0, True)); assert NEAR(a["df"], carry - 1e-4, 1e-9) and a["good"] == 4, a
        B.closing(a, A, 7, one(.012 if carry < 0 else .001, False)); assert a["df"] == 0.0 and a["good"] == n, (carry, a)
    a, ev = go(*up(.012), R=dict(shut=True)); assert a["good"] == 4 and not ev and NEAR(a["op"], .012, 1e-9), ("part of the position cannot be closed", ev)
    a, ev = go(-.004, [(0, -.04, 0)], op=.0400, bal=.045); assert "day stop" in ev and a["good"] == 5, ("a stop closes everything; the day still made a good day", ev, a)
    a, ev = go(-.004, [(0, -.04, 0)], op=.03, bal=.045); assert "day stop" in ev and a["good"] == 4, ev
    p = lambda **q: account(daily_limit=.05, **q)["p"]; s = lambda **q: dict(B.new_state(), act=True, ph=1, flat=False, **q)
    assert NEAR(B.levels(s(bal=-.02), p(limit_from=2, day_rule=1), -.01)[1], -.07, 1e-12) and NEAR(B.levels(s(bal=.05), {**p(limit_from=2, day_rule=2), "daily_limit": .04}, 0.0)[1], .05 - .04 * 1.05, 1e-12), "Atlas: fixed amount, share of the equity"
    assert NEAR(B.levels(s(bal=-.04), p(limit_from=1, day_rule=3), 0.0, -.04)[1], -.09, 1e-12) and NEAR(B.levels(s(bal=-.04), p(limit_from=1), 0.0)[1], -.088, 1e-12), "FTMO US: fixed amount below the balance at midnight"
    for gap, dead in ((-.0497, True), (-.047, False)):                              # costs push the first one through the firm's floor
        a, ev = go(gap, [(gap, gap, gap)], rules=dict(day_rule=1), R=dict(held={"crypto": 1.0}), bal=0.0); assert ("account lost" in ev) == dead, (gap, ev, a)
    for flat, opened, op, n in ((False, False, 0.0, 0), (False, True, 0.0, 1), (True, False, 0.0, 1), (False, False, -.02, 1)):      # passive carry, a new trade, from flat, closed and opened again
        a, ev = go(*up(.001), rules=dict(open_days=1, day_rule=3), R=dict(opened=opened), flat=flat, op=op, bal=0.0); assert a["days"] == n, (flat, opened, op, a["days"])
    a, ev = go(*up(.012), rules=dict(day_rule=3), op=-.02, bal=0.0, R=dict(kept=0.0)); assert "reopened" not in ev and a["good"] == 4
    print("ok good days: closed losses and charges, closed markets, stops, one more round trip, daily floors of Atlas and FTMO US, days with a new trade")


def test_mixed():
    """several strategies in one account: return, trades and positions are the sums of the parts, and so are the worst point and the last price of every UTC
    hour, so a mix never looks better than its parts did in the same hour. Futures hours before midnight UTC belong to the first hour."""
    r = random.Random(5); u = lambda v: r.uniform(-v, v); n = 0
    for d in (date(2026, 11, 4), date(2026, 11, 8)):                                # a Wednesday, and a Sunday with a closed future
        T, bars = {}, {}; shut = {"I", "06_silver_trend"} if d.weekday() > 4 else set()      # no price that can be traded: not part of the hours
        for k, c, at in (("X", "crypto", range(24)), ("I", "index", range(24)), ("06_silver_trend", "metal", range(-9, 18) if d.weekday() < 5 else ())):
            H, end = [], []; bars[k] = []
            for h in at:
                o, e = (sum(end[-1:]) + u(v) for v in (.003, .01)); low = min(o, e) - abs(u(.004)); H.append((o, low, max(o, e) + abs(u(.004)) if k[0] == "0" else e)); end.append(e); bars[k].append((max(h, 0), low, e))
            v0, v1, fund = u(1), u(1), u(1e-4); T[k] = dict(B.row(sum(end[-1:]), H, {c: abs(v1 - v0)}, {c: abs(v1)}, fund, legs={k: B.part(c, sum(end[-1:]), v0, v1, fund, dead=k in shut)}), open=(.5, 1.0)); T[k].update(dict(at=[datetime(d.year, d.month, d.day, tzinfo=timezone.utc) + timedelta(hours=h) for h in at], end=end) if k[0] == "0" else {})
        for q in ({"X": 1.0, "06_silver_trend": .5}, {"X": 1.0, "I": 1.0, "06_silver_trend": 1.0}, {"I": 1.0, "06_silver_trend": 1.0}):
            m = B.mixed(d, q, T); add = lambda f, on=False: sum(w * f(k) for k, w in q.items() if not (on and k in shut)); last = lambda k, h: ([0.0] + [e for t, _, e in bars[k] if t <= h])[-1]; assert len(m["hours"]) == 24 * bool(set(q) - shut) and NEAR(m["ret"], add(lambda k: T[k]["ret"]), 1e-7) and NEAR(m["fund"], add(lambda k: T[k]["fund"]), 1e-7)
            assert all(NEAR(m[f].get(c, 0.0), add(lambda k: T[k][f].get(c, 0.0)), 1e-6) for f in ("traded", "held") for c in B.CLS) and m["active"] == (d.weekday() < 5 or "X" in q) and m["kept"] == (.5 if d.weekday() < 5 or "X" in q else 1.0)
            for h, (_, low, e) in enumerate(m["hours"]):
                worst = add(lambda k: min([v for t, v, _ in bars[k] if t == h] or [last(k, h)]), True); assert NEAR(low, worst * 1e4) and NEAR(e, add(lambda k: last(k, h), True) * 1e4) and low <= e + .01, (d, q, h, low, worst * 1e4); n += 1
    print(f"ok mixes: {n} hours of three mixes equal the sums of their parts, worst points included")


def test_markets():
    """every market on its own books. An independent ledger of quantities, prices, average entry prices and charges (a dozen lines, nothing shared with the log)
    gives the same open results, charges and balance on 4,000 days with long and short positions that are added to, cut, closed or turned round, coins and futures at the start of the day, the index
    at the US close. Then the single cases of the audit of 26 December 2026."""
    side = dict(metal=2e-4, energy=5e-4, index=1e-4); M = {"GC=F": "metal", "NG=F": "energy", "^GSPC": "index"}; costs = [[side.get(c, 0.0) for c in B.CLS], [0.0] * len(B.CLS)]; rnd = random.Random(9); n = 0
    def there(**more):
        """a funded account that never stops, never asks and always misses a good day"""
        A = account(**{**dict(loss_funded=1e9, daily_limit=0, good_days=1e9, good_mode=2, good_size=1e9, ask=1e9), **more}); A["costs"] = costs; a = B.new_state(); B.opening(a, A, 0); a.update(ph=1, funded=1, floor=-1e9, flat=False); return A, a
    for run in range(20):
        A, a = there(); L = {x: dict(q=0.0, entry=0.0, paid=0.0, price=1.0) for x in M}; closed = 0.0
        for t in range(1, 201):
            legs = {}
            for x, cls in M.items():
                b = L[x]; old, p0 = b["q"], b["price"]; new = rnd.choice((old, old, old, 0.0, old * .4, old * 1.5, -old, rnd.uniform(-1, 1))); new = max(-2.0, min(2.0, new)); at = p0 * (1 + rnd.gauss(0, .01)) if cls == "index" else p0; p1 = at * (1 + rnd.gauss(0, .01)); price_side = side[cls] + (4e-4 if x == "NG=F" else 0.); fee = abs(new - old) * at * price_side
                legs[x] = B.part(cls, old * (at - p0) + new * (p1 - at), old * at, new * at, fund=abs(new - old) * at * (price_side - side[cls]), late=cls == "index", after=new * (p1 - at) if cls == "index" else 0.0)
                if old * new <= 0:                                                   # everything is closed, the rest is a new position
                    out = abs(old) * at * price_side; closed += old * (at - b["entry"]) - b["paid"] - out; b.update(entry=at, paid=fee - out)
                elif abs(new) < abs(old):
                    closed += (old - new) * (at - b["entry"]) - (1 - new / old) * b["paid"] - fee; b["paid"] *= new / old
                else:
                    b.update(entry=(old * b["entry"] + (new - old) * at) / new, paid=b["paid"] + fee)
                b.update(q=new, price=p1)
            add = lambda f: {c: sum(q[f] for q in legs.values() if q["cls"] == c) for c in side}
            B.closing(a, A, t, B.row(sum(q["ret"] for q in legs.values()), [(0.0, 0.0, 0.0)], add("traded"), add("held"), fund=sum(q["fund"] for q in legs.values()), legs=legs)); total = closed
            for x, b in L.items():
                v = b["q"] * (b["price"] - b["entry"]); total += v - b["paid"]; w = a["lots"].get(x); n += 1; assert (w is None) == (b["q"] == 0) and (w is None or NEAR(w[0][0], v, 2e-5) and NEAR(w[0][1], b["paid"], 2e-5)), (run, t, x, b, w)
            assert NEAR(a["bal"], total, 1e-4), (run, t, a["bal"], total)
    P = lambda x, ret, old, new, **k: B.part(M[x], ret, old, new, fund=abs(new - old) * (4e-4 if x == "NG=F" else 0.), late=x == "^GSPC", **k)
    def one(A, a, legs, hours, shut=False):
        add = lambda f: {c: sum(q[f] for q in legs.values() if q["cls"] == c) for c in side}; bal = a["bal"]; ev = [e[0] for e in B.closing(a, A, 9, B.row(sum(q["ret"] for q in legs.values()), hours, add("traded"), add("held"), fund=sum(q["fund"] for q in legs.values()), shut=shut, legs=legs))[1]]; return a["bal"] - bal, ev
    good = dict(good_days=5, good_size=.01)                                          # 1. the strategy leaves gas, which this account never held: no charge, and the day counts
    A, a = there(**good); a.update(good=3, lots={"^GSPC": [[0.0, 0.0, 1]]}); y, _ = one(A, a, {"^GSPC": P("^GSPC", .0103, 1.0, 1.0), "NG=F": P("NG=F", 0.0, -1.48, 0.0)}, [(0.0, 0.0, .0103)]); assert NEAR(y, .0103 - 2e-4 * .01 / (.0103 - 1e-4), 1e-9) and a["good"] == 4, (y, a["good"])      # only the round trip that takes the $1,000
    A, a = there(**good); a.update(good=3, exit={"NG=F": 7.4e-4}, lots={"NG=F": [[.01001, 0.0, 1]]}); y, _ = one(A, a, {"^GSPC": P("^GSPC", 0.0, 0.0, 0.0), "NG=F": P("NG=F", 0.0, 0.0, 0.0)}, [(0.0, 0.0, 0.0)]); assert NEAR(y, -7.4e-4, 1e-9) and a["good"] == 3 and not a["lots"], "2. $1,001 before and $927 after the charge of closing is no good day of $1,000"
    limits = dict(daily_limit=.05, loss_funded=.1); two = lambda: {"^GSPC": [[0.0, 0.0, 1]], "NG=F": [[0.0, 0.0, 1]]}      # 3. a loss in a closed market is booked once and stops nothing; a stop in the open one leaves the closed one open
    A, a = there(**limits); a.update(lots=two()); y, ev = one(A, a, {"^GSPC": P("^GSPC", 0.0, 1.0, 1.0), "NG=F": P("NG=F", -.031, 1.0, 1.0, dead=True)}, [(0.0, 0.0, 0.0)], True); assert NEAR(y, -.031, 1e-9) and not ev and NEAR(a["lots"]["NG=F"][0][0], -.031, 1e-9), (y, ev)
    A, a = there(**limits); a.update(lots=two()); y, ev = one(A, a, {"^GSPC": P("^GSPC", -.04, 1.0, 1.0), "NG=F": P("NG=F", -.01, 1.0, 1.0, dead=True)}, [(0.0, -.04, 0.0)], True); assert ev == ["day stop"] and NEAR(y, -.03 - .03 * .03 - B.CFG["slip"][B.CLS.index("index")] - .01, 1e-9) and list(a["lots"]) == ["NG=F"] and NEAR(a["lots"]["NG=F"][0][0], -.01, 1e-9), (y, ev, a["lots"])
    A, a = there(); y, ev = one(A, a, {"NG=F": P("NG=F", 0.0, 0.0, 1.0, dead=True), "^GSPC": P("^GSPC", 0.0, 1.0, 1.0)}, [(0.0, 0.0, 0.0)], True); assert list(a["lots"]) == ["^GSPC"] and NEAR(y, -1e-4, 1e-9), "4. an opening waits for a price"
    a = dict(B.new_state(), tally={"3": .0108}); assert B.reached(a, {"^GSPC": dict(day=True)}, 1, 9, .002, .01) == 1 and B.reached(dict(B.new_state(), tally={"3": .0108, "9": .009}), {}, 1, 9, .002, .01) == 2, "5. a sale already completed counts on the day the target is reached"
    print(f"ok markets: {n} positions equal an independent ledger of quantities and prices; charges only for what is held, closed markets, completed sales")


def test_partial_prices():
    """Unavailable index marks survive stops but never enter the intraday price path."""
    from types import SimpleNamespace
    sunday = date(2026, 12, 27)
    stamp = B.base.epoch(sunday)
    pos = {"^GSPC": -.01, "^NDX": 0.}
    def sunday_index(move):
        bars = [(stamp - 3600, 100., 100., 100., 100.), (stamp + 23 * 3600, 100., 100. + move, 100., 100. + move)]
        feed = SimpleNamespace(line={x: (bars, {}) for x in B.IDX}, C={x: {} for x in B.IDX})
        q = B.Live.index_day(feed, sunday, pos, pos)
        assert q["quiet"] and q["legs"]["^GSPC"]["dead"] and all(not any(h) for h in q["H"])
        assert q["legs"]["^GSPC"]["ret"] == -move / 100
        return q

    for move, btc, fail in [(3., .05, False), (4.5, 0., True), (4.5, .05, True)]:
        A = account(size_funded=1.33)
        A["costs"] = [[0.] * 6, [.0005, .00015, 0., 0., 0., 0.]]
        a = B.new_state()
        B.opening(a, A, 0)
        a.update(ph=1, flat=False, lots={"^GSPC": [[0., 0., 0]]})
        c = dict(legs={"BTC-USD": B.part("crypto", 0., btc, btc)}, H=[[0., 0., 0.]] * 24,
                 held=btc, turn=0., fund=0., open=(btc, btc))
        if btc:
            a["lots"]["BTC-USD"] = [[0., 0., 0]]
        xi = B.index_and_coin(sunday, c, sunday_index(move))["XI"]
        assert xi["shut"] and all(not any(h) for h in xi["hours"])
        y, events = B.closing(a, A, 1, xi)
        assert NEAR(y, -1.33 * (move / 100 + (1. + move / 100) * .00015 + btc * .0005), 1e-12)
        assert a["act"] != fail and [e[0] for e in events] == ["account lost"] * fail, events

    A = account(size_eval=2.5, target1=.08)
    A["costs"] = [[.0006, .0001, .00015, .00007, .0004, .00015], [.0005, .00015, .0001, .00004, .0002, .00005]]
    for mark in (0., .01):
        a = B.new_state()
        B.opening(a, A, 0)
        a.update(flat=False, bal=mark, op=mark, lots={"GC=F": [[mark, 0., 0]], "BTC-USD": [[0., 0., 0]]})
        legs = {"GC=F": B.part("metal", 0., .8, .8, dead=True), "BTC-USD": B.part("crypto", -.014, .25, .25)}
        r = B.row(-.014, [(0., -.014, -.014)], {}, dict(crypto=.25, metal=.8), shut=True, legs=legs)
        y, events = B.closing(a, A, 1, r)
        assert [e[0] for e in events] == ["day stop"] and NEAR(y * 1e5, -3172.5, 1e-7)
        cells = B.account_row(a, A, 1, y)
        assert cells[7] == mark * 1e5 and cells[-1].endswith(str(cells[7])), cells
        for gap, active in [(-.008, True), (-.024, False)]:
            from copy import deepcopy
            b = deepcopy(a)
            legs = {"GC=F": B.part("metal", gap, .8, .8), "BTC-USD": B.part("crypto", 0., .25, 0.)}
            B.closing(b, A, 2, B.row(gap, [(gap, gap, gap)], {"crypto": .25}, {"metal": .8}, legs=legs))
            assert b["act"] == active, b
    print("ok unavailable index, daily limit, mixed stop, surviving gold and subsequent jump")


def test_opening_dates():
    """Closed gains remain provisional while their replacement still has the same UTC opening date."""
    for loss, expected in [(0., 1), (-.002, 0)]:
        a = B.new_state()
        a.update(lots={"GC=F": [[.011, 0., 0]]})
        assert B.by_day(a, {"GC=F": dict(entry=0.)}, 1., .01, 3, 0) == 0
        assert a["good"] == 0 and a["tally"] == {"0": .011}
        a["lots"]["GC=F"][0][0] = loss
        a["lots"]["GC=F"].append([loss, 0., 1])
        B.sell(a, 1, "GC=F", 0., 0.)
        B.settle(a, .01, 3)
        assert a["good"] == expected and not a["tally"]
    a = dict(B.new_state(), lots={"GC=F": [[.0103, 0., 0]]})
    assert NEAR(B.by_day(a, {"GC=F": dict(entry=.0001)}, 1., .01, 3, 0), .0002, 1e-12)
    assert NEAR(a["tally"]["0"], .0102, 1e-12) and a["lots"]["GC=F"] == [[0., .0001, 0]]
    assert B.reached(a, {}, 1, 1, -.0002, .01) == 0
    # A sale already assigned to its date must not reduce a second date too.
    A = account(good_mode=1, good_eval=2, good_size=.01, min_days=5, lock_target=1)
    A["costs"] = [[.0004] * 6, [0.] * 6]
    a = B.new_state()
    B.opening(a, A, 0)
    a.update(bal=.0902, flat=False, lots={"GC=F": [[.0105, 0., 0]]})
    legs = {"GC=F": B.part("metal", 0., 1., 0.), "CL=F": B.part("energy", .06, 0., 1.)}
    r = B.row(.06, [(0., 0., .06)], {"metal": 1., "energy": 1.}, {"energy": 1.}, legs=legs)
    B.closing(a, A, 1, r)
    assert a["lock"] and a["good"] == 2, a
    print("ok pending opening dates, replacement costs and target with prior sales")


def test_charges():
    A = account(good_mode=2, good_days=5, good_size=.01, ask=1e9)
    A["costs"] = [[.0004] * 6, [0.] * 6]
    def funded():
        a = B.new_state()
        B.opening(a, A, 0)
        a.update(ph=1, good=4)
        return a
    def gas(old, new):
        turn = abs(old - new)
        fee = turn * .0004
        return B.row(0., [(0., 0., 0.)], {"energy": turn}, {"energy": abs(new)}, fee,
                     legs={"NG=F": B.part("energy", 0., old, new, fee)})
    for owns, reference in ((False, True), (True, False), (True, True)):
        a = funded()
        if owns:
            B.closing(a, A, 1, gas(0., 1.8465))
            assert NEAR(a["exit"]["NG=F"], .0014772, 1e-12)
            a.update(op=.011, lots={"NG=F": [[.011, 0., 1]]})
        y, _ = B.closing(a, A, 2, gas(1.8465 if reference else 0., 0.))
        assert NEAR(y, -.0014772 if owns else 0., 1e-12) and a["good"] == 4 and not a["lots"], a
    a = funded()
    a.update(flat=False, op=.013, lots={"NG=F": [[.013, .0015, 1]]})
    A["costs"][1][B.CLS.index("energy")] = .0002
    B.closing(a, A, 2, gas(1.8465, 1.8465))
    assert a["good"] == 4, a
    for x, rate in [("NG=F", .0004), ("SI=F", .00025), ("HG=F", .00025), ("6E=F", .00003), ("GC=F", 0.)]:
        cls = B.KIND[x]
        r = B.row(0., [(0., 0., 0.)], {cls: 1.}, {cls: 1.}, rate, legs={x: B.part(cls, 0., 0., 1., rate)})
        assert NEAR(B.lived(A, r, 1.)[3], .0004 + rate, 1e-12)
    # A price cap binds the firm. Liquidation costs enter the account and the shared ledger once.
    A = account(ask=1e9, size_funded=1.33)
    A.update(firm="Crypto Fund Trader", costs=[[.0006] * 6, [.0005] * 6])
    limits = B.CFG["limits"].get(A["firm"])
    try:
        B.CFG["limits"][A["firm"]] = [300000, 0, 0, 10000]
        a = funded(); firm = [0., 0., 0]
        r = B.row(.09, [(0., 0., .09)], {"crypto": 1.}, {"crypto": 1.}, legs={"BTC-USD": B.part("crypto", .09, 0., 1.)})
        y, _ = B.closing(a, A, 1, r, firm=firm)
        assert NEAR(y * 1e5, 9773.9, 1e-8) and NEAR(firm[1], y * 1e5, 1e-8) and a["bal"] == y
    finally:
        if limits is None:
            del B.CFG["limits"][A["firm"]]
        else:
            B.CFG["limits"][A["firm"]] = limits
    A = account(ask=.03)
    A["costs"] = [[.0004] * 6, [0.] * 6]
    a = funded(); firm = [0., 0., 0]
    r = B.row(.04, [(0., 0., .04)], {"crypto": 1.}, {"crypto": 1.}, legs={"BTC-USD": B.part("crypto", .04, 0., 1.)})
    y, _ = B.closing(a, A, 1, r, firm=firm)
    assert NEAR(y, .0392, 1e-12) and NEAR(firm[1], y * 1e5, 1e-8) and NEAR(a["asked"], .8 * y, 1e-12)
    print("ok all-in gas costs, missing trades, cap and payout liquidation")


def test_csv_join():
    d = B.START.isoformat()
    tape = [d, "1", "X", "0", "0", "0", "0", "", "", "", "", "0", "0"]
    btc = tape[:3] + ["BTC-USD"] + ["0"] * 9
    eth = tape[:3] + ["ETH-USD"] + ["0"] * 9
    assert len(read_days([tape], [btc, eth], B.START)[0]) == 1
    broken = [[], [btc], [btc, eth, eth], [btc, ["2000-01-01"] + eth[1:]], [btc, eth, eth[:3] + ["^NDX"] + eth[4:]],
              [btc, eth[:4] + ["nan"] + eth[5:]], [btc, eth[:4] + ["1"] + eth[5:]], [btc, eth[:-1] + ["2"]],
              [btc, eth[:8] + ["1"] + eth[9:]], [btc, eth[:11] + ["1", "0"]]]
    for bad in broken:
        try:
            read_days([tape], bad, B.START)
        except ValueError:
            continue
        raise AssertionError(bad)
    print("ok complete market join and rejected", len(broken), "corrupt ledgers")


def test_idle():
    """a trend that is held only while the index rule is flat. It is chosen at a settlement, hours before that day's US close, so it leaves one trading day
    after the index position starts and returns one after it ends, not earlier; weekends have Monday's position"""
    days = [x for x in (date(2026, 10, 1) + B.DAY * i for i in range(60)) if x.weekday() < 5]; L = object.__new__(B.Live); V = {x: ({days[10]: v}, {days[10]: .01}, [100.0] * len(days)) for x, v in zip(B.IDX, (5, 0))}
    L.K5 = B.c450.k5_positions(V, {x: dict.fromkeys(days) for x in B.IDX}, list(B.IDX)); L.W = {x: dict.fromkeys(days, 1.0) for x in B.FUT}; keep, B.IDLE = B.IDLE, ["idle|06_silver_trend"]
    try:
        for d in (days[5] + B.DAY * i for i in range(30)):                          # entry at the close of days[10], exit at the close seven trading days later
            q = L.trends(d); assert any(L.index(d).values()) == (days[10] < d <= days[17]) and any(q[B.IDLE[0]].values()) != (days[11] < d <= days[18]) and any(q["06_silver_trend"].values()), d
    finally:
        B.IDLE = keep
    print("ok idle rule: the trend is flat one settlement after the index position starts, and back one after it ends")


def test_places():
    """the firm's limits. Funded money for one account: the second one passes, waits without trading and starts three days after the first is lost.
    Evaluation money for one, or one in all: the second purchase waits for a free place and costs no try and no fee meanwhile."""
    A = [dict(account(), id=i) for i in (1, 2)]; keep = B.ACC, B.CFG["limits"], B.CFG.get("queue", []); B.ACC = A

    def play(limits, *days, queue=()):
        """[(events, result, stage in the evening) of both accounts] for each day; days: what the accounts earn, a loss at the first price"""
        A = B.ACC; B.CFG["limits"] = {"test": limits}; B.CFG["queue"] = list(queue); S = dict(acc={str(Q["id"]): B.new_state() for Q in A}); room = lambda Q, g: B.place(S, Q, g); out = []
        for t, r in enumerate(days):
            ev = [[e[0] for e in B.opening(S["acc"][str(Q["id"])], Q, t, room)] for Q in A]; [ev[Q["id"] - 1].append(e[0]) for Q, e in B.queue(S, t)]; out.append([]); use = B.in_use(S, A[0])
            for Q, v, e in zip(A, r, ev):
                a = S["acc"][str(Q["id"])]; e += [x[0] for x in B.closing(a, Q, t, B.row(v, [(min(v, 0.0), min(v, 0.0), max(v, 0.0))], {}, {"crypto": 1.0}, 0.0, 1.0), firm=use)[1]]; out[-1].append((e, round(a["bal"], 9), B.stage(a, Q, t + 1), a["tries"], a["fee"]))
        return out, S
    try:
        up, wait = ["purchase", "step passed"], "passed, waits for a funded place"
        q, S = play([1e5, 0, 0, 0], (.12, .12), *[(.01, .01)] * 3, (-.12, .01), *[(0.0, .01)] * 4); one, two = zip(*q)
        assert one[0][0] == up and two[0] == (up + ["waits for a funded place"], 0.0, wait, 1, .005) and one[4][0] == ["account lost"] and all(v == ([], 0.0, wait, 1, .005) for v in two[1:5]), two
        assert two[5] == (["funded place free"], 0.0, "funded", 1, .005) and [v[1] for v in two[6:]] == [0.0, 0.0, .01] and S["acc"]["2"]["waited"] == 4, two
        B.CFG["limits"] = {"test": [1e5, 0, 0, 0]}; a = dict(B.new_state(), act=True, ph=1, hold=True); assert B.signal_rows(a, A[1], 9, None, None, None) == [[wait, "", "flat", "", "", "", "", "", ""]]
        for limits, first in (([0, 1e5, 0, 0], 1), ([0, 0, 1e5, 0], 5)):                  # room again when the first one has passed; or only when it is lost
            q, _ = play(limits, (.12, .01), *[(.01, .01)] * 3, (-.12, .01), (0.0, .01)); two = [v[1] for v in q]; assert all(v == ([], 0.0, "waits for room at the firm", 0, 0.0) for v in two[:first]) and two[first] == (["purchase"], .01, "step 1 of 1", 1, .005), two
        # three accounts, funded money for one: account 1 has it, 3 passes on day 2, 2 on day 3, 1 is lost on day 5. By the list 2 is next; where the oldest is next (Atlas) it is 3
        B.ACC = [dict(account(), id=i) for i in (1, 2, 3)]; days = [(.12, .01, .01), (.01, .01, .12), (.01, .12, .01), (.01, .01, .01), (-.12, .01, .01)] + [(0.0, .01, .01)] * 5
        for q, order in (((), (2, 3)), (("test",), (3, 2))):
            o, S = play([1e5, 0, 0, 0], *days, queue=q); first, then = ([v[k - 1] for v in o] for k in order); assert first[5][0] == ["funded place free"] and all(v[2] == wait for v in then[5:]), (q, o[5]); assert [S["acc"][str(k)]["waited"] for k in (1, 2, 3)] == ([0, 2, 8] if not q else [0, 7, 3]), (q, [S["acc"][str(k)]["waited"] for k in (1, 2, 3)])
        big = [dict(account(), id=i, account=B_) for i, B_ in ((1, 2e5), (2, 1e5), (3, 2e5))]; B.ACC = big; o, S = play([3e5, 0, 0, 0], (.12, .01, .01), (.01, .01, .12), (.01, .12, .01), (.01, .01, .01), queue=("test",)); assert o[2][1][0][-1] == "waits for a funded place" and all(v[1][2] == wait for v in o[2:]), o      # 100,000 are free, but the older account needs 200,000: nobody jumps the queue
    finally:
        B.ACC, B.CFG["limits"], B.CFG["queue"] = keep
    print("ok places: an account that passed waits for funded money, a purchase waits for evaluation money; the oldest is next where the firm has a queue")


class Fake:
    """made-up but repeatable strategy days for the file tests. hole: a day whose data are missing"""
    hole = None; why = "made-up hole"
    def __init__(s, first, last, now): pass
    def positions(s, D):
        r = random.Random(str(D)); v = lambda: round(r.uniform(-.8, .8), 4); return dict(X={c: v() for c in B.COIN}, I={x: v() / 1e4 for x in B.IDX}, **{k: {x: v() for x in B.TREND[k.replace("idle|", "")]["legs"]} for k in (*B.TREND, *B.IDLE)}), {x: round(r.uniform(1, 9e4), 2) for x in B.NAME}
    def before(s, D):
        return s.positions(D - B.DAY)[0]
    def day(s, d, pos, old):
        if d == s.hole:
            return None
        T = {}
        for k, q in FX["days"].items():
            i = random.Random(f"{d}{k}").randrange(len(q["ret"])); f = fixture_day(k, i); w, b = (v / 1e4 for v in (f["hours"] or [(0.0, 0.0, 0.0)])[0][1:]); T[k] = B.row(f["ret"], [] if not f["hours"] or d.weekday() > 4 and k[0] == "0" else [(0, w / 3, b / 4), (b / 5, w, b / 2), (w / 2, w / 2, b), (b / 2, 0, f["ret"])], f["traded"], f["held"], f["fund"], f["kept"], "", f["shut"], f["opened"], {x: {**v, **{c: round(v[c], 8) for c in ("ret", "fund", "after")}, **{c: round(v[c], 7) for c in ("carried", "closed", "traded", "held")}, "dead": v["dead"] or not f["hours"] or d.weekday() > 4 and k[0] == "0"} for x, v in f["legs"].items()})
        return T, dict(pos, I=s.positions(d + B.DAY)[0]["I"])


def files(d):
    return {n: open(os.path.join(d, n)).read() for n in sorted(os.listdir(d))}


def quiet(d, t, feed=Fake):
    """one run 14:50 UTC on day t (0 = START); returns the error text of a failed run"""
    out, sys.stdout = sys.stdout, open(os.devnull, "w")
    try:
        B.run(d, feed, datetime.combine(B.START + B.DAY * t, datetime.min.time(), timezone.utc) + timedelta(hours=14, minutes=50)); return ""
    except SystemExit as e:
        return str(e)
    finally:
        sys.stdout.close(); sys.stdout = out


def test_replaced():
    """a log of a replaced list moves into a folder of its own; the log of the present list and unknown ones stay where they are."""
    for start, moved in ((next(iter(B.CFG["replaced"])), True), (str(B.START), False), ("2025-01-01", False)):
        with tempfile.TemporaryDirectory() as d:
            for f, x in (("state.json", json.dumps(dict(start=start, config="x"))), ("tape.csv", "a"), ("report.md", "b")):
                open(os.path.join(d, f), "w").write(x)
            to = B.set_aside(d); left = sorted(os.listdir(d)); assert (to is not None) == moved and left == (["replaced_" + start] if moved else ["report.md", "state.json", "tape.csv"]), (start, left)
            assert not moved or (sorted(os.listdir(to)) == ["report.md", "state.json", "tape.csv"] and B.set_aside(d) is None and open(os.path.join(to, "tape.csv")).read() == "a")
    print("ok a replaced list: old log kept in its own folder, new log starts empty")


def test_files():
    """daily, repeated, late, interrupted and resumed runs leave the same files; a hole is waited for, fails after three days and is caught up;
    a changed book.json is refused; the window ends after 360 days; every number follows from tape.csv."""
    root = tempfile.mkdtemp(prefix="c527f-"); D = lambda n: os.path.join(root, n); N = 75
    try:
        assert not quiet(D("late"), N); ref = files(D("late")); assert set(ref) == {f"{k}.csv" for k in B.HEAD} | {"state.json", "summary.md"}
        for t in range(-1, N + 1):
            assert not quiet(D("daily"), t); b = files(D("daily")) if t >= 0 else {}; assert not quiet(D("daily"), t); assert t < 0 or files(D("daily")) == b, "a repeated run changed a file"
        assert files(D("daily")) == ref, "daily and late runs differ"
        damaged = json.loads(ref["state.json"])
        next(iter(damaged["acc"].values()))["tally"]["0"] = .07
        state = os.path.join(D("daily"), "state.json")
        with open(state, "w") as sink:
            json.dump(damaged, sink)
        assert "saved account and position state" in quiet(D("daily"), N + 1)
        with open(state, "w") as sink:
            sink.write(ref["state.json"])
        assert not quiet(D("cut"), 30); keep = files(D("cut"))["state.json"]; assert not quiet(D("cut"), 33); open(os.path.join(D("cut"), "state.json"), "w").write(keep); assert not quiet(D("cut"), N); assert files(D("cut")) == ref, "an interrupted run left traces"
        Hole = type("Hole", (Fake,), dict(hole=B.START + B.DAY * 20)); assert not quiet(D("hole"), 21, Hole) and not quiet(D("hole"), 22, Hole); e = quiet(D("hole"), 23, Hole); assert "data missing" in e and str(Hole.hole) in e, e
        assert len(files(D("hole"))["tape.csv"].splitlines()) == 1 + 20 * len(FX["days"]); assert not quiet(D("hole"), N); assert files(D("hole")) == ref, "a hole that closes later must leave no trace"
        copy = lambda: json.load(open(os.path.join(B.HERE, "book.json"))); assert B.digest(copy()) == B.SHA
        for k in B.CFG:                                                             # nothing that decides a number or a verdict changes unseen
            c = copy(); c[k] = "changed"; assert (B.digest(c) == B.SHA) == (k == "amendments"), k
        c = copy(); c["sim_range"]["F"]["zero"][0][0] += 100000; sha, B.SHA = B.SHA, B.digest(c); assert B.SHA != sha; no = "without a dated amendment"      # a pass mark moved by $100,000
        assert no in quiet(D("cut"), N + 1); B.CFG["amendments"].append("test"); assert no in quiet(D("cut"), N + 1); B.CFG["amendments"][-1] = "2026-12-27 test"; assert not quiet(D("cut"), N + 1); B.CFG["amendments"].pop(); B.SHA = sha
        assert not quiet(D("late"), 500) and not quiet(D("late"), 501); q = files(D("late")); S = json.loads(q["state.json"]); assert S["next"] == B.HORIZON and all(len(v) == 12 for v in S["blocks"].values()) and q["books.csv"].count("\n") == 1 + B.HORIZON * len(B.BOOKS); recompute(D("late"), False)
        n = q["events.csv"].count("\n") - 1; assert all(f",{w}," in q["events.csv"] for w in ("purchase", "day stop", "account lost", "step passed", "payout request", "payout received", "reopened", "profit realised")), "the made-up year must reach every kind of event"
    finally:
        shutil.rmtree(root)
    print(f"ok files: {N} days daily = repeated = late = interrupted = with a hole; 3-day hole fails; changed book.json refused; {B.HORIZON} days with {n} events recomputed from tape.csv")


def strategy_markets(k):
    """The set is fixed even on days without a position or quote."""
    if k in B.CFG["parts"]:
        return set().union(*(strategy_markets(p) for p in B.CFG["parts"][k]))
    if k in ("X", "I"):
        return set(B.COIN if k == "X" else B.IDX)
    if k.removeprefix("idle|") not in B.TREND:
        raise ValueError("unknown tape strategy " + k)
    return set(B.TREND[k.removeprefix("idle|")]["legs"])


def read_days(tape, market_rows, expected_start):
    """Validate the full join before replay, including zero-size markets."""
    def finite(x):
        v = float(x)
        if not math.isfinite(v):
            raise ValueError("non-finite market or tape value")
        return v

    def pairs(cell):
        words = cell.split()
        fields = words[::2]
        if len(words) % 2 or len(fields) != len(set(fields)) or not set(fields) <= set(B.CLS):
            raise ValueError("invalid class totals in tape.csv")
        return dict(zip(fields, map(finite, words[1::2])))

    days, legs, universe = {}, {}, {}
    for r in market_rows:
        key = (int(r[1]) - 1, r[0], r[2])
        group = legs.setdefault(key, {})
        if r[3] in group or r[3] not in B.KIND:
            raise ValueError("duplicate or unknown market in legs.csv")
        if any(x not in ("0", "1") for x in r[11:]):
            raise ValueError("invalid flag in legs.csv")
        market, leg = B.leg_of(r)
        if not all(math.isfinite(float(x)) for x in r[4:11]) or min(leg[f] for f in ("carried", "closed", "traded", "held")) < 0:
            raise ValueError("invalid amount in legs.csv")
        if leg["late"] != (market in B.IDX) or (not leg["late"] and leg["after"] != 0):
            raise ValueError("inconsistent market clock in legs.csv")
        group[market] = leg
    first = expected_start
    for r in tape:
        t, observed, strategy = int(r[1]) - 1, date.fromisoformat(r[0]), r[2]
        if first is None:
            first = observed
        if t < 0 or observed != first + timedelta(days=t) or observed.isoformat() != r[0]:
            raise ValueError("wrong tape calendar at " + r[0])
        if strategy in days.get((t, r[0]), {}):
            raise ValueError("duplicate strategy on " + r[0] + ": " + strategy)
        if strategy not in universe:
            universe[strategy] = strategy_markets(strategy)
        group = legs.pop((t, r[0], strategy), {})
        if set(group) != universe[strategy]:
            raise ValueError("missing or unexpected market in legs.csv")
        if any(r[j] not in ("0", "1") for j in (4, 11, 12)):
            raise ValueError("invalid flag in tape.csv")
        hours = [tuple(map(finite, h.split("/"))) for h in r[9].split()]
        if any(len(h) != 3 for h in hours):
            raise ValueError("incomplete hour in tape.csv")
        current = dict(ret=finite(r[3]), active=int(r[4]), kept=finite(r[5]), fund=finite(r[6]), traded=pairs(r[7]), held=pairs(r[8]), hours=hours, shut=r[11] == "1", opened=r[12] == "1", legs=group)
        active = bool(hours and any(not v["dead"] and (v["traded"] or v["held"]) for v in group.values()))
        if active != current["active"] or not 0 <= current["kept"] <= 1:
            raise ValueError("invalid held fraction or trading status in tape.csv")
        for field in ("ret", "fund"):
            if not math.isclose(sum(q[field] for q in group.values()), current[field], rel_tol=0, abs_tol=1e-6):
                raise ValueError("aggregate disagrees with legs.csv")
        for field in ("held", "traded"):
            for cls in set(current[field]) | {q["cls"] for q in group.values()}:
                if not math.isclose(sum(q[field] for q in group.values() if q["cls"] == cls), current[field].get(cls, 0.), rel_tol=0, abs_tol=1e-6):
                    raise ValueError("class disagrees with legs.csv")
        days.setdefault((t, r[0]), {})[strategy] = current
    if legs:
        raise ValueError("legs.csv has days or strategies that tape.csv does not have")
    return days, first


def recompute(d, talk=True, minimum=1, expected_start=None):
    """run every account again on the strategy days in tape.csv, with the plan rules of book.json, and compare with accounts.csv, books.csv and
    events.csv. This is the day-21 check of the README."""
    cells = lambda r: [str(v) for v in r]; S = dict(acc={str(A["id"]): B.new_state() for A in B.ACC}, next=0, gross={}); acc, books, ev = [], [], []; room = lambda A, g: B.place(S, A, g)
    if not __debug__:
        raise RuntimeError("Run file verification without Python optimization")
    def rd(n):
        with open(os.path.join(d, n + ".csv"), newline="") as f:
            rows = list(csv.reader(f))
        schema = B.HEAD[n].split()
        if not rows or rows[0] != schema or any(len(r) != len(schema) for r in rows[1:]):
            raise ValueError(n + ".csv has a wrong or incomplete schema")
        return rows[1:]
    days, first = read_days(rd("tape"), rd("legs"), expected_start)
    required = {k for A in B.ACC for k in A["trade"]}
    if not minimum <= len(days) <= B.HORIZON:
        raise ValueError(f"expected {minimum} to {B.HORIZON} complete days, got {len(days)}")
    expected = set(next(iter(days.values())))
    if not required <= expected or any(set(rows) != expected for rows in days.values()):
        raise ValueError("missing strategy or changed tape universe")
    assert [t for t, _ in days] == list(range(len(days))), "tape.csv has a gap"
    with open(os.path.join(d, "state.json")) as checkpoint:
        saved = json.load(checkpoint)
    B.reconcile_snapshot(d, saved, len(days))
    for t in range(len(days) + (saved["opened"] == len(days))):
        iso, R = next(((i, q) for (n, i), q in days.items() if n == t), (None, None)); both = []
        for A in B.ACC:
            a = S["acc"][str(A["id"])]; both += [(0, A, a["tries"], e) for e in B.opening(a, A, t, room)]
        both += [(0, A, S["acc"][str(A["id"])]["tries"], e) for A, e in B.queue(S, t)]
        for k, v in (R or {}).items():
            S["gross"][k] = B.margin(v, S["gross"].get(k), date.fromisoformat(iso))
        use = {}
        for A in B.ACC if R else []:
            use.setdefault((A["books"][0], A["firm"]), B.in_use(S, A))
        for A in B.ACC if R else []:
            a = S["acc"][str(A["id"])]; y, q = B.closing(a, A, t, R[B.playing(a, A)], firm=use[A["books"][0], A["firm"]]); both += [(1, A, a["tries"], e) for e in q]; acc.append(cells([iso, t + 1] + B.account_row(a, A, t, y)))
        ev += [[str(first + timedelta(days=t)), "24:00" if close else "00:00", str(t + 1), str(A["id"]), A["slot"], A["strategy"], str(attempt), w, "" if v is None else str(B.money(v * A["account"])), n] for close, A, attempt, (w, v, n) in both]; books += [cells(B.book_row(iso, t + 1, b, S)) for b in B.BOOKS] if R else []
    for n, x, y in (("accounts", acc, rd("accounts")), ("books", books, rd("books")), ("events", ev, rd("events"))):
        assert len(x) == len(y), (n, len(x), len(y)); bad = next(((p, q) for p, q in zip(x, y) if p != q), None); assert not bad, (n, bad)
    if S["acc"] != saved["acc"]:
        raise ValueError("replayed account inventory does not match saved state")
    if talk:
        print(f"ok {d}: {len(days)} days, {len(acc)} account rows, {len(books)} book rows and {len(ev)} events equal a new calculation from tape.csv")


def test_live():
    """two complete replays from 2026-10-01 with public data give the same files, a third run on the first folder changes nothing, and the
    accounts follow from tape.csv."""
    root = os.environ.get("C527F_KEEP") or tempfile.mkdtemp(prefix="c527f-live-"); env = dict(os.environ, C527F_START="2026-10-01", PYTHONDONTWRITEBYTECODE="1"); got = []
    for n in ("one", "two", "one"):
        d = os.path.join(root, n); r = subprocess.run([sys.executable, os.path.join(HERE, "book_logger.py"), d], env=env, capture_output=True, text=True); assert r.returncode == 0, r.stderr[-600:]; got.append(files(d)); print(f"replay {n}:", *r.stdout.splitlines()[-4:], sep="\n  ", flush=True)
    assert got[0] == got[1], [k for k in got[0] if got[0][k] != got[1][k]]; assert got[0] == got[2], "a repeated run changed a file"
    recompute(os.path.join(root, "one")); print("ok live: two replays and a repeated run gave the same files")


if __name__ == "__main__":
    if "--files" in sys.argv:
        recompute(sys.argv[sys.argv.index("--files") + 1], minimum=21, expected_start=B.START)
    else:
        test_hours(); test_payout_rules(); test_good_days(); test_mixed(); test_markets(); test_partial_prices(); test_opening_dates(); test_charges(); test_csv_join(); test_idle(); test_places(); test_replaced(); test_engine_all(); test_files()
        if "--live" in sys.argv:
            test_live()
