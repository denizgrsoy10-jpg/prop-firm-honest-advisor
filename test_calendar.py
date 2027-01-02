"""A rule written in calendar days has to follow the trader's own calendar."""
import glob
import json
from datetime import datetime, timedelta

import pytest
from reportlab.platypus import Paragraph

import engine
import pdf_export
from load_trades import load_trades_csv
from payout import payout_rules
from report_builder import NEWS_TEXT, attempt_cost, build_full_report, build_preview


def firms():
    out = []
    for p in sorted(glob.glob("*.json")):
        d = json.load(open(p, encoding="utf-8"))
        if isinstance(d, dict) and "phases" in d and d.get("verification_status") == "verified":
            out.append(d)
    return out


def file_of(dates, money=lambda i: 420 if i % 3 else -350):
    rows = ["Open Time,Close Time,Symbol,Type,Volume,Profit,Commission,Swap"]
    for i, d in enumerate(dates):
        rows.append(f"{d:%Y.%m.%d %H:%M},{d + timedelta(minutes=9):%Y.%m.%d %H:%M},EURUSD,buy,1.00,{money(i)},0,0")
    return "\n".join(rows).encode()


def every(step, n=60):
    d, out = datetime(2026, 1, 5, 14, 30), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d += timedelta(days=step)
    return out


def test_pace_is_read_from_the_file_and_a_long_break_counts_as_a_month():
    _, daily = load_trades_csv(file_of(every(1)))[:2]
    assert 0.68 < daily["pace"] < 0.75
    _, weekly = load_trades_csv(file_of(every(7)))[:2]
    assert 0.13 < weekly["pace"] < 0.16
    a = every(1, 30)
    _, broken = load_trades_csv(file_of(a + [d + timedelta(days=200) for d in a]))[:2]
    assert broken["calendar_days"] > 230 and 0.45 < broken["pace"]


def test_a_time_limit_holds_fewer_days_for_somebody_who_trades_less_often():
    f = {"time_limit_calendar_days": 30}
    assert engine.phase_days(engine.with_pace([f], 0.2, 60)[0]) == 6
    assert engine.phase_days(engine.with_pace([f], 0.69, 60)[0]) == 21      # every weekday, some holidays
    assert engine.phase_days(engine.with_pace([f], None, 60)[0]) == 21
    assert engine.phase_days(engine.with_pace([f], 0.2, 4)[0]) == 21        # too few days to say
    assert engine.phase_days({"pace": 0.2}) == engine.MAX_DAYS              # no limit, nothing to shorten
    assert "pace" not in f


def test_monthly_fee_and_payout_wait_follow_the_same_calendar():
    fee = {"fee": 50, "fee_period": "month"}
    assert attempt_cost(fee, 8.5) == 50
    assert round(attempt_cost({**fee, "pace": 0.19}, 8.5)) == 76            # 8.5 days are a month and a half
    rules = {"account_size": 50000, "payout": {"wait_days": 14, "split_pct": 80}}
    assert payout_rules(rules)["first_day"] == 11
    assert payout_rules({**rules, "pace": 0.2})["first_day"] == 4


def test_the_same_days_traded_rarely_get_lower_odds_under_a_time_limit():
    days_daily, often = load_trades_csv(file_of(every(1)))[:2]
    days_rare, rare = load_trades_csv(file_of(every(5)))[:2]
    assert days_daily == days_rare
    apex = [f for f in firms() if f.get("time_limit_calendar_days")]
    assert apex
    a = build_preview(days_daily, apex, often, iters=1500)
    b = build_preview(days_rare, apex, rare, iters=1500)
    assert b["best_prob"] < a["best_prob"] - 0.15
    full = build_full_report(b, days_rare)
    assert "30 calendar days" in full["pace_note"] and "of your trading days" in full["pace_note"]
    assert build_full_report(a, days_daily)["pace_note"] is None


def test_a_news_rule_is_said_where_the_odds_are():
    days, meta = load_trades_csv(file_of(every(1)))[:2]
    full = build_full_report(build_preview(days, firms(), meta, iters=300), days)
    told = {r["firm"].split(" —")[0]: r["news_limited"] for r in full["firm_rows"]}
    assert told["The5ers"] and told["Eightcap"] and not told["Apex"]
    only = [f for f in firms() if f.get("news_rule") == "not_allowed"]
    assert build_preview(days, only, meta, iters=300)["news_limited"]
    with pytest.MonkeyPatch.context() as m:
        said = []
        m.setattr(pdf_export, "Paragraph", lambda text, *a, **k: said.append(text) or Paragraph(text, *a, **k))
        pdf_export.build_pdf(full)
    assert any("These limit trading around major news" in t and NEWS_TEXT in t for t in said)
