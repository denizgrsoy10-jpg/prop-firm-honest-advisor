"""The legal pages, the app and the report must say the same thing."""
import datetime as dt
import json
import pathlib
import re

import tracking
from db import LocalStore
from load_trades import load_trades_csv
from report_builder import build_full_report, build_preview
from rules_engine import apply_account_size, load_firms, verified

SITE = pathlib.Path(__file__).parent / "site"
PAGES = {p: (SITE / f"{p}.html").read_text(encoding="utf-8")
         for p in ("terms", "privacy", "refund", "risk-disclaimer")}


def test_no_blank_is_left():
    for name, html in PAGES.items():
        assert not re.search(r"\[To be|placeholder|draft|counsel|legal review", html, re.I), name
        assert "Version 1.0" in html


def test_refund_promise_is_the_same_everywhere():
    everything = " ".join(p.read_text(encoding="utf-8") for p in SITE.glob("*.html"))
    assert "generally final" not in everything + tracking.PAY_CONSENT
    assert "14 days" in PAGES["refund"] and "14 days" in PAGES["terms"]
    assert "14-day money-back" in tracking.PAY_CONSENT


def test_privacy_notice_states_the_real_storage_times():
    months = {round(d / 30.4) for _, d in tracking.RETENTION.values()}
    assert months == {24, 36}
    assert "24 months" in PAGES["privacy"] and "36 months" in PAGES["privacy"]


def test_records_past_their_time_are_deleted(tmp_path, monkeypatch):
    store = LocalStore(str(tmp_path))
    monkeypatch.setattr(tracking.db, "_STORE", store)
    day = lambda n: (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=n)).strftime("%Y-%m-%dT%H:%M:%SZ")
    for n in (1, 729, 731, 2000):
        store.insert("reports", {"created_at": day(n), "report_id": n})
        store.insert("legal_acceptances", {"created_at": day(n), "acceptance_id": n})
    tracking.delete_expired()
    assert [r["report_id"] for r in store.select("reports")] == [1, 729]
    assert [r["acceptance_id"] for r in store.select("legal_acceptances")] == [1, 729, 731]


def test_the_report_never_tells_a_person_what_to_do():
    with open("demo_trades.csv", "rb") as fh:
        days, meta = load_trades_csv(fh.read())
    firms = [f for f in (apply_account_size(f, 100000) for f in verified(load_firms())) if f]
    told = re.compile(r"\b(you should|we recommend|you must|kelly|prudent|safer|buy this|avoid this|"
                      r"increase your|reduce your|lower your|raise your|stop trading)\b", re.I)
    for sign in (1, -1):                                  # a winning and a losing history
        full = build_full_report(build_preview([sign * x for x in days], firms, meta),
                                 [sign * x for x in days])
        found = told.findall(json.dumps(full, default=str))
        assert not found, found


def test_visitors_browsers_send_no_usage_data():
    import tomllib
    config = tomllib.loads((SITE.parent / ".streamlit" / "config.toml").read_text(encoding="utf-8"))
    assert config["browser"]["gatherUsageStats"] is False
