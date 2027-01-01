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
    for name in ("API_KEY", "PRODUCT_FULL", "PRODUCT_BUNDLE"):
        monkeypatch.delenv("CREEM_" + name, raising=False)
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
        assert any("expiry date" in m.value or "Expires" in m.value for m in at.markdown)
        home = at.get("link_button")[0].proto
        assert home.url.startswith("https://candorrealitycheck.com/tell.html#in=100000&out=0&left=") and "home" in home.label
    # No payment, no payment box and no price on the step that opens the report.
    assert len(at.checkbox) == 1
    step = " ".join([h.value for h in at.subheader] + [m.value for m in at.markdown])
    assert "4. Full report, free for now" in step and "Full report, $9" not in step
    assert not any("Test mode" in w.value for w in at.warning)
    click(at, "Open the full report")
    assert not at.exception
    assert any("Full report" in h.value for h in at.subheader)
    page = " ".join(m.value for m in at.markdown)
    if mode == "prop_firm":
        assert "FTMO" in page and "Earn2Trade" not in page
        assert "does it pay you?" in page and "Best odds of being paid" in page
    # The last page is for somebody at home, in the language they read.
    assert "The last page isn't for you" in page
    files = [d.proto.label for d in at.get("download_button")]
    assert "Download PDF report" in files and "Download only that page" in files
    lang = next(s for s in at.selectbox if s.label == "Language of that page")
    assert lang.value == "en" and "Türkçe" in lang.options
    lang.select("tr").run()
    assert not at.exception


NO_DEPOSIT = ("Open Time,Symbol,Type,Volume,Close Time,Commission,Swap,Profit\n" + "".join(
    f"2026-03-{d:02d} 09:00,EURUSD,buy,0.01,2026-03-{d:02d} 10:00,0,0,{x}\n"
    for d, x in zip(range(2, 28), [10, -10, 15, 12, -10, 14, -10, 16, 11, -10, 15, -10, 13] * 2)))


@pytest.mark.parametrize("mode", ["prop_firm", "own_account"])
def test_no_result_until_the_account_balance_is_known(mode, monkeypatch, tmp_path):
    """A 1,000 dollar account's dollars against a 50,000 dollar challenge gave a wrong preview."""
    monkeypatch.setenv("PAYMENT_MODE", "mock")
    monkeypatch.setenv("ANALYTICS_LOG", str(tmp_path / "a.jsonl"))
    from load_trades import load_trades_csv
    daily, meta = load_trades_csv(NO_DEPOSIT.encode())
    assert not meta["start_balance"]
    at = AppTest.from_file(__file__.replace("test_app.py", "app.py"), default_timeout=90)
    at.query_params["mode"] = mode
    at.run()
    at.session_state["daily_pnls"], at.session_state["meta"] = daily, meta
    at.run()
    assert not at.exception
    assert any("does not say how large the account was" in i.value for i in at.info)
    assert not at.metric                                   # no verdict of any kind yet
    at.number_input[0].set_value(1000.0).run()
    assert not at.exception and at.metric
    assert not any("does not say how large" in i.value for i in at.info)


def test_the_example_file_says_how_large_the_account_was():
    import re, pathlib
    from load_trades import load_trades_csv
    source = pathlib.Path(__file__.replace("test_app.py", "app.py")).read_text(encoding="utf-8")
    example = eval("(" + re.search(r"EXAMPLE_CSV = \((.*?)\n\)", source, re.S)[1] + ")")
    _, meta = load_trades_csv(example.encode())
    assert meta["start_balance"] == 10000 and meta["n_trades"] == 5


def test_open_payments_bring_back_the_price_and_the_payment_box(monkeypatch, tmp_path):
    import payments
    monkeypatch.setenv("ANALYTICS_LOG", str(tmp_path / "a.jsonl"))
    monkeypatch.setenv("PAYMENT_MODE", "live")
    for name in ("API_KEY", "PRODUCT_FULL", "PRODUCT_BUNDLE"):
        monkeypatch.setenv("CREEM_" + name, "prod_1")
    assert payments.is_live()
    at = AppTest.from_file(__file__.replace("test_app.py", "app.py"), default_timeout=90)
    at.query_params["mode"] = "prop_firm"
    at.run()
    at.checkbox[0].check().run()
    click(at, "invented sample")
    assert not at.exception and len(at.checkbox) == 2
    assert any("4. Full report, $9" in h.value for h in at.subheader)
    assert next(b for b in at.button if b.label.startswith("Full report")).disabled


WITH_DEPOSIT = NO_DEPOSIT.replace("Profit\n", "Profit\n2026-03-01 09:00,,balance,,2026-03-01 09:00,0,0,1000\n", 1)


@pytest.mark.parametrize("mode", ["prop_firm", "own_account"])
def test_a_second_file_replaces_the_first(mode, monkeypatch, tmp_path):
    """Trying the sample first and then an own file showed the sample's results for both."""
    monkeypatch.setenv("PAYMENT_MODE", "mock")
    monkeypatch.setenv("ANALYTICS_LOG", str(tmp_path / "a.jsonl"))
    at = AppTest.from_file(__file__.replace("test_app.py", "app.py"), default_timeout=90)
    at.query_params["mode"] = mode
    at.run()
    at.checkbox[0].check().run()
    click(at, "invented sample")
    sample = [m.value for m in at.metric]
    assert at.session_state["meta"]["n_trades"] > 100 and at.session_state["used_demo"]
    at.file_uploader[0].upload("mine.csv", WITH_DEPOSIT.encode(), "text/csv").run()
    assert not at.exception
    assert at.session_state["meta"]["n_trades"] == 26 and not at.session_state["used_demo"]
    assert at.number_input[0].value == 1000 and [m.value for m in at.metric] != sample
    click(at, "invented sample")                           # and back again
    assert at.session_state["meta"]["n_trades"] > 100 and at.session_state["used_demo"]
    assert [m.value for m in at.metric] == sample


def test_a_balance_typed_before_the_upload_is_kept(monkeypatch, tmp_path):
    monkeypatch.setenv("PAYMENT_MODE", "mock")
    monkeypatch.setenv("ANALYTICS_LOG", str(tmp_path / "a.jsonl"))
    at = AppTest.from_file(__file__.replace("test_app.py", "app.py"), default_timeout=90)
    at.query_params["mode"] = "own_account"
    at.run()
    at.number_input[0].set_value(1000.0).run()
    at.checkbox[0].check().run()
    at.file_uploader[0].upload("mine.csv", NO_DEPOSIT.encode(), "text/csv").run()
    assert not at.exception and at.metric and at.number_input[0].value == 1000
    at.file_uploader[0].upload("other.csv", (NO_DEPOSIT + "2026-04-01 09:00,EURUSD,buy,0.01,2026-04-01 10:00,0,0,5\n").encode(), "text/csv").run()
    assert not at.metric and at.number_input[0].value is None   # another file, another account
