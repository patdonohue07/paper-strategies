"""Developer tool, not part of the daily job. Reads the account lists and the simulator of research C527 and writes book.json, fixture.json and the
tables of README.md. Run it again after any change in the lab (before the log starts; afterwards only with a dated amendment), then run the test.
Usage: PYTHON_WITH_NUMPY c527f/freeze.py RESEARCH_DIR [BOOKS.json]
BOOKS.json: {"books": {"P": [[account type, strategy, size, ask level, tries], ...], "P2": ..., "P3": ...}} or a file with keys "P: ...".
Default: reports/c527/final_books.json, else reports/c527/books_train.json."""
import csv, ctypes as ct, hashlib, json, os, random, sys
from datetime import date, timedelta
HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.abspath(sys.argv[1]); R = LAB + "/reports/c527/"; sys.dont_write_bytecode = True; sys.path[:0] = [LAB + "/code/c527", LAB + "/.pylibs"]
if os.path.getmtime(LAB + "/code/c527/acct3.c") > os.path.getmtime(LAB + "/code/c527/acct3.dylib"):
    sys.exit("acct3.c is newer than its compiled copy: let the lab compile it first")
import numpy as np, core, slots

RULES = ("fee steps target1 target2 target3 loss_eval loss_funded type_eval lock_eval daily_limit split first_wait cycle_wait min_days ask cap refund_at floor_to_start keep tries size_eval size_funded cost_multiple refusal stop_share cons_eval cons_funded "
         "good_days good_size start_day activation monthly breach_wait max_payouts type_funded lock_funded last_day total_cap take daycap_funded min_new payout_steps limit_from reopen_eval stop_open_loss firm_open_loss strikes good_mode good_eval good_first "
         "cap_first forfeit late ruin_jump stop_share_funded reopen_funded strike_split").split()                     # the 57 numbers of acct3.c, in order
TEXT = {"X": "coins: BTC and ETH trend", "I": "US index swing: S&P 500 and Nasdaq 100", "XI": "coins and US index swing together", "06_oil_trend": "crude oil trend", "06_gas_trend": "natural gas trend", "06_gold_trend": "gold trend", "06_silver_trend": "silver trend", "06_copper_trend": "copper trend",
        "06_fx_trend_fair": "currency trend: euro, pound, yen, Australian dollar", "06_commod_trend_fair": "commodity basket trend"}
E = json.load(open(R + "teams/06/evidence.json")); K = {k: v["k"] for k, v in E.items() if k[0] != "_"}
path = sys.argv[2] if len(sys.argv) > 2 else R + "final_books.json" if os.path.exists(R + "final_books.json") else R + "books_train.json"
B = json.load(open(path)); sha = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest(); moved = [f for f in ("code/c527/acct3.c", "code/c527/slots.py", "code/c527/core.py") if B.get("sha256", {}).get(f, sha(f"{LAB}/{f}")) != sha(f"{LAB}/{f}")]
if moved:
    print("WARNING: changed in the lab since the account list was frozen:", moved)
B = {b: next(v for k, v in B.get("books", B).items() if k == b or k.startswith(b + ":")) for b in ("P", "P2", "P3")}
fred = lambda k: [q for q in csv.reader(open(f"{LAB}/raw/fred/{k}.csv")) if q[0][:2] == "20" and q[0] >= "2021-12-01" and q[1] not in ("", ".")]


def usd():
    m = {}
    for d, v in fred("DTB3"):
        m.setdefault(d[:7], []).append(float(v))
    return [round(sum(v) / len(v), 4) for _, v in sorted(m.items())]


# ---------------------------------------------------------------- strategies, as in lib6.py (teams/06), maxbook.py (c526) and core.py
fut = lambda name, unit, cls, settle, extra, roll=None, open_share=1.0: dict(name=name, unit=unit, cls=cls, settle=settle, extra=extra, roll=roll, open_share=open_share)
one = lambda n, *x: dict(k=K[n], legs={q: 1.0 / len(x) for q in x}); five = {"GC=F": "gold_trend", "SI=F": "silver_trend", "HG=F": "copper_trend", "CL=F": "oil_trend", "NG=F": "gas_trend"}
old = os.path.join(HERE, "book.json"); old = json.load(open(old)) if os.path.exists(old) else {}; start = old.get("start", "2026-12-26")      # an edited start date and the amendments are kept
CFG = dict(start=start, horizon_days=360, payout_days=10, main_book="P", history_from="2021-12-01", hours_tolerance=0.004, borrowed={}, classes=core.CLS, slip=[5e-4, 2e-4, 2e-4, 1e-4, 4e-4, 1e-4], coin=dict(scale=0.01246875, cap=1.4), index=dict(night_long=1.5e-4),
           class_cap=dict(metal=2.0, fx=6.0, energy=1.5), parts={"XI": ["X", "I"]}, rule_names=RULES,
           futures={"CL=F": fut("crude oil", "barrels", "energy", 14, 0.0, "CL"), "BZ=F": fut("Brent oil", "barrels", "energy", 14, 0.0), "NG=F": fut("natural gas", "million BTU", "energy", 14, 4e-4, "NG"), "GC=F": fut("gold", "ounces", "metal", 13, 0.0),
                    "SI=F": fut("silver", "ounces", "metal", 13, 2.5e-4, None, 0.4), "HG=F": fut("copper", "pounds", "metal", 13, 2.5e-4, None, 0.4), **{f"{x}=F": fut(n, u, "fx", 15, 3e-5, "FX") for x, n, u in (("6E", "euro", "EUR"), ("6B", "British pound", "GBP"), ("6J", "Japanese yen", "JPY"), ("6A", "Australian dollar", "AUD"))}},
           trends={"06_oil_trend": one("oil_trend", "CL=F"), "06_gas_trend": one("gas_trend", "NG=F"), "06_gold_trend": one("gold_trend", "GC=F"), "06_silver_trend": one("silver_trend", "SI=F"), "06_copper_trend": one("copper_trend", "HG=F"), "06_fx_trend_fair": one("fx_trend", "6E=F", "6B=F", "6J=F", "6A=F")},
           rates={"from": [2021, 12], "USD": usd(), **{f"{x}=F": [round(float(v), 4) for _, v in fred(f"IR3TIB01{c}M156N")] for x, c in (("6E", "EZ"), ("6B", "GB"), ("6J", "JP"), ("6A", "AU"))}})
if any(r[1] == "06_commod_trend_fair" for v in B.values() for r in v):
    CFG["trends"]["06_commod_trend_fair"] = dict(k=K["commod_trend"], legs={x: K[n] / 5 for x, n in five.items()})
CFG["borrowed"] = {f: sha(os.path.join(HERE, "..", f))[:16] for f in ("c450f/book_logger.py", "c348f/book_logger.py")}

# ---------------------------------------------------------------- accounts: the n-th copy of a row belongs to every book that holds n copies of it
rows = []
for v in B.values():
    for r in v:
        if v.count(r) > rows.count(r):
            rows += [r] * (v.count(r) - rows.count(r))
bad = sorted({r[1] for r in rows} - set(TEXT)); known = {"firm", "B", "fee", "t", "loss", "loss_funded", "kind", "kind_funded", "lock", "lock_funded", "daily", "split", "first", "cycle", "mind", "cap", "refund", "floor0", "keep", "cons_eval", "cons_funded", "good_days", "good_size", "activation", "monthly", "wait", "max_payouts", "total_cap", "venue", "lev",
                                                          "daycap", "daycap_funded", "take", "min_new", "steps", "funded_x", "olg", "olh", "strikes", "strike_split", "qmode", "good_eval", "good_first", "cap_n", "forfeit", "ruin"}
if bad:
    sys.exit(f"the log has no strategy days for {bad}")
if any(set(slots.BY[r[0]]["plan"]) - known for r in rows):
    sys.exit(f"plan rules the log does not know: { {k for r in rows for k in slots.BY[r[0]]['plan']} - known}")
real = slots._lib3; seen = {}


class Spy:
    """hands every call on to the simulator's engine and keeps the rule numbers and both tapes it was called with"""
    def sim3(s, n, ix, T, a, die, lag, den, P, o, m, T2, a2):
        arr = lambda p, *k: np.ctypeslib.as_array(ct.cast(p, ct.POINTER(ct.c_double)), k).copy(); seen.update(P=arr(P, len(RULES)), T=arr(T, core.ND, 10), T2=arr(T2, core.ND, 10)); real.sim3(n, ix, T, a, die, lag, den, P, o, m, T2, a2)


slots._lib3 = Spy(); G = slots.prepare(core.paths("train")); sleeve = {k: core.sleeve(k) for k in sorted({r[1] for r in rows})}; RUN = {}; ACC = []
for r in sorted({json.dumps(r) for r in rows}):
    a, k, z, ask, tries = json.loads(r); RUN[r] = {c: slots.run(slots.BY[a], sleeve[k], G, c, z, ask, tries, months=True) for c in ("base", "zero")}; RUN[r]["P"] = seen["P"]
for i, r in enumerate(rows):
    a, k, z, ask, tries = r; sl = slots.BY[a]; p = sl["plan"]; q = RUN[json.dumps(r)]; n = rows[:i + 1].count(r); lev = {c: float(v) for c, v in (p.get("lev") or {}).items()}
    ACC.append(dict(id=i + 1, slot=a, firm=sl["firm"], strategy=k, size=z, ask=ask, tries=tries, books=[b for b, v in B.items() if v.count(r) >= n], account=p["B"], list_price=p["fee"], sale_price=sl["sale"], haircut={c: round(float(q[c]["factor"]), 4) for c in ("base", "zero")},
                    costs=[[float(x) for x in v] for v in p["venue"]], leverage=lev, daycap=p.get("daycap", 0), rules={x: float(v) for x, v in zip(RULES, q["P"]) if v}))
    ACC[-1]["rules"]["fee"] = p["fee"] / p["B"]; assert ACC[-1]["rules"]["fee"] == q["P"][0]

# ---------------------------------------------------------------- simulated range: gain of a book by 30-day block, list prices, after the haircut
rng, stat = {}, {}
for b, v in B.items():
    rng[b], stat[b] = {}, {}
    for c in ("base", "zero"):
        x = sum(np.cumsum(RUN[json.dumps(r)][c]["paid_m"] - RUN[json.dumps(r)][c]["fee_m"], 1) for r in v); rng[b][c] = [[int(round(y)) for y in np.percentile(x[:, m], (10, 50, 90))] for m in range(12)]; net = sum(RUN[json.dumps(r)][c]["net"] for r in v); assert np.abs(net - x[:, -1]).max() < 1; stat[b][c] = [round(100 * float((net > 0).mean())), round(float(np.median(net))), round(float(net.mean()))]
CFG.update(books={b: len(v) for b, v in B.items()}, accounts=ACC, sim_range=rng, amendments=old.get("amendments", []), research=dict(account_list=os.path.relpath(path, LAB), engine="code/c527/acct3.c, slots.py", sha256={f: sha(f"{LAB}/{f}")[:16] for f in ("code/c527/acct3.c", "code/c527/slots.py", os.path.relpath(path, LAB))}, range="6,120 one-year training paths from 2021-2026"))
flat = lambda v: json.dumps(v, ensure_ascii=False); block = lambda v: "{\n" + ",\n".join(f"  {json.dumps(k)}: {flat(x)}" for k, x in v.items()) + "\n }"
body = ",\n".join(f' {json.dumps(k)}: ' + ("[\n" + ",\n".join("  " + flat(x) for x in v) + "\n ]" if k == "accounts" else block(v) if k in ("futures", "trends", "rates", "sim_range", "research") else flat(v)) for k, v in CFG.items())
json.loads("{" + body + "}"); open(os.path.join(HERE, "book.json"), "w").write("{\n" + body + "\n}\n")

# ---------------------------------------------------------------- fixture: the simulator's own results on rounded strategy days, without edge shifts, failures, refusals
ND = core.ND; N, D = 200, 250; F = dict(days={}, accounts=[], seed=527); ro = lambda v, n=7: np.round(np.asarray(v, float), n) + 0.0; s7, pick = {}, {}
stays, gap = slots.stays, slots.gapfill; slots.stays = lambda s: ro(stays(s), 6); slots.edge = lambda s, G, c: np.zeros(len(G["era"])); slots.level = lambda *a: np.zeros(6)
slots.gapfill = lambda s, size, guard, f: ro(gap(s, size, guard, f) / size) * size
for k, s in sleeve.items():                                                         # 150 days in a row of the best stretch (passes, payouts) and 100 days from anywhere (losses)
    s = dict(s, **{q: ro(s[q]) for q in ("ret", "lo", "hi", "turn", "gross", "fund")}); c = np.convolve(s["ret"], np.ones(150), "valid"); i = int(c.argmax()); pick[k] = np.r_[np.arange(i, i + 150), random.Random(k).sample(range(ND), D - 150)]; s7[k] = s; j = pick[k]
    tab = lambda v: {core.CLS[c]: v[j, c].tolist() for c in range(6) if v[j, c].any()}
    F["days"][k] = dict(ret=s["ret"][j].tolist(), low=s["lo"][j].tolist(), high=s["hi"][j].tolist(), fund=s["fund"][j].tolist(), kept=slots.stays(s)[j].tolist(), traded=tab(s["turn"]), held=tab(s["gross"]), active=[int(v) for v in (((s["gross"].sum(1) > 0) | (s["turn"].sum(1) > 0)) & ~(slots.WEEKEND & (s["gross"][:, 0] == 0)))[j]])
rnd = random.Random(F["seed"]); P = np.array([[int(rnd.random() * D) for _ in range(360)] for _ in range(N)]); T = dict(era=np.zeros(N, int), lag=np.full(N, CFG["payout_days"]), denial=np.ones((N, 360)), noise=np.zeros((N, 64)), kind="train", firm_u={s["firm"]: np.full((N, 2), .5) for s in slots.SLOTS})
for r in sorted(RUN):
    a, k, z, ask, tries = json.loads(r); o = dict(id=rows.index(json.loads(r)) + 1)
    for name, g in (("plain", False), ("jumps", True)):
        q = slots.run(slots.BY[a], s7[k], dict(T, idx=pick[k][P]), "zero", z, ask, tries, gaps=g, cal=np.zeros(6)); o[name] = dict(net=[round(float(v), 2) for v in q["paid"] / q["factor"] - q["fee"]], tries=int(q["tries"].sum()), lost=int(q["breaches"].sum()), funded=int(q["funded"].sum()), extra=int(q["extra"].sum()))
    o["jump_eval"], o["jump_funded"] = (seen[t][pick[k], 7].round(7).tolist() for t in ("T", "T2")); F["accounts"].append(o)
json.dump(F, open(os.path.join(HERE, "fixture.json"), "w"), separators=(",", ":"))

# ---------------------------------------------------------------- README tables
usd_ = lambda v: f"-${-v:,.0f}" if v < 0 else f"${v:,.0f}"; on = lambda n: date.fromisoformat(start) + timedelta(days=n - 1); pc = lambda v: f"{100 * v:.3g}%"
tb = ["### Dates", "", f"First day {start} (UTC), last day {on(CFG['horizon_days'])}. Checks: day 14 is {on(14)}, day 21 is {on(21)}, then every 30 days from {on(30)}.", "", "### Books", "", "| Book | Accounts | Fees on day one | Fees at most | Simulated, measured edge: ahead, median, mean | Simulated, no edge: ahead, median, mean |", "|---|---|---|---|---|---|"]
for b, v in B.items():
    w = [A for A in ACC if b in A["books"]]; cell = lambda c: f"{stat[b][c][0]}%, {usd_(stat[b][c][1])}, {usd_(stat[b][c][2])}"; tb.append(f"| {b} | {len(v)} | {usd_(sum(A['list_price'] for A in w))} | {usd_(sum(A['list_price'] * A['tries'] for A in w))} | {cell('base')} | {cell('zero')} |")
tb += ["", "### Accounts", "", "| No. | Account | Strategy | Size | Asks for a payout at | Tries | List price | Sale price | Books | Haircut on payouts, measured edge / no edge |", "|---|---|---|---|---|---|---|---|---|---|"]
tb += [f"| {A['id']} | {A['slot']} | {A['strategy']} | {A['size']:g} | +{100 * A['ask']:g}% | {A['tries']} | {usd_(A['list_price'])} | ${A['sale_price']:,.2f} | {', '.join(A['books'])} | {A['haircut']['base']:.2f} / {A['haircut']['zero']:.2f} |" for A in ACC]
tb += ["", "### Plan rules used", "", "| Account | Targets | Loss limit | Firm's daily limit, counted from | The program closes the day at | First payout, next ones | Share paid out | Other rules |", "|---|---|---|---|---|---|---|---|"]
for A in {A["slot"]: A for A in ACC}.values():
    r = {**dict.fromkeys(RULES, 0.0), **A["rules"]}; stop = r["stop_share"] * r["daily_limit"]; own = f"-{pc(stop)}" + (f"; funded also at {pc(r['stop_open_loss'])} open loss" if r["stop_open_loss"] else ""); good = f"{r['good_eval'] or r['good_days']:.0f} days of +{pc(r['good_size'])}"
    more = [f"{r['min_days']:.0f} trading days per step"] * (r["min_days"] > 0) + [good + (" per step and before the first payout" if r["good_first"] else " per step and payout")] * (r["good_days"] > 0) + [f"payout at most {usd_(r['cap'] * A['account'])}" + (f" for the first {r['cap_first']:.0f}" if r["cap_first"] else "") + ", the rest is lost" * (r["forfeit"] > 0)] * (r["cap"] * A["account"] < 1e8)
    more += [f"fee back with payout {r['refund_at']:.0f}"] * (r["refund_at"] > 0) + [f"daily profit counts up to {pc(A['daycap'])}"] * (A["daycap"] > 0) + [f"firm closes funded trades at {pc(r['firm_open_loss'])} open loss, {r['strikes']:.0f} strikes end the account" + (f", the first cuts the share paid out to {pc(r['strike_split'])}" if r["strike_split"] else "")] * (r["firm_open_loss"] > 0) + ["position at most " + ", ".join(f"{v:g}x {c}" for c, v in A["leverage"].items())] * bool(A["leverage"])
    tb.append(f"| {A['slot']} | {', then '.join('+' + pc(r[f'target{i}']) for i in range(1, int(r['steps']) + 1))} | {pc(r['loss_eval'])} | {pc(r['daily_limit'])}, {('equity', 'balance', 'the higher of both')[int(r['limit_from'])]} | {own} | after {r['first_wait']:.0f} days, then every {r['cycle_wait']:.0f} | {pc(r['split'])} | {'; '.join(more)} |")
tb += ["", "### Strategies in use", "", "| Strategy | What it is | Edge |", "|---|---|---|"] + [f"| {k} | {TEXT[k]} | {'measured in earlier studies' if k in ('X', 'I', 'XI') else 'none proven'} |" for k in TEXT if k in sleeve]
tb += ["", "### Simulated range of the gain (after the haircut, list prices), 10% / 50% / 90% of the paths", "", "| Day | " + " | ".join(f"{b}, {n}" for b in ("P", "P3") for n in ("measured edge", "no edge")) + " |", "|---|---|---|---|---|"]
tb += [f"| {30 * m + 30} | " + " | ".join(" / ".join(usd_(v) for v in rng[b][c][m]) for b in ("P", "P3") for c in ("base", "zero")) + " |" for m in range(12)]
a, z = stat["P"]["base"][0], stat["P"]["zero"][0]; tb += ["", f"Book P ends ahead in {a}% of the simulated years with the measured edge and in {z}% with no edge, so a good result is only {a / z:.1f} times as likely with the edge as without it."]
f = os.path.join(HERE, "README.md")
if os.path.exists(f):
    t = open(f).read(); i, j = t.index("<!-- tables:start -->"), t.index("<!-- tables:end -->"); open(f, "w").write(t[:i] + "<!-- tables:start -->\n" + "\n".join(tb) + "\n" + t[j:])
print("\n".join(tb)); print("written: book.json,", len(ACC), "accounts from", path, "| fixture.json", os.path.getsize(os.path.join(HERE, "fixture.json")) // 1024, "KB")
