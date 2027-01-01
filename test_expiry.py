"""The day the money runs out, from a trader's own file (expiry.py)."""
from datetime import date, timedelta

import numpy as np

import expiry

NEW_YEAR = date(2027, 1, 1)


def test_an_account_that_loses_the_same_every_day_ends_on_the_day_it_must():
    # $1,000 loses $10 a day, five days a week: $900 are gone after 90 trading days = 126 days
    r = expiry.run_out([-10.0] * 50, 70, 1000, NEW_YEAR)
    assert r["half"] == r["early"] == r["late"] == NEW_YEAR + timedelta(days=126) and r["gone"] == 1


def test_an_account_that_never_loses_gets_no_date():
    r = expiry.run_out([10.0] * 50, 70, 1000, NEW_YEAR)
    assert r["half"] is None and r["gone"] == 0
    assert expiry.words(r, 1000)[0] == "No expiry date found"


def test_more_money_or_smaller_days_move_the_date_back():
    days = list(np.random.default_rng(4).normal(-12, 90, 120))
    base = expiry.run_out(days, 168, 2000, NEW_YEAR)
    assert base["early"] < base["half"] < base["late"]
    assert expiry.run_out(days, 168, 4000, NEW_YEAR)["half"] > base["half"]
    assert expiry.run_out([x / 2 for x in days], 168, 2000, NEW_YEAR)["half"] > base["half"]


def test_it_agrees_with_the_closed_form_for_a_random_walk():
    # with the history taken as exact, P(out by t) is the first-passage law of a drifting walk
    from math import erf, exp, sqrt
    def phi(x):
        return (1 + erf(x / sqrt(2))) / 2
    days = np.random.default_rng(8).normal(0, 1, 4000)
    days = (days - days.mean()) / days.std() * 100 - 4
    r = expiry.run_out(days, 5600, 3000, NEW_YEAR)
    b, mu, sd, t = 2700, -4, 100, 5 * 365.25 * 4000 / 5600
    want = phi((-b - mu * t) / (sd * sqrt(t))) + exp(-2 * mu * b / sd ** 2) * phi((-b + mu * t) / (sd * sqrt(t)))
    assert abs(r["gone"] - want) < 0.04


def test_no_date_without_dates_days_or_money():
    assert expiry.run_out([5.0, -5.0] * 20, None, 1000) is None
    assert expiry.run_out([5.0, -5.0], 3, 1000) is None
    assert expiry.run_out([5.0, -5.0] * 20, 60, 0) is None
