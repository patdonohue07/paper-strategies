"""Developer tool, not part of the daily job. Reads the two lists in c520f/book.json ("books") and fills in, from the private research kit: plan
rules, prices, firm limits, C450F streams and the simulated range (book.json), test data (fixture.json) and the tables in README.md.
Changing a list before the start = edit "books" in book.json, run this, run the tests.
Usage: PYTHON_WITH_NUMPY c520f/freeze.py RESEARCH_DIR [CONFIG.py]     (CONFIG.py defines WORLD, a kit World with extra plans)"""
import json, os, runpy, sys
HERE = os.path.dirname(os.path.abspath(__file__)); BJ, FX, RM = (os.path.join(HERE, x) for x in ("book.json", "fixture.json", "README.md")); C450 = json.load(open(os.path.join(HERE, "..", "c450f", "book.json")))
extra = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else None; sys.path.insert(0, os.path.join(os.path.abspath(sys.argv[1]), "code", "c520"))
import numpy as np
import kit
from kit import HAIR, J, L, RISK, S, Bank, World, paths, simulate
w = runpy.run_path(extra)["WORLD"] if extra else World(); cfg = json.load(open(BJ)); names = list(dict.fromkeys(n for b in cfg["books"] for n in b["accounts"]))
num = lambda x: {k: num(v) for k, v in x.items()} if isinstance(x, dict) else [num(v) for v in x] if isinstance(x, (list, tuple)) else bool(x) if isinstance(x, (bool, np.bool_)) else x if x is None or isinstance(x, (str, int)) else float(x)
if w.var or w.patch or (w.nb, w.bd, w.read) != (24, 15, "idea"): raise SystemExit("this World uses a trend variant, patch, block length or cap reading that book_logger.py does not have")
def kw_of(n): m = w.M[n]; kw = dict(w.stream(m, 0)["kw"]); mu = m.get("mult", (1., 1.)); kw["cm"] = kw.get("cm", 1.) * mu[0]; kw["fm"] = kw.get("fm", 1.) * mu[1]; return kw
for n, (p1, p2) in cfg.get("price_overrides", {}).items():                             # [day one, later]; the refunded fee is the price paid
    w.M[n] = dict(w.M[n], now=p1, lst=p2, plan=dict(w.M[n]["plan"], fee=p1)); w.NOW[w.ID[n]], w.LST[w.ID[n]] = p1, p2
KW = {n: kw_of(n) for n in names}; plans, streams = {}, {}
for n in names:
    m = w.M[n]; q = m["src"]; pl = w.stream(m, 0)["plan"]
    if pl.get("monthly") or pl.get("activation"): raise SystemExit(f"{n}: monthly or activation fees are not supported by book_logger.py")
    if isinstance(q, tuple):
        e = next(x for x in C450["entries"] if x["id"] == f"E{q[1]:02d}"); src = dict(kind="c450f", entry=e["id"], scale=q[2]); streams[e["id"]] = {k: e[k] for k in ("id", "label", "stream", "engine")}
        if e["stream"]["kind"] != "cfd": raise SystemExit(f"{n}: C450F stream kind {e['stream']['kind']} has no signals in book_logger.py")
    elif q in ("c", "c0"): src = dict(kind="trend", swing=RISK * m["plan"]["funded"]["mll"], offset=None if q == "c0" else "open" if "cap2" in m else "reset", cap2=m.get("cap2"))
    else: raise SystemExit(f"{n}: source {q} is not supported by book_logger.py")
    plans[n] = num(dict(firm=m["firm"], size=m["size"], price_day_one=m["now"], price_list=m["lst"], source=src, engine=KW[n], plan=pl))
cfg["borrowed"] = {f: __import__("hashlib").sha256(open(os.path.join(HERE, "..", f), "rb").read()).hexdigest()[:16] for f in ("c450f/book_logger.py", "c348f/book_logger.py")}
cfg.update(plans=plans, streams=streams, firm_limits={f: num([w.capn.get(f, 1), w.capa.get(f, 1e12), w.cape.get(f, 1e12)]) for f in sorted({p["firm"] for p in plans.values()})})
# simulated range: real days 2021-26 in blocks of 10, edge multiplier N(.75, .5) as in C519, no firm failures (a paper log has none), 1,500 paths a year
G = np.array([-.25, 0., .25, .5, .75, 1., 1.25]); WG = np.exp(-.5 * ((G - .25) / .5) ** 2); WG /= WG.sum(); Z = {b["budget"]: [] for b in cfg["books"]}; pol = lambda b: tuple(b["rule"][k] for k in ("day_one_share", "keep", "last_block"))
for j in J:
    for q, e in enumerate(G):
        k = Bank(w, j, paths(j, int(round(1500 * WG[q])), 684900 + 10 * q), float(e), names, fail={}, other=0.)
        for b in cfg["books"]: Z[b["budget"]].append(simulate(k, b["accounts"], b["budget"], pol(b))["path"])
Z = {B: np.concatenate(v) for B, v in Z.items()}; Q = (5, 10, 25, 50, 75, 90, 95)
cfg["sim_range"] = dict(what="cash after purchases on that day (day 360: final cash), the lists above on the years 2021-26 they were chosen on, no firm failures", paths=len(next(iter(Z.values()))), chance_of_profit={str(B): round(float((v[:, 24] > B + 1).mean()), 3) for B, v in Z.items()}, cash={str(B): {str(15 * b): {str(c): round(float(np.percentile(v[:, b], c)), 0) for c in Q} for b in range(2, 25, 2)} for B, v in Z.items()})
json.dump(cfg, open(BJ, "w"), indent=1); open(BJ, "a").write("\n")
# test data: day streams of two windows rounded to cents, 10 random paths each, and the kit's own results on exactly these numbers
FW = (1, 4); NP = 10; unit = {j: {k: np.round(v, 2) for k, v in World.unit_c(w, {"firm": "-"}, j).items()} for j in FW}; w.unit_c = lambda m, j: unit[j]
for k in ("I", "F"): kit._Z[k] = np.round(kit._Z[k], 2)
ids = {e: int(e[1:]) for e in streams}
for i in ids.values():
    for j in FW:
        for k, v in list(S[i, j].items()):
            if isinstance(v, np.ndarray) and k not in ("A", "A_f"): S[i, j][k] = np.round(v, 2)
rle = lambda x: [[int(x[a]), int(z - a)] for a, z in zip(*(lambda c: (np.r_[0, c], np.r_[c, len(x)]))(np.nonzero(np.diff(x) != 1)[0] + 1))]
fx = dict(note="made by freeze.py from the research kit; two windows of day streams in cents, random day paths as [first day, length] runs, and the kit's results on them", days={}, paths={}, accounts={n: {} for n in names}, books=[])
first = {}
for n in names: first.setdefault(plans[n]["firm"], []).append(n)
stress = [n for f in first.values() for n in f] + [f[0] for f in first.values()]
cases = [dict(budget=b["budget"], accounts=b["accounts"], rule=b["rule"], res={}) for b in cfg["books"]] + [dict(budget=3500, accounts=stress, rule=dict(day_one_share=.6, keep=.5, last_block=16), res={})]
for j in FW:
    ix = paths(j, NP, 685900); u = unit[j]; n_ = len(u["E"]); f = lambda v: [round(float(x), 2) for x in v]; m_ = {"idea": kit.closed(j, "idea"), "open": kit.closed(j, "open")}
    fx["days"][str(j)] = dict(E=f(u["E"]), Lo=f(u["Lo"]), Fa=f(u["Fa"]), reset=f(u["off"]), idea=f(m_["idea"]), open=f(m_["open"]), **{e: dict(E=f(S[i, j]["E"]), Lo=f(S[i, j]["Lo"]), Fa=f(S[i, j]["Fa"]), off=f(S[i, j]["dll_off"]), A=[int(x != 0) for x in S[i, j]["A"]]) for e, i in ids.items()})
    fx["paths"][str(j)] = [rle(x) for x in ix]; k = Bank(w, j, ix, 0., names, fail={}, other=0.)
    for n in names:
        d = dict(w.day(w.M[n], j), kw=KW[n]); c, e, why, g, _ = L.one(d, ix, opt=HAIR); pay = w.flows(w.M[n], j, ix)[0][:NP]
        fx["accounts"][n][str(j)] = dict(end=[int(x) for x in e], why=[int(x) for x in why], paid=[round(float(x), 2) for x in g], blocks=[{str(b): round(float(x), 2) for b, x in enumerate(r) if x} for r in pay]); print(n, j, "ended", int((e < 360).sum()), "paid", int((g > 0).sum()), "of", NP)
    for c in cases: r = simulate(k, c["accounts"], c["budget"], pol(c)); c["res"][str(j)] = dict(final=f(r["W"]), buys=[int(x) for x in r["nb"]], spent=f(r["spent"]), path=[f(x) for x in r["path"]]); print(c["budget"], j, "buys", c["res"][str(j)]["buys"], "final", [round(x) for x in r["W"]])
fx["books"] = cases; json.dump(fx, open(FX, "w"), separators=(",", ":")); open(FX, "a").write("\n")
# README tables
t = ["| Book | Accounts, in buying order | Price day one / later | Day-one cost |", "|---|---|---|---|"]
for b in cfg["books"]: t.append(f"| ${b['budget']:,} | " + "<br>".join(b["accounts"]) + " | " + "<br>".join(f"${plans[n]['price_day_one']:,.2f} / ${plans[n]['price_list']:,.2f}" for n in b["accounts"]) + f" | ${sum(plans[n]['price_day_one'] for n in b['accounts']):,.2f} |")
r = cfg["sim_range"]; t += ["", "Simulated cash (10% / 50% / 90% of paths) on the same rules:", "", "| Day | " + " | ".join(f"${b['budget']:,} book" for b in cfg["books"]) + " |", "|---|" + "---|" * len(cfg["books"])]
for d in range(30, 361, 30): t.append(f"| {d} | " + " | ".join(" / ".join(f"${r['cash'][str(b['budget'])][str(d)][c]:,.0f}" for c in ("10", "50", "90")) for b in cfg["books"]) + " |")
if os.path.exists(RM): x = open(RM).read(); a, z = "<!-- tables:start -->", "<!-- tables:end -->"; open(RM, "w").write(x.split(a)[0] + a + "\n" + "\n".join(t) + "\n" + z + x.split(z)[1])
print("chance of profit in the range runs", cfg["sim_range"]["chance_of_profit"], "fixture", os.path.getsize(FX) // 1024, "KB")
