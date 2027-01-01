"""The count of visits that read a file: once per visit and kind, and nothing about the person."""
import datetime as dt
import pathlib

import pytest

import tracking
from db import LocalStore
from test_app import NO_DEPOSIT, AppTest, click

APP = str(pathlib.Path(__file__).parent / "app.py")


@pytest.fixture
def store(tmp_path, monkeypatch):
    s = LocalStore(str(tmp_path))
    monkeypatch.setattr(tracking.db, "_STORE", s)
    monkeypatch.setenv("PAYMENT_MODE", "mock")
    monkeypatch.setenv("ANALYTICS_LOG", str(tmp_path / "a.jsonl"))
    return s


def test_a_visit_counts_once_per_part_and_kind(store):
    visit, other = {}, {}
    for _ in range(3):
        tracking.count_file_read(visit, "prop_firm", own=True)
    tracking.count_file_read(visit, "prop_firm", own=False)
    tracking.count_file_read(visit, "bot", own=True)
    tracking.count_file_read(other, "prop_firm", own=True)
    tracking.count_file_read(other, "somewhere", own=True)
    w, = tracking.file_reads_by_week()
    assert (w["own"], w["sample"], w["prop_firm"], w["own_account"], w["bot"]) == (3, 1, 2, 0, 1)
    assert dt.date.fromisoformat(w["week"]).weekday() == 0


def test_the_row_holds_the_day_and_two_words(store):
    tracking.count_file_read({}, "own_account", own=True)
    row, = store.select("admin_events")
    assert set(row) == {"event_id", "event_type", "created_at"}
    assert row["event_type"] == "file_read_own_account_own"
    assert row["created_at"].endswith("T00:00:00Z")
    privacy = (pathlib.Path(__file__).parent / "site" / "privacy.html").read_text(encoding="utf-8")
    assert "A count of visits where a file was read: the day, the part of the app" in privacy


def test_a_broken_database_never_stops_a_visitor(monkeypatch):
    class Down:
        def insert(self, *a): raise OSError("down")
    monkeypatch.setattr(tracking.db, "_STORE", Down())
    tracking.count_file_read({}, "bot", own=True)


def _walk(mode, upload=None, sample=None):
    at = AppTest.from_file(APP, default_timeout=90)
    at.query_params["mode"] = mode
    at.run()
    at.checkbox[0].check().run()
    if upload:
        at.file_uploader[0].upload(*upload).run()
    else:
        click(at, sample)
    assert not at.exception
    at.run()                                               # a rerun is not a second visit
    return at


@pytest.mark.parametrize("mode", ["prop_firm", "own_account", "bot"])
def test_own_file_and_sample_are_told_apart(mode, store):
    _walk(mode, upload=("secret-name.csv", NO_DEPOSIT.encode(), "text/csv"))
    _walk(mode, sample="an invented bot" if mode == "bot" else "invented sample")
    w, = tracking.file_reads_by_week()
    assert (w["own"], w["sample"], w[mode]) == (1, 1, 1)
    assert "secret-name" not in " ".join(map(str, store.select("admin_events")))


@pytest.mark.parametrize("mode", ["prop_firm", "own_account"])
def test_our_example_sent_back_is_not_an_own_file(mode, store):
    import re
    source = pathlib.Path(APP).read_text(encoding="utf-8")
    example = eval("(" + re.search(r"EXAMPLE_CSV = \((.*?)\n\)", source, re.S)[1] + ")")
    _walk(mode, upload=("candor-example-trades.csv", example.replace("\n", "\r\n").encode(), "text/csv"))
    w, = tracking.file_reads_by_week()
    assert (w["own"], w["sample"]) == (0, 1)
