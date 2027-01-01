"""
expiry.py
---------
The day the money runs out, if the account goes on the way this file did.

The trader's own days are replayed in blocks, so losing streaks stay streaks, from the balance the
file ends with until nine tenths of it is gone. Every replay first redraws the history itself: forty
days are a small sample, and their average could easily have been another one. That is why the
answer is a date with a range around it, and why there is no date at all when the file cannot show
how the account ends (insights.unseen_losses).
"""
from __future__ import annotations
from datetime import date, timedelta

import numpy as np

import engine

LEFT = 0.1          # "run out": a tenth of the balance is left
YEARS = 5
REDRAWS, ROWS = 100, 40


def run_out(daily, calendar_days: int | None, balance: float, today: date | None = None,
            seed: int = 42) -> dict | None:
    """{"half", "early", "late": date or None, "gone": share within five years}, or None if the file
    has no dates, too few days or no money left."""
    if not calendar_days or len(daily) < 10 or balance <= 0:
        return None
    d = np.asarray(daily, dtype=float)
    per_day = len(d) / calendar_days                     # trading days for each day on the calendar
    days = max(1, int(YEARS * 365.25 * per_day))
    rng = np.random.default_rng(seed)
    block = engine.block_length(d)
    hist = d[engine.block_indices(len(d), REDRAWS, len(d), block, rng)]
    paths = engine._paths(hist, ROWS, days, block, rng)

    left = np.full(paths.shape[0], float(balance))
    hit = np.full(paths.shape[0], np.inf)
    live = np.arange(paths.shape[0])
    for t in range(days):
        left[live] += paths[live, t]
        out = left[live] <= LEFT * balance
        if out.any():
            hit[live[out]] = t + 1
            live = live[~out]
            if not live.size:
                break

    hit.sort()
    today = today or date.today()

    def when(share):
        t = hit[int(np.ceil(share * hit.size)) - 1]
        return None if np.isinf(t) else today + timedelta(days=max(1, round(t / per_day)))

    return {"half": when(0.5), "early": when(0.25), "late": when(0.75),
            "gone": float(np.isfinite(hit).mean())}


def words(r: dict, balance: float) -> tuple[str, str]:
    """Headline and sentence for the preview."""
    def d(x):
        return f"{x.day} {x:%B %Y}"
    gone = round(100 * r["gone"])
    if r["half"]:
        late = f"One in four is still going on {d(r['late'])}." if r["late"] else \
            f"One in four is still going after {YEARS} years."
        return f"Expires {d(r['half'])}", (
            f"Played forward from the ${balance:,.0f} this file ends with, half of "
            f"{REDRAWS * ROWS:,} replays have run out of money by then. One in four is empty by "
            f"{d(r['early'])}. {late}")
    if gone >= 10:
        return "No date yet", (f"In {YEARS} years {gone} replays in 100 run out of money, starting from the "
                               f"${balance:,.0f} this file ends with. The others are still going.")
    return "No expiry date found", (
        f"Played forward from the ${balance:,.0f} this file ends with, "
        f"{'almost every replay' if gone < 1 else f'{100 - gone} replays in 100'} still had money after "
        f"{YEARS} years. That holds only as long as your results do.")
