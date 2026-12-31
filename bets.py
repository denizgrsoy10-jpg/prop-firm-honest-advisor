"""
bets.py
-------
How many separate bets are in a trade history?

A grid opens a second and a third trade while the first is losing, and a martingale makes the
next trade bigger after a loss. Counted one by one, those trades look like many independent
wins. Counted together they are a few bets, and that number is the one that says how much the
history proves.

leg = (opened, closed, symbol, side, size, open price), None where the file does not say.
"""
from __future__ import annotations

GROWN = 1.4            # "bigger" means at least this many times the size of the last trade


def _chases_losses(alone) -> tuple[bool, float, float]:
    """Does the size grow after a loss, and only then?"""
    after = {True: [], False: []}
    for prev, leg, prev_net in alone:
        after[prev_net < 0].append(leg[4] >= GROWN * prev[4])
    share = {k: sum(v) / len(v) if v else 0.0 for k, v in after.items()}
    yes = min(len(after[True]), len(after[False])) >= 10 and share[True] >= 0.6 and share[False] <= 0.2
    return yes, share[True], share[False]


def group(legs, nets) -> dict | None:
    """Trades that hang together, as one result each. None if the file lacks the columns."""
    if not legs or any(leg is None for leg in legs):
        return None
    rows = sorted(zip(legs, nets), key=lambda t: (t[0][0], t[0][1]))
    member, live, last, alone, adds = [], {}, {}, [], 0
    bets: list[list[int]] = []
    for i, (leg, net) in enumerate(rows):
        opened, closed, symbol, side, size, price = leg
        for j in [j for j in last.get(symbol, []) if rows[j][0][1] <= opened]:
            last[symbol].remove(j)                                  # closed before this one opened
            done = last.get((symbol, "done"))
            if done is None or rows[j][0][1] >= rows[done][0][1]:
                last[(symbol, "done")] = j
        still = [j for j in live.get((symbol, side), []) if rows[j][0][1] > opened]
        if still:
            same = any(rows[j][0][0] == opened and rows[j][0][5] == price for j in still)   # closed in parts
            entry = sum(rows[j][0][4] * rows[j][0][5] for j in still) / sum(rows[j][0][4] for j in still)
            if not same and (price < entry if side == "buy" else price > entry):
                adds += 1
            member.append(member[still[-1]])
        else:
            member.append(len(bets))
            bets.append([])
            done = last.get((symbol, "done"))
            if done is not None:
                alone.append((rows[done][0], leg, rows[done][1], done, i))
        bets[member[i]].append(i)
        live[(symbol, side)] = still + [i]
        last.setdefault(symbol, []).append(i)

    chases, up_loss, up_win = _chases_losses([a[:3] for a in alone])
    if chases:                                # a series that doubles until it wins is one bet
        for prev, leg, prev_net, j, i in alone:
            if prev_net < 0 and leg[4] >= GROWN * prev[4] and member[i] != member[j]:
                old, new = member[i], member[j]
                for k in bets[old]:
                    member[k] = new
                bets[new] += bets[old]
                bets[old] = []
    bets = [b for b in bets if b]
    sizes = [leg[4] for leg in legs]
    return {"nets": [float(sum(rows[k][1] for k in b)) for b in bets], "trades": len(rows),
            "adds": adds, "largest": max(map(len, bets)), "chases": chases,
            "up_after_loss": up_loss, "up_after_win": up_win,
            "size_min": min(sizes), "size_max": max(sizes)}


def summary(b: dict | None) -> dict | None:
    """The same, small enough to travel with the file's facts."""
    if not b:
        return None
    return {**{k: v for k, v in b.items() if k != "nets"},
            "bets": len(b["nets"]), "losing": sum(1 for x in b["nets"] if x < 0)}
