"""Payment lock tests. Run:  python -m pytest test_payments.py -q
No network and no real keys: FakeCreem stands in for Creem. It answers the way their pages
describe it (docs.creem.io, read on 1 January 2027): an unopened key is "inactive", an unknown one
is 404, and one activation too many is 400."""
import io
import json
import os
import urllib.error

import pytest
import payments

FULL, BUNDLE = "prod_full222", "prod_bundle333"
KEY1, KEY3 = "AAA111-BBB222-CCC333-DDD444", "EEE111-FFF222-GGG333-HHH444"
FOREIGN = "ZZZ999-ZZZ999-ZZZ999-ZZZ999"            # a key for something else from the same store
PAID, OPEN, OTHER, LATE = "ch_paid0001", "ch_open0002", "ch_other003", "ch_nokey004"


class FakeCreem:
    def __init__(self):
        self.down, self.calls, self.sold = False, [], []
        self.keys = {KEY1: self._k(FULL, 1), KEY3: self._k(BUNDLE, 3), FOREIGN: self._k("prod_mug999", 5)}

    @staticmethod
    def _k(product, limit):
        return {"product": product, "limit": limit, "inst": {}, "on": True}

    def _license(self, key, inst=None):
        k = self.keys[key]
        return {"id": "lic_1", "object": "license", "mode": "prod", "product_id": k["product"], "key": key,
                "status": "disabled" if not k["on"] else "active" if k["inst"] else "inactive",
                "activation": len(k["inst"]), "activation_limit": k["limit"], "expires_at": None,
                "instance": {"id": inst, "name": k["inst"][inst], "status": "active"} if inst else None}

    def call(self, method, path, body=None, query=None):
        self.calls.append(path.rsplit("/", 1)[-1])
        if self.down:
            return 0, {}
        if path == "/v1/checkouts" and method == "POST":
            self.sold.append(body)
            return 200, {"id": "ch_new", "checkout_url": f"https://checkout.creem.io/ch_new{len(self.sold)}"}
        if path == "/v1/checkouts":
            c = {PAID: ("completed", "paid", FULL, [KEY1]), OPEN: ("pending", "pending", FULL, []),
                 OTHER: ("completed", "paid", "prod_mug999", [FOREIGN]), LATE: ("completed", "paid", FULL, [])}
            if query["checkout_id"] not in c:
                return 404, {"message": ["not found"]}
            status, order, product, keys = c[query["checkout_id"]]
            return 200, {"status": status, "product": {"id": product}, "order": {"status": order},
                         "license_keys": [self._license(k) for k in keys]}
        k = self.keys.get(body["key"])
        if not k:
            return 404, {"message": ["License key not found"]}
        if path.endswith("activate"):
            if not k["on"] or len(k["inst"]) >= k["limit"]:
                return 400, {"message": ["Activation limit reached"]}
            i = f"lki_{len(k['inst']):08d}{body['key'][:3]}"
            k["inst"][i] = body["instance_name"]
            return 200, self._license(body["key"], i)
        if body.get("instance_id") and body["instance_id"] not in k["inst"]:
            return 404, {"message": ["License instance not found"]}
        return 200, self._license(body["key"], body.get("instance_id"))


@pytest.fixture
def ls(monkeypatch):
    f = FakeCreem()
    monkeypatch.setattr(payments, "_call", f.call)
    for k, v in {"PAYMENT_MODE": "live", "CREEM_API_KEY": "creem_not_a_real_key",
                 "CREEM_PRODUCT_FULL": FULL, "CREEM_PRODUCT_BUNDLE": BUNDLE, "SUPABASE_ENABLED": ""}.items():
        monkeypatch.setenv(k, v)
    return f


# ── the rules ────────────────────────────────────────────────────────────────
def test_single_key_opens_exactly_one_report(ls):
    assert payments.check_license(KEY1)["left"] == 1
    assert payments.redeem(KEY1, "r1")["ok"]
    assert payments.redeem(KEY1, "r2")["reason"] == "used"

def test_bundle_key_opens_three(ls):
    assert [payments.redeem(KEY3, f"r{i}")["ok"] for i in range(4)] == [True, True, True, False]

def test_key_for_another_product_is_refused_and_not_used_up(ls):
    assert payments.redeem(FOREIGN, "r1")["reason"] == "invalid"
    assert "activate" not in ls.calls

def test_unknown_malformed_and_disabled_keys(ls):
    for bad in ("", None, "1", "paid", "DDD000-DDD000-DDD000-DDD000", "a b;c'--" * 4):
        assert not payments.redeem(bad, "r1")["ok"]
    ls.keys[KEY1]["on"] = False
    assert payments.redeem(KEY1, "r1")["reason"] == "invalid"

def test_outage_uses_nothing(ls):
    ls.down = True
    assert payments.redeem(KEY1, "r1")["reason"] == "network"
    ls.down = False
    assert payments.redeem(KEY1, "r1")["ok"]

def test_reopen_only_for_the_same_report(ls):
    i = payments.redeem(KEY1, "r1")["instance_id"]
    assert payments.reopen(KEY1, i, "r1")
    assert not payments.reopen(KEY1, i, "other")
    assert not payments.reopen(KEY1, "lki_00000009AAA", "r1")

def test_live_without_ids_sells_nothing(ls, monkeypatch):
    monkeypatch.delenv("CREEM_API_KEY")
    assert not payments.is_live() and not payments.redeem(KEY1, "r1")["ok"]
    assert payments.create_checkout("full_report")["checkout_url"] == "MOCK_CHECKOUT"

def test_mock_session_never_counts_in_live(ls):
    assert not payments.verify_payment("mock_x") and not payments.verify_payment("ls_x")


def test_the_way_back_from_the_payment_page(ls):
    assert payments.key_from_checkout(PAID) == {"ok": True, "reason": None, "key": KEY1}
    assert payments.key_from_checkout(LATE)["reason"] == "no_key"
    for bad in (OPEN, OTHER, "ch_unknown9", "", None, "a b"):
        assert payments.key_from_checkout(bad) == {"ok": False, "reason": "invalid", "key": ""}
    ls.down = True
    assert payments.key_from_checkout(PAID)["reason"] == "network"

def test_checkout_sends_the_buyer_to_creem_and_back_to_the_same_mode(ls, monkeypatch):
    c = payments.create_checkout("bundle3", kind="own_account")
    assert c["checkout_url"].startswith("https://checkout.creem.io/")
    assert ls.sold == [{"product_id": BUNDLE, "success_url": "https://app.candorrealitycheck.com/?mode=own_account"}]
    monkeypatch.setattr(payments, "_call", lambda *a, **k: (200, {"checkout_url": "https://creem.io.example.com/x"}))
    with pytest.raises(payments.PaymentError):
        payments.create_checkout("full_report")
    ls.down = True
    monkeypatch.setattr(payments, "_call", ls.call)
    with pytest.raises(payments.PaymentError):
        payments.create_checkout("full_report")

def test_the_secret_goes_to_creem_only_and_in_the_header(monkeypatch):
    seen = []
    def opened(req, timeout):
        seen.append(req)
        raise urllib.error.HTTPError(req.full_url, 400, "no", {}, io.BytesIO(json.dumps({"message": ["x"]}).encode()))
    monkeypatch.setattr(payments.urllib.request, "urlopen", opened)
    monkeypatch.setenv("CREEM_API_KEY", "creem_secret")
    assert payments._call("POST", "/v1/licenses/validate", {"key": KEY1}) == (400, {"message": ["x"]})
    monkeypatch.setenv("CREEM_TEST", "1")
    payments._call("GET", "/v1/checkouts", query={"checkout_id": PAID})
    assert [r.full_url for r in seen] == ["https://api.creem.io/v1/licenses/validate",
                                          f"https://test-api.creem.io/v1/checkouts?checkout_id={PAID}"]
    assert all(r.get_header("X-api-key") == "creem_secret" and "creem_secret" not in r.full_url for r in seen)

@pytest.mark.parametrize("code", [401, 403, 429, 500])
def test_our_own_trouble_is_never_called_a_bad_key(code, monkeypatch):
    def opened(req, timeout):
        raise urllib.error.HTTPError(req.full_url, code, "no", {}, io.BytesIO(b"{}"))
    monkeypatch.setattr(payments.urllib.request, "urlopen", opened)
    for k, v in {"PAYMENT_MODE": "live", "CREEM_API_KEY": "x", "CREEM_PRODUCT_FULL": FULL}.items():
        monkeypatch.setenv(k, v)
    assert payments.redeem(KEY1, "r1")["reason"] == "network"


# ── the app itself ───────────────────────────────────────────────────────────
def _app(mode="prop_firm", **q):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.py"),
                           default_timeout=240)
    at.query_params["mode"] = mode
    for k, v in q.items():
        at.query_params[k] = v
    at.run(); assert not at.exception
    return at

def _upload_demo(at):
    at.checkbox(key="oa_consent_upload" if at.session_state["mode"] == "own_account"
                else "consent_upload").check().run()
    [b for b in at.button if "invented sample" in b.label][0].click().run()
    assert not at.exception, at.exception
    return at

def _open(at):
    return any(s.value == "Full report" for s in at.subheader)

def _press(at, label):
    [b for b in at.button if b.label == label][0].click().run()
    assert not at.exception, at.exception
    return at

@pytest.mark.parametrize("mode", ["prop_firm", "own_account"])
def test_paid_1_in_the_address_no_longer_unlocks(ls, mode):
    assert not _open(_upload_demo(_app(mode, paid="1")))

@pytest.mark.parametrize("mode,consent", [("prop_firm", "consent_payment"),
                                          ("own_account", "oa_consent_payment")])
def test_buyer_journey(ls, mode, consent):
    at = _upload_demo(_app(mode, license_key=KEY1))
    assert not _open(at) and "activate" not in ls.calls       # nothing used up yet
    at.checkbox(key=consent).check().run()
    _press(at, "Open my full report")
    assert _open(at) and ls.calls.count("activate") == 1
    inst = list(ls.keys[KEY1]["inst"])[0]
    # refresh: same link + same file opens again without using anything
    again = _upload_demo(_app(mode, license_key=KEY1, unlock=inst))
    assert _open(again) and ls.calls.count("activate") == 1
    # same key without the saved link: used up, stays locked
    assert not _open(_upload_demo(_app(mode, license_key=KEY1)))

@pytest.mark.parametrize("mode,consent", [("prop_firm", "consent_payment"),
                                          ("own_account", "oa_consent_payment")])
def test_from_the_payment_page_to_the_report(ls, mode, consent):
    at = _app(mode, checkout_id=PAID, order_id="ord_1", signature="x")
    assert any("Payment received" in s.value for s in at.success)
    assert at.query_params["license_key"] in (KEY1, [KEY1]) and "checkout_id" not in at.query_params
    _upload_demo(at)
    assert not _open(at) and "activate" not in ls.calls
    at.checkbox(key=consent).check().run()
    _press(at, "Open my full report")
    assert _open(at) and ls.calls.count("activate") == 1

def test_an_unpaid_checkout_opens_nothing(ls):
    at = _app(checkout_id=OPEN)
    assert any("could not find a finished payment" in w.value for w in at.warning)
    at = _upload_demo(at)
    assert not _open(at)
    at.checkbox(key="consent_payment").check().run()
    links = [b.proto.url for b in at.get("link_button") if "creem.io" in b.proto.url]
    assert len(links) == 2 and len(ls.sold) == 2
    at.run()                                                     # another click asks Creem for nothing
    assert len(ls.sold) == 2

def test_when_creem_is_down_nothing_is_sold_and_the_page_says_so(ls):
    at = _upload_demo(_app())
    ls.down = True
    at.checkbox(key="consent_payment").check().run()
    assert not at.exception and any("Nothing was charged" in e.value for e in at.error)
    assert not [b for b in at.get("link_button") if "creem.io" in b.proto.url]

def test_foreign_key_in_the_app(ls):
    at = _upload_demo(_app(license_key=FOREIGN))
    assert not _open(at) and any("not recognised" in e.value for e in at.error)

def test_live_without_ids_shows_no_checkout(ls, monkeypatch):
    monkeypatch.delenv("CREEM_PRODUCT_FULL")
    at = _upload_demo(_app(license_key=KEY1))
    assert not _open(at) and not at.get("link_button")          # nothing to pay
    assert all(c.key != "consent_payment" for c in at.checkbox)   # no payment, no payment box
    assert _open(_press(at, "Open the full report, free")) and not ls.calls

def test_demo_mode_still_works(ls, monkeypatch):
    monkeypatch.setenv("PAYMENT_MODE", "mock")
    at = _upload_demo(_app())
    assert not _open(at)
    assert all(c.key != "consent_payment" for c in at.checkbox)   # no payment, no payment box
    assert _open(_press(at, "Open the full report, free"))
