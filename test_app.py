"""Walks through the app the way a visitor does (Streamlit's own test runner)."""
import pytest
from streamlit.testing.v1 import AppTest


def click(at, text):
    next(b for b in at.button if text in b.label).click()
    return at.run()


# "live" without the provider's numbers is a server where payments are not open yet: the site
# says the full report is free until they are, so it has to open there too.
@pytest.mark.parametrize("mode,payment", [("prop_firm", "mock"), ("own_account", "mock"),
                                          ("prop_firm", "live"), ("own_account", "live")])
def test_sample_to_full_report(mode, payment, monkeypatch, tmp_path):
    monkeypatch.setenv("PAYMENT_MODE", payment)
    for name in ("STORE_ID", "VARIANT_FULL", "VARIANT_BUNDLE"):
        monkeypatch.delenv("LEMONSQUEEZY_" + name, raising=False)
    monkeypatch.setenv("ANALYTICS_LOG", str(tmp_path / "a.jsonl"))
    monkeypatch.chdir(tmp_path)
    at = AppTest.from_file(__file__.replace("test_app.py", "app.py"), default_timeout=90)
    at.query_params["mode"] = mode
    at.run()
    assert not at.exception
    assert next(b for b in at.button if "invented sample" in b.label).disabled   # consent first
    at.checkbox[0].check().run()
    click(at, "invented sample")
    assert not at.exception
    if mode == "own_account":
        assert at.number_input[0].value == 100000          # deposit found in the file
    assert next(b for b in at.button if "Open the full report" in b.label).disabled
    at.checkbox[-1].check().run()
    click(at, "Open the full report")
    assert not at.exception
    assert any("Full report" in h.value for h in at.subheader)
    page = " ".join(m.value for m in at.markdown)
    if mode == "prop_firm":
        assert "FTMO" in page and "Earn2Trade" not in page
        assert "does it pay you?" in page and "Best odds of being paid" in page
