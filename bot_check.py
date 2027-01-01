"""
bot_check.py
------------
Why does a bot that won in the test lose on the account? Three answers are possible: the
costs, plain luck, or a different bot than the one that was tested. This module says how far
each of them goes, from the closed trades alone.

Account size and lot size often differ between a test and an account, so the two are compared
in units of the average losing trade of their own file ("one average loss").

It describes what happened. It never says what to change.
"""
from __future__ import annotations
import numpy as np

DRAWS = 4000
MIN_TRADES = 20


def _edge(x: np.ndarray, axis=-1):
    """Average trade divided by the average losing trade."""
    lose = x < 0
    n = lose.sum(axis=axis)
    size = np.where(n > 0, -np.where(lose, x, 0.0).sum(axis=axis) / np.maximum(n, 1), np.nan)
    return x.mean(axis=axis) / size


def _runs(x: np.ndarray, length: int, rng, rows: int = DRAWS) -> np.ndarray:
    """Stretches of `length` trades redrawn from x in short runs, so streaks survive."""
    block = max(1, min(10, int(round(len(x) ** (1 / 3)))))
    starts = rng.integers(0, len(x), size=(rows, -(-length // block)))
    idx = (starts[:, :, None] + np.arange(block)) % len(x)
    return x[idx.reshape(rows, -1)[:, :length]]


def in_order(trades) -> list:
    """Oldest first, where the file has dates."""
    if any(t[0] is None for t in trades):
        return list(trades)
    return sorted(trades, key=lambda t: t[0])


def describe(trades) -> dict:
    """The facts of one file."""
    trades = in_order(trades)
    net = np.array([t[1] for t in trades], float)
    cost = np.array([t[2] for t in trades], float)
    gross = net - cost
    win, lose = net[net > 0], net[net < 0]
    n = len(net)
    half = n // 2
    order = np.sort(net)[::-1]
    return {
        "n": n, "net": float(net.sum()), "gross": float(gross.sum()), "costs": float(-cost.sum()),
        "has_costs": bool(np.any(cost != 0)),
        "avg": float(net.mean()), "avg_gross": float(gross.mean()), "avg_cost": float(-cost.mean()),
        "win_rate": len(win) / n if n else 0.0, "losers": len(lose),
        "avg_win": float(win.mean()) if len(win) else 0.0,
        "avg_loss": float(-lose.mean()) if len(lose) else 0.0,
        "edge": float(_edge(net)) if len(lose) else None,
        "first_half": float(net[:half].mean()) if half else 0.0,
        "second_half": float(net[half:].mean()) if n else 0.0,
        "without_best": float(order[5:].sum()) if n > 5 else 0.0,
    }


def single(trades, bets: dict | None = None, seed: int = 11) -> dict:
    """What one file can say on its own. Trades that hang together are redrawn together: a grid
    that closed 200 trades in 10 baskets has shown 10 results, not 200."""
    d = describe(trades)
    d["bets"] = bets
    together = bool(bets) and len(bets["nets"]) < len(trades)
    net = np.array(bets["nets"] if together else [t[1] for t in in_order(trades)], float)
    d["units"], d["unit"] = len(net), "bet" if together else "trade"
    d["unit_losers"] = int((net < 0).sum())
    rng = np.random.default_rng(seed)
    avg = _runs(net, len(net), rng).mean(axis=1)
    d["avg_low"], d["avg_high"] = (float(q) for q in np.quantile(avg, [0.1, 0.9]))
    d["cost_share"] = d["costs"] / d["gross"] if d["gross"] > 0 and d["costs"] > 0 else None
    return d


def carries_losses(b: dict | None) -> bool:
    """Martingale, or a grid that closes almost no position at a loss. Its losses are rare and
    huge, so two stretches of the very same bot can look like two different bots."""
    return bool(b) and (b["chases"] or (b["adds"] >= max(5, 0.05 * b["trades"])
                                        and sum(x < 0 for x in b["nets"]) < 0.10 * len(b["nets"])))


def compare(live, test, seed: int = 12, bets=()) -> dict | None:
    """If the bot had not changed, how often would a gap this wide still show up?

    Both sides are samples, so both are redrawn: one stretch as long as the test and one as
    long as the live record, from the tested trades."""
    if len(live) < MIN_TRADES or len(test) < MIN_TRADES:
        return None
    a, b = describe(live), describe(test)
    if a["edge"] is None or b["edge"] is None:
        return None
    rng = np.random.default_rng(seed)
    x = np.array([t[1] for t in in_order(test)], float)
    gap = b["edge"] - a["edge"]
    as_weak = _share_as_wide(x, len(live), gap, rng)
    # The part of the gap that disappears if live trades had cost what tested trades cost.
    extra_cost = a["avg_cost"] / a["avg_loss"] - b["avg_cost"] / b["avg_loss"]
    if gap <= 0:
        kind = "no_gap"
    elif as_weak >= 0.20:
        kind = "luck"
    elif as_weak >= 0.05:
        kind = "unclear"
    else:
        kind = "different"
    if kind in ("unclear", "different") and any(carries_losses(b) for b in bets):
        kind = "unsure"
    return {"live": a, "test": b, "gap": float(gap), "as_weak": as_weak, "kind": kind,
            "cost_part": float(min(1.0, max(0.0, extra_cost / gap))) if gap > 0 else 0.0,
            "needed": _trades_needed(x, len(live), gap, rng) if kind in ("luck", "unclear") else None}


def _share_as_wide(test, n_live: int, gap: float, rng, rows: int = DRAWS) -> float:
    d = _edge(_runs(test, len(test), rng, rows)) - _edge(_runs(test, n_live, rng, rows))
    return float((d[~np.isnan(d)] >= gap - 1e-12).mean())


def _trades_needed(test, n_live: int, gap: float, rng) -> int | None:
    """Live trades after which a gap of this size would no longer pass for luck (5 in 100)."""
    for n in (50, 100, 200, 400, 800, 1600):
        if n > n_live and _share_as_wide(test, n, gap, rng, 1500) < 0.05:
            return n
    return None


# ------------------------------------------------------------------------ words
def money(x: float) -> str:
    return f"{'-' if x < 0 else ''}${abs(x):,.2f}" if abs(x) < 100 else f"{'-' if x < 0 else ''}${abs(x):,.0f}"


def cost_text(d: dict) -> str:
    if not d["has_costs"]:
        return ("This file has no commission or swap, so the costs are unknown. The real result is "
                "lower if your broker charges them separately.")
    if d["gross"] <= 0:
        return (f"The trades lost {money(-d['gross'])} before any cost, and commission and swap added "
                f"{money(d['costs'])}. This history is in the red even without costs.")
    if d["net"] <= 0:
        return (f"Before costs the trades made {money(d['gross'])}. Commission and swap took "
                f"{money(d['costs'])}, which is all of it and more.")
    return (f"Before costs the trades made {money(d['gross'])}. Commission and swap took "
            f"{money(d['costs'])}, which is "
            f"{'less than 1' if d['cost_share'] < 0.01 else format(d['cost_share'] * 100, '.0f')}% of it.")


def room_text(d: dict) -> str:
    if d["avg"] <= 0:
        return f"The average trade lost {money(-d['avg'])} after costs, so there is no room left."
    return (f"The average trade made {money(d['avg'])} after costs. If every trade had cost "
            f"{money(d['avg'])} more, through a wider spread or a worse fill, nothing would be left.")


def bets_text(d: dict) -> str:
    """Only when trades were added to a loss, or the size grew after one."""
    b = d["bets"]
    if not b:
        return ""
    s = ""
    if b["adds"] >= max(5, 0.05 * b["trades"]):
        s = (f"{b['adds']} of the {b['trades']} trades were opened while the trades already open on the same "
             "symbol, in the same direction, were losing. A grid or an averaging bot does this: the loss "
             "is carried instead of taken, so it stays out of the win rate until it closes all at once. ")
    if b["chases"]:
        s += (f"After a losing trade the next one was at least 1.4 times as big in {b['up_after_loss']:.0%} of "
              f"cases, after a winning one in {b['up_after_win']:.0%}. A martingale does this: many small wins, "
              "then one loss that takes many of them back. ")
    if s:
        s += (f"Counted together, the {b['trades']} trades are {len(b['nets'])} separate bets, the largest made "
              f"of {b['largest']} trades. Position sizes run from {b['size_min']:g} to {b['size_max']:g}.")
    return s


def certainty_text(d: dict) -> str:
    n, unit, losers = d["units"], d["unit"], d["unit_losers"]
    lead = ""
    if unit == "bet":
        lead = f"Trades that hang together count as one bet here, which makes {n} bets. "
    if losers < 10 or losers < 0.05 * n:
        return lead + (f"Only {losers} of these {n} {unit}s lost money. That is too few to tell an edge "
                       "from a loss that has not come yet. Grid and martingale bots look exactly like this "
                       "until the day they break.")
    span = (f"Redrawing these {n} {unit}s many times puts the average {unit} between "
            f"{money(d['avg_low'])} and {money(d['avg_high'])}. ")
    if d["avg_low"] > 0:
        s = lead + span + "It stays above zero, so this history is hard to explain with luck alone."
        if d["bets"] is None:
            s += (" One thing is missing: the file does not say which trades were open together, and a "
                  "grid would look better here than it is.")
        return s
    if d["avg_high"] < 0:
        return lead + span + "It stays below zero, so bad luck alone hardly explains it."
    return lead + span + "Zero is inside that range, so this history cannot tell a small edge from none."


HEADLINE = {
    "no_gap": "The account is not behind the test",
    "luck": "A gap like this is normal luck",
    "unclear": "Luck could explain this gap, but not easily",
    "different": "Luck does not explain this gap",
    "unsure": "This gap cannot be judged for a bot like this",
}


def compare_text(c: dict) -> str:
    n, k = c["live"]["n"], c["as_weak"] * 100
    often = "fewer than 1" if k < 1 else f"about {k:.0f}"
    if c["kind"] == "no_gap":
        return (f"Per average loss, the {n} live trades did as well as the tested ones or better.")
    if c["kind"] == "unsure":
        return ("In these files the size grows after a loss, or losing trades are added to instead of "
                "closed. Such a bot looks calm for a long time and then gives a lot back at once. Two "
                "stretches of the same unchanged bot can differ this much, so the gap does not show "
                "that the bot changed. It does not show that the bot is fine either.")
    s = (f"If the bot had not changed at all, a gap this wide would still show up in {often} of 100 "
         f"cases, given {n} live trades and {c['test']['n']} tested ones.")
    if c["kind"] == "different":
        s += (" So the account behaves like a different bot than the one in the test. Usual reasons "
              "are settings fitted to the past, worse fills, or a market that changed. The trades "
              "alone cannot say which.")
    else:
        s += " That does not prove the bot is fine. It means these trades cannot show a problem yet."
    if c["needed"]:
        s += f" If the gap stays this wide, about {c['needed']} live trades would settle it."
    return s


def cost_part_text(c: dict) -> str:
    if c["kind"] == "no_gap":
        return ""
    if not c["test"]["has_costs"] and c["live"]["has_costs"]:
        lead = "The test shows no commission or swap at all. "
    else:
        lead = ""
    p = c["cost_part"] * 100
    if p < 5:
        return lead + "Commission and swap explain almost none of the gap."
    return lead + f"Higher commission and swap explain about {p:.0f}% of the gap."


def sample() -> tuple[list, list]:
    """Two invented files: a test that looks good and an account that does not follow it."""
    rng = np.random.default_rng(4)

    def bot(n, p, win, loss, cost):
        x = np.where(rng.random(n) < p, rng.gamma(3, win / 3, n), -rng.gamma(6, loss / 6, n))
        return [(None, float(v - cost), -float(cost)) for v in x]
    return bot(180, 0.47, 128, 100, 14), bot(640, 0.52, 130, 100, 4)
