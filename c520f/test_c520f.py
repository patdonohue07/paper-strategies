"""C520F tests, plain asserts, standard library only.
python3 c520f/test_c520f.py          offline: account step and buying rule against the research kit's results (fixture.json), files, missed days, gaps
python3 c520f/test_c520f.py --live   also replays the last 60 days with live public data into a temporary folder"""
import csv, json, os, shutil, subprocess, sys, tempfile
from datetime import date, datetime, timedelta, timezone
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); os.environ.pop("C520F_START", None)
import book_logger as B
FX = json.load(open(os.path.join(HERE, "fixture.json"))); NBLK = B.HORIZON // B.BLK
ROWS = {j: [({k: W[k][i] for k in ("E", "Lo", "Fa", "idea", "open", "reset")}, {e: ((W[e]["E"][i], bool(W[e]["A"][i]), W[e]["Lo"][i], "", W[e]["off"][i], W[e]["Fa"][i]), None) for e in B.CFG["streams"]}) for i in range(len(W["E"]))] for j, W in FX["days"].items()}
PATHS = {j: [[s + i for s, n in p for i in range(n)] for p in P] for j, P in FX["paths"].items()}
ERR = lambda x, y: abs(x - y) < .05                                                # the kit adds payouts in single precision


def test_accounts():
    """payouts by 15-day block, total payouts and end day of every plan equal the research kit on 20 random paths."""
    n = paid = ended = 0
    for name in B.PLANS:
        p = B.PLANS[name]; e = B.entry(p); assert sum(len(r["end"]) for r in FX["accounts"][name].values()) == 20
        for j, r in FX["accounts"][name].items():
            for i, path in enumerate(PATHS[j]):
                assert len(path) == B.HORIZON; a = B.c450.new_account(e); blocks = [0.0] * NBLK; end = B.HORIZON
                for t, ix in enumerate(path):
                    c0 = a["cash"]; B.c450.step(a, e, *B.plan_streams(p, *ROWS[j][ix]), t=t, rules_on=True); blocks[t // B.BLK] += a["cash"] - c0
                    if a["restart"]:
                        end = t; break
                assert end == r["end"][i], (name, j, i, end, r["end"][i])
                assert ERR(sum(blocks), r["paid"][i]) and all(ERR(x, r["blocks"][i].get(str(b), 0.0)) for b, x in enumerate(blocks)), (name, j, i, sum(blocks), r["paid"][i])
                n += 1; paid += sum(blocks) > 0; ended += end < B.HORIZON
    print(f"ok accounts: {len(B.PLANS)} plans, {n} paths, {paid} with payouts, {ended} ended early, all equal the kit")


def test_books():
    """cash after every purchase date, final cash, purchases and fees equal simulate() of the kit, also for a longer list that hits floor and firm limits."""
    n = 0
    for c in FX["books"]:
        for j, r in c["res"].items():
            for i, path in enumerate(PATHS[j]):
                bk = B.new_book(c)
                for t, ix in enumerate(path):
                    B.open_day(bk, c, t); B.close_day(bk, c, t, None, *ROWS[j][ix])
                B.open_day(bk, c, B.HORIZON); w = (c["budget"], j, i)
                assert len(bk["path"]) == NBLK + 1 and all(ERR(x, y) for x, y in zip(bk["path"], r["path"][i])), (w, bk["path"], r["path"][i])
                assert ERR(bk["cash"], r["final"][i]) and bk["buys"] == r["buys"][i] and ERR(bk["fees"], r["spent"][i]), (w, bk["cash"], r["final"][i], bk["buys"], r["buys"][i]); n += 1
    print(f"ok buying rule: {n} book paths equal simulate()")


def test_daily_room():
    """open profit at the reset adds no room to a daily limit, open losses take room away (C450F's raw offset can be positive)."""
    n = 0
    for name, p in B.PLANS.items():
        s = p["source"]
        for off in (5000.0, -400.0):
            U = dict(E=0.0, Lo=-1.0, Fa=0.0, idea=0.0, open=off, reset=off); X = {e: ((0.0, True, -1.0, "", off, 0.0), None) for e in B.CFG["streams"]}; k = s["scale"] if s["kind"] == "c450f" else s["swing"] / 1000.0 if s.get("offset") else None
            for S in B.plan_streams(p, U, X):
                assert S is None or S[4] == (None if k is None else min(off, 0.0) * k), (name, off, S); n += S is not None
    print(f"ok daily room: {n} streams")


class Fake:
    """offline feed: fixture path 0 of the last window from the start date on; data end before `gap`."""
    gap = None; j = max(PATHS)

    def __init__(s, first, last, today):
        assert last < today; s.why, s.rows, d = "", {}, first
        while d <= last and not (Fake.gap and d >= Fake.gap):
            s.rows[d] = ROWS[Fake.j][PATHS[Fake.j][0][(d - B.START).days]]; d += timedelta(days=1)

    def positions(s, D):
        t = (D - B.START).days; o = dict(side=1.0, n=40000.0, entry=100.0, entry_date="2026-12-01", stop=97.5, target=105.0, left=3)
        return dict(coin={"BTC-USD": 10.0 - t % 21, "ETH-USD": -5.0 + t % 11}, idx={x: o if t % 4 else None for x in B.c450.US4}, px={x: 101.0 for x in B.c450.US4 + B.base.CRY})


def files(d):
    return {f: open(os.path.join(d, f), "rb").read() for f in sorted(os.listdir(d))}


def rows(d, name):
    return list(csv.DictReader(open(os.path.join(d, name + ".csv"), newline="")))


def quiet(f, *a):
    out, sys.stdout = sys.stdout, open(os.devnull, "w")
    try:
        return f(*a)
    finally:
        sys.stdout.close(); sys.stdout = out


def test_files():
    """same files when run daily, late, twice or after an interrupted run; a data gap stops the job with an error and is caught up later."""
    top = tempfile.mkdtemp(); D = lambda t: B.START + timedelta(days=t); a, b, c, e = (os.path.join(top, x) for x in "abce")
    try:
        quiet(B.run, a, Fake, D(-1)); assert not files(a)
        for t in range(48):
            quiet(B.run, a, Fake, D(t))
        assert {r["event"] for r in rows(a, "events")} >= {"buy"} and rows(a, "signals")[-1]["date"] == str(D(47)) and rows(a, "books")[-1]["date"] == str(D(46))
        quiet(B.run, b, Fake, D(47)); assert files(a) == files(b), "one late run differs from daily runs"
        quiet(B.run, b, Fake, D(47)); assert files(a) == files(b), "a second run changed the files"
        old = open(os.path.join(a, "state.json")).read(); quiet(B.run, a, Fake, D(60)); new = files(a); open(os.path.join(a, "state.json"), "w").write(old); quiet(B.run, a, Fake, D(60)); assert files(a) == new, "an interrupted run left duplicates"
        Fake.gap = D(10); quiet(B.run, c, Fake, D(12)); part = files(c)
        try:
            quiet(B.run, c, Fake, D(13)); raise AssertionError("a three-day gap did not fail")
        except SystemExit as x:
            assert "data missing" in str(x) and str(D(10)) in str(x), x
        assert files(c) == part; Fake.gap = None; quiet(B.run, c, Fake, D(60)); assert files(c) == new, "catching up after a gap differs"
        quiet(B.run, e, Fake, D(B.HORIZON + 5)); done = files(e); quiet(B.run, e, Fake, D(B.HORIZON + 9)); assert files(e) == done
        for k in FX["books"][:len(B.BOOKS)]:
            r = [x for x in rows(e, "books") if x["budget"] == str(k["budget"])]; assert len(r) == B.HORIZON + 1 and r[-1]["note"].startswith("final") and ERR(float(r[-1]["cash"]), k["res"][Fake.j]["final"][0])
        s = json.load(open(os.path.join(e, "state.json"))); s["config"] = "x"; json.dump(s, open(os.path.join(e, "state.json"), "w"))
        try:
            quiet(B.run, e, Fake, D(B.HORIZON + 9)); raise AssertionError("a changed book.json was accepted")
        except SystemExit as x:
            assert "amendment" in str(x)
    finally:
        Fake.gap = None; shutil.rmtree(top)
    print("ok files: daily = late = repeated = interrupted runs, gap fails loudly, full 360 days end at the kit's final cash")


def test_live(days=60):
    today = datetime.now(timezone.utc).date(); st = today - timedelta(days=days); d = os.environ.get("C520F_KEEP") or tempfile.mkdtemp(); env = dict(os.environ, C520F_START=str(st)); cmd = [sys.executable, os.path.join(HERE, "book_logger.py"), d]
    x = subprocess.run(cmd, env=env, capture_output=True, text=True); assert x.returncode == 0, x.stdout[-1500:] + x.stderr[-1500:]
    one = files(d); y = subprocess.run(cmd, env=env, capture_output=True, text=True); assert y.returncode == 0 and files(d) == one, "second live run changed the files\n" + y.stdout[-500:]
    ds = [r["date"] for r in rows(d, "streams")]; assert len(ds) >= days - 2 and ds == [str(st + timedelta(days=i)) for i in range(len(ds))], (len(ds), ds[:1], ds[-1:])
    bk = rows(d, "books"); assert len(bk) == len(B.BOOKS) * len(ds); sg = {r["date"] for r in rows(d, "signals")}; assert set(ds) <= sg
    for b in B.BOOKS:
        r = [z for z in bk if z["budget"] == str(b["budget"])][-1]; assert ERR(float(r["cash"]), b["budget"] + float(r["payouts_received"]) - float(r["fees_paid"]))
    print(x.stdout.strip()[-900:]); print(f"ok live replay: {len(ds)} days {ds[0]} to {ds[-1]}, {len(bk)} book rows, {len(rows(d, 'signals'))} signal rows, second run identical, folder {d}")


if __name__ == "__main__":
    test_accounts(); test_books(); test_daily_room(); test_files()
    if "--live" in sys.argv:
        test_live()
