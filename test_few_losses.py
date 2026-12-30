"""A history without losses must never be called safe."""
import numpy as np

import bot_check as bc
from insights import few_losses, unseen_losses
from load_trades import load_trades_csv
from pdf_export import build_pdf
from report_builder import build_full_report, build_preview
from rules_engine import apply_account_size, load_firms, verified

FIRMS = [f for f in (apply_account_size(f, 100000) for f in verified(load_firms())) if f]
META = {"n_trades": 270, "n_days": 90, "profitable_days": 90, "warnings": []}


def test_grid_history_that_has_not_broken_yet_is_not_a_strong_fit():
    days = [float(x) for x in np.random.default_rng(7).normal(260, 60, 90)]
    p = build_preview(days, FIRMS, META)
    full = build_full_report(p, days)
    assert p["verdict"] == "untested" and "None of your 90" in p["unseen_losses"]["body"]
    assert full["firm_rows"][0]["verdict"] == "untested"
    assert {r["verdict"] for r in full["firm_rows"]} <= {"untested", "skip"}      # failing anyway stays failing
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


# ------------------------------------------------ losses hidden by the way of trading
def account(seed, double=False, grid=False, trades=190):
    """An invented 90-day account, coin-flip direction, in the layout MT4 exports."""
    import datetime as dt
    rng, rows, lot = np.random.default_rng(seed), [], 0.5
    t = dt.datetime(2026, 3, 2, 9)
    for _ in range(trades):
        end = t + dt.timedelta(hours=2)
        if grid:
            broke = rng.random() < 0.03
            for i in range(4):
                o = t + dt.timedelta(minutes=20 * i)
                rows.append((o, end, 0.5, 1.10 - 0.001 * i, (-160 if broke else 20) * (i + 1) - 30))
        else:
            win = rng.random() < 0.5
            size = lot if double else rng.uniform(0.3, 0.9)
            rows.append((t, end, size, 1.10, size * (110 if win else -100)))
            lot = 0.5 if win or lot >= 16 else 2 * lot
        t += dt.timedelta(hours=11)
    csv = "Open Time,Type,Volume,Symbol,Open Price,Close Time,Profit\n" + "".join(
        f"{o:%Y.%m.%d %H:%M:%S},buy,{v:.2f},EURUSD,{p:.5f},{c:%Y.%m.%d %H:%M:%S},{x:.2f}\n" for o, c, v, p, x in rows)
    return load_trades_csv(csv.encode())


def verdicts(**kind):
    out = []
    for seed in range(12):
        days, meta = account(seed, **kind)
        out.append((build_preview(days, FIRMS, meta, iters=600), days, meta))
    return out


def test_doubling_after_a_loss_is_never_a_strong_fit():
    seen = verdicts(double=True)
    assert all(m["bets"]["chases"] for _, _, m in seen)
    assert not [p for p, _, _ in seen if p["verdict"] in ("go", "wait")]
    assert any(p["verdict"] == "untested" for p, _, _ in seen)


def test_adding_to_losers_is_never_a_strong_fit():
    for p, _, _ in verdicts(grid=True):
        assert p["verdict"] in ("untested", "skip") and p["unseen_losses"]


def test_preview_report_and_pdf_say_the_same():
    p, days, _ = next(x for x in verdicts(double=True) if x[0]["verdict"] == "untested")
    full = build_full_report(p, days)
    assert full["firm_rows"][0]["verdict"] == "untested" and full["robustness"] is None
    assert full["reality_summary"]["stability_warning"]["headline"] == p["unseen_losses"]["headline"]
    assert "100 of 100" not in str(full["payout"]["headline"]) and build_pdf(full)[:4] == b"%PDF"


def test_ordinary_accounts_are_not_accused():
    for seed in range(40):
        days, meta = account(seed)
        assert unseen_losses(days, meta["bets"]) is None


def test_holding_several_trades_with_their_own_stops_is_ordinary():
    bets = {"chases": False, "adds": 80, "trades": 200, "bets": 60, "losing": 25,
            "up_after_loss": 0.0, "up_after_win": 0.0}
    days = [float(x) for x in np.random.default_rng(1).normal(140, 900, 90)]
    assert unseen_losses(days, bets) is None and unseen_losses(days, None) is None


def test_no_rule_is_blamed_when_nearly_every_attempt_passes():
    days = [float(x) for x in np.random.default_rng(5).normal(420, 500, 120)]
    p = build_preview(days, FIRMS, META)
    full = build_full_report(p, days)
    assert p["best_prob"] >= 0.99 and p["killer_rule"] == "None stands out"
    text = str(full["autopsy"]) + str(full["danger_rules"])
    assert "run out of" not in text and "no rule" in text
