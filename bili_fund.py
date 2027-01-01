"""C90 BILI pre-open ADR parity forward paper test. Shares the bond fund's Alpaca PAPER account (~/.alpaca_paper); trades only BILI, fixed $100k notional, flat overnight.
Usage: python3 bili_fund.py entry|exit [--live] [--done]   (default dry run: computes and logs, sends nothing). Standard library only.
--done only answers whether today's live entry/exit is finished (exit status 0) or still has to run (1): no API call, nothing sent.
v2.4 2026-12-01, execution fixes only (signal, size and the exit at the close minus 45 minutes are unchanged):
- Early-close days: the exit runs 45 minutes before the 13:00 close (bili-halfday.yml at 12:15, retry 12:32). It used to run at
  15:15, after the close, so the order waited for the next open (the 2026-11-27 exit filled 11-30 at 09:34) and blocked that day's entry.
- A run that sent no order, because the broker refused it or the signal's data were missing, is retried at the next slot; before,
  any logged attempt counted as done. Client order ids (c90e-/c90x-YYYYMMDD-aN) stop a retry from doubling an order.
- The broker's error text, and any position or open order still there before an entry, are logged (row note and bili_notes.log)."""
import os, re, sys, json, csv, math, statistics, urllib.request, urllib.error
from datetime import datetime, date, timedelta, timezone
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__)); LIVE = "--live" in sys.argv
MODE = "exit" if "exit" in sys.argv else "entry"
CFG = {"sym": "BILI", "hk": "9626.HK", "fx": "HKD=X", "shares_per_adr": 1.0, "thresh": 0.01, "win": 252, "min_obs": 126, "notional": 100000.0}
UA = {"User-Agent": "student-research-script/1.0"}
NOW = datetime.fromisoformat(os.environ["C90_NOW"]) if os.environ.get("C90_NOW") else datetime.now()   # C90_NOW: offline tests only
today = NOW.date()
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
def today_rows():   # today's LIVE-PAPER rows of this mode's log
    p = os.path.join(HERE, "bili_exits.csv" if MODE == "exit" else "bili_entries.csv")
    if not (LIVE and os.path.exists(p)): return []
    with open(p, newline="") as f: return [r for r in csv.DictReader(f) if (r.get("ts") or "").startswith(str(today)) and r.get("mode") == "LIVE-PAPER"]
def finished(r):   # an order went in, or none was needed: nothing held (exit), or a computed signal with no order (entry)
    o = r.get("order") or ""
    return bool(UUID.fullmatch(o)) or (o == "none" if MODE == "exit" else (o == "" and (r.get("gap") or "") != ""))
prev = today_rows(); fin = next((r for r in prev if finished(r)), None)
if "--done" in sys.argv: sys.exit(0 if fin else 1)
if fin: print(f"BILI {MODE} already ran today at {fin['ts'][11:19]} (order {fin.get('order') or 'none needed'})"); sys.exit(0)
attempt = len(prev) + 1
def keys(p):
    p = os.path.expanduser(p); return dict(l.strip().split("=", 1) for l in open(p) if "=" in l) if os.path.exists(p) else None
kv = keys("~/.alpaca_paper")
if kv is None: raise SystemExit("no ~/.alpaca_paper keys found")
BASE = kv.get("APCA_BASE", "")
if BASE.rstrip("/") != "https://paper-api.alpaca.markets": raise SystemExit("refusing: base URL is not the Alpaca PAPER endpoint")
hdr = lambda k: {"APCA-API-KEY-ID": k["APCA_API_KEY_ID"], "APCA-API-SECRET-KEY": k["APCA_API_SECRET_KEY"], "Content-Type": "application/json"}
H = hdr(kv)
def api(method, url, body=None, h=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, headers=h or H, method=method)
    try: return json.loads(urllib.request.urlopen(req, timeout=30).read() or b"null")
    except urllib.error.HTTPError as e: return {"error": e.code, "body": e.read().decode()[:300]}
def errtext(r):   # the broker's refusal on one line
    b = str(r.get("body") or "")
    try: b = json.loads(b).get("message") or b
    except Exception: pass
    return f"HTTP {r.get('error')}: {' '.join(str(b).split())[:160]}"
def note_log(msg):
    with open(os.path.join(HERE, "bili_notes.log" if LIVE else "dry_bili_notes.log"), "a") as f: f.write(f"{NOW.isoformat(timespec='seconds')} {MODE} attempt {attempt}: {msg}\n")
acct = api("GET", f"{BASE}/v2/account")
eq = float(acct.get("equity", 0))
def log(name, row):
    p = os.path.join(HERE, name if LIVE else "dry_" + name); new = not os.path.exists(p)
    with open(p, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        if new: w.writeheader()
        w.writerow(row)
cal = api("GET", f"{BASE}/v2/calendar?start={today - timedelta(days=10)}&end={today}")
if not (isinstance(cal, list) and cal and date.fromisoformat(cal[-1]["date"]) == today): print("not a US trading day"); sys.exit(0)
if MODE == "exit":
    close = str(cal[-1].get("close") or "16:00"); close = (close if ":" in close else close[:2] + ":" + close[2:4])[:5]   # "13:00" (or "1300")
    close_at = datetime.combine(today, datetime.strptime(close, "%H:%M").time())
    if LIVE and NOW < close_at - timedelta(minutes=60):   # v2.4: a 12:15 run on a normal day leaves the exit to 15:15
        print(f"BILI exit: today's close is {close}, so the exit runs from {close_at - timedelta(minutes=60):%H:%M}; nothing to do yet"); sys.exit(0)
    pos = api("GET", f"{BASE}/v2/positions/{CFG['sym']}")
    q = float(pos.get("qty", 0)) if isinstance(pos, dict) and "qty" in pos else 0.0
    res, notes = {}, []
    if q:
        o = {"symbol": CFG["sym"], "qty": str(abs(int(q))), "side": "sell" if q > 0 else "buy", "type": "market", "time_in_force": "day",
             "client_order_id": f"c90x-{today:%Y%m%d}-a{attempt}"}   # v2.2: Alpaca paper let MOC (cls) orders expire on 2026-11-05
        res = api("POST", f"{BASE}/v2/orders", o) if LIVE else {"dry_run": True}
        if NOW >= close_at: notes.append(f"sent after the {close} close, so it waits for the next open")
        if "error" in res: notes.append(errtext(res))
    oid = res.get("id") or res.get("error") or ("dry" if q else "none")
    log("bili_exits.csv", dict(ts=NOW.isoformat(timespec="seconds"), mode="LIVE-PAPER" if LIVE else "DRY", qty_held=q, order=oid,
                                entry_px=pos.get("avg_entry_price") if isinstance(pos, dict) else None))
    if notes or attempt > 1: note_log(f"held {q:g}, order {oid}" + "".join("; " + n for n in notes))
    print("exit", q, res.get("id") or res.get("error") or "", "; ".join(notes)); sys.exit(0)
# ---- entry: build the signal ----
def yahoo(sym):
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=2y&interval=1d"
    d = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30).read())["chart"]["result"][0]
    tz = ZoneInfo(d["meta"].get("exchangeTimezoneName") or "UTC")   # v2.3 2026-11-07: per-bar zone, not today's gmtoffset (HKD=X is London time,
    out = {}                                                           # so BST-era FX bars were dated a day early; HKD peg keeps the effect tiny)
    for t, c in zip(d["timestamp"], d["indicators"]["quote"][0]["close"]):
        if c is not None: out[datetime.fromtimestamp(t, tz).date()] = float(c)
    m = d["meta"]; rp, rt = m.get("regularMarketPrice"), m.get("regularMarketTime")   # latest close when the last daily bar is still blank
    if rp and rt:
        dd = datetime.fromtimestamp(rt, tz).date()
        if dd not in out: out[dd] = float(rp)
    return out
err = ""
try: hk, fx = yahoo(CFG["hk"]), yahoo(CFG["fx"])
except Exception as e: hk, fx, err = {}, {}, f"yahoo: {str(e)[:120]}"
b = api("GET", f"https://data.alpaca.markets/v2/stocks/{CFG['sym']}/bars?timeframe=1Day&start={(today - timedelta(days=500)).isoformat()}&end={(today - timedelta(days=1)).isoformat()}&adjustment=raw&feed=sip&limit=1000")
us = {date.fromisoformat(x["t"][:10]): (x["o"], x["c"]) for x in b.get("bars", [])} if isinstance(b, dict) else {}
fxd = sorted(fx)
def fx_before(d):   # last completed FX close strictly before date d
    prior = [x for x in fxd if x < d]; return fx[prior[-1]] if prior else None
def parity(d):
    if d not in hk: return None
    f = fx_before(d); return hk[d] * CFG["shares_per_adr"] / f if f else None
prem = [math.log(us[d][0] / parity(d)) for d in sorted(us) if parity(d)]
prem = prem[-CFG["win"]:]
p_today = parity(today); prior_close = us[max(us)][1] if us else None
sig, fc, gap, reason = 0, None, None, ""
if err: reason = err
elif p_today is None: reason = "no 9626.HK close dated today (HK holiday or data lag)"
elif len(prem) < CFG["min_obs"]: reason = f"only {len(prem)} premium observations"
else:
    fc = p_today * math.exp(statistics.median(prem)); gap = fc / prior_close - 1
    sig = 1 if gap > CFG["thresh"] else (-1 if gap < -CFG["thresh"] else 0)
p0 = api("GET", f"{BASE}/v2/positions/{CFG['sym']}"); held = float(p0["qty"]) if isinstance(p0, dict) and "qty" in p0 else 0.0   # v2.4: should be flat
oo = api("GET", f"{BASE}/v2/orders?status=open&symbols={CFG['sym']}"); n_open = len(oo) if isinstance(oo, list) else 0
order, note = None, ""
if sig:
    px = prior_close; qty = int(CFG["notional"] / px)
    if sig < 0:
        a = api("GET", f"{BASE}/v2/assets/{CFG['sym']}")
        if not (a.get("shortable") and a.get("easy_to_borrow")): note = "short skipped: not shortable/easy to borrow"; qty = 0
    if qty:
        o = {"symbol": CFG["sym"], "qty": str(qty), "side": "buy" if sig > 0 else "sell", "type": "market", "time_in_force": "day",
             "client_order_id": f"c90e-{today:%Y%m%d}-a{attempt}"}   # sent before the open, fills at the open (paper does not reliably fill opg)
        r = api("POST", f"{BASE}/v2/orders", o) if LIVE else {"dry_run": True}
        order = r.get("id") or r.get("error") or "dry"; note = note or f"{'long' if sig > 0 else 'short'} {qty}"
        if "error" in r: note += "; " + errtext(r)
extra = ([f"retry {attempt}"] if attempt > 1 else []) + ([f"before entry: held {held:g}, open orders {n_open}"] if held or n_open else [])
note = "; ".join(x for x in [note or reason] + extra if x)
md = [d for d in sorted(us) if parity(d)]
chk = f"{md[-1]}: parity {parity(md[-1]):.3f} vs US open {us[md[-1]][0]}" if md else ""
row = dict(ts=NOW.isoformat(timespec="seconds"), mode="LIVE-PAPER" if LIVE else "DRY", equity=round(eq, 2), hk_close=hk.get(today), fx_prior=fx_before(today) if fx else None,
           parity=round(p_today, 4) if p_today else None, median_prem=round(statistics.median(prem), 5) if prem else None, n_prem=len(prem),
           forecast_open=round(fc, 4) if fc else None, prior_close=prior_close, gap=round(gap, 5) if gap is not None else None, signal=sig, order=order, note=note, last_match=chk, hk_last=str(max(hk)) if hk else None)
log("bili_entries.csv", row); print(json.dumps(row, indent=1))
if extra or (order not in (None, "dry") and not UUID.fullmatch(str(order))) or (gap is None and sig == 0): note_log(f"signal {sig}, order {order}, {note}")
