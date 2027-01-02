"""
payout.py
---------
What happens after the pass: does the funded account reach a first payout before it
hits a loss limit, and how much would that payout be?

Every condition comes from the "payout" part of a rule file, read on the firm's own
pages on the date given there. Nothing is filled in with a typical value: where a firm's
rule for an account size is not known, there is no answer for that size.

What is simulated: the trader's own days, redrawn in short runs, traded on the funded
account with the same loss limits as the evaluation. The trader asks for a payout on the
first day the rules allow it. What is not: news and strategy bans, open losses inside a
day, and a trader who changes size once the money feels real.
"""

from __future__ import annotations
import math
import numpy as np

from engine import WEEKDAYS, _paths, block_indices, block_length, range_text, rule_params

DAYS = 90                     # trading days followed on the funded account, about four months
RANGE_HISTORIES = 100          # redraws of the trader's history for the range
RANGE_PATHS = 120


def payout_rules(firm: dict) -> dict | None:
    """The firm's payout conditions at this account size, or None if we have not read them."""
    p = firm.get("payout")
    if not p:
        return None
    out = {k: v for k, v in p.items() if k != "by_size"}
    if "by_size" in p:
        size = p["by_size"].get(str(int(firm["account_size"])))
        if size is None:
            return None
        out.update(size)
    size = float(firm["account_size"])
    out["min_profit"] = float(out.get("min_profit") or float(out.get("min_profit_pct") or 0) / 100 * size)
    # A wait is written in calendar days from the first trade; the simulation counts trading days.
    out["first_day"] = max(int(out.get("min_days") or 0),
                           math.ceil(float(out["wait_days"]) * (firm.get("pace") or WEEKDAYS)) + 1 if out.get("wait_days") else 1)
    return out


def amount(profit, best, rules: dict):
    """What reaches the trader if they ask now. 0 where the rules do not allow it."""
    profit, best = np.asarray(profit, float), np.asarray(best, float)
    ok = (profit > 0) & (profit >= rules["min_profit"])
    ask = profit - float(rules.get("keep") or 0)
    ask = ask * float(rules.get("request_pct") or 100) / 100
    share = rules.get("best_day_pct")
    if share:
        s = float(share) / 100
        if rules.get("best_day_effect") == "exclude":
            # one day may fill at most `s` of the request; the rest of that day is left out
            ask = np.where(best > s * ask, np.maximum(0.0, (ask - best) / (1 - s)), ask)
        elif rules.get("best_day_strict"):
            ok &= best < s * profit
        else:
            ok &= best <= s * profit + 1e-9
    split = float(rules["split_pct"]) / 100
    if rules.get("cap"):
        ask = np.minimum(ask, float(rules["cap"]))
    ok &= ask * split >= float(rules.get("min_payout") or 0.01)
    return np.where(ok, ask * split, 0.0)


def follow(paths: np.ndarray, firm: dict, rules: dict):
    """One funded account per row, followed until its first payout or its end.
    Returns (day paid or 0, amount paid, day lost or 0, held back by the best-day rule)."""
    lim = rule_params(firm, 0)
    rows, days = paths.shape
    bal = np.full(rows, lim["start"])
    peak, best, good = bal.copy(), np.zeros(rows), np.zeros(rows, int)
    paid_on, paid, lost_on = np.zeros(rows, int), np.zeros(rows), np.zeros(rows, int)
    held = np.zeros(rows, bool)
    need, least = int(rules.get("qualifying_days") or 0), float(rules.get("qualifying_min") or 0)
    free = {k: v for k, v in rules.items() if k != "best_day_pct"}
    for t in range(days):
        live = (lost_on == 0) & (paid_on == 0)
        if not live.any():
            break
        x = paths[:, t]
        dead = np.zeros(rows, bool)
        if lim["daily_pct"] is not None:
            base = bal if lim["daily_on_previous"] else lim["start"]
            dead |= (x < 0) & (-x > lim["daily_pct"] * base)
        bal, best = bal + x, np.maximum(best, x)
        good = good + ((x > 0) & (x >= least))
        peak = np.maximum(peak, bal)
        if lim["dd"] is not None:
            floor = peak - lim["dd"] if lim["trailing"] else np.full(rows, lim["start"] - lim["dd"])
            if lim["trailing"] and lim["lock_at_start"]:
                floor = np.minimum(floor, lim["start"])
            if lim["trailing"] and rules.get("floor_stops_at"):
                floor = np.minimum(floor, lim["start"] + float(rules["floor_stops_at"]))
            dead |= bal < floor
        lost_on[live & dead] = t + 1
        ask = live & ~dead & (t + 1 >= rules["first_day"]) & (good >= need)
        if ask.any():
            profit = bal - lim["start"]
            money = amount(profit, best, rules)
            now = ask & (money > 0)
            paid_on[now], paid[now] = t + 1, money[now]
            if rules.get("best_day_pct"):
                held |= ask & (money == 0) & (amount(profit, best, free) > 0)
    return paid_on, paid, lost_on, held


def simulate_payout(daily, firm: dict, iters: int = 4000, seed: int = 23) -> dict | None:
    """The first payout on this trader's funded account, or None where we lack the rules."""
    rules = payout_rules(firm)
    d = np.asarray(daily, float)
    if rules is None or d.size < 5:
        return None
    rng = np.random.default_rng(seed)
    block = block_length(d)
    paid_on, paid, lost_on, held = follow(_paths(d[None, :], iters, DAYS, block, rng), firm, rules)
    got = paid_on > 0
    share = float(got.mean())
    hist = d[block_indices(d.size, RANGE_HISTORIES, d.size, block, rng)]
    many = follow(_paths(hist, RANGE_PATHS, DAYS, block, rng), firm, rules)[0] > 0
    lo, hi = np.quantile(many.reshape(RANGE_HISTORIES, RANGE_PATHS).mean(axis=1), [0.1, 0.9])
    lo, hi = min(float(lo), share), max(float(hi), share)
    return {"paid": share, "lost": float((lost_on > 0).mean()),
            "waiting": float(((lost_on == 0) & ~got).mean()),
            "range_low": lo, "range_high": hi, "range": range_text(lo, hi),
            "amount": float(np.median(paid[got])) if got.any() else 0.0,
            "day": int(np.median(paid_on[got])) if got.any() else 0,
            "held": float(held.mean()), "best_day_pct": rules.get("best_day_pct"),
            "rule": rules["rule"], "source_url": rules["source_url"], "read_on": rules["read_on"]}


def payout_report(results, daily) -> dict:
    """Every firm from the fee to the first payout. `both` is the share of attempts that
    pass AND reach a payout, which is the number a fee really buys."""
    rows, missing = [], []
    for r in results:
        name = f"{r.firm['firm_name']} — {r.firm['product']}"
        p = simulate_payout(daily, r.firm)
        if p is None:
            missing.append(name)
            continue
        rows.append({"firm": name, "pass_prob": r.pass_prob, "both": r.pass_prob * p["paid"], **p})
    rows.sort(key=lambda x: -x["both"])
    return {"rows": rows, "missing": missing, "days": DAYS, "headline": _headline(rows)}


def _headline(rows) -> str:
    if not rows:
        return "We have not read the payout rules for this account size yet."
    b = rows[0]
    if b["both"] < 0.005:
        return "Almost no simulated attempt got as far as a first payout."
    n = max(1, round(b["both"] * 100))
    return (f"Best odds of being paid: {b['firm']}. About {round(b['pass_prob'] * 100)} of 100 "
            f"attempts pass, and about {n} of 100 get as far as a first payout.")
