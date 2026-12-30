"""
rules_engine.py
---------------
Loads firm rulesets (JSON) and evaluates a single equity path (a sequence of
daily P/L values) against one challenge phase's rules.

Honesty notes (these are surfaced to the user, never hidden):
- We only have daily net P/L, not tick data. "Intraday" drawdown is therefore
  approximated from end-of-day balances. This is flagged wherever it matters.
- Futures $ thresholds (e.g. Apex) are approximated as a % of account size.
- Rulesets marked verification_status="needs_verification" are never scored.
"""

from __future__ import annotations
import json
import os
from dataclasses import dataclass, field
from typing import Optional

FIRMS_DIR = os.path.join(os.path.dirname(__file__), "firms")

# Human-readable labels for each breach reason (the "killer rule").
BREACH_LABELS = {
    "daily_loss_limit": "Daily loss limit",
    "max_drawdown": "Maximum drawdown",
    "trailing_drawdown": "Trailing drawdown",
    "consistency_rule": "Consistency / best-day rule",
    "min_trading_days": "Minimum trading days not met",
    "min_profitable_days": "Minimum profitable days not met",
    "target_not_reached": "Profit target not reached",
    "none": "None stands out",
}


def load_firms(firms_dir: str | None = None) -> list[dict]:
    """
    Load every firm ruleset, whether they live in a firms/ subfolder OR sit flat
    in the repo root (GitHub's web upload sometimes flattens folders). We only
    accept JSON files that actually look like a ruleset (have firm_name + phases),
    so other JSON in the repo is ignored. Deduped by id, firms/ wins.
    """
    base = os.path.dirname(os.path.abspath(__file__))
    search_dirs = []
    if firms_dir:
        search_dirs.append(firms_dir)
    search_dirs += [os.path.join(base, "firms"), base]

    firms: dict[str, dict] = {}
    for d in search_dirs:
        if not os.path.isdir(d):
            continue
        for name in sorted(os.listdir(d)):
            if not name.endswith(".json"):
                continue
            try:
                with open(os.path.join(d, name), "r", encoding="utf-8") as fh:
                    data = json.load(fh)
            except Exception:
                continue
            if isinstance(data, dict) and "firm_name" in data and "phases" in data:
                key = data.get("id", name)
                if key not in firms:   # first hit wins -> firms/ before root
                    firms[key] = data
    return list(firms.values())


def available_account_sizes(firms: list[dict]) -> list[int]:
    """Union of all account sizes offered across the given firms, sorted."""
    sizes = set()
    for f in firms:
        for t in (f.get("size_tiers") or []):
            sizes.add(int(t["size"]))
        sizes.add(int(f.get("account_size", 0)))
    sizes.discard(0)
    return sorted(sizes)


def apply_account_size(firm: dict, size: int) -> dict | None:
    """Return a copy of `firm` at `size`, or None if the firm does not sell it.

    A size tier may carry its own limits (a 100K futures account often has a 3%
    drawdown where the 50K has 4%), so every key in the tier overrides the base.
    The trader's P/L is NOT rescaled here: the same dollars meet every firm, so
    the comparison between firms is fair. See scale_history().
    """
    tier = next((t for t in (firm.get("size_tiers") or [])
                 if int(t["size"]) == int(size)), None)
    if tier is None:
        return None
    out = dict(firm)
    out.update({k: v for k, v in tier.items() if k not in ("size", "fee_estimated")})
    out["account_size"] = int(tier["size"])
    out["_fee_estimated"] = bool(tier.get("fee_estimated"))
    return out


def scale_history(daily_pnls: list[float], history_balance: float | None,
                  size: int) -> list[float]:
    """Resize P/L so the trader risks the same share of the new account.

    A 1% day on a 10K account becomes a 1% day on a 50K challenge. Without a
    history balance the dollars are used as they are.
    """
    if not history_balance or history_balance <= 0:
        return list(daily_pnls)
    k = float(size) / float(history_balance)
    return [x * k for x in daily_pnls]


def verified(firms: list[dict]) -> list[dict]:
    """Only rule sets checked against the firm's own rules are ever scored."""
    return [f for f in firms if f.get("verification_status") == "verified"]


@dataclass
class PhaseResult:
    passed: bool
    breach_reason: Optional[str] = None
    days_used: int = 0
    final_balance: float = 0.0
    equity_curve: list[float] = field(default_factory=list)


def evaluate_phase(daily_pnls: list[float], firm: dict, phase_index: int) -> PhaseResult:
    """
    Walk one phase day by day and return whether it passes and, if not, the
    FIRST rule that ended it (the 'killer rule' for this path). Same rules as
    engine.evaluate_paths, for a single path, with the equity curve kept.
    """
    from engine import rule_params
    p = rule_params(firm, phase_index)
    start = p["start"]
    balance = peak = start
    counted = best = 0.0
    profitable_days = 0
    curve = [start]

    for i, pnl in enumerate(daily_pnls, start=1):
        if p["daily_pct"] is not None and pnl < 0:
            base = balance if p["daily_on_previous"] else start
            if -pnl > p["daily_pct"] * base:
                return PhaseResult(False, "daily_loss_limit", i, balance, curve)

        balance += pnl
        counted += min(pnl, p["day_cap"]) if p["day_cap"] else pnl
        curve.append(balance)
        best = max(best, pnl)
        if pnl > 0 and pnl >= p["profit_day_min"]:
            profitable_days += 1
        peak = max(peak, balance)

        if p["dd"] is not None:
            if p["trailing"]:
                floor = peak - p["dd"]
                if p["lock_at_start"]:
                    floor = min(floor, start)
            else:
                floor = start - p["dd"]
            if balance < floor:
                reason = "trailing_drawdown" if p["trailing"] else "max_drawdown"
                return PhaseResult(False, reason, i, balance, curve)

        if (counted >= p["target"] and i >= p["min_days"]
                and profitable_days >= p["min_profit_days"]):
            if (p["best_day_pct"] is not None
                    and best > float(p["best_day_pct"]) / 100.0 * (balance - start)):
                if p["best_day_extends"]:
                    continue        # not a breach: keep trading until it is met
                return PhaseResult(False, "consistency_rule", i, balance, curve)
            return PhaseResult(True, None, i, balance, curve)

    n = len(daily_pnls)
    reason = "target_not_reached"
    if counted >= p["target"]:
        if profitable_days < p["min_profit_days"]:
            reason = "min_profitable_days"
        elif n < p["min_days"]:
            reason = "min_trading_days"
        elif p["best_day_pct"] is not None:
            reason = "consistency_rule"
    return PhaseResult(False, reason, n, balance, curve)


def ruleset_version(firms: list[dict]) -> str:
    """Version stamp: the OLDEST check date among the rule sets used, so the stamp
    never makes one stale rule set look fresher than it is."""
    dates = [f.get("last_verified_date") for f in firms if f.get("last_verified_date")]
    return f"RULESET-{min(dates)}" if dates else "RULESET-unversioned"
