"""Paper Strategies shop monitor. Runs on GitHub Actions every 30 minutes, so it keeps
checking while the Mac sleeps. Public endpoints only: no keys, no orders, no logins.

  fail  -> the shop cannot sell (down, product missing, checkout form gone, certificate expiring)
  warn  -> worth a look (slow, sample page gone, no new YouTube video for a while)

Writes a JSON report (argv[1], default shop-monitor.json) and a Markdown summary; exits 1 on any fail.
The workflow opens one "Shop monitor alert" issue on fail and closes it once everything passes.
"""
import json
import os
import re
import socket
import ssl
import sys
import time
import urllib.request
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError

SHOP = "shop.donohuecapital.com"
PRODUCTS = ("housing", "prop", "options")
SAMPLES = "https://patdonohue07.github.io/paper-strategies-samples/"
SAMPLE_FILES = ("housing.mp4", "prop.html", "options.html", "oauth.html")
CHANNELS = {  # brand -> YouTube channel id; one video a day is queued per channel
    "housing": "UC2KLC473MBtlhIvVFW2HDvw",
    "prop": "UCLS4Idpbjvlj8PsWpfn4PtQ",
    "options": "UCZEQJ6tSWBjdQfVaebmgasA",
}
SLOW_S = 5.0
CERT_WARN_DAYS, CERT_FAIL_DAYS = 21, 7
YOUTUBE_STALE_H = 36
UA = "paper-strategies-shop-monitor/1.0"


def fetch(url, method="GET", timeout=20):
    """(status, body_bytes, seconds). Status 0 means unreachable."""
    req = urllib.request.Request(url, method=method, headers={"User-Agent": UA})
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            body = res.read() if method == "GET" else b""
            return res.status, body, time.monotonic() - t0
    except HTTPError as exc:
        return exc.code, b"", time.monotonic() - t0
    except (URLError, socket.timeout, ConnectionError, ssl.SSLError):
        return 0, b"", time.monotonic() - t0


def cert_days(host, now=None):
    ctx = ssl.create_default_context()
    with socket.create_connection((host, 443), timeout=15) as sock:
        with ctx.wrap_socket(sock, server_hostname=host) as tls:
            end = ssl.cert_time_to_seconds(tls.getpeercert()["notAfter"])
    return (end - (now or time.time())) / 86400


def check(name, level, detail):
    return {"name": name, "level": level, "detail": detail}


def run(fetch=fetch, cert_days=cert_days, now=None):
    now = now or time.time()
    out = []
    status, body, secs = fetch(f"https://{SHOP}/health")
    health = None
    if status == 200:
        try:
            health = json.loads(body)
        except ValueError:
            health = None
    if not isinstance(health, dict):
        out.append(check("shop health", "fail", f"/health answered HTTP {status or 'unreachable'}"))
    else:
        missing = [p for p in PRODUCTS if p not in (health.get("available") or [])]
        if not health.get("ok") or health.get("mode") != "live":
            out.append(check("shop health", "fail", f"ok={health.get('ok')} mode={health.get('mode')}"))
        elif missing:
            out.append(check("shop health", "fail", "not for sale: " + ", ".join(missing)))
        else:
            out.append(check("shop health", "warn" if secs > SLOW_S else "ok",
                             f"live, {len(PRODUCTS)} products, {secs:.1f} s"))
    offers = [k for k in (health.get("available") or []) if k not in PRODUCTS] if isinstance(health, dict) else []
    for page in ("", "secondprinthomes", "resetreceipt", "beyondthepremium"):
        status, _, secs = fetch(f"https://{SHOP}/{page}")
        out.append(check(f"/{page} page", "ok" if status == 200 and secs <= SLOW_S else "warn" if status == 200 else "fail",
                         f"HTTP {status or 'unreachable'}, {secs:.1f} s"))
    for p in PRODUCTS + tuple(offers):
        status, body, secs = fetch(f"https://{SHOP}/{p}")
        if status != 200:
            out.append(check(f"/{p} page", "fail", f"HTTP {status or 'unreachable'}"))
        elif not re.search(rb'<form[^>]*id="order"', body):
            out.append(check(f"/{p} page", "fail", "order form missing"))
        else:
            out.append(check(f"/{p} page", "warn" if secs > SLOW_S else "ok", f"order form, {secs:.1f} s"))
    try:
        days = cert_days(SHOP)
        level = "fail" if days < CERT_FAIL_DAYS else "warn" if days < CERT_WARN_DAYS else "ok"
        out.append(check("certificate", level, f"{days:.0f} days left"))
    except (OSError, ssl.SSLError, KeyError, ValueError) as exc:
        out.append(check("certificate", "fail", f"TLS check failed ({type(exc).__name__})"))
    for f in SAMPLE_FILES:
        status, _, _ = fetch(SAMPLES + f, method="HEAD")
        out.append(check(f"sample {f}", "ok" if status == 200 else "warn", f"HTTP {status or 'unreachable'}"))
    for brand, cid in CHANNELS.items():
        status, body, _ = fetch(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}")
        if status != 200:
            out.append(check(f"YouTube {brand}", "warn", f"feed HTTP {status or 'unreachable'}"))
            continue
        stamps = re.findall(rb"<entry>.*?<published>([^<]+)</published>", body, re.S)
        if not stamps:
            out.append(check(f"YouTube {brand}", "warn", "no public videos yet"))
            continue
        latest = max(datetime.fromisoformat(s.decode()).timestamp() for s in stamps)
        hours = (now - latest) / 3600
        out.append(check(f"YouTube {brand}", "warn" if hours > YOUTUBE_STALE_H else "ok",
                         f"latest video {hours:.0f} h ago, {len(stamps)} in feed"))
    return out


def summary(results, when):
    icon = {"ok": "✅", "warn": "⚠️", "fail": "❌"}
    worst = "fail" if any(r["level"] == "fail" for r in results) else \
        "warn" if any(r["level"] == "warn" for r in results) else "ok"
    lines = [f"**Shop monitor {icon[worst]} {worst.upper()}** · {when:%Y-%m-%d %H:%M} UTC", "",
             "| | Check | Detail |", "|---|---|---|"]
    lines += [f"| {icon[r['level']]} | {r['name']} | {r['detail']} |" for r in results]
    return worst, "\n".join(lines) + "\n"


def main(argv):
    path = argv[1] if len(argv) > 1 else "shop-monitor.json"
    when = datetime.now(timezone.utc)
    results = run()
    worst, text = summary(results, when)
    with open(path, "w") as f:
        json.dump({"time": int(when.timestamp()), "status": worst, "checks": results}, f, indent=2)
    with open(os.path.splitext(path)[0] + ".md", "w") as f:
        f.write(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(text)
    print(text)
    return 1 if worst == "fail" else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
