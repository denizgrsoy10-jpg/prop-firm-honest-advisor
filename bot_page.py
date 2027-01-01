"""The Bot check page. The numbers and the sentences come from bot_check.py."""
from __future__ import annotations
import streamlit as st

import analytics
import bot_check as bc
import tracking
from load_trades import TradeParseError, load_history

APP = "?mode=prop_firm"


def _t(text: str) -> str:
    return text.replace("$", "\\$")


def _read(upload, name: str):
    _, _, trades, bets = load_history(upload.getvalue())
    if len(trades) < bc.MIN_TRADES:
        raise TradeParseError(f"The {name} file has {len(trades)} closed trades. "
                              f"This check needs at least {bc.MIN_TRADES}.")
    return trades, bets


def render(types) -> None:
    ss = st.session_state
    st.subheader("1. Upload what your bot did")
    st.write("The history report of the account the bot trades on. Add the Strategy Tester report of "
             "the same bot and the two are compared. MT4 and MT5 reports work as saved, and so does "
             "any CSV with one row per trade.\n\nThinking of buying a bot or a signal? Upload its trade "
             "history instead of yours. On MQL5 it is on the signal's page: Trading history, then "
             "Export to CSV: History.")
    ok = st.checkbox(tracking.UPLOAD_CONSENT, key="bot_consent")
    if not ok:
        st.caption("Tick the box above to enable the upload.")
    c1, c2 = st.columns(2)
    live_file = c1.file_uploader("The account (needed)", type=types, disabled=not ok, key="bot_live")
    test_file = c2.file_uploader("The test (optional)", type=types, disabled=not ok, key="bot_test")
    if st.button("No files at hand? Try an invented bot", disabled=not ok):
        ss["bot_sample"] = True
    if live_file is not None:
        ss["bot_sample"] = False
    if not ok or not (live_file is not None or ss.get("bot_sample")):
        st.caption("Free. Your files are read in memory and are not saved.")
        return

    if not ss.get("legal_logged_upload"):
        tracking.log_legal_acceptance(source="upload", consent_text=tracking.UPLOAD_CONSENT)
        ss["legal_logged_upload"] = True
    try:
        if ss.get("bot_sample"):
            (live, test), bets, test_bets = bc.sample(), None, None
            st.info("This is an invented bot. Upload your own file to see yours.")
        else:
            live, bets = _read(live_file, "account")
            test, test_bets = _read(test_file, "test") if test_file is not None else (None, None)
    except TradeParseError as e:
        analytics.log_event("parse_failed", {"mode": "bot"})
        st.error(str(e))
        return
    analytics.log_event("preview_viewed", {"mode": "bot"})
    tracking.count_file_read(ss, "bot", own=not ss.get("bot_sample"))

    with st.spinner("Redrawing the trades"):
        one = bc.single(live, bets)
        both = bc.compare(live, test, bets=(bets, test_bets)) if test else None

    st.subheader("2. What the trades say")
    if both:
        st.markdown(f"#### {bc.HEADLINE[both['kind']]}")
        st.write(bc.compare_text(both))
        a, b = both["test"], both["live"]
        pay = lambda d: f"{d['avg_win'] / d['avg_loss']:.2f}"
        st.table([
            {"": "Closed trades", "Test": f"{a['n']:,}", "Account": f"{b['n']:,}"},
            {"": "Winning trades", "Test": f"{a['win_rate']:.0%}", "Account": f"{b['win_rate']:.0%}"},
            {"": "Average win, in average losses", "Test": pay(a), "Account": pay(b)},
            {"": "Cost per trade, in average losses",
             "Test": f"{a['avg_cost'] / a['avg_loss']:.2f}", "Account": f"{b['avg_cost'] / b['avg_loss']:.2f}"},
            {"": "Average trade, in average losses", "Test": f"{a['edge']:+.2f}", "Account": f"{b['edge']:+.2f}"},
        ])
        st.caption("One average loss is the size of the average losing trade in the same file. It makes "
                   "a small account and a large test comparable.")
        if bc.cost_part_text(both):
            st.write(bc.cost_part_text(both))
    elif test:
        st.warning("One of the files has no losing trade, so the two cannot be compared.")

    if bc.bets_text(one):
        st.markdown("#### Trades that belong together")
        st.write(_t(bc.bets_text(one)))
    st.markdown("#### What the costs took")
    st.write(_t(bc.cost_text(one)))
    st.markdown("#### How much room is left")
    st.write(_t(bc.room_text(one)))
    st.markdown("#### An edge, or luck?")
    st.write(_t(bc.certainty_text(one)))
    st.markdown("#### Early and late")
    st.write(_t(f"The average trade was {bc.money(one['first_half'])} in the first half of the file and "
                f"{bc.money(one['second_half'])} in the second. Without its five best trades the whole "
                f"file adds up to {bc.money(one['without_best'])} instead of {bc.money(one['net'])}."))

    st.warning("Only closed trades are in these files. A grid or martingale bot can look fine here while "
               "its open trades are deep in loss. A test and an account from different months also traded "
               "different markets.")
    st.caption("This describes past trades. It does not say whether to run, stop or change a bot.")
    st.markdown("#### Same file, another question")
    st.write("Would this bot pass a prop firm challenge? Candor runs the same history against nine "
             "published rule sets.")
    st.link_button("Check it against nine rule sets", APP)
