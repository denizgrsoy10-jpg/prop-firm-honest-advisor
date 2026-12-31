"""
insights.py — Wave 1 "Report Superiority" modules.

Everything here is computed from data we already have (daily P/L series, parsed
meta, simulator results, verified firm rules). No new storage, no new pages, no
network. Every output is honestly framed as a *diagnostic*, never advice, never a
guarantee. When the data can't support a claim, we say so instead of inventing it.
"""
from __future__ import annotations
import statistics as st


# ---------------------------------------------------------------- data quality
def confidence_label(n_days: int) -> str:
    """How far a history of this length can narrow the answer."""
    return "High" if n_days >= 250 else "Medium" if n_days >= 100 else "Low"


def data_quality_audit(meta: dict, daily_pnls: list[float]) -> dict:
    n_days = meta.get("n_days", len(daily_pnls))
    n_trades = meta.get("n_trades", 0)
    outliers = 0
    if len(daily_pnls) >= 5:
        m = st.mean(daily_pnls)
        sd = st.pstdev(daily_pnls) or 1.0
        outliers = sum(1 for d in daily_pnls if abs(d - m) > 3 * sd)
    conf = confidence_label(n_days)
    why = {
        "High": "A year or more of trading days. The range is as tight as history can make it.",
        "Medium": "Around half a year of trading days. Useful, but the range is still wide.",
        "Low": "Less than half a year of trading days. Read the range, not the middle of it.",
    }[conf]
    return {
        "n_trades": n_trades, "n_days": n_days,
        "profitable_days": meta.get("profitable_days"),
        "outliers": outliers,
        "confidence": conf, "confidence_why": why,
        "warnings": meta.get("warnings", []),
    }


# ------------------------------------------------------------------- risk DNA
def _label(x, lo, hi):
    return "Low" if x < lo else ("High" if x > hi else "Medium")


def risk_dna(daily_pnls: list[float], meta: dict) -> dict:
    n = len(daily_pnls)
    if n < 5:
        return {"available": False,
                "note": "Not enough history for a behavioral read (need ≥5 trading days)."}

    pos = [d for d in daily_pnls if d > 0]
    neg = [d for d in daily_pnls if d < 0]
    total_abs = sum(abs(d) for d in daily_pnls) or 1.0

    # longest losing streak
    streak = best = 0
    for d in daily_pnls:
        streak = streak + 1 if d < 0 else 0
        best = max(best, streak)

    # how much of total gains came from the single best day
    profit_concentration = (max(pos) / sum(pos)) if pos else 0.0
    # how much of all movement is one day
    largest_day_dependency = (max(abs(d) for d in daily_pnls) / total_abs)
    # risk drift: did daily swing size grow in the second half?
    half = n // 2
    sd1 = st.pstdev(daily_pnls[:half]) if half >= 2 else 0.0
    sd2 = st.pstdev(daily_pnls[half:]) if (n - half) >= 2 else 0.0
    risk_drift = (sd2 / sd1) if sd1 else 1.0
    # behavior after a losing day
    after_loss = [daily_pnls[i + 1] for i in range(n - 1) if daily_pnls[i] < 0]
    recovery = (sum(after_loss) / len(after_loss)) if after_loss else 0.0

    metrics = {
        "longest_loss_streak": best,
        "profit_concentration": round(profit_concentration, 2),
        "largest_day_dependency": round(largest_day_dependency, 2),
        "risk_drift": round(risk_drift, 2),
        "loss_streak_sensitivity": _label(best, 2, 4),
        "concentration_label": _label(profit_concentration, .25, .45),
        "drift_label": _label(risk_drift, .8, 1.3),
        "recovery_after_loss": round(recovery, 2),
    }

    # pick the single most dangerous behavior, honestly
    flags = []
    if best >= 4:
        flags.append(("Long losing streaks",
                      f"Worst observed run: {best} losing days in a row. Drawdown rules become sensitive to runs of this length."))
    if profit_concentration >= .45:
        flags.append(("Profit concentration",
                      "A large share of your gains came from one day; remove it and the edge thins."))
    if risk_drift >= 1.3:
        flags.append(("Rising risk over time",
                      "Your daily swings grew later in the sample — risk creeping up."))
    if largest_day_dependency >= .4:
        flags.append(("One-day dependency",
                      "A single day dominates your P/L; the rest is closer to break-even."))
    if not flags:
        flags.append(("No dominant red flag",
                      "No single behavior stands out as the main risk on this sample."))

    return {"available": True, "metrics": metrics,
            "most_dangerous_behavior": flags[0][0],
            "behavior_note": flags[0][1],
            "all_flags": flags,
            "label": "Behavioral risk diagnostics — not advice."}


# ---------------------------------------------------------- killer-rule autopsy
_AUTOPSY = {
    "trailing": {
        "mechanism": ("A trailing drawdown follows your highest equity. After an early "
                      "profit spike the floor ratchets up, so ordinary pullbacks now sit "
                      "much closer to the breach line."),
        "path": ["Early profit moves your equity to a new high",
                 "The trailing floor ratchets up with it",
                 "A normal cluster of losses follows",
                 "Equity touches the raised floor and the attempt ends"],
        "reduce": ["Position size: smaller days use less of the trailing room",
                   "Big winning days: each new high lifts the floor behind it",
                   "The rule itself: a static floor does not follow you up"],
    },
    "profit target": {
        "mechanism": ("At your historical pace the profit target is often not reached in the "
                      "days available. You run out of time, not capital."),
        "path": ["Gains arrive, but slowly",
                 "The days run out before the target is reached",
                 "The attempt ends without a single broken loss limit"],
        "reduce": ["The size of the target: a lower one needs fewer good days",
                   "The time allowed: many firms set no limit at all",
                   "Your average day: larger positions reach it sooner and also "
                   "hit loss limits more often"],
    },
    "daily loss": {
        "mechanism": ("A single bad day breaches the daily loss limit before the account-"
                      "level drawdown is ever in play."),
        "path": ["One outsized losing day",
                 "Daily loss limit hit",
                 "Challenge fails that day"],
        "reduce": ["Your worst single days: this rule only looks at one day at a time",
                   "Position size: the same bad day is smaller at lower size",
                   "The rule itself: limits differ from 3% to 5%, and some firms "
                   "only pause the day"],
    },
    "drawdown": {
        "mechanism": ("Cumulative losses reach the maximum drawdown ceiling over several "
                      "sessions rather than in one day."),
        "path": ["A run of losing sessions",
                 "Cumulative loss grows",
                 "The maximum drawdown is reached and the attempt ends"],
        "reduce": ["Position size: a losing run costs less at lower size",
                   "How long your losing runs are, more than how often they come",
                   "The rule itself: allowances range from 4% to 10%"],
    },
    "consistency": {
        "mechanism": ("A consistency rule caps how much of your profit can come from one "
                      "day; your best day is too large a share of the total."),
        "path": ["One day carries most of the profit",
                 "Best-day share exceeds the consistency cap",
                 "Payout/qualification blocked"],
        "reduce": ["Spreading gains across more sessions reduces best-day "
                   "share of total profit",
                   "Single-day concentration of profit is the mechanical "
                   "trigger for consistency-rule failures",
                   "Firms without a consistency cap are mechanically "
                   "permissive for concentrated profit days"],
    },
}


def killer_rule_autopsy(best_result) -> dict:
    label = (getattr(best_result, "killer_rule_label", "") or "")
    if getattr(best_result, "killer_rule_key", "") == "none":
        return {"rule": label, "path": [], "reduce": [],
                "mechanism": ("Nearly every simulated attempt on the closest rule set passed, so no rule "
                              "ended enough of them to be named."),
                "label": "General failure mechanism for this rule type — not advice."}
    key = next((k for k in _AUTOPSY if k in label.lower()), None)
    tpl = _AUTOPSY.get(key)
    if not tpl:
        return {"rule": label or "—",
                "mechanism": "This is the rule that ended the most simulated attempts for you.",
                "path": [], "reduce": [],
                "label": "General failure mechanism for this rule type — not advice."}
    return {"rule": label, "mechanism": tpl["mechanism"], "path": tpl["path"],
            "reduce": tpl["reduce"],
            "label": "General failure mechanism for this rule type — not advice."}


# --------------------------------------------------------------- fee burn 2.0
def retry_danger(pass_prob: float) -> str:
    if pass_prob >= .5:
        return "Low"
    if pass_prob >= .2:
        return "Moderate"
    if pass_prob >= .08:
        return "High"
    return "Severe"


def fee_burn_headline(firm_rows: list[dict]) -> dict:
    """A single honest reality line based on the cheapest-looking trap."""
    worst = None
    for r in firm_rows:
        if r.get("fee_burn_total") is None:
            continue
        if worst is None or r["fee_burn_total"] > worst["fee_burn_total"]:
            worst = r
    note = ("A low entry fee is not cheap if the retry loop is expensive. "
            "We price the whole loop, not just the first attempt.")
    return {"note": note,
            "worst_firm": worst["firm"] if worst else None,
            "worst_burn": worst["fee_burn_total"] if worst else None}


# ------------------------------------------------------- best-fit matchmaker
def _firm_profile(f: dict) -> list[str]:
    out = []
    dt = (f.get("drawdown_type") or "").lower()
    if "static" in dt:
        out.append("Static drawdown (floor doesn't trail your equity)")
    elif "intraday" in dt:
        out.append("Intraday trailing drawdown (tightest)")
    elif "trailing" in dt or "eod" in dt:
        out.append("End-of-day trailing drawdown")
    tgt = max((p.get("target_pct", 0) for p in f.get("phases", [])), default=0)
    if tgt:
        out.append(f"Profit target {tgt:g}%" + (" — lower" if tgt <= 6 else " — higher"))
    if not f.get("min_trading_days"):
        out.append("No minimum-day pressure")
    else:
        out.append(f"Min {f['min_trading_days']} trading days")
    if not f.get("consistency_rule_pct"):
        out.append("No consistency cap")
    else:
        out.append(f"Consistency cap {f['consistency_rule_pct']:g}%")
    if f.get("daily_loss_limit_pct"):
        out.append(f"Daily loss limit {f['daily_loss_limit_pct']:g}%")
    return out


def best_fit_matchmaker(results) -> dict:
    if not results:
        return {}
    best = results[0]
    worst = results[-1]
    return {
        "best_firm": f"{best.firm['firm_name']} — {best.firm['product']}",
        "best_why": _firm_profile(best.firm),
        "best_odds": best.pass_prob,
        "worst_firm": f"{worst.firm['firm_name']} — {worst.firm['product']}",
        "worst_why": _firm_profile(worst.firm),
        "worst_odds": worst.pass_prob,
        "label": "Based on this uploaded history and verified rules — not a recommendation.",
    }


# --------------------------------------------------------- personal danger rules
def personal_danger_rules(autopsy: dict, dna: dict, best_result) -> dict:
    rules = []
    lab = (getattr(best_result, "killer_rule_label", "") or "").lower()
    if "trailing" in lab:
        rules.append("With a trailing floor, every new high also raises the level that ends the attempt.")
        rules.append("A static floor does not move up behind you; compare those rows in the table.")
    if "daily loss" in lab:
        rules.append("One bad day ends more of your simulated attempts than a slow losing run does.")
    if "profit target" in lab:
        rules.append("Your attempts mostly run out of days. Rule sets without a time limit do not have this problem.")
    if dna.get("available"):
        m = dna["metrics"]
        if m["longest_loss_streak"] >= 4:
            rules.append(f"You had a run of {m['longest_loss_streak']} losing days. Any loss limit you accept has to survive one of those.")
        if m["risk_drift"] >= 1.3:
            rules.append("Your daily swings were larger in the second half of this history than in the first.")
    rules.append("Run this again when you have more trading days. More history is the only thing that narrows the range.")
    # de-dup, cap at 5
    seen, final = set(), []
    for r in rules:
        if r not in seen:
            seen.add(r); final.append(r)
    return {"rules": final[:5],
            "label": "Notes from your own history. Not advice."}


# ------------------------------------------------- losses that are not in the file
def unseen_losses(daily_pnls, bets: dict | None = None) -> dict | None:
    """Why this history cannot be simulated honestly, or None if it can.

    Three ways to hide a loss: there are hardly any losing days, the size grows after a loss
    (martingale), or losing trades are added to instead of closed (grid). Holding several trades
    at once is ordinary, so additions only count when almost no position closed at a loss."""
    few = few_losses(daily_pnls)
    if few or not bets:
        return few
    end = ("It cannot show the one that has not happened yet, and that one is the size of many wins. "
           "Read the odds here as unknown, not as safe.")
    if bets["chases"]:
        return {"headline": "Your size grows after a loss",
                "body": (f"After a losing trade the next one was at least 1.4 times as big in "
                         f"{bets['up_after_loss']:.0%} of cases, after a winning one in "
                         f"{bets['up_after_win']:.0%}. Wins stay small and one long losing run takes many of "
                         f"them back. A simulation can only replay the runs that are in the file. {end}")}
    if bets["adds"] >= max(5, 0.05 * bets["trades"]) and bets["losing"] < 0.10 * bets["bets"]:
        return {"headline": "Your losing trades are added to, not closed",
                "body": (f"{bets['adds']} of your {bets['trades']} trades were opened while the trades already "
                         f"open on the same symbol, in the same direction, were losing. Counted together they "
                         f"are {bets['bets']} positions, and {bets['losing']} of them closed at a loss. A "
                         f"simulation can only replay losses that are in the file. {end}")}
    return None


def few_losses(daily_pnls) -> dict | None:
    """A history with hardly any losing day cannot be simulated honestly: the engine can only
    replay losses it has seen. Grid and martingale accounts look like this until they break."""
    n = len(daily_pnls)
    k = sum(1 for x in daily_pnls if x < 0)
    if n == 0 or (k >= 5 and k >= 0.05 * n):
        return None
    who = "None" if k == 0 else f"Only {k}"
    return {
        "losing_days": k, "days": n,
        "headline": "Too few losing days to judge",
        "body": (f"{who} of your {n} trading days lost money. A simulation can only replay losses "
                 "that are in the file. It cannot show the one that has not happened yet. Grid and "
                 "martingale trading looks exactly like this until the day it breaks. Read the odds "
                 "here as unknown, not as safe."),
    }
