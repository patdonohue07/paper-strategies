"""C527F tests, plain asserts, standard library only.
python3 c527f/test_c527f.py               offline: account engine against the simulator (fixture.json), hourly stops, files, missed days, gaps
python3 c527f/test_c527f.py --live        also replays from 2026-10-01 with live public data, twice, into a temporary folder (C527F_KEEP=DIR keeps it)
python3 c527f/test_c527f.py --files DIR   recomputes every account and book of a state folder from its tape.csv (the day-21 check)"""
import csv, json, os, random, shutil, subprocess, sys, tempfile
from datetime import date, datetime, timedelta, timezone
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); os.environ.pop("C527F_START", None)
import book_logger as B
FX = json.load(open(os.path.join(HERE, "fixture.json"))); NEAR = lambda x, y, e=.02: abs(x - y) < e


def fixture_day(k, i, jump=0.0):
    """day i of strategy k as the simulator has it: one long hour. jump: loss at the first price of the day, per unit of size"""
    q = FX["days"][k]; return dict(ret=q["ret"][i], hours=[(-jump * 1e4, q["low"][i] * 1e4, q["high"][i] * 1e4)], fund=q["fund"][i], kept=q["kept"][i], active=bool(q["active"][i]), traded={c: v[i] for c, v in q["traded"].items()}, held={c: v[i] for c, v in q["held"].items()}, note="")


def test_engine():
    """every account type of the books on 200 random years: money, purchases, lost accounts, passes and forced reopenings equal acct3.c, without
    and with price jumps, evaluation and funded stage."""
    rnd = random.Random(FX["seed"]); D = len(next(iter(FX["days"].values()))["ret"]); paths = [[int(rnd.random() * D) for _ in range(B.HORIZON)] for _ in range(len(FX["accounts"][0]["plain"]["net"]))]; ACC = {A["id"]: A for A in B.ACC}; n = lost = funded = paid = 0; types = set()
    assert {json.dumps([A[k] for k in ("slot", "strategy", "size", "ask", "tries")]) for A in B.ACC} == {json.dumps([ACC[q["id"]][k] for k in ("slot", "strategy", "size", "ask", "tries")]) for q in FX["accounts"]}, "fixture.json does not fit book.json: run freeze.py"
    for q in FX["accounts"]:
        A = ACC[q["id"]]; k = A["strategy"]; types.add(A["slot"]); plain = [fixture_day(k, i) for i in range(D)]
        for name in ("plain", "jumps"):
            E = [plain] * 2 if name == "plain" else [[fixture_day(k, i, v) for i, v in enumerate(q[j])] for j in ("jump_eval", "jump_funded")]; tot = [0] * 4
            for ix, net in zip(paths, q[name]["net"]):
                a = B.new_state()
                for t, i in enumerate(ix):
                    B.opening(a, A, t); B.closing(a, A, t, E[a["ph"] >= A["p"]["steps"]][i])
                got = (a["paid"] - a["fee"]) * A["account"]; assert NEAR(got, net), (A["id"], A["slot"], k, name, got, net); n += 1; paid += a["paid"] > 0
                tot = [x + y for x, y in zip(tot, (a["tries"], a["breaches"], a["funded"], a["extra"]))]
            assert tot == [q[name][v] for v in ("tries", "lost", "funded", "extra")], (A["slot"], k, name, tot, q[name]); lost += tot[1]; funded += tot[2]
    print(f"ok engine: {len(FX['accounts'])} accounts ({len(types)} account types), {n} years, {funded} funded, {paid} with payouts, {lost} accounts lost, all equal acct3.c to the cent")


def account(**rules):
    """a made-up account for the small rule tests: $100,000, one step to +10%, 10% loss limit, 5% daily limit, stop at 60% of it, no costs"""
    r = dict(fee=.005, steps=1, target1=.1, loss_eval=.1, loss_funded=.1, lock_eval=9, lock_funded=9, daily_limit=.05, split=.8, ask=.03, cap=1e9, tries=2, size_eval=1, size_funded=1, cost_multiple=1, stop_share=.6, breach_wait=30, max_payouts=1e9, last_day=225, total_cap=1e9, take=1, limit_from=1); r.update(rules)
    return dict(id=1, slot="test", strategy="X", account=1e5, books=["P"], costs=[[0.0] * 6] * 2, leverage={}, daycap=0, p={**dict.fromkeys(B.CFG["rule_names"], 0.0), **r})


def live_day(A, *days, **start):
    """state and events after these days, each (return, hours in basis points)"""
    a = B.new_state(); ev = []
    for t, (ret, hours) in enumerate(days):
        ev += B.opening(a, A, t)
        if t == 0:
            a.update(start)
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


class Fake:
    """made-up but repeatable strategy days for the file tests. hole: a day whose data are missing"""
    hole = None; why = "made-up hole"
    def __init__(s, first, last, now): pass
    def positions(s, D):
        r = random.Random(str(D)); v = lambda: round(r.uniform(-.8, .8), 4); return dict(X={c: v() for c in B.COIN}, I={x: v() / 1e4 for x in B.IDX}, **{k: {x: v() for x in q["legs"]} for k, q in B.TREND.items()}), {x: round(r.uniform(1, 9e4), 2) for x in B.NAME}
    def before(s, D):
        return s.positions(D - B.DAY)[0]
    def day(s, d, pos, old):
        if d == s.hole:
            return None
        T = {}
        for k, q in FX["days"].items():
            i = random.Random(f"{d}{k}").randrange(len(q["ret"])); f = fixture_day(k, i); w, b = (v / 1e4 for v in f["hours"][0][1:]); T[k] = B.row(f["ret"], [] if d.weekday() > 4 and k[0] == "0" else [(0, w / 3, b / 4), (b / 5, w, b / 2), (w / 2, w / 2, b), (b / 2, 0, f["ret"])], f["traded"], f["held"], f["fund"], f["kept"])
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


def test_files():
    """daily, repeated, late, interrupted and resumed runs leave the same files; a hole is waited for, fails after three days and is caught up;
    a changed book.json is refused; the window ends after 360 days; every number follows from tape.csv."""
    root = tempfile.mkdtemp(prefix="c527f-"); D = lambda n: os.path.join(root, n); N = 75
    try:
        assert not quiet(D("late"), N); ref = files(D("late")); assert set(ref) == {f"{k}.csv" for k in B.HEAD} | {"state.json", "summary.md"}
        for t in range(-1, N + 1):
            assert not quiet(D("daily"), t); b = files(D("daily")) if t >= 0 else {}; assert not quiet(D("daily"), t); assert t < 0 or files(D("daily")) == b, "a repeated run changed a file"
        assert files(D("daily")) == ref, "daily and late runs differ"
        assert not quiet(D("cut"), 30); keep = files(D("cut"))["state.json"]; assert not quiet(D("cut"), 33); open(os.path.join(D("cut"), "state.json"), "w").write(keep); assert not quiet(D("cut"), N); assert files(D("cut")) == ref, "an interrupted run left traces"
        Hole = type("Hole", (Fake,), dict(hole=B.START + B.DAY * 20)); assert not quiet(D("hole"), 21, Hole) and not quiet(D("hole"), 22, Hole); e = quiet(D("hole"), 23, Hole); assert "data missing" in e and str(Hole.hole) in e, e
        assert len(files(D("hole"))["tape.csv"].splitlines()) == 1 + 20 * len(FX["days"]); assert not quiet(D("hole"), N); assert files(D("hole")) == ref, "a hole that closes later must leave no trace"
        sha, B.SHA = B.SHA, "other"; assert "without a dated amendment" in quiet(D("cut"), N + 1); B.CFG["amendments"].append("test"); assert not quiet(D("cut"), N + 1); B.CFG["amendments"].pop(); B.SHA = sha
        assert not quiet(D("late"), 500) and not quiet(D("late"), 501); q = files(D("late")); S = json.loads(q["state.json"]); assert S["next"] == B.HORIZON and all(len(v) == 12 for v in S["blocks"].values()) and q["books.csv"].count("\n") == 1 + B.HORIZON * len(B.BOOKS); recompute(D("late"), False)
        n = q["events.csv"].count("\n") - 1; assert all(f",{w}," in q["events.csv"] for w in ("purchase", "day stop", "account lost", "step passed", "payout request", "payout received", "reopened", "profit realised")), "the made-up year must reach every kind of event"
    finally:
        shutil.rmtree(root)
    print(f"ok files: {N} days daily = repeated = late = interrupted = with a hole; 3-day hole fails; changed book.json refused; {B.HORIZON} days with {n} events recomputed from tape.csv")


def recompute(d, talk=True):
    """run every account again on the strategy days in tape.csv, with the plan rules of book.json, and compare with accounts.csv, books.csv and
    events.csv. This is the day-21 check of the README."""
    rd = lambda n: list(csv.reader(open(os.path.join(d, n + ".csv"), newline="")))[1:]; cells = lambda r: [str(v) for v in r]; pairs = lambda s: dict(zip(s.split()[::2], map(float, s.split()[1::2]))); days = {}; S = dict(acc={str(A["id"]): B.new_state() for A in B.ACC}, next=0); acc, books, ev = [], [], []
    for r in rd("tape"):
        days.setdefault((int(r[1]) - 1, r[0]), {})[r[2]] = dict(ret=float(r[3]), active=int(r[4]), kept=float(r[5]), fund=float(r[6]), traded=pairs(r[7]), held=pairs(r[8]), hours=[tuple(map(float, h.split("/"))) for h in r[9].split()])
    assert [t for t, _ in days] == list(range(len(days))), "tape.csv has a gap"; last = max(int(r[2]) for r in rd("events")) if rd("events") else 0
    for t in range(len(days) + (last > len(days))):
        iso, R = next(((i, q) for (n, i), q in days.items() if n == t), (None, None)); both = []
        for A in B.ACC:
            a = S["acc"][str(A["id"])]; both += [(0, A, a["tries"], e) for e in B.opening(a, A, t)]
        for A in B.ACC if R else []:
            a = S["acc"][str(A["id"])]; y, q = B.closing(a, A, t, R[A["strategy"]]); both += [(1, A, a["tries"], e) for e in q]; acc.append(cells([iso, t + 1] + B.account_row(a, A, t, y)))
        ev += [[str(t + 1), str(A["id"]), w, "" if v is None else str(B.money(v * A["account"])), n] for _, A, _, (w, v, n) in both]; books += [cells(B.book_row(iso, t + 1, b, S)) for b in B.BOOKS] if R else []
    for n, x, y in (("accounts", acc, rd("accounts")), ("books", books, rd("books")), ("events", ev, [[r[2], r[3], r[7], r[8], r[9]] for r in rd("events")])):
        assert len(x) == len(y), (n, len(x), len(y)); bad = next(((p, q) for p, q in zip(x, y) if p != q), None); assert not bad, (n, bad)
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
        recompute(sys.argv[sys.argv.index("--files") + 1])
    else:
        test_engine(); test_hours(); test_files()
        if "--live" in sys.argv:
            test_live()
