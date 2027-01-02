"""
pdf_export.py
-------------
Turns a finished report into a PDF (reportlab). Presentation only: every number
comes from report_builder / own_account.

build_pdf(report, public=True) writes the sample report for the website, with a
description of each rule set in place of the firm's name.
"""

from __future__ import annotations
import io
import os
from xml.sax.saxutils import escape

from reportlab.graphics.shapes import Drawing, Rect, Line
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (CondPageBreak, Flowable, KeepTogether, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

import home_page
from report_builder import NEWS_TEXT

HERE = os.path.dirname(os.path.abspath(__file__))
MARK = os.path.join(HERE, "assets", "candor-mark.png")

INK = colors.HexColor("#11182C")
MUTED = colors.HexColor("#4B5669")
GREEN = colors.HexColor("#00774C")
LINE = colors.HexColor("#B9CCD8")

# What ended the simulated attempts. Same colours as the website.
OUTCOMES = [
    ("passed", "Passed", colors.HexColor("#00774C")),
    ("trailing_drawdown", "Trailing floor", colors.HexColor("#FE8921")),
    ("max_drawdown", "Maximum drawdown", colors.HexColor("#0C54AC")),
    ("daily_loss_limit", "Daily loss limit", colors.HexColor("#C21821")),
    ("target_not_reached", "Ran out of days", colors.HexColor("#7E8AA3")),
    ("other", "Other rule", colors.HexColor("#4B5669")),
]
VERDICT = {"go": "Strong fit", "wait": "Borderline", "skip": "High mismatch",
           "untested": "Cannot tell yet"}
W = 174 * mm


def _fonts() -> tuple[str, str, str]:
    try:
        for name, f in (("Sign", "Overpass-ExtraBold.ttf"),
                        ("Road", "Overpass-Regular.ttf"),
                        ("Road-Bold", "Overpass-Bold.ttf")):
            if name not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont(name, os.path.join(HERE, "fonts", f)))
        pdfmetrics.registerFontFamily("Road", normal="Road", bold="Road-Bold",
                                      italic="Road", boldItalic="Road-Bold")
        return "Sign", "Road", "Road-Bold"
    except Exception:
        return "Helvetica-Bold", "Helvetica", "Helvetica-Bold"


def plate(c, x, y, w, h, fill, line, r=8):
    """A road sign: one flat plate with its line inside the edge."""
    c.setFillColor(fill)
    c.roundRect(x, y, w, h, r, stroke=0, fill=1)
    c.setStrokeColor(line)
    c.setLineWidth(1.8)
    c.roundRect(x + 4, y + 4, w - 8, h - 8, max(2, r - 3.5), stroke=1, fill=0)


class _Masthead(Flowable):
    """The sign at the top of a report."""

    def __init__(self, title, font):
        super().__init__()
        self.title, self.font = title, font

    def wrap(self, width, height):
        self.width, self.height = W, 27 * mm
        return width, self.height + 7 * mm

    def draw(self):
        c, h, x = self.canv, self.height, 9 * mm
        c.translate(0, 7 * mm)
        plate(c, 0, 0, self.width, h, GREEN, colors.white, 11)
        if os.path.exists(MARK):
            c.drawImage(MARK, x, 4 * mm, 18.1 * mm, 19 * mm, mask="auto")
            x += 24 * mm
        c.setFillColor(colors.white)
        c.setFont(self.font, 25)
        c.drawString(x, h / 2 - 8.5, self.title)


class _Doc:
    """A small writer so the report reads top to bottom like a document."""

    def __init__(self, title: str, footer: str):
        self.head, self.text, self.bold = _fonts()
        self.buf = io.BytesIO()
        self.footer = footer
        self.doc = SimpleDocTemplate(
            self.buf, pagesize=A4, title=title, author="Candor RealityCheck",
            leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=18 * mm)
        S = lambda **k: ParagraphStyle(name=str(len(k)) + str(k.get("fontSize")), **k)
        self.s_h = S(fontName=self.head, fontSize=14.5, leading=17.5, textColor=INK, spaceBefore=15, spaceAfter=4)
        self.s_p = S(fontName=self.text, fontSize=10, leading=14.5, textColor=INK, spaceAfter=4)
        self.s_note = S(fontName=self.text, fontSize=8.5, leading=12, textColor=MUTED, spaceAfter=4)
        self.s_cell = S(fontName=self.text, fontSize=9, leading=12, textColor=INK)
        self.s_cellb = S(fontName=self.bold, fontSize=9, leading=12, textColor=INK)
        self.el = []

    def title(self, t):
        self.el.append(_Masthead(t, self.head))

    def h(self, t, room=42):
        self.el.append(CondPageBreak(room * mm))    # never a heading alone at the foot of a page
        self.el.append(Paragraph(t, self.s_h))

    def p(self, t):
        if t:
            self.el.append(Paragraph(t, self.s_p))

    def note(self, t):
        if t:
            self.el.append(Paragraph(t, self.s_note))

    def bullets(self, items):
        for x in items or []:
            self.el.append(Paragraph(f"•&nbsp; {x}", self.s_p))

    def table(self, rows, widths, head=True):
        data = [[Paragraph(str(c), self.s_cellb if (head and i == 0) else self.s_cell)
                 if isinstance(c, (str, int, float)) else c for c in r]
                for i, r in enumerate(rows)]
        t = Table(data, colWidths=widths, repeatRows=1 if head else 0, hAlign="LEFT")
        st = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
              ("LINEBELOW", (0, 0), (-1, -1), 0.5, LINE),
              ("LEFTPADDING", (0, 0), (0, -1), 0),
              ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]
        if head:
            st.append(("LINEBELOW", (0, 0), (-1, 0), 1.2, INK))
        t.setStyle(TableStyle(st))
        self.el += [t, Spacer(1, 4)]

    def facts(self, rows):
        """The box at the top: what matters, in one look."""
        data = [[Paragraph(a, self.s_note), Paragraph(b, self.s_cellb)] for a, b in rows]
        t = Table(data, colWidths=[52 * mm, W - 52 * mm], hAlign="LEFT")
        t.setStyle(TableStyle([
            ("BOX", (0, 0), (-1, -1), 1.8, INK), ("ROUNDEDCORNERS", [7, 7, 7, 7]),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (0, -1), 12),
            ("TOPPADDING", (0, 0), (-1, -1), 4.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5)]))
        self.el += [Spacer(1, 4), t, Spacer(1, 6)]

    def build(self) -> bytes:
        def page(c, d):
            c.saveState()
            c.setFont(self.text, 8)
            c.setFillColor(MUTED)
            c.drawString(18 * mm, 10 * mm, self.footer)
            c.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {d.page}")
            c.restoreState()
        self.doc.build(self.el, onFirstPage=page, onLaterPages=page)
        return self.buf.getvalue()


def _core(outcomes: dict, width=62 * mm, height=9) -> Drawing:
    """One rule set as a bar: how the simulated attempts ended."""
    d = Drawing(width, height)
    known = {k for k, _, _ in OUTCOMES}
    other = sum(v for k, v in outcomes.items() if k not in known)
    x = 0.0
    for key, _, col in OUTCOMES:
        share = float(other if key == "other" else outcomes.get(key, 0.0))
        w = share * width
        if w > 0.2:
            d.add(Rect(x, 0, w, height, fillColor=col, strokeColor=None))
            x += w
    d.add(Line(0, 0, width, 0, strokeColor=INK, strokeWidth=0.4))
    return d


def _money(x):
    return f"${x:,.0f}"


def _pc(x):
    return f"{x * 100:.0f}%"


DISCLAIMER_LIMITS = (
    "Candor knows each day's closed profit or loss and nothing about what happened inside the "
    "day. A day that dipped below a limit and recovered looks fine here. Real odds are therefore "
    "likely to be lower than the ones shown.")


BEST_DAY_TWICE = (
    "This part is about the whole target. At a first payout the profit is still small, so the same "
    "single day weighs more. That is why the rule holds back more accounts under \"After you pass\".")


def build_pdf(full_report: dict, public: bool = False, home: dict | None = None) -> bytes:
    """`home` is a page from home_page.challenge(): the last sheet, for somebody who does not trade."""
    r = full_report
    rows = r["firm_rows"]
    name = (lambda x: escape(x.get("public_label") or x["firm"])) if public \
        else (lambda x: escape(x["firm"]))
    by_firm = {x["firm"]: name(x) for x in rows}

    def anon(text):
        """Swap firm names for descriptions in ready-made sentences."""
        t = escape(str(text or ""))
        if public:
            for x in sorted(rows, key=lambda x: -len(x["firm"])):
                t = t.replace(escape(x["firm"]), name(x))
            for x in rows:
                t = t.replace(escape(x["firm"].split(" — ")[0]), "this firm")
            t = t[:1].upper() + t[1:]
        return t

    doc = _Doc("Prop Firm RealityCheck report",
               f"Candor RealityCheck   {r.get('report_id', '')}   candorrealitycheck.com")
    doc.title("Prop Firm RealityCheck")
    data = r["data"]
    doc.p(f"{data.get('n_trades')} trades over {data.get('n_days')} trading days. "
          f"Report {escape(str(r.get('report_id', '-')))}, made on {r['generated']}. "
          f"Rules last checked {str(r.get('ruleset_version', '')).replace('RULESET-', '')}.")
    if public:
        doc.note("This is a sample. The trades are invented, and rule sets are described instead "
                 "of named. In your own report they carry the firm's name.")

    best = rows[0]
    doc.facts([
        ("Closest fit", f"{name(best)}: {best['range']} ({VERDICT[best['verdict']].lower()})"),
        ("Rule that ends most attempts", escape(best["killer_rule"])),
        ("Data confidence", escape(str(r.get("confidence", "-")))),
    ])

    doc.h("How each challenge ended")
    doc.p("Every row is the same trading history, simulated thousands of times against one rule "
          "set. The bar shows how those attempts ended.")
    legend = [(lab, col) for key, lab, col in OUTCOMES
              if any((x["outcomes"].get(key) or 0) > 0.004 for x in rows)]
    doc.note(" &nbsp; ".join(f'<font color="#{c.hexval()[2:]}">&#9632;</font> {l}' for l, c in legend))
    t = [["Rule set", "Attempts ended by", "Passed", "Range", "Fee"]]
    for x in rows:
        t.append([name(x), _core(x["outcomes"], 52 * mm), _pc(x["pass_prob"]), x["range"],
                  escape(x["fee_text"])])
    doc.table(t, [57 * mm, 56 * mm, 16 * mm, 24 * mm, 21 * mm])
    if r.get("pace_note"):
        doc.p(escape(r["pace_note"]))
    news = [name(x) for x in rows if x.get("news_limited")]
    if news:
        doc.p(f"<b>These limit trading around major news:</b> {'; '.join(news)}. {NEWS_TEXT}")
    rg = r.get("range") or {}
    doc.note(f"Range: the middle 80% of results when your {rg.get('n_days')} trading days are redrawn "
             f"many times. It is wide because this is what {rg.get('n_days')} days can tell. About "
             f"{rg.get('days_to_halve')} more trading days would roughly halve it. {DISCLAIMER_LIMITS}")

    rs = r.get("reality_summary") or {}
    sw = rs.get("stability_warning")
    if sw:
        doc.h(escape(sw["headline"]))
        doc.p(escape(sw["body"]))

    au = r["autopsy"]
    doc.h(f"The rule that ends most attempts: {escape(au['rule']).lower()}")
    doc.p(escape(au["mechanism"]))
    if au["path"]:
        doc.p("How it usually goes:")
        doc.bullets([escape(x) for x in au["path"]])
    if au["reduce"]:
        doc.p("What it depends on:")
        doc.bullets([escape(x) for x in au["reduce"]])

    lev = r.get("leverage_map")
    if lev:
        doc.h("Across the rule sets")
        doc.p(anon(lev["headline"]))
        doc.p(anon(lev["detail"]) if not public else
              escape(lev["detail"]).split(" At ")[0] if lev.get("contradiction") else escape(lev["detail"]))

    doc.h("What the retries cost")
    doc.p("If you keep buying the same challenge until you pass once, this is what the fees add up "
          "to on average.")
    doc.table([["Rule set", "Attempts and fees"]]
              + [[name(x), escape(x["fee_burn_msg"])] for x in rows], [70 * mm, 104 * mm])

    pay = r.get("payout") or {}
    if pay:
        doc.h("After you pass: does it pay you?", room=110)
        doc.p(anon(pay["headline"]))
    if pay.get("rows"):
        doc.table([["Rule set", "Pass", "Then reach a payout", "Lose it first", "Both, of 100",
                    "Typical first payout"]]
                  + [[by_firm.get(x["firm"], "Rule set"), _pc(x["pass_prob"]),
                      f"{_pc(x['paid'])} ({x['range']})", _pc(x["lost"]), f"{x['both'] * 100:.0f}",
                      f"{_money(x['amount'])}, day {x['day']}" if x["amount"] else "none"]
                     for x in pay["rows"]],
                  [54 * mm, 14 * mm, 35 * mm, 21 * mm, 18 * mm, 32 * mm])
        held = [x for x in pay["rows"] if x["held"] >= 0.05]
        if held:
            doc.p("When one good day holds your money back:")
            doc.bullets([f"{by_firm.get(x['firm'], 'Rule set')}: no day may be more than "
                         f"{x['best_day_pct']:.0f}% of the profit. In {_pc(x['held'])} of accounts "
                         "that delayed the first request." for x in held])
        if not public:
            doc.p("The payout rules we used:")
            doc.bullets([f"{by_firm.get(x['firm'], '')}: {escape(x['rule'])} Read {x['read_on']}."
                         for x in pay["rows"]])
    for x in pay.get("missing", []):
        doc.p(f"{by_firm.get(x, 'Rule set')}: we have not read the payout rules for this account "
              "size yet.")
    if pay:
        doc.note(f"Range: the same 80% range as above. Funded accounts are followed for {pay['days']} "
                 "trading days with your own days and the same loss limits, asking for money on the "
                 "first day the rules allow. News and strategy bans, and a firm refusing a payout, "
                 "are not simulated.")

    wi = r["what_if"]
    doc.h("If every position were smaller")
    doc.p(f"For the closest fit, {name(best)}.")
    doc.table([["Position size", "Passed", "Rule that ends most attempts"]]
              + [[f"{x['risk_pct']}%", _pc(x["pass_prob"]), escape(x["killer_rule_label"])]
                 for x in wi["rows"]], [40 * mm, 30 * mm, 104 * mm])
    doc.note(escape(wi["label"]))
    ef = r.get("edge_fade")
    if ef:
        doc.h("If your average day got worse")
        doc.table([["Share of your average day kept", "Passed", "Rule that ends most attempts"]]
                  + [[f"{x['edge_pct']}%", _pc(x["pass_prob"]), escape(x["killer_rule_label"])]
                     for x in ef["rows"]], [56 * mm, 26 * mm, 92 * mm])
        doc.note(escape(ef["label"]))

    rob = r.get("robustness")
    if rob:
        doc.h("Does the answer hold on data it has not seen?")
        doc.table([["First half of your history", "Second half", "Trust score"],
                   [f"{_pc(rob['train_pass'])} passed ({rob['train_days']} days)",
                    f"{_pc(rob['test_pass'])} passed ({rob['test_days']} days)",
                    f"{rob['trust_score']} of 100"]], [62 * mm, 62 * mm, 50 * mm])
        doc.p(escape(rob["detail"]))

    dna = r.get("risk_dna") or {}
    doc.h("How you lose")
    if dna.get("available"):
        m = dna["metrics"]
        doc.p(f"<b>{escape(dna['most_dangerous_behavior'])}.</b> {escape(dna['behavior_note'])}")
        doc.table([["Longest losing streak", "Best day's share of gains", "Risk over time"],
                   [f"{m['longest_loss_streak']} days", _pc(m["profit_concentration"]),
                    m["drift_label"].lower() + " drift"]], [58 * mm] * 3)
    else:
        doc.p(escape(dna.get("note", "")))

    seq = r.get("sequence_risk") or {}
    if seq.get("label"):
        doc.h("Does the order of your days matter?")
        doc.p(f"The same days in a random order pass {_pc(seq['pass_rate_shuffled'])} of the time. "
              + escape(seq["label"]))

    ri = r.get("rule_interaction") or {}
    if ri.get("compound_label"):
        doc.h("Rules that work together")
        doc.p(escape(ri["compound_label"]))
        doc.bullets([escape(x) for x in ri.get("trap_labels") or []])

    con = r.get("consistency_risk")
    if con and con.get("applies"):
        doc.h("Best-day rule")
        doc.p(anon(con["headline"]))
        doc.p(escape(con["detail"]))
        if any(x["held"] >= 0.05 for x in (r.get("payout") or {}).get("rows", [])):
            doc.p(BEST_DAY_TWICE)

    reg = r.get("regime") or {}
    sh = reg.get("regime_shift") or {}
    if sh:
        doc.h("Has your trading changed?")
        doc.table([["", "Average day", "Winning days"]]
                  + [[lab, f"{'+' if sh[k]['mean_pnl'] >= 0 else '-'}{_money(abs(sh[k]['mean_pnl']))}",
                      _pc(sh[k]["win_rate"])]
                     for k, lab in (("early", "First third"), ("middle", "Middle third"),
                                    ("recent", "Last third"))], [58 * mm] * 3)
        doc.p(escape(sh.get("edge_label", "")))

    dr = r.get("danger_rules") or {}
    if dr.get("rules"):
        doc.h("Worth remembering")
        doc.bullets([escape(x) for x in dr["rules"]])

    if not public:
        doc.h("Changed your mind?")
        doc.p("Write to support@candorrealitycheck.com within 14 days of buying, with the report ID "
              "above. You get your money back and do not have to give a reason.")

    doc.h("Tell us how it ended")
    doc.p(f"When your challenge is over, submit the real result with report ID "
          f"<b>{escape(str(r.get('report_id', '-')))}</b>. Once enough results are in, we publish how "
          f"close our numbers were.")

    doc.h("What this report is not")
    doc.note(escape(r["disclaimer"]))
    doc.note("We do not tell you what to buy, sell, trade, enter, avoid, or attempt. " + DISCLAIMER_LIMITS)
    if home:
        home_page.add(doc.el, home, (doc.head, doc.text, doc.bold))
    return doc.build()


def build_own_account_pdf(rep: dict, home: dict | None = None) -> bytes:
    doc = _Doc("Own Account RealityCheck report",
               f"Candor RealityCheck   {rep.get('report_id', '')}   candorrealitycheck.com")
    score = rep.get("survival_score") or {}
    bands = rep.get("drawdown_bands") or {}
    kb = rep.get("killer_behavior") or {}
    acc = rep.get("account") or {}
    audit = rep.get("data_audit") or {}
    v = score.get("score")

    doc.title("Own Account RealityCheck")
    doc.p(f"{audit.get('n_trades', '-')} trades over {audit.get('n_days', '-')} trading days. "
          f"Report {escape(str(rep.get('report_id', '')))}, made on {rep.get('generated', '')}.")
    doc.facts([
        ("Account survival score", "-" if v is None else f"{v} of 100"),
        ("Observed drawdown", escape(str(bands.get("observed_max_dd_band", "-")))),
        ("Most dangerous behavior", escape(str(kb.get("behavior", "-"))) if kb.get("available") else "-"),
        ("Data confidence", escape(str(score.get("confidence", rep.get("confidence", "Limited"))))),
    ])
    doc.note("Below 40: the history shows heavy pressure on the account. 40 to 65: borderline. Above "
             "65: it held up better. The score describes the uploaded history only.")

    doc.h("Your account")
    doc.p(f"Starting balance {escape(acc.get('currency', 'USD'))} {acc.get('starting_balance', 0):,.0f}, "
          f"leverage {acc.get('leverage', 0):g}, broker stop-out {acc.get('stop_out_pct') or 50}%.")
    doc.note(escape(audit.get("confidence_why", "")))

    doc.h("Drawdown levels")
    doc.table([["Level", "Sensitivity", "Reached in your history"]]
              + [[f"{x['threshold_pct']}%", escape(x["band"]), "Yes" if x["breached_in_history"] else "No"]
                 for x in bands.get("rows", [])], [40 * mm, 60 * mm, 74 * mm])
    doc.note("Bands are coarse on purpose, so they do not pretend to be more exact than the data.")

    doc.h("How you lose")
    if kb.get("available"):
        m = kb.get("metrics", {})
        doc.p(f"<b>{escape(kb.get('behavior', ''))}.</b> {escape(kb.get('note', ''))}")
        doc.p(f"Longest losing streak {m.get('longest_loss_streak', '-')} days. Profit concentration "
              f"{str(m.get('concentration_label', '-')).lower()}. Risk drift "
              f"{str(m.get('drift_label', '-')).lower()}.")
    else:
        doc.p(escape(kb.get("note", "Not enough data for this section.")))

    mp = rep.get("margin_pressure") or {}
    doc.h("Margin pressure")
    if mp.get("available"):
        doc.p(f"The lowest point in this history was {mp.get('observed_floor_pct')}% of the starting "
              f"balance. Pressure: <b>{escape(str(mp.get('margin_pressure_band')))}</b>. Room above the "
              f"{mp.get('stop_out_pct')}% stop-out: <b>{escape(str(mp.get('stopout_headroom_band')))}</b>.")
    else:
        doc.p(escape(mp.get("note", "")))

    wif = rep.get("what_if") or {}
    doc.h("If every position were smaller")
    doc.table([["Position size", "Observed drawdown"]]
              + [[f"{x['risk_pct']}%", escape(x["observed_dd_band"])] for x in wif.get("rows", [])],
              [50 * mm, 60 * mm])
    doc.note(escape(wif.get("label", "")))

    chk = rep.get("checklist") or {}
    doc.h("Worth remembering")
    doc.bullets([escape(x) for x in chk.get("items", [])])

    doc.h("What this report is not")
    doc.note(escape(rep.get("disclaimer", "")))
    doc.note("We do not tell you what to buy, sell, trade, enter, avoid, or attempt. We show statistical "
             "estimates and risk patterns based on the data you uploaded.")
    if home:
        home_page.add(doc.el, home, (doc.head, doc.text, doc.bold))
    return doc.build()
