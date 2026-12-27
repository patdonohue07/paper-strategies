"""Developer tool, not part of the daily job. Reads the account lists and the simulator of research C529 and writes book.json, fixture.json and the
tables of README.md. Run it again after any change in the lab (before the log starts; afterwards only with a dated amendment), then run the test.
Usage: PYTHON_WITH_NUMPY c527f/freeze.py RESEARCH_DIR [BOOKS.json]
BOOKS.json: {"books": {"P": [[account type, strategy, size, ask level, tries], ...], "P2": ..., "F": ...}}; the order inside a firm says who gets a
free funded place first; a strategy written A//B@z trades A in the evaluation and B at size z once funded. Default: reports/c529/a4/log_books.json."""
import csv, hashlib, json, os, random, sys
from datetime import date, timedelta
HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.abspath(sys.argv[1]); R = LAB + "/reports/c527/"; sys.dont_write_bytecode = True; sys.path[:0] = [LAB + "/code/c529d", LAB + "/code/c528", LAB + "/code/c527", LAB + "/.pylibs"]
if os.path.getmtime(LAB + "/code/c529d/acct9.c") > os.path.getmtime(LAB + "/code/c529d/acct9.dylib"):
    sys.exit("acct9.c is newer than its compiled copy: let the lab compile it first")
import numpy as np, core, slots, firm5, firm9, grow9, paths9                          # grow9 sets the rules for buying a lost account again

RULES = ("fee steps target1 target2 target3 loss_eval loss_funded type_eval lock_eval daily_limit split first_wait cycle_wait min_days ask cap refund_at floor_to_start keep tries size_eval size_funded cost_multiple refusal stop_share cons_eval cons_funded "
         "good_days good_size start_day activation monthly breach_wait max_payouts type_funded lock_funded last_day total_cap take daycap_funded min_new payout_steps limit_from reopen_eval stop_open_loss firm_open_loss strikes good_mode good_eval good_first "
         "cap_first forfeit late ruin_jump stop_share_funded reopen_funded strike_split close_eval late_funded close_funded lock_target coast cap_step daily_funded strikes_eval cap_max reanchor win_ge_loss pay_fee best_for_life award weekdays open_days day_rule markets_eval markets_funded").split()  # the 76 numbers of acct9.c, in order
TEXT = {"X": "coins: BTC and ETH trend", "I": "US index swing: S&P 500 and Nasdaq 100", "XI": "coins and US index swing together", "06_oil_trend": "crude oil trend", "06_gas_trend": "natural gas trend", "06_gold_trend": "gold trend", "06_silver_trend": "silver trend", "06_copper_trend": "copper trend",
        "06_fx_trend_fair": "currency trend: euro, pound, yen, Australian dollar", "06_commod_trend_fair": "commodity basket trend"}
E = json.load(open(R + "teams/06/evidence.json")); K = {k: v["k"] for k, v in E.items() if k[0] != "_"}
path = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2][:2] != "--" else LAB + "/reports/c529/a4/log_books.json"
B = json.load(open(path)); sha = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest(); ENGINE = ("code/c529d/acct9.c", "code/c529d/firm9.py", "code/c529d/firm5.py", "code/c529d/plans5.py", "code/c527/slots.py", "code/c527/core.py"); moved = [f for f in ENGINE if B.get("sha256", {}).get(f) != sha(f"{LAB}/{f}")]
if moved:                                                                            # a missing digest counts as a change
    raise SystemExit(f"changed in the lab since the account list was frozen, or without a digest in it: {moved}")
failed = [k for k in ("P", "P2", "F") if B.get("passed", {}).get(k) is not True]      # every list needs its own yes
if failed:
    raise SystemExit(f"lists that did not pass their final check: {failed}")
# This export targets A4 only. Bind both inputs to their reviewed bytes,
# including the exact ordering and the attached pass flags. A later release
# needs independently reviewed inputs before updating these identities.
IDS = {"log_books.json": "b13d609355a0ad8b9734a75d73051f3f37c0dfa70fe90f8f2704303c99e07307", "shifts.json": "9d785615b7865dc43cb46db65ba4f2b0056786f7a6d4225f36376b3472a31f02"}
if sha(path) != IDS["log_books.json"]:
    raise SystemExit("The account list differs from the A4 export")
shift_file = os.path.join(os.path.dirname(os.path.abspath(path)), "shifts.json")
if sha(shift_file) != IDS["shifts.json"]:
    raise SystemExit("The shifts differ from the A4 inputs")
B = {b: [tuple(r) for r in B["books"][b]] for b in ("P", "P2", "F")}; stages = lambda k: firm9.two(k)[:2]            # strategy in the evaluation, strategy once funded
def final_text(books):
    """one sentence from the finished final check of the same lists; nothing is typed in by hand"""
    D = os.path.dirname(os.path.abspath(path)); R = json.load(open(D + "/final_result.json")); rows = json.load(open(D + "/final_books.json"))["books"]; u = lambda v: f"{'-' if v < 0 else '+'}${abs(v):,.0f}"
    if "kept_rows" in R:
        rows["F"] = R["kept_rows"]
        R["F"] = R["F_kept"]
    if not R.get("complete") or not all(R["verdict"].get(k) is True for k in ("passed", "P", "P2")) or any([tuple(r) for r in rows[b]] != books[b] for b in books):
        raise SystemExit("the final check is not finished or was made with other lists")
    return "The simulated columns come from the 6,120 training paths. The final check of study C529 on 12,240 new paths gave these averages (75% of measured edge plus estimation uncertainty / half the edge / no edge / stress): " + "; ".join(f"{b} " + " / ".join(u(R[b][f"{c} list"]["mean"]) for c in ("base", "half", "zero", "joint")) for b in books) + ". Stress means half the edge, double costs, payouts after 21 days and one request in ten refused."
def pieces(k):
    """{strategy the log knows: share}; I~06_gold_trend*0.5 = the index swing and half a unit of gold in one account; I>06_gold_trend*1 = the index
    swing, and gold only while the index rule is flat"""
    out = {}; lead, only, rest = k.partition(">")
    for q in ([lead, "idle|" + rest] if only else k.split("~")):
        a, _, w = q.partition("*"); out.update({x: float(w or 1) for x in (("X", "I") if a == "XI" else (a,))})
    return out
NAMES = sorted({x for v in B.values() for r in v for x in stages(r[1])}); USED = sorted({x.replace("idle|", "") for k in NAMES for x in pieces(k)}); words = lambda k: " + ".join({1: "", .5: "half a unit of "}.get(w, f"{w:g} units of ") + TEXT[x.replace("idle|", "")] + (" while the index rule is flat" if x[:5] == "idle|" else "") for x, w in pieces(k).items())
fred = lambda k: [q for q in csv.reader(open(f"{LAB}/raw/fred/{k}.csv")) if q[0][:2] == "20" and q[0] >= "2021-12-01" and q[1] not in ("", ".")]


def usd():
    m = {}
    for d, v in fred("DTB3"):
        m.setdefault(d[:7], []).append(float(v))
    return [round(sum(v) / len(v), 4) for _, v in sorted(m.items())]


# ---------------------------------------------------------------- strategies, as in lib6.py (teams/06), maxbook.py (c526) and core.py
fut = lambda name, unit, cls, settle, extra, roll=None, open_share=1.0: dict(name=name, unit=unit, cls=cls, settle=settle, extra=extra, roll=roll, open_share=open_share)
one = lambda n, *x: dict(k=K[n], legs={q: 1.0 / len(x) for q in x}); five = {"GC=F": "gold_trend", "SI=F": "silver_trend", "HG=F": "copper_trend", "CL=F": "oil_trend", "NG=F": "gas_trend"}
old = os.path.join(HERE, "book.json"); old = json.load(open(old)) if os.path.exists(old) else {}; start = os.environ.get("C527F_FIRST_DAY") or old.get("start", "2026-12-27")      # an edited start date and the amendments are kept
CFG = dict(start=start, horizon_days=360, payout_days=10, main_book="P", history_from="2021-12-01", hours_tolerance=0.004, borrowed={}, classes=core.CLS, slip=[5e-4, 2e-4, 2e-4, 1e-4, 4e-4, 1e-4], coin=dict(scale=0.01246875, cap=1.4), index=dict(night_long=1.5e-4),
           class_cap=dict(metal=2.0, fx=6.0, energy=1.5), parts={"XI": {"X": 1.0, "I": 1.0}, **{k: pieces(k) for k in NAMES if "~" in k or ">" in k}}, limits={f: [int(x) if x < 1e12 else 0 for x in (L[0], L[1], L[3], L[4])] for f in sorted({slots.BY[r[0]]["firm"] for v in B.values() for r in v}) for L in [firm5.LIMIT.get(f, firm5.FREE)]}, queue=sorted(f for f in {slots.BY[r[0]]["firm"] for v in B.values() for r in v} if firm5.LIMIT.get(f, firm5.FREE)[5:] == (1,)), rule_names=RULES,
           futures={"CL=F": fut("crude oil", "barrels", "energy", 14, 0.0, "CL"), "BZ=F": fut("Brent oil", "barrels", "energy", 14, 0.0), "NG=F": fut("natural gas", "million BTU", "energy", 14, 4e-4, "NG"), "GC=F": fut("gold", "ounces", "metal", 13, 0.0),
                    "SI=F": fut("silver", "ounces", "metal", 13, 2.5e-4, None, 0.4), "HG=F": fut("copper", "pounds", "metal", 13, 2.5e-4, None, 0.4), **{f"{x}=F": fut(n, u, "fx", 15, 3e-5, "FX") for x, n, u in (("6E", "euro", "EUR"), ("6B", "British pound", "GBP"), ("6J", "Japanese yen", "JPY"), ("6A", "Australian dollar", "AUD"))}},
           trends={"06_oil_trend": one("oil_trend", "CL=F"), "06_gas_trend": one("gas_trend", "NG=F"), "06_gold_trend": one("gold_trend", "GC=F"), "06_silver_trend": one("silver_trend", "SI=F"), "06_copper_trend": one("copper_trend", "HG=F"), "06_fx_trend_fair": one("fx_trend", "6E=F", "6B=F", "6J=F", "6A=F")},
           rates={"from": [2021, 12], "USD": usd(), **{f"{x}=F": [round(float(v), 4) for _, v in fred(f"IR3TIB01{c}M156N")] for x, c in (("6E", "EZ"), ("6B", "GB"), ("6J", "JP"), ("6A", "AU"))}})
if "06_commod_trend_fair" in USED:
    CFG["trends"]["06_commod_trend_fair"] = dict(k=K["commod_trend"], legs={x: K[n] / 5 for x, n in five.items()})
CFG["borrowed"] = {f: sha(os.path.join(HERE, "..", f))[:16] for f in ("c450f/book_logger.py", "c348f/book_logger.py")}

# ---------------------------------------------------------------- accounts: every book has its own, because the firms' limits tie them together
rows = [(b, r) for b, v in B.items() for r in v]
bad = sorted(set(USED) - set(TEXT)); known = {"firm", "B", "fee", "t", "loss", "loss_funded", "kind", "kind_funded", "lock", "lock_funded", "daily", "split", "first", "cycle", "mind", "cap", "refund", "floor0", "keep", "cons_eval", "cons_funded", "good_days", "good_size", "activation", "monthly", "wait", "max_payouts", "total_cap", "venue", "lev",
                                                          "daycap", "daycap_funded", "take", "min_new", "steps", "funded_x", "olg", "olh", "strikes", "strike_split", "qmode", "good_eval", "good_first", "cap_n", "forfeit", "ruin", "cap_step", "cap_max", "daily_funded", "ol_eval", "reanchor", "win_ge_loss", "pay_fee", "best_for_life", "award", "weekdays"}
if bad:
    sys.exit(f"the log has no strategy days for {bad}")
if any(set(slots.BY[r[0]]["plan"]) - known for _, r in rows):
    sys.exit(f"plan rules the log does not know: { {k for _, r in rows for k in slots.BY[r[0]]['plan']} - known}")
G = paths9.make(52711); ACC = []; firm9.TRAIN[0] = G; firm9.SHIFT.update({k: v[0] for k, v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(path)), "shifts.json"))).items()})      # amendment A2: profit without an edge that comes from the order of the days is taken out of the simulated range
for i, (b, r) in enumerate(rows):
    a, k, z, ask, tries = r; sl = slots.BY[a]; p = sl["plan"]; q = {c: firm9.prep2(sl, k, G, c, z, ask, tries) for c in ("base", "zero")}; lev = {c: float(v) for c, v in (p.get("lev") or {}).items()}; P = q["zero"]["P"]
    assert len(P) == len(RULES) and P[57] == P[59] == 0 and P[52] == float(stages(k)[0] == "I") and P[58] == float(stages(k)[1] == "I"), (a, k)      # targets are watched during the day; orders at the US close only for the index rule alone
    ACC.append(dict(id=i + 1, slot=a, firm=sl["firm"], strategy=k, trade=list(stages(k)), size=z, ask=ask, tries=tries, books=[b], account=p["B"], list_price=p["fee"], sale_price=sl["sale"], haircut={c: round(float(q[c]["factor"]), 4) for c in ("base", "zero")},
                    costs=[[float(x) for x in v] for v in p["venue"]], leverage=lev, daycap=p.get("daycap", 0), rules={x: float(v) for x, v in zip(RULES, P) if v}))
    ACC[-1]["rules"]["fee"] = p["fee"] / p["B"]; assert ACC[-1]["rules"]["fee"] == P[0]
firm9.clear()

# ---------------------------------------------------------------- simulated range: gain of a book by 30-day block, list prices, after the haircut
rng, stat = {}, {}
for b, v in B.items():
    rng[b], stat[b] = {}, {}
    for c in ("base", "zero"):
        q = [firm9.firm(w, G, c, months=True) for w in firm5.split(v).values()]; x = sum(np.cumsum((y["paid_m"] - y["fee_m"]).sum(0), 1) for y in q); rng[b][c] = [[round(float(y), 2) for y in np.percentile(x[:, m], (10, 50, 90))] for m in range(12)]; net = sum(y["net"].sum(0) for y in q); assert np.abs(net - x[:, -1]).max() < 1; stat[b][c] = [round(100 * float((net > 0).mean())), round(float(np.median(net))), round(float(net.mean()))]
CFG.update(books={b: len(v) for b, v in B.items()}, accounts=ACC, sim_range=rng, amendments=old.get("amendments", []), replaced={"2026-12-26": "the first lists, replaced on 25 December 2026 because firm rules and the simulator had errors (README, Amendments)"}, research=dict(account_list=os.path.relpath(path, LAB), engine="code/c529d/acct9.c, firm9.py", sha256={f: sha(f"{LAB}/{f}")[:16] for f in (*ENGINE, os.path.relpath(path, LAB))}, range="6,120 one-year training paths from 2021-2026"))
flat = lambda v: json.dumps(v, ensure_ascii=False); block = lambda v: "{\n" + ",\n".join(f"  {json.dumps(k)}: {flat(x)}" for k, x in v.items()) + "\n }"
body = ",\n".join(f' {json.dumps(k)}: ' + ("[\n" + ",\n".join("  " + flat(x) for x in v) + "\n ]" if k == "accounts" else block(v) if k in ("futures", "trends", "rates", "sim_range", "research") else flat(v)) for k, v in CFG.items())
json.loads("{" + body + "}"); open(os.path.join(HERE, "book.json"), "w").write("{\n" + body + "\n}\n")

# ---------------------------------------------------------------- fixture: the simulator's own results on rounded strategy days, without edge shifts, failures, refusals
ND = core.ND; N, D = 100, 250; F = dict(days={}, accounts=[], firms=[], seed=527); ro = lambda v, n=7: np.round(np.asarray(v, float), n) + 0.0; firm9.LUCK[0] = "off"; pick = {}; NS = firm9._n; gap = NS["gap2"]; JUMPS = [True]; full = firm9._live
firm9.clear(); firm9._live = lambda s: s                                             # the highs of a mix are summed below, once, and rounded
TICKER = {"BTC": "BTC-USD", "ETH": "ETH-USD", "S&P 500": "^GSPC", "Nasdaq 100": "^NDX", "euro": "6E=F", "pound": "6B=F", "yen": "6J=F", "Australian dollar": "6A=F", "gold": "GC=F", "silver": "SI=F", "copper": "HG=F", "oil": "CL=F", "gas": "NG=F"}      # the simulator's names, the log's names
gaps_ = lambda s, size, guard, f: gap(s, size, guard, f) if JUMPS[0] else np.zeros(ND); firm5.gap2 = gaps_
NS.update(edge2=lambda s, G, c: np.zeros(len(G["era"])), table=lambda T, xs=(): np.r_[np.zeros(6 * firm9.NG ** 2), np.arange(firm9.NG, dtype=float)], gap2=gaps_)
for k in NAMES:                                                                      # 150 days in a row of the best stretch (passes, payouts) and 100 days from anywhere (losses)
    s = full(firm5.sl(k)); c = np.convolve(s["ret"], np.ones(150), "valid"); i = int(c.argmax()); pick[k] = np.r_[np.arange(i, i + 150), random.Random(k).sample(range(ND), D - 150)]; firm5.SLV[k] = s; j = pick[k]; fl = NS["flags"](s, NS["stays"](s)); legs = firm9.legs_of(s); zero = np.zeros(ND)
    tab = lambda v: {core.CLS[c]: v[j, c].tolist() for c in range(6) if v[j, c].any()}; day = firm9.alive(np.column_stack([s["ret"], zero, s["lo"], s["hi"], s["adj"], zero, zero, zero, zero, zero, fl]), s, np.ones(ND), 1.0, None)      # low and high of the markets with a price
    active = ((s["gross"].sum(1) > 0) | (s["turn"].sum(1) > 0)) & ~(slots.WEEKEND & (s["gross"][:, 0] == 0))
    active &= np.any([~q["dead"] & (q["held"] + q["turn"] >= 1e-12) for q in legs], 0)
    F["days"][k] = dict(ret=s["ret"][j].tolist(), low=day[j, 2].tolist(), high=day[j, 3].tolist(), fund=s["fund"][j].tolist(), kept=NS["stays"](s)[j].round(6).tolist(), traded=tab(s["turn"]), held=tab(s["gross"]), margin=tab(np.maximum(s["gross"], np.vstack([s["gross"][:1], s["gross"][:-1]]))), weekday=[int(v) for v in ~slots.WEEKEND[j]], flag=[int(v) for v in fl[j]], active=[int(v) for v in active[j]],
                        legs={TICKER[q["name"]]: dict(cls=core.CLS[q["cls"]], late=bool(q["late"]), dead=[int(v) for v in q["dead"][j]], **{a: q[b][j].tolist() for a, b in (("ret", "ret"), ("carried", "carried"), ("closed", "gone"), ("traded", "turn"), ("held", "held"), ("fund", "fund"), ("after", "after")) if b in q}) for q in legs})
rnd = random.Random(F["seed"]); P = np.array([[int(rnd.random() * D) for _ in range(360)] for _ in range(N)]); T = dict(idx=P, era=np.zeros(N, int), lag=np.full(N, CFG["payout_days"]), denial=np.ones((N, 360)), noise=np.zeros((N, 64)), kind="fixture", firm_u={s["firm"]: np.full((N, 2), .5) for s in slots.SLOTS})


def made(r, gaps):
    """account r of the simulator on the 250 chosen days of its strategies, ready for the engine"""
    JUMPS[0] = gaps; firm9.clear(); a, k, z, ask, tries = r; q = dict(firm9.prep2(slots.BY[a], k, T, "zero", z, ask, tries), factor=1.0); q["T"], q["T2"] = (np.ascontiguousarray(q[t][pick[x]]) for t, x in zip(("T", "T2"), stages(k))); return q


for r in sorted({r for _, r in rows}):                                              # every kind of account alone
    o = dict(id=next(A["id"] for A, (_, x) in zip(ACC, rows) if x == r))
    for name, g in (("plain", False), ("jumps", True)):
        m = made(r, g); q = firm9.go([m], T, firm5.LIMIT.get(slots.BY[r[0]]["firm"], firm5.FREE)); o[name] = dict(net=[round(float(v), 2) for v in q["net"][0]], tries=int(q["tries"].sum()), funded=int(q["funded"].sum()))
    o["jump_eval"], o["jump_funded"] = (m[t][:, 7].tolist() for t in ("T", "T2")); F["accounts"].append(o)
for b, v in B.items():                                                              # all accounts of a book at one firm together, with the firm's limits
    for f, w in firm5.split(v).items():
        if len(w) > 1:
            q = firm9.go([made(r, True) for r in w], T, firm5.LIMIT.get(f, firm5.FREE)); F["firms"].append(dict(book=b, firm=f, ids=[A["id"] for A in ACC if A["books"] == [b] and A["firm"] == f], net=q["net"].round(2).tolist(), waited=int(q["waited"].sum()), funded=int(q["funded"].sum())))
json.dump(F, open(os.path.join(HERE, "fixture.json"), "w"), separators=(",", ":"))

# ---------------------------------------------------------------- README tables
usd_ = lambda v: f"-${-v:,.0f}" if v < 0 else f"${v:,.0f}"; on = lambda n: date.fromisoformat(start) + timedelta(days=n - 1); pc = lambda v: f"{100 * v:.3g}%"
tb = ["### Dates", "", f"First day {start} (UTC), last day {on(CFG['horizon_days'])}. Checks: day 14 is {on(14)}, day 21 is {on(21)}, then every 30 days from {on(30)}.", "", "### Books", "", "| Book | Accounts | Fees on day one | Fees at most | Simulated, measured edge: ahead, median, mean | Simulated, no edge: ahead, median, mean |", "|---|---|---|---|---|---|"]
def first_day(w):
    """list prices of the accounts of one book that the limits on evaluations let in on the first day"""
    fee, used = 0.0, {}
    for A in w:
        L = CFG["limits"][A["firm"]][:3]; u = used.get(A["firm"], 0.0) + A["account"]
        if u <= min([x for x in L[1:] if x] or [1e18]):
            used[A["firm"]] = u; fee += A["list_price"]
    return fee


for b, v in B.items():
    w = [A for A in ACC if b in A["books"]]; cell = lambda c: f"{stat[b][c][0]}%, {usd_(stat[b][c][1])}, {usd_(stat[b][c][2])}"; tb.append(f"| {b} | {len(v)} | {usd_(first_day(w))} | {usd_(sum(A['list_price'] * A['tries'] for A in w))} | {cell('base')} | {cell('zero')} |")
tb += ["", final_text(B), "", "### Accounts", "", "| No. | Account | Strategy | Size | Asks for a payout at | Tries | List price | Sale price | Book | Haircut on payouts, measured edge / no edge |", "|---|---|---|---|---|---|---|---|---|---|"]
tb += [f"| {A['id']} | {A['slot']} | {A['strategy']} | {A['size']:g} | +{100 * A['ask']:g}% | {A['tries']} | {usd_(A['list_price'])} | ${A['sale_price']:,.2f} | {', '.join(A['books'])} | {A['haircut']['base']:.2f} / {A['haircut']['zero']:.2f} |" for A in ACC]
tb += ["", "### Most money at one firm", "", "What the firms allow one person. Where a firm sets no limit, the study sets none.", "", "| Firm | Funded | In evaluations | Both together | Profit a person may make a day |", "|---|---|---|---|---|"] + [f"| {f} | " + " | ".join(usd_(x) if x else "no limit" for x in v) + " |" for f, v in CFG["limits"].items()]
tb += ["", "### Plan rules used", "", "| Account | Targets | Loss limit | Firm's daily limit, counted from | The program closes the day at | First payout, next ones | Share paid out | Other rules |", "|---|---|---|---|---|---|---|---|"]
for A in {A["slot"]: A for A in ACC}.values():
    r = {**dict.fromkeys(RULES, 0.0), **A["rules"]}
    stop = r["stop_share"] * r["daily_limit"]
    both = " (in the evaluation too)" * (r["strikes_eval"] > 0)
    own = f"-{pc(stop)}" + (f", funded{both} also at {pc(r['stop_open_loss'])} open loss" if r["stop_open_loss"] else "")
    limit = "none"
    if r["daily_limit"] <= .9:
        rates = pc(r["daily_limit"])
        if r["daily_funded"] and r["daily_funded"] != r["daily_limit"]:
            rates += f", {pc(r['daily_funded'])} once funded"
        basis = ("equity", "balance", "the higher of both")[int(r["limit_from"])]
        if r["day_rule"] == 1:
            basis = "of initial size deducted from reset equity"
        elif r["day_rule"] == 2:
            basis = "of reset equity deducted from that equity"
        elif r["day_rule"] == 3:
            basis = "of initial size deducted from reset balance (UTC approximation)"
        limit = f"{rates} {basis}" if r["day_rule"] else f"{rates}, {basis}"
    more = []
    if r["steps"] and r["min_days"]:
        kind = "days with a new opening" if r["open_days"] else "trading days"
        more.append(f"{r['min_days']:.0f} {kind} per step")
    if r["steps"] and r["good_eval"]:
        more.append(f"{r['good_eval']:.0f} days of at least +{pc(r['good_size'])} per step")
    if r["good_days"]:
        when = "before the first payout only" if r["good_first"] else "per payout cycle"
        more.append(f"{r['good_days']:.0f} days of at least +{pc(r['good_size'])} {when}")
    if r["min_new"]:
        more.append(f"at least {pc(r['min_new'])} new profit for a request")
    more += [f"payout at most {usd_(r['cap'] * A['account'])}" + (f", {usd_(r['cap_step'] * A['account'])} more with every payout" if r["cap_step"] else "") + (f", never more than {usd_(r['cap_max'] * A['account'])}" if r["cap_max"] else "") + (f", for the first {r['cap_first']:.0f}" if r["cap_first"] else "") + ", the rest is lost" * (r["forfeit"] > 0)] * (r["cap"] * A["account"] < 1e8)
    more += [f"fee back with payout {r['refund_at']:.0f}"] * (r["refund_at"] > 0) + [f"daily profit counts up to {pc(A['daycap'])}"] * (A["daycap"] > 0) + [f"firm closes funded trades at {pc(r['firm_open_loss'])} open loss, {r['strikes']:.0f} strikes end the account" + (f", the first cuts the share paid out to {pc(r['strike_split'])}" if r["strike_split"] else "")] * (r["firm_open_loss"] > 0) + ["position at most " + ", ".join(f"{v:g}x {c}" for c, v in A["leverage"].items())] * bool(A["leverage"])
    more += [f"{usd_(r['pay_fee'] * A['account'])} taken from every payout"] * (r["pay_fee"] > 0) + ["no payout while the worst day since the last one is larger than the best"] * (r["win_ge_loss"] > 0) + ["payouts asked for from Monday to Friday"] * (r["weekdays"] > 0) + ["the best day counts for the life of the account"] * (r["best_for_life"] > 0) + [f"passing pays {usd_(r['award'] * A['account'])} once, then the account ends"] * (r["award"] > 0) + [f"at most {pc(r['take'])} of the profit per request"] * (r["take"] < 1) + ["loss limit counted again after every payout"] * (r["reanchor"] > 0) + [f"{pc(r['keep'])} stays in the account"] * (r["keep"] > 0) + [f"best day at most {pc(r['cons_eval'])} of the target"] * (r["cons_eval"] > 0) + [f"best day at most {pc(r['cons_funded'])} of a payout"] * (r["cons_funded"] > 0) + [f"{usd_(r['activation'] * A['account'])} on passing"] * (r["activation"] > 0)
    tb.append(f"| {A['slot']} | {', then '.join('+' + pc(r[f'target{i}']) for i in range(1, int(r['steps']) + 1))} | {pc(r['loss_eval'])} | {limit} | {own} | after {r['first_wait']:.0f} days, then every {r['cycle_wait']:.0f} | {pc(r['split'])} | {'; '.join(more)} |")
tb += ["", "### Strategies in use", "", "| Strategy | What it is | Edge |", "|---|---|---|"] + [f"| {k} | {words(k)} | {'measured in earlier studies' if set(pieces(k)) <= {'X', 'I'} else 'measured for the coins or the index part, none proven for the rest' if set(pieces(k)) & {'X', 'I'} else 'none proven'} |" for k in NAMES]
tb += ["", "### Simulated range of the gain (after the haircut, list prices), 10% / 50% / 90% of the paths", "", "| Day | " + " | ".join(f"{b}, {n}" for b in ("P", "F") for n in ("measured edge", "no edge")) + " |", "|---|---|---|---|---|"]
tb += [f"| {30 * m + 30} | " + " | ".join(" / ".join(usd_(v) for v in rng[b][c][m]) for b in ("P", "F") for c in ("base", "zero")) + " |" for m in range(12)]
a, z = stat["P"]["base"][0], stat["P"]["zero"][0]; tb += ["", f"Book P ends ahead in {a}% of the simulated years with the measured edge and in {z}% with no edge, so a good result is only {a / z:.1f} times as likely with the edge as without it."]
f = os.path.join(HERE, "README.md")
if os.path.exists(f):
    t = open(f).read(); i, j = t.index("<!-- tables:start -->"), t.index("<!-- tables:end -->"); open(f, "w").write(t[:i] + "<!-- tables:start -->\n" + "\n".join(tb) + "\n" + t[j:])
print("\n".join(tb)); print("written: book.json,", len(ACC), "accounts from", path, "| fixture.json", os.path.getsize(os.path.join(HERE, "fixture.json")) // 1024, "KB")
