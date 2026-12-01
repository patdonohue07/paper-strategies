"""C457F forward paper test of the C457 Truth Social post-count model (research_lab claude/c457f-preregistration.md).

Markets: Kalshi KXTRUTHSOCIAL (weekly, Sunday-Saturday ET, brackets of 20) and KXTRUTHSOCIALD (daily, ET day, brackets of 5),
settled on Roll Call's count of Donald Trump's Truth Social posts. C457 passed its preregistered backtest (+4.8c per contract,
t 3.28, 555 trades in 92 events). This job runs the same frozen model and trade rule on live data:
- Checkpoints as in C457: each event's start plus every 6 h (weekly) or 2 h (daily), from the time the event's markets open.
  ci/scheduler.py starts this job hourly at :01 ET. The first run within 90 minutes after a checkpoint processes it; a checkpoint
  that no run processed in time is logged as missed.
- A processed checkpoint:
  - refreshes the post archive from www.trumpstruth.org (C457's parser; robots allow all; 3 s between pages);
  - counts the posts so far and fits the remaining count on the same window in the trailing 13 weeks / 91 days (negative
    binomial when overdispersed, else Poisson);
  - prices every open bracket and reads its live order book;
  - logs paper trades: YES at the ask if model - ask - fee >= 5c, NO at 1 - bid if bid - model - fee >= 5c, the first signal per
    market and side, 10 contracts held to settlement, Kalshi's quadratic taker fee with multiplier 1 (frozen);
  - also logs how many contracts were on offer at prices that still clear the rule.
- After an event ends: Kalshi's results and the archive's own count for the period.
Public data only: no keys, no account, no orders. Scored offline by research_lab code/c457f_score.py (hashed before launch).
State (branch state-c457f):
- posts.jsonl (seeded from the research_lab C457 archive);
- checkpoints/YYYY-MM.jsonl, missed.jsonl, settlements.jsonl;
- state.json, status.json, logs/YYYY-MM.log.
Usage: python3 logger.py STATE_DIR | python3 logger.py --selftest"""
import base64, bisect, glob, html, json, math, os, re, shutil, sys, time, traceback, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York"); HERE = os.path.dirname(os.path.abspath(__file__))
API = "https://api.elections.kalshi.com/trade-api/v2"; UA = {"User-Agent": "research-client/1.0"}
ARCHIVE = "https://www.trumpstruth.org/?sort=desc&per_page=100"; GAP = 3.0; OVERLAP = 48 * 3600; MAX_PAGES = 40
CFG = {"KXTRUTHSOCIAL": dict(step=6 * 3600, W=13, shift=7 * 86400),     # weekly: 6-h checkpoints, 13 prior weeks
       "KXTRUTHSOCIALD": dict(step=2 * 3600, W=91, shift=86400)}       # daily: 2-h checkpoints, 91 prior days
LOTS, THR, MULT, BIG, MAXLAG = 10, 0.05, 1.0, 10 ** 6, 90 * 60
END = datetime(2027, 3, 31, tzinfo=ET).timestamp()                     # no new checkpoints from here on; settlements continue
GIVE_UP = 10 * 86400                                                    # an event still unsettled 10 days after its end is recorded as incomplete
MON = {m: i + 1 for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])}
STATUS = re.compile(r'href="https://www\.trumpstruth\.org/statuses/(\d+)" class="status-info__meta-item"><time datetime="([^"]+)"')
CURSOR = re.compile(r'href="([^"]*[?&](?:amp;)?cursor=[^"]+)"')
STATE = None


# ---------------------------------------------------------------- the frozen C457 model (research_lab code/c457_analysis.py)
def ts(s):
    """ISO time to UTC epoch seconds (C457 ts). A time without an offset is read as UTC (the archive's cursor times are UTC)."""
    s = s.replace("Z", "+00:00").replace(" ", "T")
    if "." in s:
        head, rest = s.split(".", 1); i = 0
        while i < len(rest) and rest[i].isdigit():
            i += 1
        s = f"{head}.{(rest[:i] + '000000')[:6]}{rest[i:]}"
    d = datetime.fromisoformat(s)
    return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp()


def day(s):
    m = re.match(r"([A-Z][a-z]{2})[a-z]* (\d{1,2}), (\d{4})", s)
    return datetime(int(m.group(3)), MON[m.group(1)], int(m.group(2)), tzinfo=ET)


def period(rules):
    """(P0, P1) in UTC epoch s: ET midnight starting the first day to ET midnight after the last day."""
    m = re.search(r"from ([A-Z][a-z]+ \d{1,2}, \d{4}) to ([A-Z][a-z]+ \d{1,2}, \d{4})", rules)
    if m:
        a, b = day(m.group(1)), day(m.group(2))
    else:
        a = b = day(re.search(r" on ([A-Z][a-z]+ \d{1,2}, \d{4})", rules).group(1))
    return a.timestamp(), (b + timedelta(days=1)).timestamp()


def bounds(st, f, c):
    """Bracket [lo, hi] in posts from Kalshi's strike type: between is inclusive, below b is <= b - 1, above a is >= a + 1."""
    if st == "between":
        return int(round(f)), int(round(c))
    if st == "less":
        return 0, int(round(c)) - 1
    if st == "less_or_equal":
        return 0, int(round(c))
    if st == "greater":
        return int(round(f)) + 1, BIG
    if st == "greater_or_equal":
        return int(round(f)), BIG
    return None


def fee(p, mult=MULT):
    """Kalshi taker fee per contract for a 10-contract order: ceil(0.07 x mult x 10 x p x (1 - p) in cents) spread over 10."""
    return math.ceil(round(0.07 * mult * LOTS * p * (1 - p) * 100, 6)) / 100 / LOTS


def count(T, a, b):
    """Posts with a <= time < b (T sorted)."""
    return bisect.bisect_left(T, b) - bisect.bisect_left(T, a)


def fit(T, series, P0, P1, t):
    """Remaining-count distribution for [t, P1) from the same window in the W prior weeks / days.
    Returns (dist, trailing counts, sample variance); dist = (kind, a, b, m, v) exactly as C457's fit(..., 'nb')."""
    sh, W = CFG[series]["shift"], CFG[series]["W"]
    x = [count(T, t - k * sh, P1 - k * sh) for k in range(1, W + 1)]
    m = math.fsum(x) / W; v = math.fsum((xi - m) ** 2 for xi in x) / (W - 1)
    if v <= m or m <= 0:
        return ("pois", m, None, m, m), x, v
    r = m * m / (v - m)
    return ("nb", r, r / (r + m), m, v), x, v


def cdf(k, d):
    """P(K <= k) for d from fit(): Poisson(m), or negative binomial with size r and p = r / (r + m) (scipy's conventions).
    Summed in log space from k = 0 with the pmf recursion, which stays accurate for any size r."""
    if k < 0:
        return 0.0
    if k >= BIG // 2:
        return 1.0
    k = int(k)
    if d[0] == "pois":
        mu = d[1]
        if mu <= 0:
            return 1.0
        lmu = math.log(mu); lp = -mu; terms = [lp]
        for j in range(1, k + 1):
            lp += lmu - math.log(j); terms.append(lp)
    else:
        r, m = d[1], d[3]
        lq = math.log(m / (r + m)); lp = -r * math.log1p(m / r); terms = [lp]
        for j in range(1, k + 1):
            lp += math.log((j - 1 + r) / j) + lq; terms.append(lp)
    return min(1.0, math.fsum(math.exp(x) for x in terms))


def p_in(lo, hi, c, d):
    """Model price of a bracket: P(c + K in [lo, hi])."""
    if hi < c:
        return 0.0
    return max(0.0, min(1.0, cdf(hi - c, d) - cdf(max(lo - c, 0) - 1, d)))


def signals(P, bid, ask):
    """C457 trade rule for one market at one checkpoint: [(side, price, edge after fee)]."""
    out = []
    if ask is not None and 0 < ask < 1 and P - ask - fee(ask) >= THR:
        out.append(("yes", ask, P - ask - fee(ask)))
    if bid is not None and 0 < bid < 1 and bid - P - fee(1 - bid) >= THR:
        out.append(("no", round(1 - bid, 4), bid - P - fee(1 - bid)))
    return out


def capacity(P, side, b):
    """Contracts on the book at prices that still clear the rule (the edge falls as the price worsens, so stop at the first miss)."""
    n = 0.0
    if side == "yes":
        for no_px, q in b["no"]:                       # NO bids, best first: YES ask = 1 - NO bid
            ask = round(1 - no_px, 4)
            if not (0 < ask < 1 and P - ask - fee(ask) >= THR):
                break
            n += q
    else:
        for bid, q in b["yes"]:                        # YES bids, best first: NO costs 1 - bid
            if not (0 < bid < 1 and bid - P - fee(1 - bid) >= THR):
                break
            n += q
    return n


def pnl(side, px, result):
    """Paper P&L per contract at settlement, after the fee."""
    y = 1.0 if result == "yes" else 0.0
    return (y if side == "yes" else 1.0 - y) - px - fee(px)


# ---------------------------------------------------------------- public data
def get(url):
    """Kalshi JSON, or None after three failed tries."""
    for k in range(3):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20).read())
        except urllib.error.HTTPError as e:
            if e.code in (400, 404):
                return None
            time.sleep(1 + 2 * k)
        except Exception:  # noqa: BLE001
            time.sleep(1 + 2 * k)
    return None


def fetch(url):
    """An archive page, or None."""
    for k in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and k < 2:
                time.sleep(15 * (k + 1)); continue
            return None
        except Exception:  # noqa: BLE001
            if k == 2:
                return None
            time.sleep(10)
    return None


def parse_page(h):
    """Statuses [(id, time, retruth)] and the next page (url, cursor time), read exactly as C457's crawler read them."""
    marks = list(STATUS.finditer(h)); out = []
    for i, m in enumerate(marks):
        block = h[m.start(): marks[i + 1].start() if i + 1 < len(marks) else len(h)]
        out.append((int(m.group(1)), m.group(2), bool(re.search(r"(?i)retruth", block[:3000]))))
    nxt = None
    for x in (html.unescape(x) for x in CURSOR.findall(h) if "sort=desc" in x):
        c = x.split("cursor=")[1]; c += "=" * (-len(c) % 4)
        try:
            cur = json.loads(base64.urlsafe_b64decode(c))
        except Exception:  # noqa: BLE001
            continue
        if cur.get("_pointsToNextItems"):
            nxt = (x, cur["status_created_at"])
    return out, nxt


def crawl(posts, now, fetch_fn=None):
    """Add new archive statuses to posts (id -> record), paging back until the next page is older than the newest stored post
    minus 48 h. The first sighting of an id wins, as in C457."""
    fetch_fn = fetch_fn or fetch
    newest = min(now, max((p["ts"] for p in posts.values()), default=now - 120 * 86400))
    stop, url, pages, added, new, why = newest - OVERLAP, ARCHIVE, 0, 0, [], "page cap"
    while url and pages < MAX_PAGES:
        if pages:
            time.sleep(GAP)
        h = fetch_fn(url); pages += 1
        if h is None:
            return dict(ok=False, pages=pages, added=added, error="fetch failed"), new
        try:                                           # an unreadable time fails the crawl: never count from a partial page
            sts, nxt = parse_page(h); rows = [(sid, t, rt, ts(t)) for sid, t, rt in sts]; nxt_t = ts(nxt[1]) if nxt else None
        except Exception as e:  # noqa: BLE001
            return dict(ok=False, pages=pages, added=added, error=f"unreadable page: {e}"[:200]), new
        if not rows:
            return dict(ok=False, pages=pages, added=added, error="no statuses on the page"), new
        for sid, t, rt, t_s in rows:
            if sid not in posts:
                p = dict(id=sid, t=t, retruth=rt, seen=round(now, 1)); new.append(dict(p)); p["ts"] = t_s; posts[sid] = p; added += 1
        if nxt is None:
            url, why = None, "no next page"
        elif nxt_t < stop:
            url, why = None, "reached overlap"
        else:
            url = nxt[0]
    return dict(ok=True, pages=pages, added=added, stopped=why), new


def open_markets(s):
    """Open markets of one series, or None if Kalshi did not answer."""
    out, cur = [], ""
    for _ in range(20):
        d = get(f"{API}/markets?series_ticker={s}&status=open&limit=1000" + (f"&cursor={cur}" if cur else ""))
        if d is None:
            return None
        out += d.get("markets") or []
        cur = d.get("cursor")
        if not cur or not d.get("markets"):
            break
    return out


def book(ticker):
    """Live order book: best bid / ask, their sizes, and all levels best first (the /markets list is a ~15-s cache)."""
    d = get(f"{API}/markets/{ticker}/orderbook")
    try:
        o = d["orderbook_fp"]
        yb = sorted(((float(p), float(q)) for p, q in o.get("yes_dollars") or []), reverse=True)
        nb = sorted(((float(p), float(q)) for p, q in o.get("no_dollars") or []), reverse=True)
    except Exception:  # noqa: BLE001  (no answer, or a format this parser does not know: no quote)
        return None
    return dict(bid=yb[0][0] if yb else None, ask=round(1 - nb[0][0], 4) if nb else None, bid_size=yb[0][1] if yb else 0.0,
                ask_size=nb[0][1] if nb else 0.0, yes=yb, no=nb, read_time=round(time.time(), 3))


def current_events(ms, now):
    """Events of one series whose period contains now: {event: {P0, P1, opened, markets: [{ticker, lo, hi}]}}."""
    ev = {}
    for m in ms:
        try:
            P0, P1 = period(m["rules_primary"]); b = bounds(m.get("strike_type"), m.get("floor_strike"), m.get("cap_strike"))
            opened, et, tk = ts(m["open_time"]), m["event_ticker"], m["ticker"]
        except Exception:  # noqa: BLE001
            log(f"cannot parse {m.get('ticker')}: {str(m.get('rules_primary'))[:120]}"); continue
        if b is None:
            continue
        e = ev.setdefault(et, dict(P0=P0, P1=P1, opened=opened, markets=[]))
        if (P0, P1) != (e["P0"], e["P1"]):
            log(f"{tk}: period differs from its event's; skipped"); continue
        e["opened"] = min(e["opened"], opened); e["markets"].append(dict(ticker=tk, lo=b[0], hi=b[1]))
    return {k: v for k, v in ev.items() if v["P0"] <= now < v["P1"]}


# ---------------------------------------------------------------- state
def path(*a):
    return os.path.join(STATE, *a)


def log(msg):
    line = f"{datetime.now(ET):%Y-%m-%d %H:%M:%S} ET {msg}"; print(line, flush=True)
    if STATE:
        os.makedirs(path("logs"), exist_ok=True)
        with open(path("logs", datetime.now(ET).strftime("%Y-%m") + ".log"), "a") as f:
            f.write(line + "\n")


def jsonl(p):
    if not os.path.exists(p):
        return []
    return [json.loads(x) for x in open(p) if x.strip()]


def append(rel, rec):
    p = path(rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "a") as f:
        f.write(json.dumps(rec, separators=(",", ":")) + "\n")


def write_json(rel, obj):
    tmp = path(rel + ".tmp")
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=1)
    os.replace(tmp, path(rel))


def load_posts():
    p = path("posts.jsonl")
    if not os.path.exists(p):
        shutil.copyfile(os.path.join(HERE, "seed_posts.jsonl"), p)
    posts = {}
    for x in jsonl(p):
        x["ts"] = ts(x["t"]); posts.setdefault(x["id"], x)
    return posts


def month(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m")


# ---------------------------------------------------------------- one run
def process(S, e, ev, cp, T, newest, crawl_info, traded):
    """Price one checkpoint and log its paper trades. Returns the record, or None if no order book could be read."""
    t = time.time(); P0, P1 = ev["P0"], ev["P1"]
    c = count(T, P0, t); d, x, v = fit(T, S, P0, P1, t)
    tickers = [m["ticker"] for m in ev["markets"]]
    with ThreadPoolExecutor(max_workers=6) as pool:
        books = dict(zip(tickers, pool.map(book, tickers)))
    if not any(books.values()):
        log(f"{e} checkpoint {datetime.fromtimestamp(cp, ET):%m-%d %H:%M}: no order book could be read; will retry"); return None
    s = (get(f"{API}/series/{S}") or {}).get("series") or {}
    rows, trades = [], []
    for m in sorted(ev["markets"], key=lambda z: z["lo"]):
        P = p_in(m["lo"], m["hi"], c, d); b = books[m["ticker"]]
        row = dict(ticker=m["ticker"], lo=m["lo"], hi=None if m["hi"] >= BIG else m["hi"], model=round(P, 6))
        if b is None:
            row["book"] = None; rows.append(row); continue
        row.update(bid=b["bid"], ask=b["ask"], bid_size=b["bid_size"], ask_size=b["ask_size"], yes=b["yes"][:10], no=b["no"][:10],
                   read_time=b["read_time"])
        for side, px, edge in signals(P, b["bid"], b["ask"]):
            if (m["ticker"], side) in traded:
                continue
            traded.add((m["ticker"], side))
            trades.append(dict(ticker=m["ticker"], side=side, px=px, fee=round(fee(px), 6), edge=round(edge, 6), model=round(P, 6),
                               top_size=b["ask_size"] if side == "yes" else b["bid_size"], capacity=capacity(P, side, b), lots=LOTS))
        rows.append(row)
    rec = dict(kind="checkpoint", series=S, event=e, P0=P0, P1=P1, opened=ev["opened"], cp=cp, t=round(t, 3), lag_s=round(t - cp, 1),
               count=c, trailing=x, mean=d[3], var=v, dist=[d[0], d[1], d[2]], posts=len(T), newest_post=newest, crawl=crawl_info,
               fee_type=s.get("fee_type"), fee_multiplier=s.get("fee_multiplier"), markets=rows, trades=trades)
    append(f"checkpoints/{month(t)}.jsonl", rec)
    log(f"{e} checkpoint {datetime.fromtimestamp(cp, ET):%m-%d %H:%M} ET (lag {t - cp:.0f} s): count {c}, model mean +{d[3]:.1f} "
        f"({d[0]}), books {sum(1 for b in books.values() if b)}/{len(books)}, trades {len(trades)}")
    return rec


def settle(e, info, M, T, now):
    """Kalshi's results for one ended event, the archive's count for its period, and the paper P&L of its trades."""
    res = {m["ticker"]: m.get("result") or "" for m in M}
    n = count(T, info["P0"], info["P1"]); win = []
    for m in M:
        if m.get("result") == "yes":
            b = bounds(m.get("strike_type"), m.get("floor_strike"), m.get("cap_strike"))
            win.append(dict(ticker=m["ticker"], lo=b[0] if b else None, hi=(None if b[1] >= BIG else b[1]) if b else None))
    inside = any(w["lo"] is not None and w["lo"] <= n <= (BIG if w["hi"] is None else w["hi"]) for w in win)
    tr = [dict(x, result=res.get(x["ticker"], ""),
               pnl=round(pnl(x["side"], x["px"], res[x["ticker"]]), 6) if res.get(x["ticker"]) in ("yes", "no") else None)
          for x in info["trades"]]
    rec = dict(kind="settlement", event=e, series=info["series"], P0=info["P0"], P1=info["P1"], checked=round(now, 3),
               complete=bool(M) and all(r in ("yes", "no") for r in res.values()), results=res, archive_count=n, winners=win,
               archive_in_winner=inside, trades=tr)
    append("settlements.jsonl", rec)
    done = [x["pnl"] for x in tr if x["pnl"] is not None]
    log(f"{e} settled: archive count {n}, winner {[(w['lo'], w['hi']) for w in win]}, in bracket {inside}, trades {len(tr)}, "
        f"P&L {100 * sum(done):+.1f}c per contract-set")
    return rec


def status(st, posts, recs, missed, setts, now):
    tr = [x for s in setts for x in s["trades"] if x["pnl"] is not None]
    by = {S: dict(checkpoints=sum(r["series"] == S for r in recs), trades=sum(len(r["trades"]) for r in recs if r["series"] == S))
          for S in CFG}
    write_json("status.json", dict(
        updated=datetime.fromtimestamp(now, ET).isoformat(timespec="seconds"),
        launch=datetime.fromtimestamp(st["launch"], ET).isoformat(timespec="seconds"),
        posts=len(posts), newest_post=max(posts.values(), key=lambda p: p["ts"])["t"] if posts else None, by_series=by,
        missed=len(missed), settled_events=len(setts), settled_trades=len(tr),
        settled_mean_c=round(100 * sum(x["pnl"] for x in tr) / len(tr), 2) if tr else None,
        archive_in_winner=f"{sum(s['archive_in_winner'] for s in setts)}/{len(setts)}"))


def main(state):
    global STATE
    STATE = state; os.makedirs(state, exist_ok=True); now = time.time()
    st = json.load(open(path("state.json"))) if os.path.exists(path("state.json")) else {}
    if "launch" not in st:
        st["launch"] = round(now, 3); write_json("state.json", st); log("first run: launch time recorded")
    posts = load_posts()
    recs = [r for f in sorted(glob.glob(path("checkpoints", "*.jsonl"))) for r in jsonl(f)]
    missed, setts = jsonl(path("missed.jsonl")), jsonl(path("settlements.jsonl"))
    processed = {(r["event"], r["cp"]) for r in recs} | {(r["event"], r["cp"]) for r in missed}
    traded = {(x["ticker"], x["side"]) for r in recs for x in r["trades"]}; settled = {s["event"] for s in setts}
    due = []
    if now < END:
        for S, cfg in CFG.items():
            ms = open_markets(S)
            if ms is None:
                log(f"{S}: Kalshi market list unavailable"); continue
            for e, ev in current_events(ms, now).items():
                past = [cp for cp in range(int(ev["P0"]) + cfg["step"], int(ev["P1"]), cfg["step"]) if ev["opened"] <= cp <= now]
                for cp in past:
                    if (e, cp) in processed:
                        continue
                    if cp == past[-1] and now - cp <= MAXLAG:
                        due.append((S, e, ev, cp))
                    elif cp >= st["launch"]:
                        rec = dict(kind="missed", series=S, event=e, cp=cp, noticed=round(now, 3)); append("missed.jsonl", rec)
                        missed.append(rec); processed.add((e, cp))
                        log(f"{e} checkpoint {datetime.fromtimestamp(cp, ET):%m-%d %H:%M} ET missed")
    pending = {}
    for r in recs:
        if r["event"] not in settled and r["P1"] <= now:
            i = pending.setdefault(r["event"], dict(series=r["series"], P0=r["P0"], P1=r["P1"], trades=[]))
            i["trades"] += [dict(x, cp=r["cp"]) for x in r["trades"]]
    ready = {}
    for e, info in pending.items():
        d = get(f"{API}/markets?event_ticker={e}&limit=1000")
        M = (d or {}).get("markets") or []
        if (M and all(m.get("result") in ("yes", "no") for m in M)) or now > info["P1"] + GIVE_UP:
            ready[e] = M
    if due or ready:
        crawl_info, new = crawl(posts, now)
        if new:
            with open(path("posts.jsonl"), "a") as f:
                for p in new:
                    f.write(json.dumps(p, separators=(",", ":")) + "\n")
        T = sorted(p["ts"] for p in posts.values()); newest = max(posts.values(), key=lambda p: p["ts"])["t"]
        if not crawl_info["ok"]:
            log(f"post archive unavailable ({crawl_info.get('error')}); {len(due)} checkpoint(s) and {len(ready)} settlement(s) wait")
        else:
            for S, e, ev, cp in due:
                r = process(S, e, ev, cp, T, newest, crawl_info, traded)
                if r:
                    recs.append(r)
            for e, M in ready.items():
                setts.append(settle(e, pending[e], M, T, time.time()))
    status(st, posts, recs, missed, setts, time.time())
    log(f"run done: due {len(due)}, settled {len(ready)}, posts {len(posts)}")


# ---------------------------------------------------------------- self-test (no network)
def selftest():
    assert fee(0.95) == 0.004 and fee(0.99) == 0.001 and fee(0.5) == 0.018 and fee(0.85) == 0.009 and fee(0.14) == 0.009
    assert bounds("between", 80, 99) == (80, 99) and bounds("less", None, 60) == (0, 59) and bounds("greater", 159, None) == (160, BIG)
    assert bounds("greater_or_equal", 160, None) == (160, BIG) and bounds("less_or_equal", None, 5) == (0, 5) and bounds("x", 1, 2) is None
    P0, P1 = period("If the number of Truth Social posts by Donald Trump from Nov 29, 2026 to Dec 5, 2026 is below 60, then ...")
    assert (P0, P1) == (datetime(2026, 11, 29, tzinfo=ET).timestamp(), datetime(2026, 12, 6, tzinfo=ET).timestamp()) and P1 - P0 == 7 * 86400
    P0, P1 = period("If the number of Truth Social posts by Donald Trump on Nov 30, 2026 is below 5, then the market resolves to Yes.")
    assert P0 == ts("2026-11-30T05:00:00Z") and P1 == ts("2026-12-01T05:00:00Z")
    P0, P1 = period("... on Mar 14, 2027 is ...")                                  # 23-hour DST day
    assert P1 - P0 == 23 * 3600
    assert ts("2026-11-21 21:09:08") == ts("2026-11-21T21:09:08+00:00") == ts("2026-11-21T21:09:08.000Z")
    # cdf against scipy 1.18.1 (poisson.cdf, nbinom.cdf), from research_lab code/c457f_check.py
    r = 3.0258449982593842; m = 182.76923076923077
    ref = [(("pois", 2.0, None, 2.0, 2.0), 1, 0.40600584970983811), (("nb", 2.0, 0.5, 2.0, 6.0), 1, 0.5),
           (("nb", r, r / (r + m), m, 11222.52564102564), 150, 0.44878859516431957),
           (("pois", 350.0, None, 350.0, 350.0), 340, 0.3081266955870271),
           (("nb", 2.5e7, 2.5e7 / (2.5e7 + 50), 50.0, 50.0001), 45, 0.26686670315967703), (("pois", 0.0, None, 0.0, 0.0), 0, 1.0)]
    for d, k, want in ref:
        assert abs(cdf(k, d) - want) < 1e-10, (d, k, cdf(k, d), want)
    d = ("nb", 2.0, 0.5, 2.0, 6.0); close = lambda a, b: abs(a - b) < 1e-12
    assert cdf(-1, d) == 0.0 and cdf(BIG, d) == 1.0 and close(p_in(0, 0, 0, d), 0.25) and close(p_in(5, BIG, 3, d), 0.5)
    assert p_in(0, 4, 5, d) == 0.0 and close(sum(p_in(a, a + 4, 10, d) for a in range(10, 400, 5)), 1.0)
    T = sorted([0.0, 10.0, 20.0, 30.0]); assert count(T, 0, 20) == 2 and count(T, 10, 10.5) == 1 and count(T, 31, 40) == 0
    assert signals(0.30, 0.10, 0.20) == [("yes", 0.20, 0.30 - 0.20 - fee(0.20))]
    assert [s[:2] for s in signals(0.07, 0.15, 0.18)] == [("no", 0.85)] and signals(0.2, 0.18, 0.22) == []
    assert signals(0.5, None, None) == [] and signals(0.99, 0.0, 1.0) == []
    b = dict(no=[(0.80, 5.0), (0.79, 7.0), (0.70, 100.0)], yes=[(0.15, 3.0), (0.12, 4.0)])     # YES asks 0.20, 0.21, 0.30
    assert capacity(0.30, "yes", b) == 12.0 and capacity(0.05, "no", b) == 7.0 and capacity(0.20, "no", b) == 0.0
    assert close(pnl("yes", 0.14, "no"), -0.149) and close(pnl("no", 0.85, "no"), 0.141) and close(pnl("no", 0.85, "yes"), -0.859)
    assert close(pnl("yes", 0.14, "yes"), 0.851)

    def page(items, cursor=None):
        h = "".join(f'<a href="https://www.trumpstruth.org/statuses/{i}" class="status-info__meta-item"><time datetime="{t}">x</a>{extra}'
                    for i, t, extra in items)
        if cursor:
            c = base64.urlsafe_b64encode(json.dumps(dict(status_created_at=cursor, _pointsToNextItems=True)).encode()).decode().rstrip("=")
            h += f'<a href="https://www.trumpstruth.org?sort=desc&amp;per_page=100&amp;cursor={c}">Next</a>'
        return h
    p1 = page([(3, "2026-11-30T21:47:59+00:00", " ReTruth "), (2, "2026-11-30T15:15:22+00:00", ""),
               (3, "2026-11-30T21:47:59+00:00", "")], cursor="2026-11-30 15:15:22")
    p2 = page([(1, "2026-11-28T01:00:00+00:00", ""), (9, "2026-10-01T00:00:00+00:00", "")], cursor="2026-11-28 01:00:00")
    sts, nxt = parse_page(p1)
    assert sts == [(3, "2026-11-30T21:47:59+00:00", True), (2, "2026-11-30T15:15:22+00:00", False), (3, "2026-11-30T21:47:59+00:00", False)]
    assert nxt[0].startswith("https://www.trumpstruth.org?sort=desc&per_page=100&cursor=") and ts(nxt[1]) == ts("2026-11-30T15:15:22Z")
    posts = {2: dict(id=2, t="2026-11-30T15:15:22+00:00", ts=ts("2026-11-30T15:15:22Z"), retruth=False)}
    global GAP
    gap, GAP = GAP, 0.0
    info, new = crawl(posts, ts("2026-12-01T00:00:00Z"), fetch_fn=lambda u: p1 if u == ARCHIVE else p2)
    GAP = gap        # stop = newest stored (11-30 15:15) - 48 h, so page 2 is read and its cursor (11-28 01:00) ends the crawl
    assert info == dict(ok=True, pages=2, added=3, stopped="reached overlap") and [p["id"] for p in new] == [3, 1, 9]
    assert posts[3]["retruth"] and not posts[1]["retruth"] and sorted(posts) == [1, 2, 3, 9]
    assert crawl({}, 0.0, fetch_fn=lambda u: None)[0]["ok"] is False and crawl({}, 0.0, fetch_fn=lambda u: "<html/>")[0]["ok"] is False
    for bad in (page([(5, "2026-11-30T21:47:59+00:00", "")], cursor="not a time"), page([(5, "garbage", "")])):
        posts = {}; info, new = crawl(posts, 0.0, fetch_fn=lambda u: bad)
        assert not info["ok"] and info["error"].startswith("unreadable page") and not new and not posts
    T = [float(i) for i in range(0, 14 * 7 * 86400, 3600)]                       # one post an hour: Poisson, mean 24 per day
    d, x, v = fit(T, "KXTRUTHSOCIALD", 91 * 86400, 92 * 86400, 91 * 86400 + 3600)
    assert d[0] == "pois" and x == [23] * 91 and d[3] == 23 and v == 0
    print("selftest OK")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--selftest":
        selftest()
    else:
        try:
            main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "state"))
        except Exception:  # noqa: BLE001
            log("ERROR " + traceback.format_exc().replace("\n", " | ")); sys.exit(1)
