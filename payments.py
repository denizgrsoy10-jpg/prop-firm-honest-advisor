"""
payments.py
-----------
Payment adapter for Candor RealityCheck.

  PAYMENT_MODE=mock  (default)  -> instant local success, no network, no keys.
                                   Lets the whole funnel be tested locally.
  PAYMENT_MODE=live             -> real Creem checkout. A report opens only after
                                   Creem confirms the buyer's license key.

How live unlocking works
  1. The buyer pays on Creem's own page and comes back to <app>/?checkout_id=<id>.
  2. Creem is asked about that checkout. If it was paid for one of our products, the
     answer holds the buyer's license key. The same key is in the receipt e-mail.
  3. Opening a report ACTIVATES the key. One activation = one report, so the
     activation limit on the product (1 for the single report, 3 for the bundle) is
     the number of reports that were paid for.

Nothing in the address unlocks anything by itself: Creem is asked every time.

Live mode needs CREEM_API_KEY (a secret: it lives in the server's settings and never in this
public repo) and CREEM_PRODUCT_FULL; CREEM_PRODUCT_BUNDLE for the bundle. Without them
payments count as not open yet: nothing is sold and the full report opens free of charge, as
in mock mode. CREEM_TEST=1 talks to Creem's sandbox, where no real money moves.
"""

from __future__ import annotations
import hashlib
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
import uuid

# ── Product catalogue ────────────────────────────────────────────────────────

PRODUCTS = {
    "full_report": {"name": "Candor RealityCheck — Full Report",
                    "amount": 900, "currency": "usd", "env": "CREEM_PRODUCT_FULL"},        # $9.00
    "bundle3": {"name": "Candor RealityCheck — 3-Report Bundle",
                "amount": 1900, "currency": "usd", "env": "CREEM_PRODUCT_BUNDLE"},         # $19.00
}

_KEY_RE = re.compile(r"^[A-Za-z0-9_-]{8,80}$")


def _setting(name: str) -> str:
    return os.environ.get(name, "").strip()


def _product_id(product_key: str) -> str:
    return _setting(PRODUCTS[product_key]["env"])


def _product_ids() -> set[str]:
    return {i for i in map(_product_id, PRODUCTS) if i}


def mode() -> str:
    """'live' only when the provider's numbers are there too. Without them nothing can be
    sold, and the site says the full report is free until payments open, so it opens free."""
    wanted = (_setting("PAYMENT_MODE") or "mock").lower()
    return wanted if _setting("CREEM_API_KEY") and _product_id("full_report") else "mock"


def is_live() -> bool:
    return mode() != "mock"


class PaymentError(Exception):
    pass


# ── Talking to Creem ─────────────────────────────────────────────────────────

def _call(method: str, path: str, body: dict | None = None, query: dict | None = None) -> tuple[int, dict]:
    """(HTTP status, answer). Status 0 = no usable answer: network, outage, or our own key
    refused. None of those is the buyer's fault, and nothing was used up."""
    base = "https://test-api.creem.io" if _setting("CREEM_TEST") == "1" else "https://api.creem.io"
    req = urllib.request.Request(
        base + path + ("?" + urllib.parse.urlencode(query) if query else ""),
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Accept": "application/json", "Content-Type": "application/json",
                 "User-Agent": "candor-realitycheck", "x-api-key": _setting("CREEM_API_KEY")},
        method=method)
    try:
        with urllib.request.urlopen(req, timeout=12) as r:
            code, raw = r.status, r.read()
    except urllib.error.HTTPError as e:          # refusals carry a JSON body too
        code, raw = e.code, e.read()
        if code >= 500 or code in (401, 403, 429):
            return 0, {}
    except Exception:
        return 0, {}
    try:
        out = json.loads(raw.decode())
        return (code, out) if isinstance(out, dict) else (0, {})
    except Exception:
        return 0, {}


# ── Checkout ─────────────────────────────────────────────────────────────────

def create_checkout(product_key: str, report_id: str = "", kind: str = "prop_firm", **_kw) -> dict:
    """
    Returns {checkout_url, session_id}.

    In mock mode the checkout_url is a local sentinel the app can resolve immediately (for
    local testing). In live mode it is a page on creem.io; coming back from it does not
    unlock anything by itself. Raises PaymentError if Creem does not answer.
    """
    if product_key not in PRODUCTS:
        raise PaymentError(f"Unknown product: {product_key}")
    if not is_live():
        return {"checkout_url": "MOCK_CHECKOUT", "session_id": f"mock_{uuid.uuid4().hex[:12]}"}
    if not _product_id(product_key):
        raise PaymentError("This product is not for sale yet.")
    home = _setting("APP_URL") or "https://app.candorrealitycheck.com"
    code, c = _call("POST", "/v1/checkouts", {"product_id": _product_id(product_key),
                                              "success_url": f"{home.rstrip('/')}/?mode={kind}"})
    url = str(c.get("checkout_url") or "")
    host = urllib.parse.urlsplit(url).hostname or ""
    if code not in (200, 201) or not url.startswith("https://") or not ("." + host).endswith(".creem.io"):
        raise PaymentError("No checkout page came back.")
    return {"checkout_url": url, "session_id": str(c.get("id") or "")}


def key_from_checkout(checkout_id) -> dict:
    """The buyer came back from Creem. Was it paid, for one of our products, and which key
    belongs to it? Returns {ok, reason, key}."""
    cid = clean_key(checkout_id)
    if not (is_live() and cid):
        return {"ok": False, "reason": "invalid", "key": ""}
    code, c = _call("GET", "/v1/checkouts", query={"checkout_id": cid})
    if not code:
        return {"ok": False, "reason": "network", "key": ""}
    order = c.get("order") if isinstance(c.get("order"), dict) else {}
    product = c.get("product")
    product = product.get("id") if isinstance(product, dict) else product
    if (code != 200 or c.get("status") != "completed" or order.get("status", "paid") != "paid"
            or product not in _product_ids()):
        return {"ok": False, "reason": "invalid", "key": ""}
    keys = [clean_key(k.get("key")) for k in c.get("license_keys") or [] if isinstance(k, dict)]
    key = next((k for k in keys if k), "")
    return {"ok": bool(key), "reason": None if key else "no_key", "key": key}


def verify_payment(session_id: str) -> bool:
    """Mock sessions only. A live payment is proven by redeem(), never by a session."""
    return not is_live() and session_id.startswith("mock_")


def get_price_display(product_key: str) -> str:
    """Returns a human-readable price string like '$9'."""
    if product_key not in PRODUCTS:
        return "?"
    return f"${PRODUCTS[product_key]['amount'] // 100}"


# ── License keys (live mode) ─────────────────────────────────────────────────

def clean_key(raw) -> str:
    """The key if it looks like one, else ''."""
    key = str(raw or "").strip()
    return key if _KEY_RE.match(key) else ""


def fingerprint(daily_pnls, kind: str) -> str:
    """Short stable ID of one uploaded history in one mode. It ties an activation
    to a report, and holds nothing from the trades themselves."""
    body = ",".join(f"{float(x):.2f}" for x in daily_pnls)
    return hashlib.sha256(f"{kind}|{body}".encode()).hexdigest()[:20]


def _usable(lic: dict) -> bool:
    """One of our products, and neither expired nor switched off. A key nobody has opened a
    report with yet is 'inactive' at Creem, which is fine."""
    return lic.get("product_id") in _product_ids() and lic.get("status") in ("active", "inactive")


def _left(lic: dict):
    """Reports left on the key; None = no limit is set on the product."""
    limit = lic.get("activation_limit")
    return None if limit is None else max(0, int(limit) - int(lic.get("activation") or 0))


def _instance(lic: dict) -> dict:
    inst = lic.get("instance")
    inst = inst[-1] if isinstance(inst, list) and inst else inst
    return inst if isinstance(inst, dict) else {}


def _fail(reason: str) -> dict:
    return {"ok": False, "reason": reason, "left": 0, "instance_id": None}


def check_license(key: str) -> dict:
    """Is this a paid Candor key, and how many reports are left? Uses nothing up."""
    if not is_live():
        return _fail("not_configured")
    key = clean_key(key)
    if not key:
        return _fail("invalid")
    code, lic = _call("POST", "/v1/licenses/validate", {"key": key})
    if not code:
        return _fail("network")
    if code not in (200, 201) or not _usable(lic):
        return _fail("invalid")
    return {"ok": True, "reason": None, "left": _left(lic), "instance_id": None}


def redeem(key: str, report_fp: str) -> dict:
    """Open one report: activates the key once. Returns the activation's ID."""
    st = check_license(key)          # refuses other keys before touching them
    if not st["ok"]:
        return st
    if st["left"] == 0:
        return _fail("used")
    code, lic = _call("POST", "/v1/licenses/activate",
                      {"key": clean_key(key), "instance_name": f"candor-{report_fp}"})
    if not code:
        return _fail("network")
    if code not in (200, 201):
        return _fail("used" if code == 400 else "invalid")       # 400 is "Activation limit reached"
    inst = clean_key(_instance(lic).get("id"))
    if not inst or not _usable(lic):
        return _fail("invalid")
    return {"ok": True, "reason": None, "left": _left(lic), "instance_id": inst}


def reopen(key: str, instance_id: str, report_fp: str) -> bool:
    """True if this activation was made for this same report (page refreshed, or
    the buyer came back later). Uses nothing up."""
    key, instance_id = clean_key(key), clean_key(instance_id)
    if not (is_live() and key and instance_id):
        return False
    code, lic = _call("POST", "/v1/licenses/validate", {"key": key, "instance_id": instance_id})
    inst = _instance(lic)
    return (code in (200, 201) and _usable(lic) and inst.get("name") == f"candor-{report_fp}"
            and inst.get("status", "active") == "active")
