"""Trades that hang together must not be counted as separate proof."""
import datetime as dt
import random

import pytest

import bets
import bot_check as bc
from load_trades import load_history

T0 = dt.datetime(2026, 3, 2, 9)


def leg(start, end, price, side="buy", size=1.0, symbol="EURUSD"):
    return (T0 + dt.timedelta(minutes=start), T0 + dt.timedelta(minutes=end), symbol, side, size, price)


def test_a_grid_is_one_bet_and_its_additions_are_counted():
    legs = [leg(0, 90, 1.10), leg(10, 90, 1.09), leg(20, 90, 1.08), leg(100, 110, 1.10)]
    b = bets.group(legs, [-20, 5, 30, 7])
    assert sorted(b["nets"]) == [7, 15] and b["adds"] == 2 and b["largest"] == 3


def test_direction_decides_what_a_worse_price_is():
    down = [leg(0, 90, 1.10), leg(10, 90, 1.09)]
    assert bets.group(down, [1, 1])["adds"] == 1
    assert bets.group([(*x[:3], "sell", *x[4:]) for x in down], [1, 1])["adds"] == 0    # added to a winner


def test_other_symbols_and_directions_are_other_bets():
    legs = [leg(0, 90, 1.10), leg(10, 90, 1.09, side="sell"), leg(20, 90, 1.08, symbol="GBPUSD")]
    assert len(bets.group(legs, [1, 1, 1])["nets"]) == 3


def test_a_trade_closed_in_parts_is_not_an_addition():
    legs = [leg(0, 30, 1.10), leg(0, 60, 1.10), leg(0, 90, 1.10)]
    b = bets.group(legs, [1, 2, 3])
    assert b["adds"] == 0 and b["nets"] == [6]


def martingale(n, seed=3):
    rnd, legs, nets, size, t = random.Random(seed), [], [], 1.0, 0
    for _ in range(n):
        win = rnd.random() < 0.5
        legs.append(leg(t, t + 5, 1.1, size=size))
        nets.append(size if win else -size)
        size, t = (1.0 if win or size >= 32 else 2 * size), t + 10
    return legs, nets


def test_a_martingale_is_seen_and_its_series_are_the_bets():
    legs, nets = martingale(300)
    b = bets.group(legs, nets)
    assert b["chases"] and set(b["nets"]) <= {1.0, -63.0} | {b["nets"][-1]}
    assert sum(b["nets"]) == sum(nets)


def test_risking_a_percentage_is_not_called_a_martingale():
    wrong = 0
    for seed in range(200):
        rnd = random.Random(seed)
        legs = [leg(i * 10, i * 10 + 5, 1.1, size=rnd.uniform(0.5, 1.5)) for i in range(150)]
        wrong += bets.group(legs, [rnd.choice((-1, 1)) for _ in legs])["chases"]
    assert wrong == 0


def test_a_file_without_the_columns_says_nothing():
    csv = "Close Time,Profit\n" + "".join(f"2026-01-{d:02d},{x}\n" for d, x in zip(range(1, 29), [9, -5] * 14))
    b = load_history(csv.encode())[3]
    assert b is None and bc.bets_text(bc.single([(None, 1.0, 0.0), (None, -1.0, 0.0)] * 20)) == ""


def signal_csv(baskets=70, broken=2):
    """An invented grid in the layout MQL5 exports: three buys on the way down, closed together."""
    out, t = [], T0
    for k in range(baskets):
        end = t + dt.timedelta(hours=3)
        for i, size in enumerate((0.01, 0.02, 0.03)):
            o, move = t + dt.timedelta(minutes=30 * i), -2 * (i + 1) if k < broken else 2 * i - 1
            out.append(f"{o:%Y.%m.%d %H:%M:%S};Buy;{size};XAUUSD;4 0{30 - 5 * i}.500;;;{end:%Y.%m.%d %H:%M:%S};"
                       f"4 026.000;;-0.01;{move:.2f};")
        t += dt.timedelta(hours=6)
    head = "Time;Type;Volume;Symbol;Price;S/L;T/P;Time;Price;Commission;Swap;Profit;Comment\n"
    return ("\ufeff" + head + "\n".join(reversed(out)) + f"\n{T0:%Y.%m.%d %H:%M:%S};Balance;;;;;;;;;;1 000.00;Deposit\n")


def test_a_grid_is_not_called_hard_to_explain_with_luck():
    _, meta, trades, b = load_history(signal_csv().encode())
    assert meta["start_balance"] == 1000 and len(trades) == 210 and len(b["nets"]) == 70 and b["adds"] == 140
    old, new = bc.certainty_text(bc.single(trades)), bc.certainty_text(bc.single(trades, b))
    assert "hard to explain" in old and "Only 2 of these 70 bets" in new
    assert "140 of the 210" in bc.bets_text(bc.single(trades, b))


def test_the_money_does_not_change():
    _, _, trades, b = load_history(signal_csv().encode())
    assert sum(b["nets"]) == pytest.approx(sum(t[1] for t in trades))


def test_mt4_and_mt5_reports_show_their_bets_in_any_language():
    import test_load_trades as f
    for page in (f.MT4.encode(), f.mt5_html().encode("utf-8"),
                 f.mt5_html(f.ES, label="Beneficio Neto:", title="Posiciones").encode("utf-16")):
        _, _, trades, b = load_history(page)
        assert b and b["trades"] == len(trades) and sum(b["nets"]) == pytest.approx(sum(t[1] for t in trades))
