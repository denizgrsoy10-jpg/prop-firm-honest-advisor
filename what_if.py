"""
what_if.py
----------
Two questions about the trader's best-fit rule set:

  what_if_table   - what if every position were smaller?
  edge_fade_table - what if the average day were worse than in this history?

The second one matters because a history that gets uploaded is usually a good
one. Showing the result with half the edge, and with none, tells the trader how
much of the answer is skill in the sample and how much is the rule set itself.
"""

from __future__ import annotations
from simulator import simulate_firm

WHATIF_LABEL = ("Every past day scaled by the same factor. A first-order estimate, "
                "not a guarantee and not a size recommendation.")
EDGE_LABEL = ("Your days with their average moved towards zero. At 0% you have no edge "
              "at all, so whatever is left is luck and the shape of the rules.")

DEFAULT_PRESETS = [1.00, 0.80, 0.65, 0.50]
EDGE_PRESETS = [1.00, 0.50, 0.00]


def scale_pnls(daily_pnls: list[float], factor: float) -> list[float]:
    return [p * factor for p in daily_pnls]


def fade_edge(daily_pnls: list[float], keep: float) -> list[float]:
    """Keep `keep` of the average day; the swings around it stay the same."""
    if not daily_pnls:
        return []
    mean = sum(daily_pnls) / len(daily_pnls)
    return [p - mean * (1.0 - keep) for p in daily_pnls]


def _row(pnls, firm, iters, seed):
    r = simulate_firm(pnls, firm, iters=iters, seed=seed, with_range=False)
    return {"pass_prob": r.pass_prob, "killer_rule_label": r.killer_rule_label}


def what_if_table(daily_pnls: list[float], firm: dict, presets=DEFAULT_PRESETS,
                  iters: int = 4000, seed: int = 7) -> list[dict]:
    return [{"risk_pct": int(round(f * 100)),
             **_row(scale_pnls(daily_pnls, f), firm, iters, seed)} for f in presets]


def edge_fade_table(daily_pnls: list[float], firm: dict, presets=EDGE_PRESETS,
                    iters: int = 4000, seed: int = 7) -> list[dict]:
    return [{"edge_pct": int(round(k * 100)),
             **_row(fade_edge(daily_pnls, k), firm, iters, seed)} for k in presets]
