"""The last page: every number on it adds up, in every language, and it is always one page."""
from datetime import date
import re

import pytest

import home_page
import pdf_export

META = {"n_trades": 214, "added_later": 2500.0, "taken_out": 1200.0, "costs": -812.4,
        "last_day": date(2026, 12, 28), "worst_day": (date(2026, 11, 14), -1240.0), "weeks": (17, 24)}


def report(**k):
    row = {"firm": "Some Firm — Two Step", "public_label": "a two-step challenge", "pass_prob": 0.34,
           "range_low": 0.12, "range_high": 0.61, "verdict": "wait", "fee": 300, "fee_text": "$300",
           "fee_burn_total": 882.35} | k
    return {"firm_rows": [row], "data": {"n_trades": 316},
            "payout": {"rows": [{"firm": row["firm"], "both": 0.21, "amount": 1350.0}]}}


def drawn(page):
    """Print it, and give back the sheet and how many pages came out."""
    doc = pdf_export._Doc("t", "f")
    s = home_page.add(doc.el, page, (doc.head, doc.text, doc.bold))
    return s, len(re.findall(rb"/Type /Page\b(?!s)", doc.build()))


def amounts(page):
    return {r[1]: r[2] for r in page["rows"] if isinstance(r, tuple)}


def test_every_language_says_the_same_things():
    for lang, words in home_page.WORDS.items():
        assert words.keys() == home_page.WORDS["en"].keys() and lang in home_page.LANGS
        for k, v in words.items():
            assert sorted(re.findall(r"{(\w+)}", v)) == sorted(re.findall(r"{(\w+)}", home_page.WORDS["en"][k])), (lang, k)
        assert len(home_page.MONTHS[lang].split()) == 12
        for ch in "".join(words.values()) + home_page.MONTHS[lang]:       # a letter the font lacks prints as a box
            assert ch == " " or ord(ch) in pdf_export.pdfmetrics.getFont(pdf_export._fonts()[1]).face.charToGlyph, (lang, ch)


@pytest.mark.parametrize("lang", home_page.LANGS)
def test_the_account_adds_up(lang):
    page = home_page.own([-6000.0, -990.0], META, 10000, date(2027, 6, 7), lang)
    got = list(amounts(page).values())
    money = [int(re.sub(r"\D", "", v)) for v in got[:4]]
    assert money == [12500, 4310, 1200, 6990] and money[0] == sum(money[1:])
    assert abs(sum(s for s, _ in page["bar"]) - 1) < 1e-9
    assert "2027" in page["then"] and not page["small"] and len(page["lines"]) == 3
    s, pages = drawn(page)
    assert pages == 1 and s.pitch >= s.WRITE


@pytest.mark.parametrize("lang", home_page.LANGS)
def test_what_the_file_does_not_list_is_asked_and_not_claimed(lang):
    meta = META | {"added_later": None, "taken_out": None, "costs": -1234567.0,
                   "worst_day": (date(2026, 9, 28), -2240123.0)}
    page = home_page.own([-6990000.0], meta, 12500000, None, lang, blind=True)
    w = home_page.WORDS[lang]
    assert w["out"] not in amounts(page) and w["moved"] in page["lines"]
    assert page["small"] == w["typed"] and page["then"] == w["blind"]
    s, pages = drawn(page)                                  # the fullest page there is
    assert pages == 1 and s.pitch >= s.WRITE


def test_a_winning_and_an_empty_account():
    page = home_page.own([5400.0], META, 10000, None, "en")
    rows = amounts(page)
    assert rows["Made so far"] == "$5,400" and rows["In the account on 28 December 2026"] == "$16,700"
    assert page["then"] is None and "Lost so far" not in rows
    rows = amounts(home_page.own([-99999.0], META, 10000, None, "en"))
    assert rows["In the account on 28 December 2026"] == "$0" and rows["Lost so far"] == "$11,300"


@pytest.mark.parametrize("lang", home_page.LANGS)
def test_the_hundred_tries_add_up(lang):
    page = home_page.challenge(report(), "Some Firm — Two Step", lang)
    assert [n for n, _ in page["squares"]] == [21, 13, 66]
    assert "79" in page["then"] and "12" in page["small"] and "61" in page["small"]
    assert "Some Firm, Two Step" in amounts(page).values()
    s, pages = drawn(page)
    assert pages == 1 and s.pitch >= s.WRITE


def test_no_honest_number_means_no_number():
    page = home_page.challenge(report(verdict="untested"), "Some Firm — Two Step", "en")
    assert page["squares"] is None and page["then"].startswith("The losses that would decide this")
    assert set(amounts(page)) == {"The challenge", "One try costs"}
    page = home_page.challenge(report(pass_prob=0.01, fee_burn_total=30000, fee_text="$300 (est.)"), "Some Firm — Two Step", "en")
    rows = amounts(page)
    assert rows["Fees until one try passes, on average"] == "more than $15,000" and rows["One try costs"] == "~$300"
    none = report(pass_prob=0.0, fee_burn_total=None)
    assert "Fees until one try passes, on average" not in amounts(home_page.challenge(none, "Some Firm — Two Step", "en"))


def test_the_public_sample_names_no_firm():
    page = home_page.challenge(report(), "Some Firm — Two Step", "en", public=True)
    assert "a two-step challenge" in amounts(page).values() and "Some Firm" not in str(page)


def test_money_and_dates_the_way_each_language_writes_them():
    m = {k: home_page.money(k, 12500).replace("\u00a0", " ") for k in home_page.LANGS}
    assert m == {"en": "$12,500", "es": "12.500 US$", "pt": "US$ 12.500", "fr": "12 500 $US", "de": "12.500 $",
                 "tr": "$12.500", "id": "US$12.500"}
    assert home_page.money("es", 4310) == "4310\u00a0US$" and home_page.money("en", 540, "€") == "€540"
    d = {k: home_page.day(k, date(2027, 6, 1)) for k in home_page.LANGS}
    assert d == {"en": "1 June 2027", "es": "1 de junio de 2027", "pt": "1 de junho de 2027", "fr": "1er juin 2027",
                 "de": "1. Juni 2027", "tr": "1 Haziran 2027", "id": "1 Juni 2027"}
