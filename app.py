"""
app.py — Prop Firm RealityCheck (Candor)
========================================
The money-taking V1 funnel:

  upload CSV -> parse/validate -> FREE preview -> locked full report
  -> (mock or live) payment -> unlock -> full report + PDF -> rerun/bundle CTAs

Run locally:
    pip install -r requirements.txt
    PAYMENT_MODE=mock streamlit run app.py
"""

from __future__ import annotations
import os
import threading
import time
import streamlit as st

import fresh_code
fresh_code.drop_old_modules()          # must stay above our own imports

from rules_engine import (BREACH_LABELS, load_firms, verified, available_account_sizes,
                          apply_account_size, scale_history)
from load_trades import load_trades_csv, TradeParseError
from report_builder import NEWS_TEXT, build_preview, build_full_report
from pdf_export import BEST_DAY_TWICE, build_pdf, build_own_account_pdf
import payments
import analytics
import tracking
import own_account
import insights
import expiry
import home_page
import bot_page


@st.cache_resource(ttl=86400, show_spinner=False)
def _daily_cleanup():
    """Once a day, in the background: remove records that are past their time."""
    threading.Thread(target=tracking.delete_expired, daemon=True).start()
    return True


# --- branding assets (robust: never crash if a file is missing) --------------
ASSETS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
def _asset(name):
    p = os.path.join(ASSETS_DIR, name)
    return p if os.path.exists(p) else None


def _md(text):
    """Escape $ so Streamlit's markdown never interprets $...$ as LaTeX math.

    Dollar amounts in our diagnostic copy (fees, payouts) would otherwise be
    swallowed or garbled when two dollar signs appear on one line.
    """
    return text.replace("$", "\\$") if isinstance(text, str) else text

st.set_page_config(page_title="Candor RealityCheck",
                   page_icon=_asset("candor-favicon-32.png"),
                   layout="centered")

_daily_cleanup()

# Ask the browser not to auto-translate the app. Candor's report is English by
# design; a partial machine translation (e.g. a Turkish-locale browser turning
# "Candor" into "Dürüstlük" while leaving the dynamic report in English) would
# produce a confusing mixed-language screen. This keeps the surface consistent.
st.markdown(
    '<meta name="google" content="notranslate">'
    '<style>html{-webkit-translate:no;}'
    '[data-testid=stMetricValue]{font-size:1.75rem;font-weight:800;white-space:normal;line-height:1.2}'
    '[data-testid=stMetricValue]>div{white-space:normal;overflow:visible}'
    '.cores{width:100%;border-collapse:collapse;margin:.4rem 0 1rem}'
    '.cores th{text-align:left;font-weight:700;font-size:.9rem;padding:.4rem .6rem .4rem 0;'
    'border:0;border-bottom:2px solid #11182C}'
    '.cores td{padding:.6rem .6rem .6rem 0;border:0;border-bottom:1px solid #B9CCD8;'
    'vertical-align:middle;font-size:.95rem;line-height:1.3}'
    '.cores td:nth-child(2){width:33%;min-width:110px}.cores td:nth-child(n+3):nth-child(-n+4){white-space:nowrap}'
    '.core{display:flex;gap:2px;height:18px;overflow:hidden;background:none}'
    '.core i{display:block;height:100%}'
    '.keys{display:flex;flex-wrap:wrap;gap:.3rem 1rem;font-size:.9rem;margin:.2rem 0}'
    '.keys span{display:inline-flex;align-items:center;gap:.4rem}'
    '.keys i{width:12px;height:12px;border-radius:2px}'
    '@media(max-width:560px){.cores,.cores tbody,.cores tr,.cores td{display:block}'
    '.cores .hd{display:none}.cores tr{padding:.7rem 0;border-bottom:1px solid #B9CCD8}'
    '.cores td{border:0;padding:.12rem 0}.cores td:nth-child(2){width:100%;padding:.35rem 0}'
    '.cores td[data-l]{display:inline-block;margin-right:1.1rem}h1{font-size:2.1rem!important}'
    '.cores td[data-l]:before{content:attr(data-l) " ";color:#4B5669}}'
    # the same road signs as candorrealitycheck.com: the question is a green sign, the button to press is yellow
    'h1,h2,h3,h4{font-weight:800!important;letter-spacing:-.015em!important}'
    '[data-testid=stHeading] h1{background:#00774C;color:#F8FAFD;border-radius:24px;padding:1.9rem 2rem 1.7rem;'
    'box-shadow:inset 0 0 0 7px #00774C,inset 0 0 0 11px #F8FAFD;line-height:1.05;margin:.6rem 0 .5rem}'
    '[data-testid=stBaseButton-primary]{background:#FFCC00;border-color:#FFCC00;color:#11182C;padding:.8rem 1.4rem .7rem}'
    '[data-testid=stBaseButton-primary] p{font-weight:800;font-size:1.125rem}'
    '[data-testid=stBaseButton-primary]:hover,[data-testid=stBaseButton-primary]:focus{background:#11182C;border-color:#11182C;color:#F8FAFD}'
    '[data-testid=stBaseButton-primary]:disabled{background:#B9CCD8;border-color:#B9CCD8;color:#4B5669}'
    '[data-testid=stBaseButton-secondary],[data-testid=stBaseLinkButton-secondary]{border:2px solid #11182C!important}'
    '@media(max-width:560px){[data-testid=stHeading] h1{padding:1.5rem 1.5rem 1.3rem}}'
    '</style>',
    unsafe_allow_html=True,
)

# --- routing to extra surfaces (?page=outcome|honesty-ledger|admin|signal) ----
import views
_qp = st.query_params
_page = _qp.get("page")
if _page in ("outcome", "ledger", "honesty-ledger", "admin", "signal", "autopilot"):
    if _page == "outcome":
        views.render_outcome(_qp.get("report_id", ""))
    elif _page in ("ledger", "honesty-ledger"):
        views.render_ledger()
    elif _page == "admin":
        views.render_admin()
    elif _page == "signal":
        views.render_signal()
    elif _page == "autopilot":
        views.render_autopilot()
    st.stop()

# --- session state -----------------------------------------------------------
ss = st.session_state

# The website links here with ?mode=own_account or ?mode=prop_firm, so the right part is open
# without touching the selector.
_qp_mode = _qp.get("mode")
if _qp_mode in ("own", "own_account"):
    ss["mode"] = "own_account"
elif _qp_mode in ("prop", "prop_firm"):
    ss["mode"] = "prop_firm"
elif _qp_mode == "bot":
    ss["mode"] = "bot"
ss.setdefault("daily_pnls", None)
ss.setdefault("meta", None)
ss.setdefault("preview", None)
ss.setdefault("unlocked", False)
ss.setdefault("checkout", None)
ss.setdefault("market_label", None)
ss.setdefault("account_size", None)
ss.setdefault("preview_market", None)
ss.setdefault("report_id", None)
ss.setdefault("logged", False)
ss.setdefault("used_demo", False)
ss.setdefault("oa_preview", None)
ss.setdefault("mode", "prop_firm")
ss.setdefault("paid", False)

# --- PAYMENT RETURN --------------------------------------------------------
# After paying, the buyer comes back with ?checkout_id=<id>, and Creem is asked which key
# belongs to it. The key is only remembered here; a report opens when Creem confirms it
# (see payments.redeem). No URL parameter unlocks anything on its own.
LIVE = payments.is_live()
ss.setdefault("license_key", "")
ss.setdefault("license_status", None)
ss.setdefault("open_reports", {})      # report fingerprint -> activation id
ss.setdefault("reopen_tried", [])
if LIVE and payments.clean_key(_qp.get("license_key")):
    _k = payments.clean_key(_qp.get("license_key"))
    if _k != ss.license_key:
        ss.license_key, ss.license_status = _k, None
elif LIVE and _qp.get("checkout_id") and ss.get("checkout_done") != _qp.get("checkout_id"):
    _back = payments.key_from_checkout(_qp.get("checkout_id"))
    ss["came_back"] = _back["reason"] or "paid"
    if _back["reason"] != "network":              # then it is worth asking again on a reload
        ss["checkout_done"] = _qp.get("checkout_id")
    if _back["ok"]:
        ss.license_key, ss.license_status = _back["key"], None
        st.query_params.from_dict({"mode": ss["mode"], "license_key": _back["key"]})

LICENSE_MESSAGES = {
    "invalid": "This license key was not recognised. Check that you copied all of it "
               "from your receipt e-mail.",
    "used": "All reports on this license key have already been opened. To see one of "
            "them again, use the link you saved when you opened it and upload the "
            "same file. Lost the link? Write to support@candorrealitycheck.com.",
    "network": "We could not reach the payment provider, so nothing was used up. "
               "Please try again in a minute.",
    "not_configured": "Checkout is not available right now. Your free preview still "
                      "works.",
}


CAME_BACK = {
    "paid": "**Payment received, thank you.** Upload the same trade history below, then press "
            "**Open my full report**.",
    "no_key": "Payment received, but your key is not here yet. It is in your receipt e-mail: "
              "upload your file, then paste the key under \"Already paid?\".",
    "network": "We could not reach the payment provider yet. Nothing is lost: reload this page in a "
               "minute, or use the key in your receipt e-mail.",
    "invalid": "We could not find a finished payment for this link. If you have paid, the key in "
               "your receipt e-mail opens the report.",
}


def _pay_link(product, kind):
    """Creem's page for this product. Asked for once, then kept for twenty minutes: the script
    runs again at every click."""
    links = ss.setdefault("pay_links", {})
    url, at = links.get((product, kind), ("", 0))
    if time.time() - at > 1200:
        url = payments.create_checkout(product, kind=kind)["checkout_url"]
        links[(product, kind)] = url, time.time()
    return url


def _sync_unlock(kind):
    """Live mode: a report is open only if a paid activation belongs to THIS data."""
    if not LIVE:
        return
    fp = payments.fingerprint(ss.daily_pnls, kind)
    inst = _qp.get("unlock")
    if (fp not in ss.open_reports and ss.license_key and inst
            and [fp, inst] not in ss.reopen_tried):
        ss.reopen_tried = ss.reopen_tried + [[fp, inst]]
        if payments.reopen(ss.license_key, inst, fp):
            ss.open_reports = {**ss.open_reports, fp: inst}
    ss.unlocked = fp in ss.open_reports


def _live_paywall(kind, consent, log_consent, success_event):
    """Buy, or open the report with a paid license key."""
    if ss.license_key and ss.license_status is None:
        ss.license_status = payments.check_license(ss.license_key)
    stat = ss.license_status or {}
    if ss.license_key and stat.get("ok") and stat.get("left") != 0:
        left = stat.get("left")
        st.success("Payment confirmed." + ("" if left is None else
                   f" Reports left on your key: {left}."))
        if st.button("Open my full report", type="primary", disabled=not consent,
                     key=f"{kind}_open_report"):
            log_consent()
            fp = payments.fingerprint(ss.daily_pnls, kind)
            res = payments.redeem(ss.license_key, fp)
            if res["ok"]:
                ss.open_reports = {**ss.open_reports, fp: res["instance_id"]}
                ss.license_status = {**stat, "left": res["left"]}
                ss.unlocked = True
                st.query_params["license_key"] = ss.license_key
                st.query_params["unlock"] = res["instance_id"]
                analytics.log_event(success_event, {"product": kind})
                st.rerun()
            if res["reason"] != "network":
                ss.license_status = res
            st.error(LICENSE_MESSAGES[res["reason"]])
        if not consent:
            st.caption("Tick the box above to open the report.")
        return
    if ss.license_key and stat:
        st.error(LICENSE_MESSAGES.get(stat.get("reason") or "used"))
        if stat.get("reason") == "network" and st.button("Try again", key=f"{kind}_retry"):
            ss.license_status = None
            st.rerun()

    c1, c2 = st.columns(2)
    if consent:
        try:
            c1.link_button("Full report, " + payments.get_price_display("full_report"),
                           _pay_link("full_report", kind), type="primary")
            c2.link_button("Three reports, " + payments.get_price_display("bundle3"),
                           _pay_link("bundle3", kind))
            log_consent()
        except payments.PaymentError:
            st.error("The checkout page did not open. Nothing was charged. Please try again in a minute.")
    else:
        c1.button("Full report, " + payments.get_price_display("full_report"),
                  disabled=True, key=f"{kind}_buy_off")
        c2.button("Three reports, " + payments.get_price_display("bundle3"),
                  disabled=True, key=f"{kind}_bundle_off")
    st.caption("Checkout opens in a new tab. After paying you come straight back here: upload the "
               "same file and open the report. Your key is in the receipt e-mail too.")
    with st.expander("Already paid? Enter your license key"):
        typed = st.text_input("License key", key=f"{kind}_key_input",
                              placeholder="XXXXXXXX-XXXX-XXXX-XXXX-XXXXXXXXXXXX")
        if st.button("Use this key", key=f"{kind}_key_use"):
            if payments.clean_key(typed):
                ss.license_key, ss.license_status = payments.clean_key(typed), None
                st.rerun()
            st.error(LICENSE_MESSAGES["invalid"])


def _full_report_head():
    """While payments are closed the report is free, and the page says only that."""
    price = payments.get_price_display("full_report")
    if LIVE:
        st.subheader(f"4. Full report, {price}")
        st.write("Candor is in early access. The engine works and the reports are real. "
                 f"{_md(price)} is the early price for one full report.")
    else:
        st.subheader("4. Full report, free for now")
        st.write("Payments are not open yet, so the full report opens free of charge. No card "
                 f"needed. Once they open, one report will cost {_md(price)}.")


def _reset():
    for k in ("daily_pnls", "meta", "preview", "checkout", "market_label",
              "preview_market", "report_id", "oa_preview", "account_size"):
        ss[k] = None
    # Demo mode stays unlocked after "Start over". In live mode each report is
    # opened with a paid license key, so new data starts locked.
    ss["unlocked"] = bool(ss.get("paid")) and not LIVE
    ss["logged"] = False
    ss["legal_logged_upload"] = False
    ss["legal_logged_payment"] = False
    ss["oa_balance"] = None                # the next file may come from another account


def _new_file():
    """Another file, or the sample, replaces the one on screen. Without this the page kept
    showing the results of the first file."""
    if ss.daily_pnls is not None:
        _reset()


def _demo_path():
    """Find the demo CSV whether it's in data/ or sitting flat in the repo root."""
    base = os.path.dirname(os.path.abspath(__file__))
    for p in (os.path.join(base, "data", "demo_trades.csv"),
              os.path.join(base, "demo_trades.csv")):
        if os.path.exists(p):
            return p
    return None
UPLOAD_TYPES = ["csv", "xlsx", "html", "htm"]
UPLOAD_HELP = ("The history report from **MT4 or MT5** as you saved it, or any **CSV** with "
               "one row per trade. Your file is used only for this simulation and is not "
               "stored.")

NO_BALANCE = ("Your file does not say how large the account was. Type the balance you started "
              "with in the box above, and the preview opens.")
# The file people can download to see the layout. It has a deposit row, so its balance is known.
EXAMPLE_CSV = (
    "Open Time,Symbol,Type,Volume,Close Time,Commission,Swap,Profit\n"
    "2026-01-02 09:00,,balance,,2026-01-02 09:00,0.00,0.00,10000.00\n"
    "2026-01-05 09:14,XAUUSD,buy,0.50,2026-01-05 14:32,-3.20,-0.80,125.40\n"
    "2026-01-05 15:02,EURUSD,sell,0.30,2026-01-05 16:10,-1.90,0.00,-60.20\n"
    "2026-01-06 08:47,NAS100,buy,0.20,2026-01-06 11:05,-1.10,-0.40,88.00\n"
    "2026-01-07 07:33,GBPUSD,sell,0.40,2026-01-07 09:48,-2.40,0.00,-42.10\n"
    "2026-01-07 13:05,XAUUSD,buy,0.60,2026-01-07 15:20,-3.80,-1.20,210.75\n"
)


def _is_example(upload) -> bool:
    """Our own example file, downloaded and sent back. Not a person's history."""
    data = upload.getvalue()
    return len(data) < 2000 and data.split() == EXAMPLE_CSV.encode().split()


OUTCOMES = [("passed", "Passed", "#00774C"), ("trailing_drawdown", "Trailing floor", "#FE8921"),
            ("max_drawdown", "Maximum drawdown", "#0C54AC"),
            ("daily_loss_limit", "Daily loss limit", "#C21821"),
            ("target_not_reached", "Ran out of days", "#7E8AA3"),
            ("other", "Other rule", "#4B5669")]


def _cores_html(rows):
    """Every rule set as one bar: how its simulated attempts ended."""
    from html import escape
    known = {k for k, _, _ in OUTCOMES}
    used, body = set(), ""
    for r in rows:
        o = dict(r["outcomes"])
        o["other"] = sum(v for k, v in r["outcomes"].items() if k not in known)
        bar = ""
        for k, lab, col in OUTCOMES:
            if o.get(k, 0) > 0.002:
                used.add(k)
                bar += f'<i style="width:{o[k]*100:.2f}%;background:{col}" title="{lab} {o[k]*100:.0f}%"></i>'
        body += (f'<tr><td>{escape(r["firm"])}</td><td><div class="core" role="img" aria-label="'
                 f'{o.get("passed", 0)*100:.0f}% passed">{bar}</div></td>'
                 f'<td data-l="Passed"><b>{r["pass_prob"]*100:.0f}%</b></td>'
                 f'<td data-l="Range">{r["range"]}</td><td data-l="Fee">{escape(r["fee_text"])}</td></tr>')
    keys = "".join(f'<span><i style="background:{c}"></i>{l}</span>' for k, l, c in OUTCOMES if k in used)
    return (f'<div class="keys">{keys}</div><table class="cores"><tr class="hd"><th>Rule set</th><th>How attempts '
            f'ended</th><th>Passed</th><th>Range</th><th>Fee</th></tr>{body}</table>')


# ============================================================================
# Own Account RealityCheck — full mode flow
# ============================================================================
def _expiry_date(start):
    """The day this account runs out of money if it goes on like its file, or why there is none."""
    meta, found = ss.meta or {}, None
    put, out, balance = home_page.balance(ss.daily_pnls, meta, start)
    hidden = insights.unseen_losses(ss.daily_pnls, meta.get("bets"))
    if balance <= 0:
        head, text = "This account has already run out", "The losses in the file are larger than the balance it started with."
    elif hidden:
        head, text = "No date for this account", (
            f"{hidden['headline']}. The loss that would end it is not in the file, so no replay can put a day on it.")
    else:
        key = (round(balance, 2), len(ss.daily_pnls), sum(ss.daily_pnls))
        if ss.get("oa_expiry_for") != key:
            ss["oa_expiry"], ss["oa_expiry_for"] = expiry.run_out(
                ss.daily_pnls, meta.get("calendar_days"), balance), key
        if ss["oa_expiry"] is None:
            head, text = "No date yet", "It takes at least ten trading days with dates to put a day on an account."
        else:
            found = ss["oa_expiry"]["half"]
            head, text = expiry.words(ss["oa_expiry"], balance)
    st.markdown(f"### {head}")
    st.write(_md(text))
    st.caption("A replay of your own days, not a forecast. Run out means nine tenths of the money is gone. "
               + ("Deposits and withdrawals in the file are counted." if meta.get("added_later") is not None else
                  "Later deposits and withdrawals are not counted."))
    # Plain words for somebody who has never traded. The amounts travel in the part of the address
    # that browsers keep to themselves, and the page removes them as it opens.
    home = {"in": round(put), "out": round(out), "left": round(balance),
            "m": round((meta.get("calendar_days") or 0) / 30.4)}
    st.link_button("Make a page for the person at home", "https://candorrealitycheck.com/tell.html#"
                   + "&".join(f"{k}={v}" for k, v in (home | ({"day": found.isoformat()} if found else {})).items()))
    return found, bool(hidden)


def _last_page(kind, make):
    """Both reports end with a sheet for somebody who has never traded, in their language."""
    st.markdown("#### The last page isn't for you")
    st.write("It is for the person at home. One sheet, no trading words: what your file says, lines to fill "
             "in for what no file can know, and a limit you can both sign.")
    page = make(st.selectbox("Language of that page", list(home_page.LANGS), format_func=home_page.LANGS.get,
                             key=f"{kind}_home_lang"))
    st.download_button("Download only that page", data=home_page.sheet(page), mime="application/pdf",
                       file_name="for-the-person-at-home.pdf", key=f"{kind}_home_dl")
    return page


def _render_own_account():
    """Render the Own Account RealityCheck flow.

    Mirrors the Prop Firm funnel structurally:
      account inputs -> upload (with consent) -> free preview ->
      locked full report -> (mock/live) payment -> full report + PDF

    But scoring is band-only (no sharp probabilities), and every output is
    framed as statistical risk diagnostics, not advice.
    """
    UPLOAD_CONSENT_TEXT = tracking.UPLOAD_CONSENT
    PAY_CONSENT_TEXT = tracking.PAY_CONSENT

    # --- 1) account inputs ---------------------------------------------------
    st.subheader("1. Your account")
    if ss.get("oa_found_balance"):        # a deposit read from the file just uploaded
        ss["oa_balance"] = max(100.0, float(ss.pop("oa_found_balance")))
    c1, c2, c3 = st.columns(3)
    start_balance = c1.number_input("Starting balance (USD)", min_value=100.0, value=None,
                                    step=500.0, key="oa_balance", placeholder="From your file")
    leverage = c2.number_input("Leverage (e.g. 30 for 1:30)",
                               min_value=1.0, value=30.0, step=1.0)
    stop_out_pct = c3.number_input("Broker stop-out % (optional)",
                                   min_value=10.0, max_value=100.0,
                                   value=50.0, step=5.0)
    st.caption("Used only for margin-pressure context. Estimated from "
               "uploaded history; not a forecast. Leave the balance empty if your file shows "
               "the first deposit.")

    # --- 2) upload (with consent) -------------------------------------------
    st.subheader("2. Upload your trade history")
    st.write(UPLOAD_HELP)

    _consent_upload = st.checkbox(UPLOAD_CONSENT_TEXT, key="oa_consent_upload")
    if not _consent_upload:
        st.caption("Tick the box above to enable the upload.")

    up = st.file_uploader("Trade history", type=UPLOAD_TYPES,
                          key="oa_uploader", on_change=_new_file,
                          disabled=not _consent_upload)
    use_demo = st.button("No file at hand? Try the invented sample", key="oa_demo",
                         on_click=_new_file, disabled=not _consent_upload)

    if (up is not None or use_demo) and ss.daily_pnls is None and _consent_upload:
        analytics.log_event("oa_upload_started", {"demo": bool(use_demo)})
        if not ss.get("legal_logged_upload"):
            tracking.log_legal_acceptance(
                source="upload", consent_text=UPLOAD_CONSENT_TEXT)
            ss["legal_logged_upload"] = True
        try:
            if use_demo:
                dp = _demo_path()
                if not dp:
                    raise TradeParseError("Demo file not found in the repo.")
                with open(dp, "rb") as fh:
                    daily, meta = load_trades_csv(fh.read())
            else:
                daily, meta = load_trades_csv(up.getvalue())
            ss.daily_pnls, ss.meta = daily, meta
            ss.used_demo = bool(use_demo)
            analytics.log_event("oa_parse_success", {"n_days": meta["n_days"]})
            tracking.count_file_read(ss, "own_account", own=not use_demo and not _is_example(up))
            if meta.get("start_balance"):
                ss["oa_found_balance"] = meta["start_balance"]
                st.rerun()
        except TradeParseError as e:
            analytics.log_event("oa_parse_failed")
            st.error(str(e))

    if ss.daily_pnls is None:
        st.button("Start over", on_click=_reset, key="oa_reset_top")
        return

    if not start_balance:                 # never guess it: every band below depends on it
        st.info(NO_BALANCE)
        st.button("Start over", on_click=_reset, key="oa_reset_no_balance")
        return

    # --- 3) free preview ----------------------------------------------------
    _inputs = (float(start_balance), float(leverage), float(stop_out_pct))
    if not ss.get("oa_preview") or ss.get("oa_inputs") != _inputs:
        ss["oa_inputs"] = _inputs
        ss["oa_preview"] = own_account.build_own_account_report(
            ss.daily_pnls, ss.meta,
            start_balance=float(start_balance),
            leverage=float(leverage),
            stop_out_pct=float(stop_out_pct),
        )
    rep = ss["oa_preview"]

    for w in (ss.meta or {}).get("warnings", []):
        st.caption(w)

    st.subheader("3. Free preview")
    runs_out, unseen = _expiry_date(float(start_balance))
    ss_score = rep.get("survival_score") or {}
    bands = rep.get("drawdown_bands") or {}
    kb = rep.get("killer_behavior") or {}
    pc1, pc2, pc3 = st.columns(3)
    score_val = ss_score.get("score")
    pc1.metric("Account Survival Score",
               "—" if score_val is None else f"{score_val} of 100")
    pc2.metric("Observed drawdown band",
               bands.get("observed_max_dd_band", "—"))
    pc3.metric("How you lose most",
               kb.get("behavior", "—") if kb.get("available") else "—")
    st.caption(f"Data confidence: {str(ss_score.get('confidence', 'Low')).lower()}. Bands are "
               "coarse on purpose. Estimated from uploaded history; not a forecast. Not "
               "trading advice.")
    st.divider()

    _sync_unlock("own_account")
    # --- 4) paywall / locked report -----------------------------------------
    if not ss.unlocked:
        _full_report_head()
        st.write("Locked: drawdown-band table, killer behavior detail, "
                 "margin pressure, what-if lab, personal risk-control "
                 "checklist, PDF with a last page for the person at home.")
        _consent_payment = LIVE and st.checkbox(PAY_CONSENT_TEXT,
                                                key="oa_consent_payment")
        def _log_consent():
            if not ss.get("legal_logged_payment"):
                tracking.log_legal_acceptance(
                    source="payment", consent_text=PAY_CONSENT_TEXT,
                    report_id=rep.get("report_id"))
                ss["legal_logged_payment"] = True

        if LIVE:
            _live_paywall("own_account", _consent_payment, _log_consent,
                          "oa_payment_success")
        elif st.button("Open the full report, free", type="primary", key="oa_unlock"):
            analytics.log_event("oa_unlock_clicked")
            ss.checkout = payments.create_checkout("full_report")
        if ss.checkout:
            if ss.checkout["checkout_url"] == "MOCK_CHECKOUT":
                if payments.verify_payment(ss.checkout["session_id"]):
                    ss.unlocked = True
                    ss.paid = True
                    analytics.log_event("oa_payment_success",
                                        {"product": "own_account_report"})
                    st.rerun()

    # --- 5) full report -----------------------------------------------------
    if ss.unlocked:
        analytics.log_event("oa_full_report_viewed")
        if not ss.report_id:
            ss.report_id = rep["report_id"]

        if not ss.logged:
            is_demo = bool(ss.get("used_demo", False))
            pay_status = ("demo" if is_demo else
                          ("mock" if payments.mode() == "mock" else "paid"))
            tracking.log_own_account_report(rep, pay_status, is_demo)
            ss.logged = True

        st.subheader("Full report")
        if LIVE:
            st.caption("To see this report again later, bookmark this page now and "
                       "upload the same file when you return.")
        st.caption(f"Report ID {rep['report_id']} · {rep['generated']} · "
                   f"Confidence: {rep['confidence']}")

        # Data quality
        audit = rep["data_audit"]
        with st.expander(f"Data quality — confidence: {audit['confidence']}",
                         expanded=False):
            st.write(f"- Trades detected: {audit['n_trades']}")
            st.write(f"- Trading days: {audit['n_days']}")
            st.write(f"- Profitable days: {audit['profitable_days']}")
            st.write(f"- Large outliers: {audit['outliers']}")
            st.caption(audit["confidence_why"])

        # Drawdown bands table
        st.markdown("**Drawdown risk bands**")
        st.table([{
            "Threshold": f"{r['threshold_pct']}%",
            "Sensitivity band": r["band"],
            "Breached in history?": "Yes" if r["breached_in_history"] else "No",
        } for r in bands["rows"]])
        st.caption("Bands are coarse on purpose to avoid false precision. "
                   "Estimated from uploaded history; not a forecast.")

        # Killer behavior detail
        st.markdown("**How you lose**")
        if kb.get("available"):
            st.write(f"- Most dangerous behavior: **{kb['behavior']}** — "
                     f"{kb['note']}")
            m = kb["metrics"]
            st.write(f"- Longest losing streak: {m['longest_loss_streak']} "
                     f"days (sensitivity: {m['loss_streak_sensitivity']})")
            st.write(f"- Profit concentration: {m['concentration_label']}")
            st.write(f"- Risk drift over time: {m['drift_label']}")
            st.caption(kb["label"])
        else:
            st.caption(kb.get("note",
                              "Not enough data for a behavioral read."))

        # Margin pressure
        st.markdown("**Margin pressure**")
        mp = rep["margin_pressure"]
        if mp.get("available"):
            st.write(f"- Observed equity floor: **{mp['observed_floor_pct']}%** "
                     "of starting balance")
            st.write(f"- Margin pressure band: **{mp['margin_pressure_band']}**")
            st.write(f"- Headroom vs {mp['stop_out_pct']}% stop-out: "
                     f"**{mp['stopout_headroom_band']}**")
            st.caption(mp["label"])
        else:
            st.caption(mp.get("note", ""))

        # What-if
        st.markdown("**If every position were smaller**")
        wif = rep["what_if"]
        st.table([{
            "Historical risk scaled to": f"{r['risk_pct']}%",
            "Observed drawdown band": r["observed_dd_band"],
        } for r in wif["rows"]])
        st.caption(wif["label"])

        # Checklist
        st.markdown("**Worth remembering**")
        for it in rep["checklist"]["items"]:
            st.write(f"- {it}")
        st.caption(rep["checklist"]["label"])

        # PDF
        st.divider()
        try:
            pdf_bytes = build_own_account_pdf(rep, _last_page("oa", lambda lang: home_page.own(
                ss.daily_pnls, ss.meta or {}, float(start_balance), runs_out, lang, unseen)))
            if st.download_button("Download PDF report",
                                  data=pdf_bytes,
                                  file_name=f"{rep['report_id']}_own_account.pdf",
                                  mime="application/pdf",
                                  key="oa_pdf_dl"):
                analytics.log_event("oa_pdf_downloaded")
                tracking.log_pdf_download(rep["report_id"])
        except Exception as _e:
            st.error(f"PDF generation failed: {_e}")

        st.caption("Your data is used only for this simulation. "
                   + rep["disclaimer"])

    st.divider()
    st.button("Start over", on_click=_reset, key="oa_reset_bot")



def pct(p):
    return f"{p * 100:.0f}%"


MARKET_OPTIONS = {
    "Forex and CFD": "cfd_forex",
    "Futures": "futures",
    "All": "all",
}


def _market_match(firm, market_class):
    return market_class == "all" or firm.get("instrument_class") == market_class


VERDICT_COPY = {
    "go": ("Strong fit", "Even the low end of your range holds up against at least one rule set."),
    "wait": ("Borderline", "Your closest rule set could go either way on this history."),
    "skip": ("High mismatch", "This history rarely passes, even against the closest rule set."),
    "untested": ("Cannot tell yet", "The losses that would decide this are not in the history."),
}

# --- header ------------------------------------------------------------------
_logo = _asset("candor-logo-primary-light.png")
if _logo:
    st.image(_logo, width=230)
else:
    st.title("Candor")

# --- mode selector -----------------------------------------------------------
ss.setdefault("mode", "prop_firm")
_MODES = {"prop_firm": "Prop Firm RealityCheck", "own_account": "Own Account RealityCheck",
          "bot": "Bot check"}
_TITLES = {"prop_firm": "Which rule ends your challenge?",
           "own_account": "Would your own account survive your trading?",
           "bot": "Why does my bot do worse than its test?"}
_new_mode = st.radio(
    "Choose what to analyze", list(_MODES), format_func=_MODES.get, horizontal=True,
    index=list(_MODES).index(ss.mode),
    help=("Prop Firm: can I pass this challenge? "
          "Own Account: can my own account survive my trading? "
          "Bot: is the gap between test and account cost, luck or something else?"),
)
if _new_mode != ss.mode:
    # another part of the app: nothing from the last one may stay on the screen
    _reset()
    ss.mode = _new_mode

st.title(_TITLES[ss.mode])
st.caption("Statistical simulation of your own history. No signals, no guarantees, not "
           "financial advice.")

# Buyer back from checkout: the upload is gone after the page change, so say what
# to do next. The key itself is checked when the report is opened.
if LIVE and ss.daily_pnls is None:
    if ss.get("came_back"):
        (st.success if ss.came_back == "paid" else st.warning)(CAME_BACK[ss.came_back])
    elif ss.license_key:
        st.success("Your key is in. Upload the same trade history below, then press **Open my full report**.")

# --- mode branch -------------------------------------------------------------
if ss.mode == "own_account":
    _render_own_account()
    st.stop()

if ss.mode == "bot":
    bot_page.render(UPLOAD_TYPES)
    st.stop()

firms = verified(load_firms())      # unchecked rule sets are never scored

# --- 1) upload ---------------------------------------------------------------
st.subheader("1. Upload your trading history")
st.write(UPLOAD_HELP)

with st.expander("Where do I get the file?"):
    st.markdown(
        "**MetaTrader 5**\n"
        "1. Press Ctrl+T to open the Toolbox and go to **History**.\n"
        "2. Right-click anywhere in the list and choose the period you want.\n"
        "3. Right-click again, **Report**, then **Open XML** or **HTML**.\n"
        "4. Upload the file it saves. No need to convert it.\n\n"
        "**MetaTrader 4**\n"
        "1. Press Ctrl+T to open the Terminal and go to **Account History**.\n"
        "2. Right-click, choose the period, then **Save as Report**.\n"
        "3. Upload the .htm file it saves.\n\n"
        "**Anything else**\n\n"
        "A CSV with one row per trade and a **Profit** column. Add a close time column so "
        "trades can be grouped by day. Commission and swap columns are included when "
        "they are there. If the file has no deposit row, we ask you for the account balance."
    )
    st.download_button("Download an example file", EXAMPLE_CSV,
                       file_name="candor-example-trades.csv", mime="text/csv")

# Pre-upload consent (clickwrap, logged to Supabase on first valid upload)
_consent_upload = st.checkbox(
    tracking.UPLOAD_CONSENT, key="consent_upload")
if not _consent_upload:
    st.caption("Tick the box above to enable the upload.")

up = st.file_uploader("Trade history", type=UPLOAD_TYPES, on_change=_new_file,
                      disabled=not _consent_upload)
use_demo = st.button("No file at hand? Try the invented sample", on_click=_new_file,
                     disabled=not _consent_upload)

if (up is not None or use_demo) and ss.daily_pnls is None and _consent_upload:
    analytics.log_event("upload_started", {"demo": bool(use_demo)})
    # Real clickwrap record (once per session for upload-time consent)
    if not ss.get("legal_logged_upload"):
        tracking.log_legal_acceptance(
            source="upload",
            consent_text=tracking.UPLOAD_CONSENT,
        )
        ss["legal_logged_upload"] = True
    try:
        if use_demo:
            dp = _demo_path()
            if not dp:
                raise TradeParseError("Demo file not found in the repo.")
            with open(dp, "rb") as fh:
                daily, meta = load_trades_csv(fh.read())
        else:
            daily, meta = load_trades_csv(up.getvalue())
        ss.daily_pnls, ss.meta = daily, meta
        ss.used_demo = bool(use_demo)
        ss.market_label = "All"
        analytics.log_event("parse_success", {"n_days": meta["n_days"]})
        tracking.count_file_read(ss, "prop_firm", own=not use_demo and not _is_example(up))
    except TradeParseError as e:
        analytics.log_event("parse_failed")
        st.error(str(e))

# --- 2) set up the comparison -------------------------------------------------
if ss.daily_pnls is not None:
    for w in (ss.meta or {}).get("warnings", []):
        st.caption(w)
    st.subheader("2. Set up the comparison")
    labels = list(MARKET_OPTIONS)
    chosen = st.radio("Challenges to test", labels, horizontal=True,
                      index=labels.index(ss.market_label) if ss.market_label in labels else 2)
    in_market = [f for f in firms if _market_match(f, MARKET_OPTIONS[chosen])]

    _sizes = available_account_sizes(in_market)
    _size = st.selectbox("Challenge size", _sizes, format_func=lambda s_: f"${s_:,.0f}",
                         index=_sizes.index(50000) if 50000 in _sizes else 0)
    _found = (ss.meta or {}).get("start_balance")
    _bal = st.number_input(
        "Balance of the account these trades come from (USD)", min_value=0.0,
        value=float(_found) if _found else None, step=1000.0, placeholder="For example 10000",
        help="Used to keep your risk the same. If you made 1% a day on a 10,000 account, we "
             "test 1% a day on the challenge.")
    if not _bal:
        # Without it a small account's dollars would meet a large challenge's limits,
        # and the preview would be wrong. So no preview until we know.
        st.info(NO_BALANCE)
        st.button("Start over", on_click=_reset, key="reset_no_balance")
        st.stop()
    st.caption(("Read from the deposits in your file. " if _found and _bal == _found else "")
               + f"Your results are resized by {_size / _bal:.2g}x to fit a "
                 f"\\${_size:,.0f} challenge.")

    filtered = [g for g in (apply_account_size(f, _size) for f in in_market) if g]
    _left_out = len(in_market) - len(filtered)
    if _left_out:
        st.caption(f"{_left_out} rule set(s) are not sold at this size, so they are left out.")
    pnls = scale_history(ss.daily_pnls, _bal, _size)

    _key = f"{chosen}|{_size}|{_bal}"
    if ss.preview is None or ss.preview_market != _key:
        with st.spinner("Simulating thousands of attempts"):
            ss.preview = build_preview(pnls, filtered, ss.meta)
        ss.preview_market, ss.market_label, ss.account_size = _key, chosen, _size
        analytics.log_event("preview_viewed")
    p = ss.preview

    st.subheader("3. Your free preview")
    _n = p["data"].get("n_trades")
    _killer_name = p.get("killer_rule") or "None"
    _killer_found = bool(p.get("killer_rule")) and _killer_name != BREACH_LABELS["none"]
    vlabel, vmsg = VERDICT_COPY[p["verdict"]]
    if p["unseen_losses"]:
        st.warning(f"**{p['unseen_losses']['headline']}.** {p['unseen_losses']['body']}")
    if p["news_limited"]:
        st.warning("**Your closest fit limits trading around major news.** " + NEWS_TEXT)
    c1, c2 = st.columns(2)
    c1.metric("Rule that ends most attempts", _killer_name)
    c2.metric("Closest fit", vlabel)
    st.write(f"{vmsg} The full report shows which rule set that is, how often each one "
             f"passes, and what the retries would cost.")

    # --- shareable Risk Card (viral loop) --------------------------------
    if _killer_found:
        try:
            from risk_card import build_risk_card
            _card_png = build_risk_card(
                killer_rule=_killer_name,
                fit_label=vlabel,
                n_trades=_n or 0,
                blocks=None,
                url="candorrealitycheck.com",
            )
            _cc1, _cc2 = st.columns([2, 1])
            _cc1.caption(f"A picture to share: the rule that ends my challenges is "
                         f"{_killer_name.lower()}. What is yours?")
            _cc2.download_button("Download picture", _card_png,
                                 file_name="candor-risk-card.png",
                                 mime="image/png", use_container_width=True)
        except Exception:
            pass

    st.divider()

    _sync_unlock("prop_firm")
    # --- 3) paywall / locked full report ------------------------------------
    if not ss.unlocked:
        _full_report_head()
        st.markdown("In the full report:\n"
                    f"- All {len(filtered)} rule sets by name, with how often each one passes\n"
                    "- After the pass: how often you reach a first payout, how much and when\n"
                    "- The rule that ends most attempts at each firm\n"
                    "- What the retries would cost\n"
                    "- What changes with smaller positions, and with half your edge\n"
                    "- A check of the odds on days the model has not seen\n"
                    "- A PDF to keep, with a last page in plain words for the person at home")
        st.markdown("[See a finished sample report](https://candorrealitycheck.com/"
                    "candor-sample-report.pdf)")

        # The payment box belongs to a payment. A free report asks for nothing more.
        _consent_payment = LIVE and st.checkbox(
            tracking.PAY_CONSENT, key="consent_payment")

        def _log_consent():
            # Real clickwrap record (payment-time consent)
            if not ss.get("legal_logged_payment"):
                tracking.log_legal_acceptance(
                    source="payment",
                    consent_text=tracking.PAY_CONSENT,
                    report_id=ss.get("report_id"),
                )
                ss["legal_logged_payment"] = True

        if LIVE:
            _live_paywall("prop_firm", _consent_payment, _log_consent,
                          "payment_success")
        elif st.button("Open the full report, free", type="primary"):
            analytics.log_event("unlock_clicked")
            ss.checkout = payments.create_checkout("full_report")

        if ss.checkout:
            if ss.checkout["checkout_url"] == "MOCK_CHECKOUT":
                if payments.verify_payment(ss.checkout["session_id"]):
                    ss.unlocked = True
                    ss.paid = True
                    analytics.log_event("payment_success", {"product": "full_report"})
                    st.rerun()

    # --- 4) full report ------------------------------------------------------
    if ss.unlocked:
        analytics.log_event("full_report_viewed")
        if not ss.report_id:
            ss.report_id = tracking.make_report_id()
        full = build_full_report(p, pnls, report_id=ss.report_id)

        # persist the report once (Supabase if configured, else local fallback)
        if not ss.logged:
            is_demo = bool(ss.get("used_demo", False))
            pay_status = ("demo" if is_demo else
                          ("mock" if payments.mode() == "mock" else "paid"))
            tracking.log_report(full, ss.market_label, pay_status, is_demo)
            ss.logged = True

        st.subheader("Full report")
        if LIVE:
            st.caption("To see this report again later, bookmark this page now and "
                       "upload the same file when you return.")
        rows, rg = full["firm_rows"], full["range"]
        st.write(f"{full['data']['n_trades']} trades over {full['data']['n_days']} trading days. "
                 f"Report {full['report_id']}. Rules last checked "
                 f"{full['ruleset_version'].replace('RULESET-', '')}.")
        st.markdown(_md(f"**Closest fit:** {rows[0]['firm']}, {rows[0]['range']} "
                        f"({VERDICT_COPY[rows[0]['verdict']][0].lower()}). "
                        f"**Data confidence:** {full['confidence'].lower()}."))

        st.markdown("#### How each challenge ended")
        st.write("Every row is your history, simulated thousands of times against one rule set.")
        st.markdown(_cores_html(rows), unsafe_allow_html=True)
        if full["pace_note"]:
            st.write(full["pace_note"])
        _news = [x["firm"] for x in rows if x["news_limited"]]
        if _news:
            st.markdown(_md(f"**These limit trading around major news:** {'; '.join(_news)}. {NEWS_TEXT}"))
        st.caption(f"Range: the middle 80% of results when your {rg['n_days']} trading days are "
                   f"redrawn many times. About {rg['days_to_halve']} more trading days would "
                   "roughly halve it.")
        st.warning("Candor only knows each day's closed result. A day that dipped below a limit "
                   "and recovered looks fine here, so real odds are likely to be lower than these.")
        _sw = (full.get("reality_summary") or {}).get("stability_warning")
        if _sw:
            st.warning(f"**{_sw['headline'].replace(' · ', ', ')}.** {_sw['body']}")

        _au = full["autopsy"]
        st.markdown(f"#### The rule that ends most attempts: {_au['rule'].lower()}")
        st.write(_au["mechanism"])
        _a1, _a2 = st.columns(2)
        if _au["path"]:
            _a1.markdown("**How it usually goes**\n" + "\n".join(f"- {x}" for x in _au["path"]))
        if _au["reduce"]:
            _a2.markdown("**What it depends on**\n" + "\n".join(f"- {x}" for x in _au["reduce"]))

        _lev = full.get("leverage_map")
        if _lev:
            st.write(_md(f"{_lev['headline']} {_lev['detail']}"))

        st.markdown("#### What the retries cost")
        st.write("If you keep buying the same challenge until you pass once, this is what the fees "
                 "add up to on average.")
        st.table([{"Rule set": r["firm"], "Attempts and fees": _md(r["fee_burn_msg"])}
                  for r in rows])

        _pay = full.get("payout") or {}
        st.markdown("#### After you pass: does it pay you?")
        st.write(_md(_pay.get("headline", "")))
        if _pay.get("rows"):
            st.table([{"Rule set": x["firm"], "Pass": pct(x["pass_prob"]),
                       "Then paid": f"{pct(x['paid'])} ({x['range']})",
                       "Both, of 100": f"{x['both'] * 100:.0f}",
                       "First payout": _md(f"${x['amount']:,.0f}, day {x['day']}")
                       if x["amount"] else "none"} for x in _pay["rows"]])
            _held = [x for x in _pay["rows"] if x["held"] >= 0.05]
            if _held:
                st.markdown("**When one good day holds your money back**\n" + "\n".join(
                    f"- {x['firm']}: no day may be more than {x['best_day_pct']:.0f}% of the profit. "
                    f"In {pct(x['held'])} of accounts that delayed the first request."
                    for x in _held))
            with st.expander("The payout rules we used, with the page we read"):
                for x in _pay["rows"]:
                    st.markdown(_md(f"**{x['firm']}.** {x['rule']} "
                                    f"[Source, read {x['read_on']}]({x['source_url']})"))
        for x in _pay.get("missing", []):
            st.write(f"{x}: we have not read the payout rules for this account size yet.")
        st.caption(f"In brackets: the 80% range. Funded accounts are followed for {_pay.get('days', 90)} trading days with your "
                   "own days and the same loss limits, asking for money on the first day the rules "
                   "allow. News and strategy bans, and a firm refusing a payout, are not simulated.")

        st.markdown("#### If every position were smaller")
        st.write(f"For {full['what_if']['firm']}.")
        st.table([{"Position size": f"{x['risk_pct']}%", "Passed": pct(x["pass_prob"]),
                   "Rule that ends most attempts": x["killer_rule_label"]}
                  for x in full["what_if"]["rows"]])
        st.caption(full["what_if"]["label"])

        st.markdown("#### If your average day got worse")
        st.table([{"Share of your average day kept": f"{x['edge_pct']}%",
                   "Passed": pct(x["pass_prob"]),
                   "Rule that ends most attempts": x["killer_rule_label"]}
                  for x in full["edge_fade"]["rows"]])
        st.caption(full["edge_fade"]["label"])

        _rob = full.get("robustness")
        if _rob:
            st.markdown("#### Does the answer hold on days it has not seen?")
            r1, r2, r3 = st.columns(3)
            r1.metric(f"First {_rob['train_days']} days", pct(_rob["train_pass"]))
            r2.metric(f"Last {_rob['test_days']} days", pct(_rob["test_pass"]))
            r3.metric("Trust score", f"{_rob['trust_score']} of 100")
            st.write(_md(_rob["detail"]))

        if full["equity_curve"]:
            st.markdown("#### One simulated attempt")
            st.line_chart({"Profit or loss ($)": [round(x - full["equity_start"])
                                                  for x in full["equity_curve"]]},
                          color="#00774C")
            st.caption("One of thousands. It shows what an attempt looks like, not what to expect.")

        _dna = full["risk_dna"]
        st.markdown("#### How you lose")
        if _dna.get("available"):
            m = _dna["metrics"]
            st.write(f"**{_dna['most_dangerous_behavior']}.** {_dna['behavior_note']}")
            d1, d2, d3 = st.columns(3)
            d1.metric("Longest losing streak", f"{m['longest_loss_streak']} days")
            d2.metric("Best day's share of gains", pct(m["profit_concentration"]))
            d3.metric("Risk drift over time", m["drift_label"])
        else:
            st.caption(_dna.get("note", "Not enough data for this section."))

        with st.expander("Order, rules together, best-day rule"):
            _seq = full.get("sequence_risk") or {}
            if _seq.get("label"):
                st.markdown("**Does the order of your days matter?**")
                st.write(f"The same days in a random order pass {pct(_seq['pass_rate_shuffled'])} "
                         f"of the time. {_seq['label']}")
            _ri = full.get("rule_interaction") or {}
            if _ri.get("compound_label"):
                st.markdown("**Rules that work together**")
                st.write(_ri["compound_label"])
                for trap in _ri.get("trap_labels") or []:
                    st.write(f"- {trap}")
            _con = full.get("consistency_risk")
            if _con and _con.get("applies"):
                st.markdown("**Best-day rule**")
                st.write(_md(f"{_con['headline']} {_con['detail']}"))
                if any(x["held"] >= 0.05 for x in (full.get("payout") or {}).get("rows", [])):
                    st.write(BEST_DAY_TWICE)

        _reg = full.get("regime") or {}
        _sh = _reg.get("regime_shift") or {}
        with st.expander("Has your trading changed?"):
            if _sh:
                g = st.columns(3)
                for col, k, lab in zip(g, ("early", "middle", "recent"),
                                       ("First third", "Middle third", "Last third")):
                    col.metric(lab, _md(f"${_sh[k]['mean_pnl']:,.0f} a day"),
                               f"{pct(_sh[k]['win_rate'])} winning days", delta_color="off")
                st.write(_md(_sh["edge_label"]))

        st.markdown("#### Worth remembering")
        for r in full["danger_rules"]["rules"]:
            st.write(f"- {r}")

        st.divider()
        pdf_bytes = build_pdf(full, home=_last_page("pf", lambda lang: home_page.challenge(
            full, st.selectbox("The challenge it is about", [r["firm"] for r in rows], key="pf_home_firm"), lang)))
        if st.download_button("Download PDF report", data=pdf_bytes,
                              file_name=f"{full['report_id']}.pdf",
                              mime="application/pdf"):
            analytics.log_event("pdf_downloaded")
            tracking.log_pdf_download(full["report_id"])

        st.divider()
        if payments.is_live():
            try:
                st.link_button("Three reports, " + payments.get_price_display("bundle3"),
                               _pay_link("bundle3", "prop_firm"))
            except payments.PaymentError:
                pass                                  # nothing to sell right now

        # --- Watchtower waitlist --------------------------------------------
        st.markdown("**Know when a firm changes its rules**")
        st.caption("Not running yet. Leave your email and we will write once it is.")
        wc1, wc2 = st.columns([3, 1])
        wl_email = wc1.text_input("Watchtower email", label_visibility="collapsed",
                                  placeholder="you@example.com", key="watch_input")
        if wc2.button("Join the list"):
            if tracking.log_watchtower_signup(wl_email, full["report_id"],
                                              full["ruleset_version"]):
                st.success("You are on the list.")
            else:
                st.error("That doesn't look like a valid email.")

        st.divider()
        st.markdown(f"[Tell us how your challenge ended](./?page=outcome&report_id={full['report_id']})"
                    " so we can publish how close our numbers were. "
                    "[See the results so far](./?page=honesty-ledger)")

        st.caption("Your data is used only for this simulation. " + full["disclaimer"])

    st.divider()
    st.button("Start over", on_click=_reset)
