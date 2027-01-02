"""
engine.py
---------
Fast path simulation. Same rules as rules_engine.evaluate_phase, evaluated for
many simulated attempts at once with numpy. test_engine.py checks that both give
the same answer on the same paths.

Three decisions a reader should know about:

1. TIME. A phase runs for as long as the firm allows. Where a firm sets no time
   limit the simulation stops after MAX_DAYS trading days (about a year) and the
   report says so.
2. RANGE. pass_range() is a two-layer bootstrap. It first redraws the trader's own
   history (what another stretch of the same trading could have looked like), then
   works out pass odds for each redraw. The middle 80% of those answers is the
   range. Few trading days give a wide range, and that is the honest result.
3. DATA. Only daily closed profit and loss is known. A day that dipped below a
   limit and recovered looks fine here, so real odds are likely to be lower.
"""

from __future__ import annotations
import numpy as np

MAX_DAYS = 250                 # trading days simulated when a firm sets no limit
RANGE_HISTORIES = 160          # redraws of the trader's history
RANGE_PATHS = 220              # attempts simulated per redraw

REASONS = ("", "daily_loss_limit", "max_drawdown", "trailing_drawdown",
           "consistency_rule", "min_profitable_days", "min_trading_days",
           "target_not_reached")
_R = {k: i for i, k in enumerate(REASONS)}


WEEKDAYS = 5 / 7               # trading days per calendar day for somebody who trades every weekday


def with_pace(firms: list[dict], pace: float | None, days: int) -> list[dict]:
    """The same firms, told how often this trader trades. A rule written in calendar days (a 30-day
    limit, a monthly fee, a two-week wait) holds fewer trading days for somebody who trades twice a
    week. Anyone close to every weekday keeps the plain weekday count, so holidays change nothing."""
    if not pace or days < 10 or pace >= 0.65:
        return firms
    return [{**f, "pace": pace} for f in firms]


def phase_days(firm: dict) -> int:
    """Trading days available in one phase."""
    cal = firm.get("time_limit_calendar_days")
    if cal:
        return max(1, int(round(float(cal) * (firm.get("pace") or WEEKDAYS))))
    return MAX_DAYS


def rule_params(firm: dict, phase_index: int) -> dict:
    """The one place where a rule file becomes numbers. Shared with rules_engine."""
    start = float(firm["account_size"])
    phase = firm["phases"][phase_index]
    target = start * float(phase["target_pct"]) / 100.0
    dd = firm.get("max_drawdown_pct")
    dtype = firm.get("drawdown_type", "static")
    dl = firm.get("daily_loss_limit_pct")
    if firm.get("daily_loss_effect", "breach") != "breach":
        dl = None              # a daily pause does not end the attempt
    cap = firm.get("daily_profit_cap_pct_of_target")
    return {
        "start": start,
        "target": target,
        "dd": (float(dd) / 100.0 * start) if dd else None,
        "trailing": dtype != "static",
        "lock_at_start": firm.get("drawdown_lock") == "start",
        "daily_pct": (float(dl) / 100.0) if dl else None,
        "daily_on_previous": firm.get("daily_loss_basis") == "previous_balance",
        "min_days": int(firm.get("min_trading_days") or 0),
        "min_profit_days": int(firm.get("min_profitable_days") or 0),
        "profit_day_min": float(firm.get("profitable_day_pct") or 0) / 100.0 * start,
        "best_day_pct": firm.get("consistency_rule_pct"),
        "best_day_extends": firm.get("consistency_effect") == "extend",
        "day_cap": (float(cap) / 100.0 * target) if cap else None,
    }


# --------------------------------------------------------------------- sampling
def block_length(daily: np.ndarray) -> int:
    from sequence_risk import lag1_autocorrelation, _optimal_block_len
    d = [float(x) for x in daily]
    return _optimal_block_len(len(d), lag1_autocorrelation(d))


def block_indices(n: int, rows: int, cols: int, block: int, rng) -> np.ndarray:
    """Circular block bootstrap: rows x cols day indices in runs of `block`."""
    k = -(-cols // block)
    starts = rng.integers(0, n, size=(rows, k))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]) % n
    return idx.reshape(rows, k * block)[:, :cols]


# ------------------------------------------------------------------- evaluation
def evaluate_paths(paths: np.ndarray, firm: dict, phase_index: int):
    """Return (passed, reason_index, days_used) for each row of daily P/L."""
    p = rule_params(firm, phase_index)
    n_rows, n_days = paths.shape
    passed = np.zeros(n_rows, dtype=bool)
    reason = np.full(n_rows, _R["target_not_reached"], dtype=np.int8)
    used = np.full(n_rows, n_days, dtype=np.int32)

    live = np.arange(n_rows)
    bal = np.full(n_rows, p["start"])
    peak = bal.copy()
    counted = np.zeros(n_rows)          # profit that counts towards the target
    best = np.zeros(n_rows)
    pdays = np.zeros(n_rows, dtype=np.int32)

    for t in range(n_days):
        if live.size == 0:
            break
        x = paths[live, t]
        done = np.zeros(live.size, dtype=bool)

        if p["daily_pct"] is not None:
            base = bal if p["daily_on_previous"] else p["start"]
            hit = (x < 0) & (-x > p["daily_pct"] * base)
            if hit.any():
                r = live[hit]
                reason[r], used[r] = _R["daily_loss_limit"], t + 1
                done |= hit

        bal = bal + x
        counted = counted + (np.minimum(x, p["day_cap"]) if p["day_cap"] else x)
        best = np.maximum(best, x)
        pdays = pdays + ((x > 0) & (x >= p["profit_day_min"]))
        peak = np.maximum(peak, bal)

        if p["dd"] is not None:
            if p["trailing"]:
                floor = peak - p["dd"]
                if p["lock_at_start"]:
                    floor = np.minimum(floor, p["start"])
            else:
                floor = p["start"] - p["dd"]
            hit = (bal < floor) & ~done
            if hit.any():
                r = live[hit]
                reason[r] = _R["trailing_drawdown" if p["trailing"] else "max_drawdown"]
                used[r] = t + 1
                done |= hit

        reached = (counted >= p["target"]) & ~done & (t + 1 >= p["min_days"]) \
            & (pdays >= p["min_profit_days"])
        if p["best_day_pct"] is not None and reached.any():
            over = best > float(p["best_day_pct"]) / 100.0 * (bal - p["start"])
            if not p["best_day_extends"]:
                hit = reached & over
                r = live[hit]
                reason[r], used[r] = _R["consistency_rule"], t + 1
                done |= hit
            reached &= ~over
        if reached.any():
            r = live[reached]
            passed[r], reason[r], used[r] = True, 0, t + 1
            done |= reached

        if done.any():
            keep = ~done
            live, bal, peak = live[keep], bal[keep], peak[keep]
            counted, best, pdays = counted[keep], best[keep], pdays[keep]

    if live.size:                        # days ran out: say which gate was still shut
        money = counted >= p["target"]
        short = money & (pdays < p["min_profit_days"])
        reason[live[short]] = _R["min_profitable_days"]
        few = money & ~short & (n_days < p["min_days"])
        reason[live[few]] = _R["min_trading_days"]
        if p["best_day_pct"] is not None:
            reason[live[money & ~short & ~few]] = _R["consistency_rule"]
    return passed, reason, used


class _paths:
    """hist: (H, n) histories -> (H*rows_per_hist, days) attempts, read one day at a time.

    Most attempts are over within weeks, so a day is looked up only for the attempts still
    running: paths[live, t]. Same draws and same numbers as building the whole table first.
    """
    def __init__(self, hist: np.ndarray, rows_per_hist: int, days: int, block: int, rng):
        h, self.n = hist.shape
        self.shape = (h * rows_per_hist, days)
        self.block = block
        self.starts = rng.integers(0, self.n, size=(self.shape[0], -(-days // block)))
        self.first = np.repeat(np.arange(h) * self.n, rows_per_hist)
        self.flat = hist.ravel()

    def __getitem__(self, key):
        live, t = key
        k, step = divmod(t, self.block)
        return self.flat[self.first[live] + (self.starts[live, k] + step) % self.n]


def simulate(daily, firm: dict, iters: int, rng):
    """Whole challenge, phase after phase. Returns (pass_prob, phase1_prob,
    {rule: share of all attempts it ended}, average trading days per attempt)."""
    hist = np.asarray(daily, dtype=float)[None, :]
    block = block_length(hist[0])
    overall, p1, counts, days = 1.0, 0.0, {}, 0.0
    for i in range(len(firm["phases"])):
        ok, why, used = evaluate_paths(
            _paths(hist, iters, phase_days(firm), block, rng), firm, i)
        reached = overall                        # later phases only if reached
        days += reached * float(used.mean())
        overall *= float(ok.mean())
        if i == 0:
            p1 = float(ok.mean())
        for j, v in enumerate(np.bincount(why[~ok], minlength=len(REASONS))):
            if j and v:       # share of ALL attempts that this rule ended here
                counts[REASONS[j]] = counts.get(REASONS[j], 0.0) + reached * v / iters
    return overall, p1, counts, days


def pass_range(daily, firm: dict, point: float, rng, cred: float = 0.80,
               histories: int = RANGE_HISTORIES, paths: int = RANGE_PATHS):
    """Middle `cred` of pass odds over redrawn histories of the same length."""
    d = np.asarray(daily, dtype=float)
    if d.size < 2:
        return 0.0, 1.0
    block = block_length(d)
    hist = d[block_indices(d.size, histories, d.size, block, rng)]
    prob = np.ones(histories)
    for i in range(len(firm["phases"])):
        ok, _, _ = evaluate_paths(
            _paths(hist, paths, phase_days(firm), block, rng), firm, i)
        prob *= ok.reshape(histories, paths).mean(axis=1)
    tail = (1.0 - cred) / 2.0
    lo, hi = np.quantile(prob, [tail, 1.0 - tail])
    return float(min(lo, point)), float(max(hi, point))


def range_text(lo: float, hi: float) -> str:
    """'52–91%'. Never prints 0% or 100%."""
    a = "under 1" if lo < 0.01 else f"{min(99, round(lo * 100)):.0f}"
    b = "over 99" if hi > 0.99 else f"{max(1, round(hi * 100)):.0f}"
    if lo < 0.01 and hi < 0.01:
        return "under 1%"
    if lo > 0.99 and hi > 0.99:
        return "over 99%"
    if a == b:
        return f"{a}%"
    return f"{a}–{b}%" if a[0].isdigit() and b[0].isdigit() else f"{a}% to {b}%"
