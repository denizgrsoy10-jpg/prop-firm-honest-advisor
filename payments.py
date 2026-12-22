"""
payments.py
-----------
Payment adapter for Candor RealityCheck.

  PAYMENT_MODE=mock  (default)  -> instant local success, no network, no keys.
                                   Lets the whole funnel be tested locally.
  PAYMENT_MODE=live             -> real LemonSqueezy checkout. A report opens only
                                   after LemonSqueezy confirms the buyer's
                                   license key.

How live unlocking works
  1. The buyer pays on LemonSqueezy and gets a license key.
  2. The confirmation button (and the receipt e-mail) brings them back to
     <app>/?license_key=<key>.
  3. Opening a report ACTIVATES the key. One activation = one report, so the
     activation limit on the product (1 for the single report, 3 for the
     bundle) is the number of reports that were paid for.

A URL parameter alone never unlocks anything.

Live mode needs two IDs (they are not secrets, but they live with the other
settings): LEMONSQUEEZY_STORE_ID, LEMONSQUEEZY_VARIANT_FULL and, for the bundle,
LEMONSQUEEZY_VARIANT_BUNDLE. Without them nothing is sold and nothing opens.

NO API KEY IS STORED IN THIS REPO, and none is needed for license checks.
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
    "full_report": {
        "name": "Candor RealityCheck — Full Report",
        "amount": 900,       # $9.00
        "currency": "usd",
        "checkout_url": (
            "https://candorrealitycheck.lemonsqueezy.com"
            "/checkout/buy/a7327162-1176-4f60-b312-e0599b66bf6c"
        ),
    },
    "bundle3": {
        "name": "Candor RealityCheck — 3-Report Bundle",
        "amount": 1900,      # $19.00
        "currency": "usd",
        "checkout_url": (
            "https://candorrealitycheck.lemonsqueezy.com"
            "/checkout/buy/6c39422c-98a6-4209-9c21-4b98e2a3c398"
        ),
    },
}

LICENSE_API = "https://api.lemonsqueezy.com/v1/licenses"
_KEY_RE = re.compile(r"^[A-Za-z0-9-]{16,64}$")


def mode() -> str:
    return os.environ.get("PAYMENT_MODE", "mock").strip().lower()


def is_live() -> bool:
    return mode() != "mock"


def _store_id() -> str:
    return os.environ.get("LEMONSQUEEZY_STORE_ID", "").strip()


def _variant_ids() -> set[str]:
    names = ("LEMONSQUEEZY_VARIANT_FULL", "LEMONSQUEEZY_VARIANT_BUNDLE")
    return {v for v in (os.environ.get(n, "").strip() for n in names) if v}


def live_ready() -> bool:
    """Live mode with everything a license check needs. If this is False the app
    must not sell: a buyer could pay and still not be able to open the report."""
    return is_live() and bool(_store_id()) and bool(
        os.environ.get("LEMONSQUEEZY_VARIANT_FULL", "").strip())


class PaymentError(Exception):
    pass


# ── Checkout ─────────────────────────────────────────────────────────────────

def create_checkout(product_key: str, report_id: str = "", **_kw) -> dict:
    """
    Returns {checkout_url, session_id}.

    In mock mode the checkout_url is a local sentinel the app can resolve
    immediately (for local testing). In live mode it is the LemonSqueezy hosted
    checkout; coming back from it does not unlock anything by itself.
    """
    if product_key not in PRODUCTS:
        raise PaymentError(f"Unknown product: {product_key}")

    if not is_live():
        return {
            "checkout_url": "MOCK_CHECKOUT",
            "session_id": f"mock_{uuid.uuid4().hex[:12]}",
        }
    if not live_ready():
        raise PaymentError("Live payments are not fully configured.")
    return {
        "checkout_url": PRODUCTS[product_key]["checkout_url"],
        "session_id": f"ls_{uuid.uuid4().hex[:12]}",
    }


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


def _post(action: str, fields: dict) -> dict | None:
    """POST to the License API. None = no usable answer (network, outage)."""
    req = urllib.request.Request(
        f"{LICENSE_API}/{action}",
        data=urllib.parse.urlencode(fields).encode(),
        headers={"Accept": "application/json",
                 "Content-Type": "application/x-www-form-urlencoded",
                 "User-Agent": "candor-realitycheck"},
        method="POST")
    try:
        with urllib.request.urlopen(req, timeout=12) as r:
            body = r.read()
    except urllib.error.HTTPError as e:      # refusals also carry a JSON body
        if e.code >= 500 or e.code == 429:
            return None
        body = e.read()
    except Exception:
        return None
    try:
        out = json.loads(body.decode())
        return out if isinstance(out, dict) else None
    except Exception:
        return None


def _is_ours(answer: dict) -> bool:
    """Any LemonSqueezy store can issue keys, so the store and product must match."""
    meta = answer.get("meta") or {}
    return (bool(_store_id()) and str(meta.get("store_id")) == _store_id()
            and str(meta.get("variant_id")) in _variant_ids())


def _left(answer: dict):
    """Reports left on the key; None = no limit is set on the product."""
    lk = answer.get("license_key") or {}
    limit = lk.get("activation_limit")
    if limit is None:
        return None
    return max(0, int(limit) - int(lk.get("activation_usage") or 0))


def _fail(reason: str) -> dict:
    return {"ok": False, "reason": reason, "left": 0, "instance_id": None}


def check_license(key: str) -> dict:
    """Is this a paid Candor key, and how many reports are left? Uses nothing up."""
    if not live_ready():
        return _fail("not_configured")
    key = clean_key(key)
    if not key:
        return _fail("invalid")
    a = _post("validate", {"license_key": key})
    if a is None:
        return _fail("network")
    if not a.get("valid") or not _is_ours(a):
        return _fail("invalid")
    return {"ok": True, "reason": None, "left": _left(a), "instance_id": None}


def redeem(key: str, report_fp: str) -> dict:
    """Open one report: activates the key once. Returns the activation's ID."""
    st = check_license(key)          # refuses foreign keys before touching them
    if not st["ok"]:
        return st
    if st["left"] == 0:
        return _fail("used")
    a = _post("activate", {"license_key": clean_key(key),
                           "instance_name": f"candor-{report_fp}"})
    if a is None:
        return _fail("network")
    inst = (a.get("instance") or {}).get("id")
    if not a.get("activated") or not inst:
        return _fail("used" if _left(a) == 0 else "invalid")
    if not _is_ours(a):
        return _fail("invalid")
    return {"ok": True, "reason": None, "left": _left(a), "instance_id": inst}


def reopen(key: str, instance_id: str, report_fp: str) -> bool:
    """True if this activation was made for this same report (page refreshed, or
    the buyer came back later). Uses nothing up."""
    key, instance_id = clean_key(key), clean_key(instance_id)
    if not (live_ready() and key and instance_id):
        return False
    a = _post("validate", {"license_key": key, "instance_id": instance_id})
    return bool(a and a.get("valid") and _is_ours(a)
                and (a.get("instance") or {}).get("name") == f"candor-{report_fp}")
