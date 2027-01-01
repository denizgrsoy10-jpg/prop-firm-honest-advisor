"""
tracking.py — credibility plumbing on top of db.get_store().

Pure helpers (make_report_id, confidence_from) stay dependency-free.
Everything else writes through the store, so it persists in Supabase when
configured and degrades to the local fallback otherwise. No fake data is ever
synthesised; reads return whatever is really there.
"""
from __future__ import annotations
import re
import uuid
from datetime import date, datetime, timedelta, timezone

import db

APP_VERSION = "candor-v1-wave2"
LEDGER_MIN_OUTCOMES = 50          # public calibration gate
LEDGER_MIN_PER_BUCKET = 10


# ----------------------------------------------------------------- pure helpers
def make_report_id() -> str:
    return f"CND-{date.today().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6]}"


def confidence_from(meta: dict) -> str:
    from insights import confidence_label
    return confidence_label(int((meta or {}).get("n_days", 0) or 0))

# The two boxes a person ticks. The text that was ticked is stored with the record.
UPLOAD_CONSENT = (
    "I understand this is a statistical simulation, not financial, investment or trading advice. "
    "My file is read on a server that may be outside my country, only to make this report.")
PAY_CONSENT = (
    "Open my report right after payment. I agree that my legal right of withdrawal ends when it "
    "opens. Candor's own 14-day money-back promise still applies. No outcome is guaranteed.")

# How long a record is kept, in days. The privacy notice says the same (test_legal.py checks).
RETENTION = {"reports": ("created_at", 730), "leads": ("created_at", 730),
             "watchtower_waitlist": ("created_at", 730), "outcomes": ("submitted_at", 730),
             "signal_scans": ("created_at", 730), "admin_events": ("created_at", 730),
             "legal_acceptances": ("created_at", 1095)}


def delete_expired() -> None:
    """Remove every record that is past its time. Runs once a day from app.py."""
    now = datetime.now(timezone.utc)
    for table, (column, days) in RETENTION.items():
        db.get_store().delete_before(table, column, (now - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ"))


def valid_email(email: str) -> bool:
    email = (email or "").strip()
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email))


# ----------------------------------------------------------------- writes
def log_report(full: dict, market_type: str, payment_status: str, is_demo: bool) -> None:
    """Prop Firm report logger (back-compat). Writes report_type='prop_firm'."""
    rows = full.get("firm_rows", [])
    worst = rows[-1] if rows else {}
    best = rows[0] if rows else {}
    db.get_store().insert("reports", {
        "report_id": full.get("report_id"),
        "created_at": db.now_iso(),
        "email": None,
        "payment_status": payment_status,
        "is_demo": bool(is_demo),
        "report_type": "prop_firm",
        "market_type": market_type,
        "selected_firm_filter": market_type,
        "best_firm": full.get("best_firm"),
        "best_pass_odds": round(float(full.get("best_pass_prob", 0)), 4),
        "worst_firm": worst.get("firm"),
        "worst_pass_odds": round(float(worst.get("pass_prob", 0)), 4),
        "killer_rule": full.get("best_killer_rule"),
        "verdict": (best.get("verdict") or "").upper(),
        "confidence": full.get("confidence"),
        "ruleset_version": full.get("ruleset_version"),
        "simulation_date": full.get("simulation_date"),
        "pdf_downloaded": False,
        "source_app_version": APP_VERSION,
    })


def log_own_account_report(rep: dict, payment_status: str, is_demo: bool) -> None:
    """Own Account report logger. Same table, report_type='own_account'."""
    ss = rep.get("survival_score") or {}
    kb = rep.get("killer_behavior") or {}
    mp = rep.get("margin_pressure") or {}
    acc = rep.get("account") or {}
    bands = rep.get("drawdown_bands") or {}
    db.get_store().insert("reports", {
        "report_id": rep.get("report_id"),
        "created_at": db.now_iso(),
        "email": None,
        "payment_status": payment_status,
        "is_demo": bool(is_demo),
        "report_type": "own_account",
        "market_type": acc.get("currency"),
        "selected_firm_filter": None,
        "best_firm": None,
        "best_pass_odds": None,
        "worst_firm": None,
        "worst_pass_odds": None,
        "killer_rule": kb.get("behavior") if kb.get("available") else None,
        "verdict": (bands.get("observed_max_dd_band") or "").upper(),
        "confidence": rep.get("confidence"),
        "ruleset_version": None,
        "simulation_date": rep.get("generated"),
        "pdf_downloaded": False,
        "source_app_version": APP_VERSION,
    })


def log_lead(email: str, report_id: str, source: str = "report", consent: bool = True) -> bool:
    if not valid_email(email):
        return False
    db.get_store().insert("leads", {
        "email": email.strip(), "created_at": db.now_iso(),
        "source": source, "report_id": report_id, "consent": bool(consent),
    })
    return True


def log_pdf_download(report_id: str) -> None:
    log_admin_event("pdf_download", report_id=report_id)


def log_watchtower_signup(email: str, report_id: str, ruleset_version: str,
                          firm_interest: str | None = None) -> bool:
    if not valid_email(email):
        return False
    db.get_store().insert("watchtower_waitlist", {
        "email": email.strip(), "report_id": report_id, "created_at": db.now_iso(),
        "firm_interest": firm_interest, "ruleset_version": ruleset_version,
        "notified": False,
    })
    return True


def log_outcome(payload: dict) -> bool:
    row = {"outcome_id": uuid.uuid4().hex, "submitted_at": db.now_iso()}
    row.update(payload)
    db.get_store().insert("outcomes", row)
    log_admin_event("outcome_submitted", report_id=payload.get("report_id"))
    return True


def log_signal_scan(payload: dict) -> None:
    row = {"scan_id": uuid.uuid4().hex, "created_at": db.now_iso()}
    row.update(payload)
    db.get_store().insert("signal_scans", row)


def log_admin_event(event_type: str, report_id=None, email=None, metadata=None) -> None:
    db.get_store().insert("admin_events", {
        "event_id": uuid.uuid4().hex, "created_at": db.now_iso(),
        "event_type": event_type, "report_id": report_id, "email": email,
        "metadata": metadata,
    })



# How many people bring a file of their own? One row per visit, part and kind: the day and these
# two words, nothing about the person or the file. The privacy notice describes exactly this.
PARTS = ("prop_firm", "own_account", "bot")


def count_file_read(session, part: str, own: bool) -> None:
    """Call after a file was read. `session` remembers it, so a visit counts once per kind."""
    event = f"file_read_{part}_{'own' if own else 'sample'}"
    if part not in PARTS or session.get(event):
        return
    session[event] = True
    try:
        db.get_store().insert("admin_events", {
            "event_id": uuid.uuid4().hex, "event_type": event,
            "created_at": date.today().strftime("%Y-%m-%dT00:00:00Z")})       # the day, no time
    except Exception:
        pass                              # counting never stands in a visitor's way


def file_reads_by_week() -> list[dict]:
    """Newest week first: {"week": Monday, "own": n, "sample": n, "prop_firm": own files there, ...}"""
    weeks: dict = {}
    for part in PARTS:
        for kind in ("own", "sample"):
            for r in db.get_store().select("admin_events", {"event_type": f"file_read_{part}_{kind}"},
                                           select="created_at", order="created_at.desc", limit=1000):
                day = date.fromisoformat(str(r["created_at"])[:10])
                w = weeks.setdefault((day - timedelta(days=day.weekday())).isoformat(),
                                     {"own": 0, "sample": 0, **dict.fromkeys(PARTS, 0)})
                w[kind] += 1
                w[part] += kind == "own"
    return [{"week": k, **weeks[k]} for k in sorted(weeks, reverse=True)]


def log_legal_acceptance(*, source: str,
                        consent_text: str,
                        report_id: str | None = None,
                        email: str | None = None,
                        gate_version: str = "2026-12-27",
                        terms_version: str = "1.0",
                        privacy_version: str = "1.0",
                        risk_disclaimer_version: str = "1.0",
                        accepted_advice_disclaimer: bool = True,
                        accepted_terms: bool = True,
                        acknowledged_privacy_notice: bool = True,
                        session_id: str | None = None,
                        user_agent_hash: str | None = None,
                        ip_hash: str | None = None) -> None:
    """Clickwrap record. Called whenever the user actively confirms a legal
    checkbox in the app (upload-time, payment-time). The landing-page gate
    is recorded separately in browser localStorage; this is the real audit
    record. Failures are swallowed so logging never blocks the user."""
    try:
        db.get_store().insert("legal_acceptances", {
            "acceptance_id": uuid.uuid4().hex,
            "created_at": db.now_iso(),
            "session_id": session_id,
            "email": email,
            "report_id": report_id,
            "gate_version": gate_version,
            "terms_version": terms_version,
            "privacy_version": privacy_version,
            "risk_disclaimer_version": risk_disclaimer_version,
            "accepted_advice_disclaimer": bool(accepted_advice_disclaimer),
            "accepted_terms": bool(accepted_terms),
            "acknowledged_privacy_notice": bool(acknowledged_privacy_notice),
            "source": source,            # 'landing' | 'upload' | 'payment'
            "consent_text": consent_text, # exact wording the user saw
            "user_agent_hash": user_agent_hash,
            "ip_hash": ip_hash,
        })
    except Exception:
        # never block the user on logging
        pass


# ----------------------------------------------------------------- reads
def ledger_public_stats() -> dict:
    s = db.get_store()
    total = s.count("outcomes")
    return {
        "total_outcomes": total,
        "min_required": LEDGER_MIN_OUTCOMES,
        "ready": total >= LEDGER_MIN_OUTCOMES,
        "backend": s.backend,
    }


def _tally(rows, key):
    out = {}
    for r in rows:
        v = r.get(key) or "—"
        out[v] = out.get(v, 0) + 1
    return dict(sorted(out.items(), key=lambda kv: kv[1], reverse=True))


def admin_stats() -> dict:
    s = db.get_store()
    reports = s.select("reports", select="*", limit=5000)
    return {
        "backend": s.backend,
        "total_reports": len(reports),
        "real_reports": sum(1 for r in reports if not r.get("is_demo")),
        "leads": s.count("leads"),
        "pdf_downloads": s.count("admin_events", {"event_type": "pdf_download"}),
        "watchtower": s.count("watchtower_waitlist"),
        "outcomes": s.count("outcomes"),
        "signal_scans": s.count("signal_scans"),
        "killer_rule_dist": _tally(reports, "killer_rule"),
        "best_firm_dist": _tally(reports, "best_firm"),
        "payment_dist": _tally(reports, "payment_status"),
        "recent": sorted(reports, key=lambda r: r.get("created_at") or "",
                         reverse=True)[:10],
    }
