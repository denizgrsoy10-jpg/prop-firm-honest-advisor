"""
robustness.py — Layer 9: Out-of-Sample Validation

Every other layer tells you what the model concludes. This one asks the harder
question: how much should you trust that conclusion at all?

A pass-odds number from a short history can be a real edge — or the fingerprint
of a hot streak that's about to revert. The only honest way to tell them apart
is to make the model prove itself out-of-sample: learn from the first half of
the trader's history, then test that prediction on the second half it never saw.
If the two halves agree, the edge is probably real and the headline odds are
trustworthy. If they diverge wildly, the single number is hiding a regime split,
and the trader should gather more data before betting on it.

No prop tool does this, because it means the product grading its own homework in
public. Candor's whole brand is honesty, so this belongs here.

Pure-Python (no scipy/numpy). Diagnostic only, not advice.

Masking note (showroom name, mechanism hidden):
  - "Self-Validation Split"  (the train/test out-of-sample check)
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import List, Optional


# ---------------------------------------------------------------------------
# Data container
# ---------------------------------------------------------------------------
@dataclass
class Robustness:
    """Out-of-sample validation result for the best-fit firm."""
    firm: str
    n_days: int
    train_days: int
    test_days: int

    train_pass: float = 0.0       # pass odds learned on first half
    test_pass: float = 0.0        # pass odds observed on second half
    full_pass: float = 0.0        # pass odds on the whole history
    gap: float = 0.0              # |train - test|

    stability: str = ""           # "stable" | "moderate" | "fragile"
    trust_score: int = 0          # 0-100, higher = more trustworthy headline

    headline: str = ""
    detail: str = ""
    label: str = ""
    available: bool = True


# ---------------------------------------------------------------------------
# Core: the same engine as the headline odds, run on one part of the history
# ---------------------------------------------------------------------------
def _pass_rate(pnls: List[float], firm: dict, trials: int, seed: int) -> Optional[float]:
    if not pnls or len(pnls) < 3:
        return None
    from simulator import simulate_firm
    return simulate_firm(pnls, firm, iters=trials, seed=seed, with_range=False).pass_prob


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------
def robustness_report(
    firm: dict,
    daily_pnls: List[float],
    *,
    trials: int = 2500,
    seed: int = 17,
    full_pass: float | None = None,
) -> Robustness:
    """Build an out-of-sample validation result for one firm.

    Splits the trader's daily history in half (chronologically), learns pass
    odds on the first half, tests on the second, and reports how well the two
    agree. A small gap means the headline odds are trustworthy; a large gap
    means the single number is masking a regime split.

    `full_pass` is the full-history figure the report already shows. Passing it
    in keeps one number for one question instead of two that differ by noise.
    """
    name = firm.get("firm_name", "This firm")
    n = len(daily_pnls)

    # Need enough days to split meaningfully (at least ~6 per half + signal)
    if n < 12:
        return Robustness(
            firm=name, n_days=n, train_days=0, test_days=0, available=False,
            label=("Not enough trading history to validate out-of-sample yet — "
                   "this check needs a longer record to split into train/test."),
        )

    mid = n // 2
    first_half = daily_pnls[:mid]
    second_half = daily_pnls[mid:]

    train_pass = _pass_rate(first_half, firm, trials, seed)
    test_pass = _pass_rate(second_half, firm, trials, seed + 1)
    if full_pass is None:
        full_pass = _pass_rate(daily_pnls, firm, trials, seed + 2)

    if train_pass is None or test_pass is None:
        return Robustness(
            firm=name, n_days=n, train_days=len(first_half),
            test_days=len(second_half), available=False,
            label=("One half of your history was too thin to validate "
                   "out-of-sample. Add more trades to enable this check."),
        )

    gap = abs(train_pass - test_pass)

    # Stability bands + trust score
    if gap < 0.10:
        stability = "stable"
        trust_score = max(60, int(100 - gap * 400))   # ~60-100
    elif gap < 0.25:
        stability = "moderate"
        trust_score = int(60 - (gap - 0.10) * 200)     # ~30-60
    else:
        stability = "fragile"
        trust_score = max(5, int(30 - (gap - 0.25) * 80))  # ~5-30

    # --- narrative ----------------------------------------------------------
    headline = (
        f"Out-of-sample check: trained on your first {len(first_half)} days "
        f"({train_pass*100:.0f}% odds), tested on your last {len(second_half)} "
        f"({test_pass*100:.0f}% odds). The two halves "
        + ("agree closely." if stability == "stable"
           else "differ somewhat." if stability == "moderate"
           else "diverge sharply.")
    )

    if stability == "stable":
        detail = (
            f"Your pattern reproduces across both halves, so the full-history "
            f"figure ({full_pass*100:.0f}%) is a fair summary rather than an artifact of "
            f"one lucky stretch. This is the strongest case the data can make "
            f"for treating the odds as real."
        )
    elif stability == "moderate":
        detail = (
            f"There is some drift between your earlier and later trading, so the "
            f"full-history figure ({full_pass*100:.0f}%) is reasonable but not rock-solid. "
            f"Treat it as a central estimate with real uncertainty on either side."
        )
    else:
        detail = (
            f"Your two halves tell very different stories, so the single "
            f"{full_pass*100:.0f}% figure is averaging a weak stretch and a "
            f"strong one. That pattern is the fingerprint of a hot-or-cold run "
            f"rather than a stable edge. More history is needed before any single "
            f"number means much."
        )

    label = (
        "Out-of-sample validation splits your own history into train and test "
        "halves — the model checking its own prediction on data it didn't learn "
        "from. A diagnostic of how much to trust the headline odds, not a "
        "recommendation or a guarantee."
    )

    return Robustness(
        firm=name, n_days=n, train_days=len(first_half),
        test_days=len(second_half), train_pass=train_pass, test_pass=test_pass,
        full_pass=full_pass, gap=gap, stability=stability,
        trust_score=trust_score, headline=headline, detail=detail, label=label,
        available=True,
    )


# ---------------------------------------------------------------------------
# Convenience: validate on the best-fit firm
# ---------------------------------------------------------------------------
def best_robustness(results, daily_pnls: List[float]):
    """Run out-of-sample validation on the single best-fit firm from
    simulate_all results (sorted by pass odds).
    """
    if not results:
        return None
    top = results[0]
    firm = getattr(top, "firm", None)
    if isinstance(firm, dict):
        return robustness_report(firm, daily_pnls,
                                 full_pass=getattr(top, "pass_prob", None))
    return None
