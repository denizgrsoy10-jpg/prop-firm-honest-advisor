"""
build_site_data.py
------------------
Writes the numbers shown on the website, straight from the engine, so the page can
never disagree with the product. Run after any change to a rule file or the engine:

    python3 build_site_data.py

  site/sample.js                    the invented sample history and its results
  site/candor-sample-report.pdf     the full report for that history
"""
import csv
import json
import os

import home_page
from load_trades import load_trades_csv
from pdf_export import build_pdf
from report_builder import build_full_report, build_preview
from rules_engine import apply_account_size, evaluate_phase, load_firms, verified
from simulator import simulate_firm
from what_if import EDGE_PRESETS, fade_edge

SIZE = 100000
STORY = 95          # the purchase day the page tells: over with money still made, and the day before passes
CODE = {None: "P", "trailing_drawdown": "T", "max_drawdown": "M", "daily_loss_limit": "D",
        "target_not_reached": "O", "consistency_rule": "O", "min_profitable_days": "O",
        "min_trading_days": "O"}


def walk(days, firm):
    """The sample's real days, in their real order, bought on the first of `days`.
    Returns (letter, trading days used). '-' means the history ends undecided."""
    from engine import phase_days
    at = 0
    for i in range(len(firm["phases"])):
        window = days[at:at + phase_days(firm)]
        r = evaluate_phase(window, firm, i)
        at += r.days_used
        if not r.passed:
            limited = bool(firm.get("time_limit_calendar_days"))
            if CODE[r.breach_reason] == "O" and not (limited and len(window) == phase_days(firm)):
                return "-", at
            return CODE[r.breach_reason], at
    return "P", at


def weaker(days, firm, keep):
    """How the attempts end when only `keep` of the average day is left. The report works it out the same way."""
    r = simulate_firm(fade_edge(days, keep), firm, iters=4000, seed=7, with_range=False)
    return {"p": round(r.pass_prob * 100), "o": {k: round(float(v), 3) for k, v in r.outcomes.items()}}


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "demo_trades.csv"), "rb") as fh:
        days, meta = load_trades_csv(fh.read())
    firms = [f for f in (apply_account_size(f, SIZE) for f in verified(load_firms())) if f]
    preview = build_preview(days, firms, meta)
    full = build_full_report(preview, days, report_id="CND-SAMPLE")

    starts = range(len(days) - 28)            # leave every start a full window
    order = [r.firm for r in preview["_results"]]
    matrix = ["".join(walk(days[s:], f)[0] for f in order) for s in starts]
    apex = next(f for f in order if f["id"] == "apex_eod_50k")
    scene = [walk(days[s:], apex) for s in starts]

    rows = []
    for r, x in zip(preview["_results"], full["firm_rows"]):
        rows.append({"name": x["public_label"], "o": {k: round(v, 3) for k, v in x["outcomes"].items()},
                     "p": round(x["pass_prob"] * 100), "range": x["range"], "fee": x["fee_text"],
                     "burn": x["fee_burn_msg"], "checked": r.firm["last_verified_date"],
                     "fade": [weaker(days, r.firm, keep) for keep in EDGE_PRESETS[1:]]})
    with open(os.path.join(here, "demo_trades.csv"), encoding="utf-8") as fh:
        ledger = [r for r in csv.DictReader(fh) if r["Type"] in ("buy", "sell")]
    names = sorted({r["Symbol"] for r in ledger})
    result = [round(float(r["Profit"]) + float(r["Commission"]) + float(r["Swap"])) for r in ledger]

    out = {"trades": meta["n_trades"], "symbols": names,
           "book": "".join(str(names.index(r["Symbol"])) for r in ledger), "results": result, "days": [round(x) for x in days], "rows": rows,
           "starts": matrix, "scene": "".join(c for c, _ in scene),
           "rules": {"size": SIZE, "target": round(SIZE * apex["phases"][0]["target_pct"] / 100),
                     "room": round(SIZE * apex["max_drawdown_pct"] / 100), "days": 21}, "story": STORY,
           "edge": [{"k": e["edge_pct"], "p": round(e["pass_prob"] * 100)}
                    for e in full["edge_fade"]["rows"]],
           "checked": full["ruleset_version"].replace("RULESET-", "")}
    with open(os.path.join(here, "site", "sample.js"), "w", encoding="utf-8") as fh:
        fh.write("/* Written by build_site_data.py. The trades are invented. */\nwindow.SAMPLE="
                 + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n")
    with open(os.path.join(here, "site", "candor-sample-report.pdf"), "wb") as fh:
        fh.write(build_pdf(full, public=True, home=home_page.challenge(
            full, full["firm_rows"][0]["firm"], "en", public=True)))
    n = len(scene)
    print({c: sum(1 for k, _ in scene if k == c) for c in "PTO-"}, "of", n)
    for f, i in zip(order, range(9)):
        col = [m[i] for m in matrix]
        print(f["firm_name"], {c: col.count(c) for c in "PTMDO-"})
    print(scene[:12], out["edge"])


if __name__ == "__main__":
    main()
