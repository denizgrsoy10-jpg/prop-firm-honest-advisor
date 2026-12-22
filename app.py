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
import streamlit as st

from rules_engine import load_firms, available_account_sizes, apply_account_size
from load_trades import load_trades_csv, TradeParseError
from report_builder import build_preview, build_full_report
from pdf_export import build_pdf, build_own_account_pdf
import payments
import analytics
import tracking
import own_account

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
                   page_icon=_asset("candor-favicon-32.png") or "🔦",
                   layout="centered")

# Ask the browser not to auto-translate the app. Candor's report is English by
# design; a partial machine translation (e.g. a Turkish-locale browser turning
# "Candor" into "Dürüstlük" while leaving the dynamic report in English) would
# produce a confusing mixed-language screen. This keeps the surface consistent.
st.markdown(
    '<meta name="google" content="notranslate">'
    '<style>html{-webkit-translate:no;}</style>',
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

# Landing'den gelen ?mode=own_account / ?mode=prop_firm linkleri:
# kullanıcı modu sayfa açılınca seçsin diye, radio'yu manuel oynatmasına gerek kalmasın.
_qp_mode = _qp.get("mode")
if _qp_mode in ("own", "own_account"):
    ss["mode"] = "own_account"
elif _qp_mode in ("prop", "prop_firm"):
    ss["mode"] = "prop_firm"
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
# After paying, the buyer comes back with ?license_key=<key>. The key is only
# remembered here; a report opens when LemonSqueezy confirms the key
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
    if not payments.live_ready():
        st.info(LICENSE_MESSAGES["not_configured"])
        return
    if ss.license_key and ss.license_status is None:
        ss.license_status = payments.check_license(ss.license_key)
    stat = ss.license_status or {}
    if ss.license_key and stat.get("ok") and stat.get("left") != 0:
        left = stat.get("left")
        st.success("Payment confirmed." + ("" if left is None else
                   f" Reports left on your key: {left}."), icon="✅")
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
        c1.link_button("Get the full report — " + payments.get_price_display("full_report"),
                       payments.create_checkout("full_report")["checkout_url"], type="primary")
        c2.link_button("3-report bundle — " + payments.get_price_display("bundle3"),
                       payments.create_checkout("bundle3")["checkout_url"])
        log_consent()
    else:
        c1.button("Get the full report — " + payments.get_price_display("full_report"),
                  disabled=True, key=f"{kind}_buy_off")
        c2.button("3-report bundle — " + payments.get_price_display("bundle3"),
                  disabled=True, key=f"{kind}_bundle_off")
    st.caption("Checkout opens in a new tab. After paying, use the button on the "
               "confirmation or in your receipt e-mail to come back, then upload the "
               "same file.")
    with st.expander("Already paid? Enter your license key"):
        typed = st.text_input("License key", key=f"{kind}_key_input",
                              placeholder="XXXXXXXX-XXXX-XXXX-XXXX-XXXXXXXXXXXX")
        if st.button("Use this key", key=f"{kind}_key_use"):
            if payments.clean_key(typed):
                ss.license_key, ss.license_status = payments.clean_key(typed), None
                st.rerun()
            st.error(LICENSE_MESSAGES["invalid"])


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


def _demo_path():
    """Find the demo CSV whether it's in data/ or sitting flat in the repo root."""
    base = os.path.dirname(os.path.abspath(__file__))
    for p in (os.path.join(base, "data", "demo_trades.csv"),
              os.path.join(base, "demo_trades.csv")):
        if os.path.exists(p):
            return p
    return None
# ============================================================================
# Own Account RealityCheck — full mode flow
# ============================================================================
def _render_own_account():
    """Render the Own Account RealityCheck flow.

    Mirrors the Prop Firm funnel structurally:
      account inputs -> upload (with consent) -> free preview ->
      locked full report -> (mock/live) payment -> full report + PDF

    But scoring is band-only (no sharp probabilities), and every output is
    framed as statistical risk diagnostics, not advice.
    """
    UPLOAD_CONSENT_TEXT = ("I understand this report is a statistical "
                           "simulation and risk-diagnostics report, not "
                           "financial, investment, or trading advice.")
    PAY_CONSENT_TEXT = ("Digital report. Statistical simulation only. "
                        "No guaranteed outcome. Sales are generally final "
                        "after report generation.")

    # --- 1) account inputs ---------------------------------------------------
    st.subheader("1 · Your account")
    c1, c2, c3 = st.columns(3)
    start_balance = c1.number_input("Starting balance (USD)",
                                    min_value=100.0, value=10000.0, step=500.0)
    leverage = c2.number_input("Leverage (e.g. 30 for 1:30)",
                               min_value=1.0, value=30.0, step=1.0)
    stop_out_pct = c3.number_input("Broker stop-out % (optional)",
                                   min_value=10.0, max_value=100.0,
                                   value=50.0, step=5.0)
    st.caption("Used only for margin-pressure context. Estimated from "
               "uploaded history; not a forecast.")

    # --- 2) upload (with consent) -------------------------------------------
    st.subheader("2 · Upload your trade history")
    st.write("Same CSV format as Prop Firm mode. **MT4 / MT5 history export** "
             "or **generic CSV** with a profit column. Your file is used "
             "only for this simulation and is not stored.")

    _consent_upload = st.checkbox(UPLOAD_CONSENT_TEXT, key="oa_consent_upload")
    if not _consent_upload:
        st.caption("Tick the box above to enable the upload.")

    up = st.file_uploader("Trade history (.csv)", type=["csv"],
                          key="oa_uploader",
                          disabled=not _consent_upload)
    col_a, col_b = st.columns([1, 1])
    use_demo = col_b.button("Use demo data", key="oa_demo",
                            disabled=not _consent_upload)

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
        except TradeParseError as e:
            analytics.log_event("oa_parse_failed")
            st.error(str(e))

    if ss.daily_pnls is None:
        st.button("Start over", on_click=_reset, key="oa_reset_top")
        return

    # --- 3) free preview ----------------------------------------------------
    if not ss.get("oa_preview"):
        ss["oa_preview"] = own_account.build_own_account_report(
            ss.daily_pnls, ss.meta,
            start_balance=float(start_balance),
            leverage=float(leverage),
            stop_out_pct=float(stop_out_pct),
        )
    rep = ss["oa_preview"]

    for w in (ss.meta or {}).get("warnings", []):
        st.info(w, icon="ℹ️")

    st.subheader("3 · Free preview")
    ss_score = rep.get("survival_score") or {}
    bands = rep.get("drawdown_bands") or {}
    kb = rep.get("killer_behavior") or {}
    pc1, pc2, pc3 = st.columns(3)
    score_val = ss_score.get("score")
    pc1.metric("Account Survival Score",
               "—" if score_val is None else f"{score_val}/100",
               ss_score.get("confidence", "Limited"))
    pc2.metric("Observed drawdown band",
               bands.get("observed_max_dd_band", "—"))
    pc3.metric("Killer behavior",
               kb.get("behavior", "—") if kb.get("available") else "—")
    st.caption("Bands are coarse on purpose. Estimated from uploaded "
               "history; not a forecast. Not trading advice.")
    st.divider()

    _sync_unlock("own_account")
    # --- 4) paywall / locked report -----------------------------------------
    if not ss.unlocked:
        st.subheader("4 · Early access — $9")
        st.info("**Candor is in early access.** The engine works, reports are real. "
                "$9 gets you a full report now + locked-in pricing when monitoring "
                "launches. Early access pricing won\u2019t last forever, but "
                "there\u2019s no fake countdown.", icon="🔦")
        if payments.mode() == "mock":
            st.warning("DEMO / TEST MODE — clicking below does **not** "
                       "charge anything. Live payments are not connected yet.", icon="⚠️")
        st.write("Locked: drawdown-band table, killer behavior detail, "
                 "margin pressure, what-if lab, personal risk-control "
                 "checklist, PDF.")
        _consent_payment = st.checkbox(PAY_CONSENT_TEXT,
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
        elif st.button("Unlock (demo — no charge)", type="primary",
                       disabled=not _consent_payment, key="oa_unlock"):
            analytics.log_event("oa_unlock_clicked")
            _log_consent()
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
        st.markdown("**🧬 Killer behavior**")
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
        st.markdown("**⚖️ Margin pressure**")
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
        st.markdown("**🔬 What-if lab**")
        wif = rep["what_if"]
        st.table([{
            "Historical risk scaled to": f"{r['risk_pct']}%",
            "Observed drawdown band": r["observed_dd_band"],
        } for r in wif["rows"]])
        st.caption(wif["label"])

        # Instrument & session (V0: graceful)
        st.markdown("**📊 Instrument fit**")
        st.caption(rep["instrument_fit"]["note"])
        st.markdown("**🕐 Session risk**")
        st.caption(rep["session_risk"]["note"])

        # Checklist
        st.markdown("**🛡️ Personal risk-control checklist**")
        for it in rep["checklist"]["items"]:
            st.write(f"- {it}")
        st.caption(rep["checklist"]["label"])

        # PDF
        st.divider()
        try:
            pdf_bytes = build_own_account_pdf(rep)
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
    return f"{p * 100:.1f}%"


def pct_range(p, n_trades=None):
    """Display a pass-odds credible interval (Bayesian Beta-Binomial posterior).
    Presentation only — does NOT change the engine's computed probability.
    Uses a Jeffreys prior; smaller samples widen the band automatically, and the
    band is asymmetric and bounded in [0,1] near the extremes (never 0% or 100%).
    """
    import bayesian
    return bayesian.credible_interval_pct(p, n_trades, cred=0.80)


MARKET_OPTIONS = {
    "Forex / CFD firms": "cfd_forex",
    "Futures firms": "futures",
    "All firms": "all",
}


def _market_match(firm, market_class):
    if market_class == "all":
        return True
    return firm.get("instrument_class") == market_class


def _default_market_label(meta):
    """If the upload looks like MT4/MT5 (forex), default to Forex and keep
    futures firms off, so Apex doesn't pop up as a confusing 'best match'."""
    hint = (meta or {}).get("source_hint", "").lower()
    if "mt4" in hint or "mt5" in hint:
        return "Forex / CFD firms"
    return "All firms"


VERDICT_COPY = {
    "go":   ("Strong fit",
             "Historical pattern aligns well with this firm's published rules."),
    "wait": ("Borderline",
             "Historical pattern sits on the edge of this firm's published rules."),
    "skip": ("High mismatch",
             "Historical pattern shows a low fit with this firm's published rules."),
}

# --- header ------------------------------------------------------------------
_logo = _asset("candor-logo-primary-dark.png")
if _logo:
    st.image(_logo, width=300)
else:
    st.title("Candor")

# --- mode selector -----------------------------------------------------------
ss.setdefault("mode", "prop_firm")
_mode_label = st.radio(
    "Choose what to analyze",
    ["Prop Firm RealityCheck", "Own Account RealityCheck"],
    horizontal=True,
    index=(0 if ss.mode == "prop_firm" else 1),
    help=("Prop Firm: 'Can I pass this challenge?' · "
          "Own Account: 'Can my own account survive my trading?'"),
)
_new_mode = "own_account" if _mode_label.startswith("Own") else "prop_firm"
if _new_mode != ss.mode:
    # mode degisti -> daha onceki state'i temizle
    _reset()
    ss.mode = _new_mode

_sub_text = ("Own Account RealityCheck" if ss.mode == "own_account"
             else "Prop Firm RealityCheck")
_tagline = ("Candor · We don't sell guarantees — we tell you the odds. "
            "Statistical simulation only, not financial advice."
            if ss.mode == "prop_firm" else
            "Candor · Statistical risk diagnostics for your own MT4/MT5 "
            "account. No signals, no guarantees, no trading advice.")
st.markdown(
    "<div style='font-family:Georgia,serif;font-size:1.18rem;letter-spacing:.01em;"
    f"color:#D9A332;margin:.4rem 0 .15rem'>{_sub_text}</div>",
    unsafe_allow_html=True)
st.caption(_tagline)

# Buyer back from checkout: the upload is gone after the page change, so say what
# to do next. The key itself is checked when the report is opened.
if LIVE and ss.license_key and ss.daily_pnls is None:
    st.success("**Thank you!** Upload the same trade history CSV below, then press "
               "**Open my full report**.", icon="✅")

# --- mode branch -------------------------------------------------------------
if ss.mode == "own_account":
    _render_own_account()
    st.stop()

firms = load_firms()

# --- 1) upload ---------------------------------------------------------------
st.subheader("1 · Upload your trading history")
st.write("Export a CSV from your platform. Currently supports: **MT4 / MT5 history "
         "export** and **generic CSV** with a profit column. Your file is used only "
         "for this simulation and is not stored.")

# --- upload helper: what & how to upload (top-of-funnel friction killer) ---
with st.expander("📥 What do I upload, and how? (MT4 / MT5 → CSV)"):
    st.markdown(
        "**All the engine needs is a CSV with a `Profit` column** — one row per "
        "trade showing that trade's profit/loss. A close-time or date column makes "
        "the read sharper but is not required. Extra columns (Symbol, Type, Size, "
        "prices) are fine — they are simply ignored.\n\n"
        "**MetaTrader 5** — Toolbox (Ctrl+T) → **History** tab → right-click → "
        "**Report** (or **Save as Detailed Report**). If it saves as HTML or XLSX, "
        "open it in Excel / Google Sheets and **Save As / Download → CSV**.\n\n"
        "**MetaTrader 4** — Terminal (Ctrl+T) → **Account History** tab → right-click "
        "→ **Save as Report**. Open the saved file in Excel / Google Sheets and "
        "**Save As → CSV**.\n\n"
        "**No MT4/MT5?** Any spreadsheet works — just export a CSV that has a "
        "**Profit** (or P/L) column. Account numbers, names and emails are removed "
        "automatically before anything is processed.\n\n"
        "Not sure about the format? Download the sample below to see exactly what a "
        "valid file looks like, or hit **Use demo data** for a full report instantly "
        "— no upload needed."
    )
    _sample_csv = (
        "Ticket,Open Time,Type,Size,Symbol,Open Price,Close Time,Close Price,Commission,Swap,Profit\n"
        "10482913,2026-01-05 09:14,buy,0.50,XAUUSD,2032.10,2026-01-05 14:32,2035.05,-3.20,-0.80,125.40\n"
        "10482914,2026-01-05 15:02,sell,0.30,EURUSD,1.09120,2026-01-05 16:10,1.09300,-1.90,0.00,-60.20\n"
        "10482915,2026-01-06 08:47,buy,0.20,NAS100,17240.0,2026-01-06 11:05,17284.0,-1.10,-0.40,88.00\n"
        "10482916,2026-01-07 07:33,sell,0.40,GBPUSD,1.27410,2026-01-07 09:48,1.27520,-2.40,0.00,-42.10\n"
        "10482917,2026-01-07 13:05,buy,0.60,XAUUSD,2041.30,2026-01-07 15:20,2045.90,-3.80,-1.20,210.75\n"
        "10482918,2026-01-08 08:20,buy,0.25,USDJPY,148.10,2026-01-08 10:15,148.42,-1.30,-0.30,64.30\n"
        "10482919,2026-01-08 12:41,sell,0.35,US30,38210.0,2026-01-08 16:03,38150.0,-2.10,0.00,151.20\n"
    )
    st.download_button("⬇ Download sample CSV", _sample_csv,
                       file_name="candor-sample-trades.csv", mime="text/csv")

# Pre-upload consent (clickwrap, logged to Supabase on first valid upload)
_consent_upload = st.checkbox(
    "I understand this report is a statistical simulation and risk-diagnostics report, not financial, investment, or trading advice.",
    key="consent_upload")
if not _consent_upload:
    st.caption("Tick the box above to enable the upload.")

up = st.file_uploader("Trade history (.csv)", type=["csv"],
                       disabled=not _consent_upload)
col_a, col_b = st.columns([1, 1])
use_demo = col_b.button("Use demo data", disabled=not _consent_upload)

if (up is not None or use_demo) and ss.daily_pnls is None and _consent_upload:
    analytics.log_event("upload_started", {"demo": bool(use_demo)})
    # Real clickwrap record (once per session for upload-time consent)
    if not ss.get("legal_logged_upload"):
        tracking.log_legal_acceptance(
            source="upload",
            consent_text="I understand this report is a statistical simulation and risk-diagnostics report, not financial, investment, or trading advice.",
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
        ss.market_label = "All firms" if use_demo else _default_market_label(meta)
        analytics.log_event("parse_success", {"n_days": meta["n_days"]})
    except TradeParseError as e:
        analytics.log_event("parse_failed")
        st.error(str(e))

# --- 2) market filter + build preview ----------------------------------------
if ss.daily_pnls is not None:
    labels = list(MARKET_OPTIONS.keys())
    idx = labels.index(ss.market_label) if ss.market_label in labels else len(labels) - 1
    chosen = st.radio("Which firms to test?", labels, index=idx, horizontal=True,
                      help="MT4/MT5 (forex) uploads default to Forex/CFD firms so "
                           "futures firms like Apex don't show as a confusing best match.")
    if chosen != ss.market_label:
        ss.market_label = chosen
        ss.preview = None  # market changed -> recompute

    market_class = MARKET_OPTIONS[ss.market_label]
    filtered = [f for f in firms if _market_match(f, market_class)]

    # --- account-size selector (presentation only; odds are % based) --------
    _sizes = available_account_sizes(filtered)
    if _sizes:
        _size_labels = [f"${s_//1000}K" for s_ in _sizes]
        # default to 50K if available, else the middle option
        if ss.account_size in _sizes:
            _sidx = _sizes.index(ss.account_size)
        elif 50000 in _sizes:
            _sidx = _sizes.index(50000)
        else:
            _sidx = len(_sizes) // 2
        _chosen_label = st.radio("Account size to simulate", _size_labels,
                                 index=_sidx, horizontal=True,
                                 help="Your trade history is fixed in dollars, but targets and "
                                      "limits are percentages — so a smaller account usually means "
                                      "your same dollar P/L clears the target more easily. Size "
                                      "changes both your pass-odds and the challenge fee.")
        _chosen_size = _sizes[_size_labels.index(_chosen_label)]
        if _chosen_size != ss.account_size:
            ss.account_size = _chosen_size
            ss.preview = None  # size changed -> recompute
        # rebase every firm to the chosen size
        filtered = [apply_account_size(f, ss.account_size) for f in filtered]
        # honesty: warn if any shown firm's fee at this size is estimated
        if any(f.get("_fee_estimated") and f.get("_selected_size") == ss.account_size
               for f in filtered):
            st.caption("ⓘ Some fees at this size are estimated from typical pricing and "
                       "marked pending verification. Pass-odds are unaffected.")

    if not filtered:
        st.warning("No firms in this category yet.")
    elif ss.preview is None or ss.preview_market != ss.market_label:
        ss.preview = build_preview(ss.daily_pnls, filtered, ss.meta)
        ss.preview_market = ss.market_label
        analytics.log_event("preview_viewed")
    if ss.preview is None:
        st.button("Start over", on_click=_reset)
        st.stop()
    p = ss.preview
    for w in p["data"].get("warnings", []):
        st.info(w, icon="ℹ️")

    st.subheader("2 · Your free preview")
    _n = p["data"].get("n_trades")
    _killer_found = bool(p.get("killer_rule"))
    _killer_name = p.get("killer_rule") or "None flagged"
    c1, c2, c3 = st.columns(3)
    c1.metric("Your killer rule", _killer_name if _killer_found else "None flagged")
    c2.metric("Highest historical fit", VERDICT_COPY[p["verdict"]][0])
    c3.metric("Pass-odds ranges", "🔒 Locked")

    vlabel, vmsg = VERDICT_COPY[p["verdict"]]
    st.markdown(f"**Your highest historical fit:** {vlabel} — {vmsg}")
    st.info("🔦 Your **killer rule** is shown above — the rule most likely to end your "
            "challenge. **Which ruleset triggers it, your pass-odds ranges, and the fix** "
            "are in the full report.", icon="🔦")

    # --- shareable Risk Card (viral loop) --------------------------------
    if _killer_found:
        try:
            from risk_card import build_risk_card
            _card_png = build_risk_card(
                killer_rule=_killer_name,
                fit_label=VERDICT_COPY[p["verdict"]][0],
                n_trades=_n or 0,
                blocks=None,
                url="candorrealitycheck.com",
            )
            _cc1, _cc2 = st.columns([2, 1])
            _cc1.caption("Share your Risk Card \u2014 \u201cMy killer rule is "
                         f"{_killer_name}. What\u2019s yours?\u201d")
            _cc2.download_button("\u2b07 Download Risk Card", _card_png,
                                 file_name="candor-risk-card.png",
                                 mime="image/png", use_container_width=True)
        except Exception:
            pass

    st.divider()

    _sync_unlock("prop_firm")
    # --- 3) paywall / locked full report ------------------------------------
    if not ss.unlocked:
        st.subheader("3 · Early access — $9")
        st.info("**Candor is in early access.** The engine works, reports are real. "
                "$9 gets you a full report now + locked-in pricing when monitoring "
                "launches. Early access pricing won\u2019t last forever, but "
                "there\u2019s no fake countdown.", icon="🔦")
        if payments.mode() == "mock":
            st.warning("DEMO / TEST MODE — clicking below does **not** charge "
                       "anything. Live payments are not connected yet.", icon="⚠️")
        st.write("Locked: every firm scored · killer rule per firm · expected fee burn "
                 "· **what-if simulator** · daily breakdown · equity curve · PDF.")
        # blurred teaser (ranges, no single-point numbers, no real firm names)
        st.markdown(
            "<div style='filter:blur(5px);opacity:.55;pointer-events:none;"
            "border:1px solid #ddd4c3;border-radius:6px;padding:14px'>"
            "Ruleset A 55–70% · Ruleset B 20–35% · Ruleset C 2–9% &nbsp;|&nbsp; "
            "what-if: 100%→55–70%, 80%→48–63%, 65%→38–54% · fee burn per ruleset · equity curve</div>",
            unsafe_allow_html=True)
        st.write("")

        _consent_payment = st.checkbox(
            "Digital report. Statistical simulation only. No guaranteed outcome. Sales are generally final after report generation.",
            key="consent_payment")

        def _log_consent():
            # Real clickwrap record (payment-time consent)
            if not ss.get("legal_logged_payment"):
                tracking.log_legal_acceptance(
                    source="payment",
                    consent_text="Digital report. Statistical simulation only. No guaranteed outcome. Sales are generally final after report generation.",
                    report_id=ss.get("report_id"),
                )
                ss["legal_logged_payment"] = True

        if LIVE:
            _live_paywall("prop_firm", _consent_payment, _log_consent,
                          "payment_success")
        elif st.button("Unlock (demo — no charge)", type="primary",
                       disabled=not _consent_payment):
            analytics.log_event("unlock_clicked")
            _log_consent()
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
        full = build_full_report(p, ss.daily_pnls, report_id=ss.report_id)

        # persist the report once (Supabase if configured, else local fallback)
        if not ss.logged:
            is_demo = (ss.market_label == "All firms" and ss.get("used_demo", False))
            pay_status = ("demo" if is_demo else
                          ("mock" if payments.mode() == "mock" else "paid"))
            tracking.log_report(full, ss.market_label, pay_status, is_demo)
            ss.logged = True

        st.subheader("Full report")
        if LIVE:
            st.caption("To see this report again later, bookmark this page now and "
                       "upload the same file when you return.")
        st.caption(f"Report ID {full['report_id']} · {full['ruleset_version']} · "
                   f"Confidence: {full['confidence']}")
        st.write(f"Generated {full['generated']} · {full['data']['n_trades']} trades · "
                 f"{full['data']['n_days']} trading days")

        # --- Reality Summary (shareable first screen) -----------------------
        _rs = full.get("reality_summary")
        if _rs:
            st.markdown("### 📋 Reality Summary")
            rsa, rsb = st.columns(2)
            if _rs.get("highest_fit"):
                _hf = _rs["highest_fit"]
                rsa.metric(f"Highest fit · {_hf['firm']}",
                           _hf["range"])
            if _rs.get("severe_mismatch"):
                _sm = _rs["severe_mismatch"]
                rsb.metric(f"Severe mismatch · {_sm['firm']}",
                           _sm["range"])
            _summary_lines = []
            if _rs.get("dominant_blocker"):
                _summary_lines.append(
                    f"- **Dominant blocker:** {_rs['dominant_blocker']} "
                    f"({_rs['dominant_blocker_count']} firms)")
            _summary_lines.append(f"- **Killer rule:** {_rs['killer_rule']}")
            _summary_lines.append(f"- **Data confidence:** {_rs['data_confidence']}")
            if _rs.get("stability_trust_label"):
                _summary_lines.append(
                    f"- **Stability trust:** {_rs['stability_trust_label']}")
            _summary_lines.append(f"- **Main finding:** {_rs['main_warning']}")
            st.markdown(_md("\n".join(_summary_lines)))
            st.caption(_rs["disclaimer"])

            # Stability warning — reconciles strong fit vs low stability trust
            _sw = _rs.get("stability_warning")
            if _sw:
                st.warning(f"**{_sw['headline']}** — {_sw['body']}")
            st.divider()

        _dq = full["data_audit"]
        with st.expander(f"Data quality — confidence: {_dq['confidence']}", expanded=False):
            st.write(f"- Trades detected: {_dq['n_trades']}")
            st.write(f"- Trading days: {_dq['n_days']}")
            st.write(f"- Profitable days: {_dq['profitable_days']}")
            st.write(f"- Large outliers: {_dq['outliers']}")
            st.caption(_dq["confidence_why"])

        _nt = full["data"]["n_trades"]
        st.markdown("**All firms** — pass odds shown as 80% confidence ranges")
        st.table([{
            "Firm": r["firm"], "Pass odds": pct_range(r["pass_prob"], _nt),
            "Risk label": VERDICT_COPY.get(r["verdict"], ("—",""))[0], "Killer rule": r["killer_rule"],
            "Fee": f"${r['fee']:,}",
        } for r in full["firm_rows"]])
        _bayes = full.get("bayesian") or {}
        _tth = _bayes.get("trades_to_halve")
        _cap = (f"Ranges are 80% adaptive confidence intervals from {_nt} trades "
                f"— asymmetric and bounded, never 0% or 100%, and they sharpen as "
                f"you add data.")
        if _tth:
            _cap += f" About +{_tth} more trades would roughly halve the band width."
        st.caption(_cap)
        if any(r.get("verification_status") == "needs_verification"
               for r in full["firm_rows"]):
            st.caption("⚠️ Some rulesets are seed data pending verification. "
                       "Treat numbers as estimates until each firm's rules are confirmed.")

        # --- Cross-firm leverage map ----------------------------------------
        _lev = full.get("leverage_map") or {}
        if _lev and _lev.get("headline"):
            st.markdown("**🗺️ Leverage map — broadest blocker across rulesets**")
            if _lev.get("firms_blocked_by_dominant", 0) >= 2:
                lv1, lv2 = st.columns(2)
                lv1.metric("Dominant blocker",
                           _lev["dominant_blocker_label"])
                lv2.metric("Firms it blocks",
                           f"{_lev['firms_blocked_by_dominant']} of {_lev['total_firms']}")
            st.write(_md(f"- {_lev['headline']}"))
            if _lev.get("contradiction"):
                st.warning("⚠️ The simulation shows **opposite failure modes** "
                           "across rulesets — see below. They don't share a single "
                           "fix.", icon="⚠️")
            st.write(_md(f"- {_lev['detail']}"))
            st.caption("Cross-firm leverage analysis on your uploaded history. "
                       "Diagnostic only, not advice.")

        # --- Killer Rule Autopsy (the wow screen) ---------------------------
        _au = full["autopsy"]
        st.markdown(f"### 🔎 Killer Rule Autopsy — {_au['rule']}")
        st.write(_au["mechanism"])
        if _au["path"]:
            st.write("**How it usually happens:** " + " → ".join(_au["path"]))
        if _au["reduce"]:
            st.write("**What the simulation is sensitive to:**")
            for x in _au["reduce"]:
                st.write(f"- {x}")
        st.caption(_au["label"])

        st.markdown("**Expected fee burn**")
        _fb = full["fee_burn_headline"]
        st.caption(_fb["note"])
        for r in full["firm_rows"]:
            # Escape $ so Streamlit's markdown doesn't read $...$ as LaTeX math.
            _msg = r["fee_burn_msg"].replace("$", "\\$")
            st.write(f"- {r['firm']}: {_msg}  ·  retry danger: **{r['retry_danger']}**")

        # --- Best-fit firm matchmaker ---------------------------------------
        _mm = full["matchmaker"]
        if _mm:
            st.markdown("**Historical ruleset alignment**")
            c1, c2 = st.columns(2)
            c1.write(f"✅ **Highest historical fit — {_mm['best_firm']}** ({pct_range(_mm['best_odds'], _nt)})")
            for x in _mm["best_why"]:
                c1.write(f"- {x}")
            c2.write(f"⚠️ **Severe mismatch — {_mm['worst_firm']}** ({pct_range(_mm['worst_odds'], _nt)})")
            for x in _mm["worst_why"]:
                c2.write(f"- {x}")
            st.caption(_mm["label"])

        st.markdown(f"**What-if simulator — {full['what_if']['firm']}**")
        st.caption(full["what_if"]["label"])
        st.table([{
            "Risk level": f"{row['risk_pct']}%",
            "Estimated pass odds": pct_range(row["pass_prob"], _nt),
            "Killer rule": row["killer_rule_label"],
        } for row in full["what_if"]["rows"]])

        if full["equity_curve"]:
            start_bal = full.get("equity_start", full["equity_curve"][0])
            st.markdown(f"**Account equity — one simulated attempt** "
                        f"(starts at your ${start_bal:,.0f} balance)")
            st.line_chart({"Account equity ($)": full["equity_curve"]})
            st.caption("This is account balance over the attempt, not cumulative P/L.")

        # --- Risk DNA ---------------------------------------------------------
        _dna = full["risk_dna"]
        st.markdown("**🧬 Your Risk DNA**")
        if _dna.get("available"):
            m = _dna["metrics"]
            st.write(f"- Most dangerous behavior: **{_dna['most_dangerous_behavior']}** — {_dna['behavior_note']}")
            st.write(f"- Longest losing streak: {m['longest_loss_streak']} days "
                     f"(sensitivity: {m['loss_streak_sensitivity']})")
            st.write(f"- Profit concentration: {m['concentration_label']} "
                     f"(best day = {int(m['profit_concentration']*100)}% of gains)")
            st.write(f"- Risk drift over time: {m['drift_label']}")
            st.caption(_dna["label"])
        else:
            st.caption(_dna.get("note", "Not enough data for a behavioral read."))

        # --- Kelly sizing ---------------------------------------------------
        _kel = full.get("kelly") or {}
        if _kel and _kel.get("headline"):
            st.markdown("**🎯 Sizing pressure — Kelly lens**")
            st.caption("Growth-optimal fraction estimate, not a live size recommendation.")
            kc1, kc2, kc3 = st.columns(3)
            kc1.metric("Win rate", f"{_kel['win_rate']*100:.0f}%")
            _pr = _kel.get("payoff_ratio", 0)
            kc2.metric("Payoff ratio",
                       "∞" if _pr == float("inf") else f"{_pr:.2f}",
                       help="Average win ÷ average loss.")
            _kf = _kel.get("kelly_fraction", 0)
            _klo = _kel.get("kelly_low", _kf)
            _khi = _kel.get("kelly_high", _kf)
            if _khi > _klo:
                _kval = f"{_klo*100:.0f}–{_khi*100:.0f}%"
            else:
                _kval = f"{_kf*100:.0f}%"
            kc3.metric("Full Kelly range", _kval,
                       help="Growth-optimal fraction of bankroll per bet, from "
                            "your own edge — shown as a range because your win "
                            "rate is itself uncertain on this sample size. Most "
                            "pros risk a fraction of this.")
            st.write(_md(f"- {_kel['headline']}"))
            st.write(_md(f"- **Prudent range:** {_kel['recommended_fraction_label']}"))
            st.write(_md(f"- {_kel['detail']}"))
            st.caption(_md(_kel.get("sizing_note", "") + " Diagnostic only, not advice."))

        # --- Regime analysis ------------------------------------------------
        _reg = full.get("regime") or {}
        if _reg:
            st.markdown("**📈 Regime & volatility — is your history stable?**")
            _rs = _reg.get("regime_shift") or {}
            rg1, rg2, rg3 = st.columns(3)
            if _rs:
                rg1.metric("Early third",
                           f"${_rs['early']['mean_pnl']:+,.0f}/day",
                           f"{_rs['early']['win_rate']*100:.0f}% win")
                rg2.metric("Middle third",
                           f"${_rs['middle']['mean_pnl']:+,.0f}/day",
                           f"{_rs['middle']['win_rate']*100:.0f}% win")
                rg3.metric("Recent third",
                           f"${_rs['recent']['mean_pnl']:+,.0f}/day",
                           f"{_rs['recent']['win_rate']*100:.0f}% win")
                st.write(f"- {_rs['edge_label']}")
            if _reg.get("vol_clustering_label"):
                st.write(f"- {_reg['vol_clustering_label']}")
            _rd = _reg.get("risk_drift") or {}
            if _rd.get("label"):
                st.write(f"- {_rd['label']}")
            st.write(f"- **Regime trust: {_reg.get('regime_trust','—')}** — "
                     f"{_reg.get('regime_trust_label','')}")
            st.caption("Regime analysis on your uploaded history. Diagnostic "
                       "only, not advice.")

        # --- Rule interaction -----------------------------------------------
        _ri = full.get("rule_interaction") or {}
        if _ri.get("compound_label"):
            st.markdown("**⚙️ Rule interaction — how rules compound**")
            _cpct = _ri.get("compound_breach_pct", 0)
            _spct = _ri.get("solo_breach_pct", 0)
            ri1, ri2 = st.columns(2)
            ri1.metric("Compound failures",
                       f"{_cpct*100:.0f}%",
                       help="Failures where 2+ rules fired near-simultaneously. "
                            "High = the ruleset has a compounding structure.")
            ri2.metric("Single-rule failures",
                       f"{_spct*100:.0f}%",
                       help="Failures caused by one rule alone.")
            st.write(f"- {_ri['compound_label']}")
            for trap in (_ri.get("trap_labels") or []):
                st.write(f"- ⚠️ {trap}")
            if _ri.get("active_rules"):
                st.caption("Active rules in this ruleset: " +
                           " · ".join(_ri["active_rules"]))
            st.caption("Rule-interaction analysis on your uploaded history. "
                       "Diagnostic only, not advice.")

        # --- Sequence risk (path-dependency) --------------------------------
        _seq = full.get("sequence_risk") or {}
        _stk = _seq.get("streak") or {}
        st.markdown("**🔀 Sequence risk — the order, not just the average**")
        if _seq.get("label"):
            _osens = _seq["order_sensitivity"]
            sc1, sc2, sc3 = st.columns(3)
            sc1.metric("Avg pass (any order)",
                       f"{_seq['pass_rate_shuffled']*100:.0f}%")
            sc2.metric("Unluckiest 25% of orders",
                       f"{_seq['worst_quartile_pass']*100:.0f}%")
            sc3.metric("Order sensitivity",
                       f"{_osens*100:.0f}%",
                       help="Gap between a lucky and an unlucky ordering of the "
                            "very same trading days. High = your risk is the run, "
                            "not the average.")
            st.write(f"- {_seq['label']}")
            if _stk.get("lag1_autocorr") is not None:
                st.write(f"- Your streakiness score: "
                         f"**{_stk['lag1_autocorr']:+.2f}** — "
                         f"longest observed runs: {_stk['longest_win_streak']} up, "
                         f"{_stk['longest_loss_streak']} down. "
                         f"(0 = independent days; higher = results cluster.)")
            st.write(f"- When a bad ordering breaks this ruleset, the rule that "
                     f"usually does it: **{_seq['dominant_breach_label']}**.")
            st.caption("Same days, same totals — only the order changes. This "
                       "isolates run-of-the-cards risk that a single win-rate "
                       "can't show. It uses your full history and does not apply "
                       "the challenge time window, so it is not directly comparable "
                       "to the pass-odds ranges above. Diagnostic only, not advice.")
        else:
            st.caption(_stk.get("label", "Not enough data for a sequence read."))

        # --- Funded survival (what happens AFTER the pass) -------------------
        _fnd = full.get("funded_survival")
        if _fnd:
            st.markdown("**🏦 Funded survival — passing is the easy part**")
            _hz = _fnd["horizons"]
            _sr = _fnd["survival_rates"]
            fc = st.columns(len(_hz))
            for _i, (_h, _r) in enumerate(zip(_hz, _sr)):
                fc[_i].metric(f"Hold at {_h} days", f"{_r*100:.0f}%")
            st.write(f"- {_fnd['headline'].replace('$', chr(92)+'$')}")
            st.write(
                f"- First-payout path: **{_fnd['reach_payout_rate']*100:.0f}%** "
                f"reach a first payout "
                f"(~\\${_fnd['avg_first_payout']:,.0f} to you at "
                f"{_fnd['profit_split']*100:.0f}% split), while "
                f"**{_fnd['blow_before_payout_rate']*100:.0f}%** bust the floor "
                f"before getting there."
            )
            _ddtype = "trailing" if _fnd["dd_is_trailing"] else "static"
            st.write(
                f"- The funded account keeps a {_ddtype} "
                f"{_fnd['dd_pct']:.0f}% drawdown floor with no profit target to "
                f"chase — survival, not target-hitting, becomes the whole game."
            )
            st.caption(_md(_fnd["label"]))

        # --- Consistency cap (the "made money but still failed" trap) -------
        _con = full.get("consistency_risk")
        if _con and _con.get("applies"):
            st.markdown("**⚖️ Consistency cap — made the money, still failed?**")
            cc1, cc2, cc3 = st.columns(3)
            cc1.metric("Consistency cap", f"{_con['cap_pct']:.0f}%")
            cc2.metric("Your best day share", f"{_con['best_day_share']*100:.0f}%",
                       help="Your single best day as a share of total net "
                            "profit. If this exceeds the cap, you're eliminated "
                            "even after hitting the target.")
            cc3.metric("Caught by the cap", f"{_con['consistency_kill_rate']*100:.0f}%",
                       help="Of simulated runs that reach the profit target, the "
                            "share still eliminated by the consistency rule.")
            st.write(_md(f"- {_con['headline']}"))
            st.write(_md(f"- {_con['detail']}"))
            st.caption(_md(_con["label"]))
        elif _con and not _con.get("applies"):
            st.markdown("**⚖️ Consistency cap**")
            st.write(_md(f"- {_con['headline']}"))
            st.caption(_md(_con["label"]))

        # --- Out-of-sample validation (the model checking itself) -----------
        _rob = full.get("robustness")
        if _rob:
            st.markdown("**🔬 Self-validation — does the model hold out-of-sample?**")
            _stab = _rob["stability"]
            _badge = {"stable": "🟢 Stable", "moderate": "🟡 Moderate",
                      "fragile": "🔴 Fragile"}.get(_stab, _stab)
            rc1, rc2, rc3 = st.columns(3)
            rc1.metric(f"Trained ({_rob['train_days']}d)",
                       f"{_rob['train_pass']*100:.0f}%")
            rc2.metric(f"Tested ({_rob['test_days']}d)",
                       f"{_rob['test_pass']*100:.0f}%")
            rc3.metric("Trust score", f"{_rob['trust_score']}/100",
                       help="How well the odds learned on the first half of your "
                            "history reproduce on the second half it never saw. "
                            "Low = the headline number may be a hot streak.")
            st.write(_md(f"- **{_badge}** — {_rob['headline']}"))
            st.write(_md(f"- {_rob['detail']}"))
            st.caption(_md(_rob["label"]))

        # --- Personal danger rules -------------------------------------------
        _dr = full["danger_rules"]
        st.markdown("**🛡️ Your personal danger rules**")
        for r in _dr["rules"]:
            st.write(f"- {r}")
        st.caption(_dr["label"])

        # --- email capture (optional, before download) ----------------------
        st.divider()
        st.markdown("**Email me this report (optional)**")
        ec1, ec2 = st.columns([3, 1])
        email = ec1.text_input("Email", label_visibility="collapsed",
                               placeholder="you@example.com", key="email_input")
        if ec2.button("Send"):
            if tracking.log_lead(email, full["report_id"], "report"):
                st.success("Saved. (We'll email this report and rule-change alerts.)")
            else:
                st.error("That doesn't look like a valid email.")

        pdf_bytes = build_pdf(full)
        if st.download_button("Download PDF report", data=pdf_bytes,
                              file_name=f"{full['report_id']}.pdf",
                              mime="application/pdf"):
            analytics.log_event("pdf_downloaded")
            tracking.log_pdf_download(full["report_id"])

        st.divider()
        st.subheader("Keep going")
        cc1, cc2 = st.columns(2)
        if cc1.button("Rerun with new data — $9"):
            analytics.log_event("rerun_clicked")
            st.info("Upload a new CSV to compare before / after.")
        _bundle = "Bundle · 3 reports — " + payments.get_price_display("bundle3")
        if payments.live_ready():
            cc2.link_button(_bundle, payments.create_checkout("bundle3")["checkout_url"])
        else:
            cc2.button(_bundle, disabled=True)

        # --- Watchtower waitlist --------------------------------------------
        st.markdown("**Candor Watchtower — get alerted when a firm's rules change**")
        st.caption("Prop firms change their rules. When they do, your pass odds change. "
                   "Join the waitlist for rule-change alerts + reruns (coming soon).")
        wc1, wc2 = st.columns([3, 1])
        wl_email = wc1.text_input("Watchtower email", label_visibility="collapsed",
                                  placeholder="you@example.com", key="watch_input")
        if wc2.button("Join waitlist"):
            if tracking.log_watchtower_signup(wl_email, full["report_id"],
                                              full["ruleset_version"]):
                st.success("You're on the Watchtower waitlist.")
            else:
                st.error("That doesn't look like a valid email.")

        st.divider()
        oc1, oc2 = st.columns(2)
        oc1.markdown(f"[Submit your outcome when it ends →](./?page=outcome&report_id={full['report_id']})")
        oc2.markdown("[See the Honesty Ledger →](./?page=honesty-ledger)")

        st.caption("Your data is used only for this simulation. " + full["disclaimer"])

    st.divider()
    st.button("Start over", on_click=_reset)
