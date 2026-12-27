# Rule sets

Only rule sets with `verification_status: "verified"` are scored. Everything else is
loaded but never shown (`rules_engine.verified`).

`last_verified_date` is the day the rule file was compared with **the firm's own
pages**. The stamp on a report is the oldest of those dates, so one stale rule set
cannot hide behind eight fresh ones. The website never says a person checked them.

## Last comparison: 27 December 2026

| Rule set | Source | Not confirmed there |
|---|---|---|
| FTMO 2-Step | ftmo.com/en/trading-objectives | Swing accounts with a 3% daily loss are not modelled |
| FTMO 1-Step | ftmo.com/en/trading-objectives | Fee for 200K |
| FundedNext Stellar 2-Step | help.fundednext.com | |
| The5ers New High Stakes | the5ers.com | Fees for 25K and larger |
| Eightcap Two Phase | Rules and Conditions, 22 Oct 2026 | |
| FundingPips 2 Step Standard | fundingpips.com | Fees other than 50K |
| E8 One, 6% drawdown | e8markets.com, help.e8markets.com | |
| Topstep Trading Combine | help.topstep.com | |
| Apex end-of-day evaluation | apextraderfunding.com | Fees change with every offer |

Fees that could not be confirmed carry `fee_estimated: true` and are shown with "(est.)".

## What changed on that day

- Apex: drawdown is 2,000 on a 50K account, not 2,500. The daily limit pauses the day and does not fail the evaluation. 30 calendar days.
- Topstep: the floor follows the end-of-day balance and locks at the start. Best day 55%, and going over raises the target instead of failing.
- The5ers New: first target is 10%, not 8%.
- Eightcap: targets are 9% and 5%. One day counts for at most half the target.
- FundedNext: at least 5 trading days per phase.
- E8 One: the option preselected at checkout is 6% drawdown with a 9% target.
- FTMO 1-Step: the best-day rule extends the challenge, it does not end it.

## After changing a rule file

    python3 -m pytest -q
    python3 build_site_data.py     # the numbers and the sample PDF on the website
    node test_site.js

## Known limits, shown to the user

- Only daily closed results are known. Lows inside the day are not, so real odds are likely lower.
- News, weekend and banned-strategy rules are not simulated.
- Where a firm sets no time limit, a phase stops after 250 trading days.
