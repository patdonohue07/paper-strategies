"""Offline tests for ci/shop_monitor.py (python3 ci/test_shop_monitor.py, or pytest)."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import shop_monitor as m  # noqa: E402

NOW = 1_800_000_000
FORM = b'<html><form id="order" data-key="x"></form></html>'


def feed(hours_ago):
    from datetime import datetime, timezone
    if hours_ago is None:
        return b"<feed><published>2026-12-01T00:00:00+00:00</published></feed>"
    t = datetime.fromtimestamp(NOW - hours_ago * 3600, timezone.utc).isoformat()
    return f"<feed><published>2026-01-01T00:00:00+00:00</published><entry><published>{t}</published></entry></feed>".encode()


def fake(health=None, pages=None, yt=None, slow=0.1):
    health = health if health is not None else {"ok": True, "mode": "live", "available": list(m.PRODUCTS)}
    pages = pages or {}
    yt = yt or {}

    def fetch(url, method="GET", timeout=20):
        if url.endswith("/health"):
            return (200, json.dumps(health).encode(), slow) if health != "down" else (0, b"", 20)
        for p in list(m.PRODUCTS) + ["prop-cost-check"]:
            if url.endswith("/" + p):
                return pages.get(p, (200, FORM, slow))
        if url.rstrip("/").endswith(("donohuecapital.com", "secondprinthomes", "resetreceipt", "beyondthepremium")):
            return pages.get("hub", (200, b"<html>hub</html>", slow))
        if "youtube.com" in url:
            brand = next(b for b, c in m.CHANNELS.items() if c in url)
            return 200, feed(yt.get(brand, 3)), 0.2
        return 200, b"", 0.1
    return fetch


def levels(results):
    return {r["name"]: r["level"] for r in results}


def test_all_good():
    r = m.run(fetch=fake(), cert_days=lambda h: 80, now=NOW)
    assert set(levels(r).values()) == {"ok"}
    assert m.summary(r, __import__("datetime").datetime(2026, 12, 16))[0] == "ok"


def test_shop_down_and_missing_product_fail():
    r = m.run(fetch=fake(health="down"), cert_days=lambda h: 80, now=NOW)
    assert levels(r)["shop health"] == "fail"
    r = m.run(fetch=fake(health={"ok": True, "mode": "live", "available": ["housing"]}), cert_days=lambda h: 80, now=NOW)
    assert levels(r)["shop health"] == "fail" and "prop" in r[0]["detail"]
    r = m.run(fetch=fake(health={"ok": True, "mode": "demo", "available": list(m.PRODUCTS)}), cert_days=lambda h: 80, now=NOW)
    assert levels(r)["shop health"] == "fail"


def test_page_without_order_form_fails():
    r = m.run(fetch=fake(pages={"prop": (200, b"<html>maintenance</html>", 0.1), "options": (502, b"", 0.1)}),
              cert_days=lambda h: 80, now=NOW)
    lv = levels(r)
    assert lv["/prop page"] == "fail" and lv["/options page"] == "fail" and lv["/housing page"] == "ok"
    assert m.summary(r, __import__("datetime").datetime(2026, 12, 16))[0] == "fail"


def test_certificate_and_cadence_levels():
    r = m.run(fetch=fake(yt={"prop": None, "options": 50}), cert_days=lambda h: 10, now=NOW)
    lv = levels(r)
    assert lv["certificate"] == "warn" and lv["YouTube prop"] == "warn" and lv["YouTube options"] == "warn"
    assert lv["YouTube housing"] == "ok"
    assert levels(m.run(fetch=fake(), cert_days=lambda h: 3, now=NOW))["certificate"] == "fail"

    def broken(host):
        raise OSError("refused")
    assert levels(m.run(fetch=fake(), cert_days=broken, now=NOW))["certificate"] == "fail"


def test_slow_is_a_warning():
    r = m.run(fetch=fake(slow=9), cert_days=lambda h: 80, now=NOW)
    assert levels(r)["shop health"] == "warn" and levels(r)["/housing page"] == "warn"


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)


def test_published_offers_and_brand_pages_are_checked():
    h = {"ok": True, "mode": "live", "available": list(m.PRODUCTS) + ["prop-cost-check"]}
    lv = levels(m.run(fetch=fake(health=h), cert_days=lambda h: 80, now=NOW))
    assert lv["/prop-cost-check page"] == "ok" and lv["/resetreceipt page"] == "ok" and lv["/ page"] == "ok"
    lv = levels(m.run(fetch=fake(health=h, pages={"prop-cost-check": (200, b"<html>gone</html>", 0.1)}),
                      cert_days=lambda h: 80, now=NOW))
    assert lv["/prop-cost-check page"] == "fail"
    lv = levels(m.run(fetch=fake(health=h, pages={"hub": (502, b"", 0.1)}), cert_days=lambda h: 80, now=NOW))
    assert lv["/resetreceipt page"] == "fail"
