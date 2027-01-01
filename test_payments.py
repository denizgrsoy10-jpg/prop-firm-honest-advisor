"""Payment lock tests. Run:  python -m pytest test_payments.py -q
No network and no real keys: FakeLemonSqueezy stands in for the License API."""
import os
import pytest
import payments

STORE, FULL, BUNDLE = "111", "222", "333"
KEY1, KEY3 = "AAAAAAAA-1111-1111-1111-111111111111", "BBBBBBBB-3333-3333-3333-333333333333"
FOREIGN = "CCCCCCCC-9999-9999-9999-999999999999"


class FakeLemonSqueezy:
    def __init__(self):
        self.down, self.calls = False, []
        self.keys = {KEY1: self._k(STORE, FULL, 1), KEY3: self._k(STORE, BUNDLE, 3),
                     FOREIGN: self._k("999", "888", 5)}

    @staticmethod
    def _k(store, variant, limit):
        return {"store": store, "variant": variant, "limit": limit, "inst": {}, "on": True}

    def post(self, action, f):
        self.calls.append(action)
        if self.down:
            return None
        k = self.keys.get(f["license_key"])
        flag = "valid" if action == "validate" else "activated"
        if not k:
            return {flag: False, "error": "license_key not found."}
        out = {flag: k["on"], "error": None, "instance": None,
               "meta": {"store_id": int(k["store"]), "variant_id": int(k["variant"])}}
        if action == "activate" and k["on"]:
            if len(k["inst"]) >= k["limit"]:
                out.update(activated=False, error="This license key has reached the activation limit.")
            else:
                i = f"{len(k['inst']):08d}-aaaa-bbbb-cccc-{f['license_key'][:8]}"
                k["inst"][i] = f["instance_name"]
                out["instance"] = {"id": i, "name": f["instance_name"]}
        if action == "validate" and f.get("instance_id"):
            n = k["inst"].get(f["instance_id"])
            out["instance"] = {"id": f["instance_id"], "name": n} if n else None
            out["valid"] = bool(n) and k["on"]
        out["license_key"] = {"activation_limit": k["limit"], "activation_usage": len(k["inst"])}
        return out


@pytest.fixture
def ls(monkeypatch):
    f = FakeLemonSqueezy()
    monkeypatch.setattr(payments, "_post", f.post)
    for k, v in {"PAYMENT_MODE": "live", "LEMONSQUEEZY_STORE_ID": STORE,
                 "LEMONSQUEEZY_VARIANT_FULL": FULL, "LEMONSQUEEZY_VARIANT_BUNDLE": BUNDLE,
                 "SUPABASE_ENABLED": ""}.items():
        monkeypatch.setenv(k, v)
    return f


# ── the rules ────────────────────────────────────────────────────────────────
def test_single_key_opens_exactly_one_report(ls):
    assert payments.check_license(KEY1)["left"] == 1
    assert payments.redeem(KEY1, "r1")["ok"]
    assert payments.redeem(KEY1, "r2")["reason"] == "used"

def test_bundle_key_opens_three(ls):
    assert [payments.redeem(KEY3, f"r{i}")["ok"] for i in range(4)] == [True, True, True, False]

def test_key_from_another_store_is_refused_and_not_used_up(ls):
    assert payments.redeem(FOREIGN, "r1")["reason"] == "invalid"
    assert "activate" not in ls.calls

def test_unknown_malformed_and_disabled_keys(ls):
    for bad in ("", None, "1", "paid", "DDDDDDDD-0000-0000-0000-000000000000", "a b;c'--" * 4):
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
    assert not payments.reopen(KEY1, "00000009-aaaa-bbbb-cccc-000000000000", "r1")

def test_live_without_ids_sells_nothing(ls, monkeypatch):
    monkeypatch.delenv("LEMONSQUEEZY_STORE_ID")
    assert not payments.is_live() and not payments.redeem(KEY1, "r1")["ok"]
    assert payments.create_checkout("full_report")["checkout_url"] == "MOCK_CHECKOUT"

def test_mock_session_never_counts_in_live(ls):
    assert not payments.verify_payment("mock_x") and not payments.verify_payment("ls_x")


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

def test_foreign_key_in_the_app(ls):
    at = _upload_demo(_app(license_key=FOREIGN))
    assert not _open(at) and any("not recognised" in e.value for e in at.error)

def test_live_without_ids_shows_no_checkout(ls, monkeypatch):
    monkeypatch.delenv("LEMONSQUEEZY_VARIANT_FULL")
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
