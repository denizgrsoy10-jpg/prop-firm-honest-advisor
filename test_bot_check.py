"""The bot check: honest arithmetic, few false alarms, no advice."""
import re

import numpy as np
import pytest
from streamlit.testing.v1 import AppTest

import bot_check as bc
from load_trades import load_trade_list, load_trades_csv


def bot(rng, n, p=0.5, win=130, loss=100, cost=5, size=1.0):
    x = np.where(rng.random(n) < p, rng.exponential(win, n), -rng.exponential(loss, n))
    return [(None, float(v - cost) * size, -cost * size) for v in x]


def test_costs_are_split_from_profit():
    csv = ("Close Time,Commission,Swap,Profit\n2026-01-05,-5,-1,100\n2026-01-06,-5,0,-40\n"
           "2026-01-07,-5,0,20\n")
    daily, meta, trades = load_trade_list(csv.encode())
    assert load_trades_csv(csv.encode()) == (daily, meta)
    d = bc.describe(trades)
    assert (d["gross"], d["costs"], d["net"]) == (80, 16, 64)
    assert "20% of it" in bc.cost_text({**d, "cost_share": 0.2})


def test_position_size_does_not_matter():
    rng = np.random.default_rng(3)
    live, test = bot(rng, 200), bot(rng, 600)
    small = [(d, x / 10, c / 10) for d, x, c in live]
    a, b = bc.compare(live, test), bc.compare(small, test)
    assert a["kind"] == b["kind"] and a["as_weak"] == pytest.approx(b["as_weak"])


def test_the_same_bot_is_rarely_called_different(monkeypatch):
    monkeypatch.setattr(bc, "DRAWS", 800)
    monkeypatch.setattr(bc, "_trades_needed", lambda *a: None)
    rng = np.random.default_rng(8)
    wrong = sum(bc.compare(bot(rng, 200), bot(rng, 600))["kind"] == "different" for _ in range(200))
    assert wrong / 200 < 0.10                         # 5 in 100 by design


def test_a_bot_that_lost_its_edge_is_seen_with_enough_trades():
    rng = np.random.default_rng(9)
    c = bc.compare(bot(rng, 1500, p=0.40), bot(rng, 1500))
    assert c["kind"] == "different" and c["cost_part"] < 0.2


def test_higher_costs_are_named_as_the_reason():
    rng = np.random.default_rng(10)
    test = bot(rng, 1500, cost=2)
    live = [(d, x - 25, c - 25) for d, x, c in test]
    c = bc.compare(live, test)
    assert c["kind"] == "different" and c["cost_part"] > 0.7


def test_newest_first_files_are_put_in_order():
    import datetime as dt
    day = [dt.date(2026, 1, d) for d in range(1, 31)]
    up = [(d, float(i), 0.0) for i, d in enumerate(day)]
    assert bc.describe(up[::-1])["first_half"] < bc.describe(up[::-1])["second_half"]


def test_page_with_the_invented_bot_gives_no_orders(monkeypatch, tmp_path):
    monkeypatch.setenv("ANALYTICS_LOG", str(tmp_path / "a.jsonl"))
    at = AppTest.from_file(__file__.replace("test_bot_check.py", "app.py"), default_timeout=90)
    at.query_params["mode"] = "bot"
    at.run()
    assert not at.exception and at.title[0].value == "Why does my bot do worse than its test?"
    at.checkbox[0].check().run()
    next(b for b in at.button if "invented bot" in b.label).click()
    at.run()
    assert not at.exception
    page = " ".join(m.value for m in at.markdown)
    assert "Luck" in page or "luck" in page
    assert not re.search(r"\b(you should|we recommend|stop the bot|reduce|increase your|lower your)\b", page, re.I)
