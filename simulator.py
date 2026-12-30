"""
simulator.py
------------
Turns a trader's daily P/L and a list of firm rule sets into results: pass odds,
an honest range around them, and the rule that ends most failed attempts.
The simulation itself lives in engine.py.
"""

from __future__ import annotations
from dataclasses import dataclass, field

import numpy as np

import engine
from rules_engine import evaluate_phase, BREACH_LABELS

DEFAULT_ITERS = 4000


@dataclass
class FirmResult:
    firm: dict
    pass_prob: float                      # 0..1, full challenge (all phases chained)
    phase1_prob: float
    killer_rule_key: str
    killer_rule_label: str
    breach_breakdown: dict                # reason_key -> share of failures
    outcomes: dict = field(default_factory=dict)   # 'passed' and each rule -> share of attempts
    range_low: float = 0.0                # middle 80% over redrawn histories
    range_high: float = 1.0
    mean_days: float = 0.0                # trading days one attempt lasts on average
    sample_curve: list[float] = field(default_factory=list)
    note: str = ""

    @property
    def range_text(self) -> str:
        return engine.range_text(self.range_low, self.range_high)


def _note(firm: dict) -> str:
    parts = []
    if firm.get("drawdown_type", "").startswith("trailing"):
        parts.append("Trailing drawdown is estimated from end-of-day balances.")
    if not firm.get("time_limit_calendar_days"):
        parts.append(f"No time limit at this firm; simulated for up to "
                     f"{engine.MAX_DAYS} trading days per phase.")
    return " ".join(parts)


def simulate_firm(daily_pnls: list[float], firm: dict, iters: int = DEFAULT_ITERS,
                  seed: int | None = None, with_range: bool = True) -> FirmResult:
    if not daily_pnls:
        return FirmResult(firm, 0.0, 0.0, "target_not_reached",
                          BREACH_LABELS["target_not_reached"], {}, 0.0, 1.0)
    rng = np.random.default_rng(seed)
    prob, p1, counts, days = engine.simulate(daily_pnls, firm, iters, rng)
    lo, hi = (engine.pass_range(daily_pnls, firm, prob, rng) if with_range
              else (prob, prob))
    total = sum(counts.values()) or 1
    # With almost no failed attempt there is no rule to blame, and naming one next to
    # "over 99% passed" would contradict it.
    key = "none" if prob >= 0.99 else max(counts, key=counts.get) if counts else "target_not_reached"

    d = np.asarray(daily_pnls, dtype=float)
    one = d[engine.block_indices(d.size, 1, engine.phase_days(firm),
                                 engine.block_length(d), rng)][0]
    curve = evaluate_phase([float(x) for x in one], firm, 0).equity_curve

    return FirmResult(
        firm=firm, pass_prob=prob, phase1_prob=p1,
        killer_rule_key=key, killer_rule_label=BREACH_LABELS.get(key, key),
        breach_breakdown={k: v / total for k, v in counts.items()},
        outcomes={"passed": prob, **counts},
        range_low=lo, range_high=hi, mean_days=days, sample_curve=curve, note=_note(firm))


def simulate_all(daily_pnls: list[float], firms: list[dict],
                 iters: int = DEFAULT_ITERS, seed: int | None = 42) -> list[FirmResult]:
    results = [simulate_firm(daily_pnls, f, iters=iters, seed=seed) for f in firms]
    results.sort(key=lambda r: r.pass_prob, reverse=True)
    return results


def verdict_for(prob: float, low: float, unseen: bool = False) -> str:
    """`unseen`: the losses that would decide it are not in the history. Then nothing better than
    'untested' is said; a history that fails anyway is still a mismatch. 'go' needs more than a good middle: even the low end of the range has to
    hold up, so a lucky short history is never called a strong fit."""
    if prob >= 0.55 and low >= 0.30:
        return "untested" if unseen else "go"
    if prob >= 0.30:
        return "untested" if unseen else "wait"
    return "skip"
