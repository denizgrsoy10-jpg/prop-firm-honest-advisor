"""
report_builder.py
-----------------
Turns raw simulation results into the two payloads the product sells:

  build_preview(...)  -> the free teaser (best/worst firm, odds range, killer
                         rule, go/wait/skip verdict)
  build_full_report(...) -> the paid report (every firm, killer rule per firm,
                         expected fee burn, what-if table, daily breakdown,
                         equity curve)
"""

from __future__ import annotations
from datetime import date

from engine import WEEKDAYS, phase_days, with_pace
from simulator import simulate_all, verdict_for
from rules_engine import ruleset_version
from what_if import what_if_table, edge_fade_table, WHATIF_LABEL, EDGE_LABEL
from tracking import make_report_id, confidence_from
import insights
import sequence_risk
import rule_interaction
import regime_analysis
import leverage_map as leverage_map_mod
import payout as payout_mod
import consistency_risk as consistency_risk_mod
import robustness as robustness_mod


TRADING_DAYS_PER_MONTH = 21
MAX_ATTEMPTS_SHOWN = 20


def attempt_cost(firm, mean_days):
    """What one attempt costs. A monthly fee is paid for as long as it lasts."""
    fee = float(firm.get("fee") or 0)
    if firm.get("fee_period") == "month":
        month = TRADING_DAYS_PER_MONTH * (firm.get("pace") or WEEKDAYS) / WEEKDAYS
        return fee * max(1.0, mean_days / month)
    return fee


def _round_sig(x, sig=2):
    import math
    if x <= 0:
        return 0
    return round(x, sig - int(math.floor(math.log10(abs(x)))) - 1)


def _expected_fee_burn(cost, pass_prob, low, high, cur="$", pass_fee=0, pass_fee_unknown=False):
    """Average fees paid up to and including the first pass, as a range.

    On average it takes 1/p attempts to pass once. The low end of the odds gives
    the many-attempts end of the cost, and the high end gives the few-attempts end.
    `pass_fee` is what the firm charges once for the attempt that passes, so it is added
    once and never multiplied by the attempts. `pass_fee_unknown` means the firm charges
    one but does not publish the amount: the message says so instead of guessing.
    Returns (midpoint total for sorting, message).
    """
    if pass_prob <= 0.0:
        return None, "No simulated attempt passed, so there is no average cost to show."
    many = 1.0 / max(low, 1e-9)
    few = 1.0 / max(high, 1e-9)

    def _n(a):
        return f"{a:.0f}" if a >= 2 else f"{a:.1f}".replace(".0", "")

    if many > MAX_ATTEMPTS_SHOWN:
        attempts = f"{_n(few)} to more than {MAX_ATTEMPTS_SHOWN} attempts"
        money = (f"{cur}{_round_sig(cost * few + pass_fee):,.0f} to more than "
                 f"{cur}{_round_sig(cost * MAX_ATTEMPTS_SHOWN + pass_fee):,.0f}")
    else:
        a, b = _n(few), _n(many)
        attempts = f"{a} attempts" if a == b else f"{a} to {b} attempts"
        c1, c2 = _round_sig(cost * few + pass_fee), _round_sig(cost * many + pass_fee)
        money = f"{cur}{c1:,.0f}" if c1 == c2 else f"{cur}{c1:,.0f} to {cur}{c2:,.0f}"
    msg = f"{attempts} on average, about {money} in fees"
    if pass_fee:
        msg += f", including {cur}{pass_fee:,.0f} charged once when you pass"
    elif pass_fee_unknown:
        msg += (". An activation fee after you pass comes on top; the firm's rules page "
                "does not give the amount")
    return cost / pass_prob + pass_fee, msg


def currency(firm):
    return {"EUR": "€", "USD": "$"}.get(firm.get("fee_currency", "USD"), "$")


def fee_text(firm):
    t = f"{currency(firm)}{firm.get('fee') or 0:,.0f}"
    if firm.get("fee_period") == "month":
        t += " a month"
    if firm.get("_fee_estimated"):
        t += " (est.)"
    return t


NEWS_RULES = ("not_allowed", "restricted")
NEWS_TEXT = ("Your file does not say which trades were news trades, so all of them are counted here. "
             "For somebody who trades the news, these odds are too high.")


def pace_note(firms):
    """One sentence on what a calendar limit means for somebody who does not trade every day."""
    f = next((f for f in firms if f.get("pace") and f.get("time_limit_calendar_days")), None)
    if not f:
        return None
    n = phase_days(f)
    return (f"You trade about {f['pace'] * 7:.1f} days a week. Where a firm gives "
            f"{f['time_limit_calendar_days']} calendar days, that is about {n} of your trading "
            f"day{'' if n == 1 else 's'}, and the odds use that number.")


def build_preview(daily_pnls, firms, meta, iters=4000):
    firms = with_pace(firms, meta.get("pace"), len(daily_pnls))
    results = simulate_all(daily_pnls, firms, iters=iters)
    unseen = insights.unseen_losses(daily_pnls, meta.get("bets"))
    best = results[0]
    worst = results[-1]
    low = min(r.pass_prob for r in results)
    high = max(r.pass_prob for r in results)
    return {
        "generated": str(date.today()),
        "data": meta,
        "best_firm": f"{best.firm['firm_name']} — {best.firm['product']}",
        "best_prob": best.pass_prob,
        "worst_firm": f"{worst.firm['firm_name']} — {worst.firm['product']}",
        "worst_prob": worst.pass_prob,
        "odds_range": (low, high),
        "killer_rule": best.killer_rule_label,
        "verdict": verdict_for(best.pass_prob, best.range_low, bool(unseen)),
        "unseen_losses": unseen,
        "news_limited": best.firm.get("news_rule") in NEWS_RULES,
        "_results": results,  # carried internally for the full report
    }


def _build_reality_summary(firm_rows, best, results, _leverage, _robust,
                           confidence, n_trades):
    """Assemble the shareable Reality Summary + a stability-warning card.

    This is the first screen a reader (or an influencer screenshot) sees: the
    handful of facts that matter, plus an explicit reconciliation of the two
    different trust signals (data confidence vs. self-validation stability) so
    a strong fit alongside a low stability score never reads as a contradiction.
    """
    # Highest and lowest fit firms (results are sorted best-first)
    best_row = firm_rows[0] if firm_rows else None
    worst_row = firm_rows[-1] if firm_rows else None

    highest_fit = None
    if best_row:
        highest_fit = {
            "firm": best_row["firm"],
            "range": best_row["range"],
            "verdict": best_row["verdict"],
        }
    severe_mismatch = None
    if worst_row and worst_row is not best_row:
        severe_mismatch = {
            "firm": worst_row["firm"],
            "range": worst_row["range"],
            "verdict": worst_row["verdict"],
        }

    # Dominant blocker + whether failure modes contradict
    dominant_blocker = None
    blocker_count = None
    contradiction = False
    if _leverage:
        dominant_blocker = _leverage.dominant_blocker_label
        blocker_count = (f"{_leverage.firms_blocked_by_dominant} of "
                         f"{_leverage.total_firms}")
        contradiction = bool(_leverage.contradiction)

    # Stability trust from out-of-sample validation
    stability_trust = None
    stability_label = None
    if _robust and _robust.available:
        stability_trust = _robust.stability      # stable | moderate | fragile
        stability_label = {
            "stable": "Stable",
            "moderate": "Moderate",
            "fragile": "Low / Fragile",
        }.get(_robust.stability, _robust.stability)

    # Main warning line: opposite failure modes is the headline risk when present
    if contradiction:
        main_warning = ("Same behavior creates opposite failure modes across "
                        "rulesets — there is no single fix.")
    else:
        main_warning = (f"{dominant_blocker} is the broadest blocker "
                        f"({blocker_count} firms)." if dominant_blocker else
                        "See the per-ruleset breakdown below.")

    # --- Stability warning card -----------------------------------------------
    # Only fires when fit looks strong but the history is not stable, i.e. the
    # exact situation that would otherwise read as a contradiction.
    stability_warning = None
    strong_fit = bool(best_row and best_row["verdict"] == "go")
    if stability_trust == "fragile":
        warn_headline = "Your two halves disagree"
        stability_warning = {
            "headline": warn_headline,
            "body": (
                "The first and second half of your history behave very differently. "
                "One of them is not typical, and the data cannot say which. Read "
                "every number here as provisional until you have more trades."),
        }
    elif stability_trust == "moderate" and strong_fit:
        stability_warning = {
            "headline": "Your two halves differ somewhat",
            "body": (
                "Your earlier and recent trading are not quite the same, so the ranges "
                "are a fair summary but not a precise one."),
        }

    return {
        "highest_fit": highest_fit,
        "severe_mismatch": severe_mismatch,
        "dominant_blocker": dominant_blocker,
        "dominant_blocker_count": blocker_count,
        "killer_rule": best.killer_rule_label,
        "data_confidence": confidence,
        "stability_trust": stability_trust,
        "stability_trust_label": stability_label,
        "main_warning": main_warning,
        "disclaimer": "Diagnostic only — not a recommendation.",
        "stability_warning": stability_warning,
    }


def build_full_report(preview, daily_pnls, report_id=None):
    results = preview["_results"]
    _n_tr = preview["data"].get("n_trades")
    _unseen = preview["unseen_losses"]
    firm_rows = []
    for r in results:
        fee = r.firm.get("fee", 0) or 0
        burn_total, burn_msg = _expected_fee_burn(
            attempt_cost(r.firm, r.mean_days), r.pass_prob, r.range_low, r.range_high,
            currency(r.firm), float(r.firm.get("pass_fee") or 0),
            bool(r.firm.get("pass_fee_unknown")))
        firm_rows.append({
            "firm": f"{r.firm['firm_name']} — {r.firm['product']}",
            "pass_prob": r.pass_prob,
            "range": r.range_text,
            "range_low": r.range_low,
            "range_high": r.range_high,
            "verdict": verdict_for(r.pass_prob, r.range_low, bool(_unseen)),
            "killer_rule": r.killer_rule_label,
            "fee": fee,
            "fee_text": fee_text(r.firm),
            "fee_burn_total": burn_total,
            "fee_burn_msg": burn_msg,
            "retry_danger": insights.retry_danger(r.pass_prob),
            "note": r.note,
            "verification_status": r.firm.get("verification_status"),
            "breach_breakdown": r.breach_breakdown,
            "outcomes": {k: float(v) for k, v in r.outcomes.items()},
            "public_label": r.firm.get("public_label"),
            "news_limited": r.firm.get("news_rule") in NEWS_RULES,
        })

    best = results[0]
    whatif = what_if_table(daily_pnls, best.firm)
    edge_fade = edge_fade_table(daily_pnls, best.firm)
    # The unchanged history is the same question as the headline, so it gets the
    # same answer rather than a second estimate that differs by a point.
    for row in whatif + edge_fade:
        if row.get("risk_pct") == 100 or row.get("edge_pct") == 100:
            row["pass_prob"] = best.pass_prob
    firms = [r.firm for r in results]

    # --- Wave 1 insight modules (all honest diagnostics, never advice) -------
    autopsy = insights.killer_rule_autopsy(best)
    dna = insights.risk_dna(daily_pnls, preview["data"])

    # --- Cross-firm leverage map (needs the full firm list from results) ------
    _leverage = leverage_map_mod.leverage_map(results)

    # --- How sharp the range is, and what would sharpen it -------------------
    _n_days = preview["data"].get("n_days") or len(daily_pnls)
    _range = {
        "best_interval": best.range_text,
        "band_width_pct": round((best.range_high - best.range_low) * 100, 1),
        "n_days": _n_days,
        "days_to_halve": 3 * _n_days,      # width shrinks with the square root of n
    }

    # --- Out-of-sample validation layer (the model checking itself) ----------
    # Computed early so the regime read can defer to it: if the two halves of
    # the history diverge, regime must not call the record stationary.
    _robust = robustness_mod.best_robustness(results, daily_pnls)
    _robust_dict = ({"stability": _robust.stability, "gap": _robust.gap}
                    if _robust and _robust.available else None)

    # --- Regime layer (trader-level; uses raw history, firm-independent) -------
    # Passes the out-of-sample result so regime trust and self-validation agree.
    _regime = regime_analysis.regime_report(daily_pnls, robustness=_robust_dict)

    # --- Rule interaction layer (how rules compound for best-fit firm) --------
    _ri = rule_interaction.rule_interaction_analysis(
        daily_pnls, best.firm, phase_index=0)

    # --- Path-dependency layer (sequence risk on the best-fit ruleset) -------
    _seq = sequence_risk.sequence_risk(daily_pnls, best.firm, phase_index=0)
    _streak = sequence_risk.streak_profile(daily_pnls)

    # --- After the pass: the firm's own payout rules, first payout or loss ----
    _payout = payout_mod.payout_report(results, daily_pnls)
    if _unseen:
        _payout["headline"] = ("This history cannot say what happens after a pass, because the losses "
                               "that would decide it are not in it. The numbers below only repeat the "
                               "days in the file.")

    # --- Consistency cap layer (the "made money but still failed" trap) ------
    # Many firms cap how much of total profit a single day can represent.
    # This is a separate elimination path from drawdown/target rules.
    _consistency = consistency_risk_mod.best_consistency_target(
        results, {f["firm_name"]: f for f in firms}, daily_pnls)

    # --- Reality Summary (shareable first screen + stability reconciliation) --
    _reality = _build_reality_summary(
        firm_rows, best, results, _leverage, _robust,
        confidence_from(preview["data"]), _n_tr)
    if _unseen:
        _reality["stability_warning"] = {"headline": _unseen["headline"], "body": _unseen["body"]}
        _robust = None          # two halves with the same gap agree, and that would read as trust

    return {
        "reality_summary": _reality,
        "report_id": report_id or make_report_id(),
        "ruleset_version": ruleset_version(firms),
        "simulation_date": preview["generated"],
        "confidence": confidence_from(preview["data"]),
        "generated": preview["generated"],
        "data": preview["data"],
        "firm_rows": firm_rows,
        "pace_note": pace_note(firms),
        "best_firm": preview["best_firm"],
        "best_pass_prob": best.pass_prob,
        "best_killer_rule": best.killer_rule_label,
        "equity_curve": best.sample_curve,
        "equity_start": float(best.firm["account_size"]),
        "what_if": {
            "firm": preview["best_firm"],
            "label": WHATIF_LABEL,
            "rows": whatif,
        },
        "edge_fade": {"label": EDGE_LABEL, "rows": edge_fade},
        "data_audit": insights.data_quality_audit(preview["data"], daily_pnls),
        "autopsy": autopsy,
        "risk_dna": dna,
        "fee_burn_headline": insights.fee_burn_headline(firm_rows),
        "matchmaker": insights.best_fit_matchmaker(results),
        "danger_rules": insights.personal_danger_rules(autopsy, dna, best),
        "leverage_map": ({
            "dominant_blocker_label": _leverage.dominant_blocker_label,
            "firms_blocked_by_dominant": _leverage.firms_blocked_by_dominant,
            "total_firms": _leverage.total_firms,
            "dominant_firm_names": _leverage.dominant_firm_names,
            "contradiction": _leverage.contradiction,
            "aggression_firms": _leverage.aggression_firms,
            "caution_firms": _leverage.caution_firms,
            "headline": _leverage.headline,
            "detail": _leverage.detail,
        } if _leverage else None),
        "range": _range,
        "regime": _regime,
        "rule_interaction": ({
            "compound_breach_pct": _ri.compound_breach_pct,
            "solo_breach_pct": _ri.solo_breach_pct,
            "spike_then_floor_pct": _ri.spike_then_floor_pct,
            "consistency_ceiling_pct": _ri.consistency_ceiling_pct,
            "double_window_pct": _ri.double_window_pct,
            "active_rules": _ri.active_rules,
            "trap_labels": _ri.trap_labels,
            "compound_label": _ri.compound_label,
        } if _ri else {"compound_label": None, "trap_labels": []}),
        "sequence_risk": ({
            "pass_rate_shuffled": _seq.pass_rate_shuffled,
            "worst_quartile_pass": _seq.worst_quartile_pass,
            "order_sensitivity": _seq.order_sensitivity,
            "dominant_breach_label": _seq.dominant_breach_label,
            "label": _seq.label,
            "streak": _streak,
        } if _seq else {"streak": _streak, "label": None}),
        "payout": _payout,
        "consistency_risk": ({
            "firm": _consistency.firm,
            "cap_pct": _consistency.cap_pct,
            "cap_source": _consistency.cap_source,
            "applies": _consistency.applies,
            "pass_target_rate": _consistency.pass_target_rate,
            "consistency_kill_rate": _consistency.consistency_kill_rate,
            "clean_pass_rate": _consistency.clean_pass_rate,
            "best_day_share": _consistency.best_day_share,
            "headroom": _consistency.headroom,
            "headline": _consistency.headline,
            "detail": _consistency.detail,
            "label": _consistency.label,
        } if _consistency and _consistency.available else None),
        "robustness": ({
            "firm": _robust.firm,
            "n_days": _robust.n_days,
            "train_days": _robust.train_days,
            "test_days": _robust.test_days,
            "train_pass": _robust.train_pass,
            "test_pass": _robust.test_pass,
            "full_pass": _robust.full_pass,
            "gap": _robust.gap,
            "stability": _robust.stability,
            "trust_score": _robust.trust_score,
            "headline": _robust.headline,
            "detail": _robust.detail,
            "label": _robust.label,
        } if _robust and _robust.available else None),
        "disclaimer": ("Statistical simulation only. Not financial, investment or "
                       "trading advice. No outcome with any firm is guaranteed."),
    }
