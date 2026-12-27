"""A history without losses must never be called safe."""
import numpy as np

import bot_check as bc
from insights import few_losses
from pdf_export import build_pdf
from report_builder import build_full_report, build_preview
from rules_engine import apply_account_size, load_firms, verified

FIRMS = [f for f in (apply_account_size(f, 100000) for f in verified(load_firms())) if f]
META = {"n_trades": 270, "n_days": 90, "profitable_days": 90, "warnings": []}


def test_grid_history_that_has_not_broken_yet_is_not_a_strong_fit():
    days = [float(x) for x in np.random.default_rng(7).normal(260, 60, 90)]
    p = build_preview(days, FIRMS, META)
    full = build_full_report(p, days)
    assert p["verdict"] == "untested" and "None of your 90" in p["few_losses"]["body"]
    assert {r["verdict"] for r in full["firm_rows"]} == {"untested"}
    assert "100 of 100" not in full["payout"]["headline"]
    assert full["reality_summary"]["stability_warning"]["headline"] == "Too few losing days to judge"
    assert build_pdf(full)[:4] == b"%PDF"


def test_ordinary_histories_are_judged_as_before():
    days = [float(x) for x in np.random.default_rng(1).normal(140, 900, 90)]
    assert few_losses(days) is None
    assert build_preview(days, FIRMS, META)["verdict"] in ("go", "wait", "skip")
    assert few_losses([100.0] * 300 + [-50.0] * 10)["losing_days"] == 10      # under 5 in 100


def test_bot_without_losers_is_not_told_it_has_an_edge():
    trades = [(None, 20.0, -1.0)] * 200 + [(None, -30.0, -1.0)] * 3
    assert "too few to tell" in bc.certainty_text(bc.single(trades))
