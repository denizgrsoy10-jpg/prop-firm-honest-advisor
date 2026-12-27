"""The first payout: the arithmetic of each kind of rule, and the whole table."""
import json
import numpy as np
import pytest

from payout import amount, follow, payout_report, payout_rules, simulate_payout
from rules_engine import apply_account_size, load_firms, verified

FIRMS = {f["id"]: f for f in verified(load_firms())}


def sized(firm_id, size):
    f = apply_account_size(FIRMS[firm_id], size)
    return f, payout_rules(f)


def one(firm_id, size, days):
    """A single account that trades these days and then stands still."""
    f, r = sized(firm_id, size)
    path = np.zeros((1, 90)); path[0, :len(days)] = days
    on, paid, lost, held = follow(path, f, r)
    return int(on[0]), float(paid[0]), int(lost[0]), bool(held[0])


def test_every_verified_firm_has_dated_and_sourced_payout_rules():
    for f in FIRMS.values():
        p = f["payout"]
        assert p["source_url"].startswith("https://") and p["read_on"] and p["rule"]


def test_ftmo_two_step_waits_two_weeks_and_pays_80():
    # 14 calendar days after the first trade is the 11th trading day
    assert one("ftmo_2step", 100000, [1000]) == (11, 800.0, 0, False)


def test_best_day_rule_holds_the_payout_back_until_it_is_met():
    # 1-Step: the 3,000 day is more than half of 5,000 on day 11, exactly half of 6,000 on day 12
    on, paid, _, held = one("ftmo_1step", 100000, [3000] + [200] * 10 + [1000])
    assert (on, paid, held) == (12, 5400.0, True)


def test_eightcap_leaves_out_what_one_day_made_above_half():
    # 3,000 in one day and 1,000 on the others: only 1,000 of the big day counts, 80% of 2,000
    _, r = sized("eightcap_2phase", 100000)
    assert amount(4000, 3000, r) == pytest.approx(1600)
    assert amount(4000, 2000, r) == pytest.approx(3200)


def test_topstep_needs_five_good_days_and_gives_half_up_to_a_cap():
    assert one("topstep_50k_combine", 100000, [500, 100, 500, 500, 500, 500])[:2] == (6, 0.9 * 1300)
    _, r = sized("topstep_50k_combine", 100000)
    assert amount(50000, 1000, r) == pytest.approx(0.9 * 3000)


def test_apex_keeps_a_safety_net_and_wants_the_best_day_under_half():
    _, r = sized("apex_eod_50k", 100000)
    assert amount(3500, 900, r) == 0                      # under 3,100 + 500
    assert amount(3600, 900, r) == pytest.approx(500)
    assert amount(4000, 2000, r) == 0                     # exactly half is too much
    assert amount(9000, 900, r) == pytest.approx(2000)    # first payout is capped


def test_an_account_that_hits_the_floor_is_not_paid():
    on, paid, lost, _ = one("ftmo_2step", 100000, [-4000, -4000, -4000, 30000])
    assert (on, paid, lost) == (0, 0.0, 3)


def test_no_answer_where_the_size_was_not_read():
    f, r = sized("the5ers_highstakes", 25000)
    assert r is None and simulate_payout([100, -50] * 20, f) is None


def test_table_adds_up_and_is_repeatable():
    from simulator import simulate_all
    rng = np.random.default_rng(5)
    days = [float(x) for x in rng.normal(120, 900, 80)]
    res = simulate_all(days, [apply_account_size(f, 100000) for f in FIRMS.values()])
    a, b = payout_report(res, days), payout_report(res, days)
    assert json.dumps(a) == json.dumps(b)
    assert len(a["rows"]) == 9 and not a["missing"]
    for x in a["rows"]:
        assert x["paid"] + x["lost"] + x["waiting"] == pytest.approx(1)
        assert x["both"] == pytest.approx(x["pass_prob"] * x["paid"])
        assert x["range_low"] <= x["paid"] <= x["range_high"]
    assert [x["both"] for x in a["rows"]] == sorted((x["both"] for x in a["rows"]), reverse=True)
