"""The simulation, the rule files and the finished reports."""
import json
import os

import numpy as np
import pytest

import engine
from load_trades import load_trades_csv
from pdf_export import build_own_account_pdf, build_pdf
from report_builder import _expected_fee_burn, build_full_report, build_preview
from rules_engine import (apply_account_size, evaluate_phase, load_firms, ruleset_version,
                          scale_history, verified)
from simulator import simulate_firm, verdict_for

HERE = os.path.dirname(os.path.abspath(__file__))
FIRMS = verified(load_firms())
AT100 = [f for f in (apply_account_size(f, 100000) for f in FIRMS) if f]


def firm(**kw):
    base = {"firm_name": "T", "product": "T", "account_size": 1000, "phases": [{"target_pct": 10}],
            "max_drawdown_pct": 10, "drawdown_type": "static", "daily_loss_limit_pct": 5}
    return {**base, **kw}


def test_fast_and_slow_evaluators_agree():
    rng = np.random.default_rng(3)
    for f in AT100:
        for i in range(len(f["phases"])):
            paths = rng.normal(60, 900, size=(400, 80))
            ok, why, used = engine.evaluate_paths(paths, f, i)
            for k in range(400):
                r = evaluate_phase(list(paths[k]), f, i)
                assert (r.passed, r.breach_reason or "", r.days_used) == \
                    (bool(ok[k]), engine.REASONS[why[k]], int(used[k])), (f["id"], i, k)


def test_static_floor_and_target():
    assert evaluate_phase([50, 50], firm(), 0).passed
    r = evaluate_phase([-40, -40, -30], firm(), 0)
    assert (r.breach_reason, r.days_used) == ("max_drawdown", 3)
    assert evaluate_phase([-51], firm(), 0).breach_reason == "daily_loss_limit"


def test_trailing_floor_can_end_an_account_in_profit():
    r = evaluate_phase([60, -45, -45, -20], firm(drawdown_type="trailing_eod"), 0)
    assert r.breach_reason == "trailing_drawdown"
    f = firm(drawdown_type="trailing_eod", drawdown_lock="start", phases=[{"target_pct": 50}],
             daily_loss_limit_pct=None)
    assert evaluate_phase([150, -120], f, 0).breach_reason == "target_not_reached"   # locked at 1000
    assert evaluate_phase([150, -151], f, 0).breach_reason == "trailing_drawdown"


def test_daily_pause_is_not_a_failure():
    assert evaluate_phase([-60, 80, 90], firm(daily_loss_effect="pause"), 0).passed


def test_best_day_rule_extends_or_fails():
    days = [90, 20, 40, 40]
    assert evaluate_phase(days, firm(consistency_rule_pct=50), 0).breach_reason == "consistency_rule"
    r = evaluate_phase(days, firm(consistency_rule_pct=50, consistency_effect="extend"), 0)
    assert r.passed and r.days_used == 4


def test_day_minimums_and_daily_profit_cap():
    assert evaluate_phase([100, 1, 1], firm(min_trading_days=3), 0).days_used == 3
    f = firm(min_profitable_days=2, profitable_day_pct=0.5)
    assert evaluate_phase([100, 1], f, 0).breach_reason == "min_profitable_days"
    assert evaluate_phase([100, 1, 5], f, 0).passed
    f = firm(daily_profit_cap_pct_of_target=50)
    assert not evaluate_phase([100], f, 0).passed and evaluate_phase([100, 50], f, 0).passed


def test_time_limit_is_the_firms_own():
    assert engine.phase_days(firm()) == engine.MAX_DAYS
    assert engine.phase_days(firm(time_limit_calendar_days=30)) == 21


def test_only_checked_rule_sets_are_scored():
    assert len(FIRMS) == 9
    every = load_firms()
    assert len(every) > 9 and all(f["verification_status"] == "verified" for f in FIRMS)
    for f in FIRMS:
        assert f["source_url"].startswith("https://") and f["public_label"]
        assert f["fee"] == next(t["fee"] for t in f["size_tiers"] if t["size"] == f["account_size"])
    assert ruleset_version([{"last_verified_date": "2026-01-01"},
                            {"last_verified_date": "2026-12-27"}]) == "RULESET-2026-01-01"


def test_sizes():
    apex = next(f for f in FIRMS if f["id"] == "apex_eod_50k")
    assert apply_account_size(apex, 100000)["max_drawdown_pct"] == 3.0
    assert apply_account_size(apex, 10000) is None
    assert scale_history([100, -50], 10000, 50000) == [500, -250]
    assert scale_history([100, -50], 0, 50000) == [100, -50]


def test_same_dollars_meet_every_firm():
    """Two firms with the same rules must give the same answer."""
    d = list(np.random.default_rng(1).normal(50, 700, 90))
    a, b = (simulate_firm(d, firm(account_size=50000, daily_loss_limit_pct=None, firm_name=n), seed=5)
            for n in ("A", "B"))
    assert a.pass_prob == b.pass_prob


def test_range_is_honest():
    rng = np.random.default_rng(9)
    f = next(x for x in AT100 if x["id"] == "ftmo_2step")
    short = simulate_firm(list(rng.normal(60, 800, 40)), f, seed=1)
    long = simulate_firm(list(rng.normal(60, 800, 1500)), f, seed=1)
    assert short.range_low <= short.pass_prob <= short.range_high
    assert short.range_high - short.range_low > 1.5 * (long.range_high - long.range_low)
    assert engine.range_text(0.0, 1.0) == "under 1% to over 99%" and engine.range_text(.25, .98) == "25–98%"
    assert verdict_for(.7, .1) == "wait" and verdict_for(.7, .4) == "go" and verdict_for(.1, 0) == "skip"


@pytest.fixture(scope="module")
def sample():
    with open(os.path.join(HERE, "demo_trades.csv"), "rb") as fh:
        days, meta = load_trades_csv(fh.read())
    return days, meta


def test_reports_build_and_the_public_one_names_no_firm(sample):
    days, meta = sample
    assert meta["start_balance"] == 100000 and meta["n_trades"] == 316
    full = build_full_report(build_preview(days, AT100, meta), days, report_id="CND-T")
    for r in full["firm_rows"]:
        assert abs(sum(r["outcomes"].values()) - 1) < 0.01, r["firm"]
    # one question, one number: every table repeats the headline figure
    head = full["best_pass_prob"]
    assert full["robustness"]["full_pass"] == head
    assert full["what_if"]["rows"][0]["pass_prob"] == head
    assert full["edge_fade"]["rows"][0]["pass_prob"] == head
    assert build_pdf(full)[:4] == b"%PDF"
    pdf = build_pdf(full, public=True)
    path = os.path.join(HERE, ".candor_data", "t.pdf")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(pdf)
    text = os.popen(f"pdftotext '{path}' - 2>/dev/null").read()
    if text:
        for f in AT100:
            assert f["firm_name"] not in text, f["firm_name"]
    os.remove(path)


def test_fee_for_passing_is_added_once():
    plain, msg = _expected_fee_burn(50, .5, .25, 1.0)
    total, with_fee = _expected_fee_burn(50, .5, .25, 1.0, pass_fee=149)
    assert (plain, total) == (100, 249)
    assert "$50 to $200 in fees" in msg and "when you pass" not in msg
    assert "$200 to $350 in fees, including $149 charged once when you pass" in with_fee
    assert "more than $1,100 in fees" in _expected_fee_burn(50, .02, .01, .5, pass_fee=149)[1]
    total, unknown = _expected_fee_burn(50, .5, .25, 1.0, pass_fee_unknown=True)
    assert total == 100 and unknown.startswith(msg) and "does not give the amount" in unknown


def test_reports_show_what_passing_costs(sample):
    days, meta = sample
    at50 = [f for f in (apply_account_size(f, 50000) for f in FIRMS) if f]
    rows = {r["firm"].split(" ")[0]: r["fee_burn_msg"]
            for r in build_full_report(build_preview(days, at50, meta), days)["firm_rows"]}
    assert "$230 to $310 in fees, including $149 charged once" in rows["Topstep"]
    assert "activation fee" in rows["Apex"]
    assert not any("activation fee" in m or "when you pass" in m
                   for k, m in rows.items() if k not in ("Topstep", "Apex"))
    assert all(apply_account_size(f, s)["pass_fee"] == 149 for f in FIRMS
               if f["id"] == "topstep_50k_combine" for s in (50000, 100000, 150000))


@pytest.mark.parametrize("days", [[100.0] * 12, [-100.0] * 12, [50, -20, 30], [0.0] * 20])
def test_odd_histories_do_not_break_the_report(days):
    meta = {"n_trades": len(days), "n_days": len(days), "profitable_days": 1, "warnings": []}
    full = build_full_report(build_preview(days, AT100, meta), days)
    assert build_pdf(full)[:4] == b"%PDF"
    import own_account
    rep = own_account.build_own_account_report(days, meta, start_balance=1000.0, leverage=30.0,
                                               stop_out_pct=50.0)
    assert build_own_account_pdf(rep)[:4] == b"%PDF"


def test_website_numbers_come_from_this_engine(sample):
    with open(os.path.join(HERE, "site", "sample.js"), encoding="utf-8") as fh:
        data = json.loads(fh.read().split("window.SAMPLE=")[1].rstrip().rstrip(";"))
    days, meta = sample
    assert data["days"] == [round(x) for x in days]
    p = build_preview(days, AT100, meta)
    assert [r["p"] for r in data["rows"]] == [round(r.pass_prob * 100) for r in p["_results"]]
    assert [r["range"] for r in data["rows"]] == [r.range_text for r in p["_results"]]


def test_attempts_read_day_by_day_equal_the_whole_table():
    """The fast lookup must give the numbers the full table gives, for every attempt and day."""
    hist = np.random.default_rng(3).normal(20, 300, size=(4, 37))
    lazy = engine._paths(hist, 5, 53, 4, np.random.default_rng(9))
    idx = engine.block_indices(37, 20, 53, 4, np.random.default_rng(9))
    table = hist[np.repeat(np.arange(4), 5)[:, None], idx]
    assert lazy.shape == table.shape
    live = np.array([0, 3, 7, 19])
    for t in range(53):
        assert (lazy[:, t] == table[:, t]).all()
        assert (lazy[live, t] == table[live, t]).all()
