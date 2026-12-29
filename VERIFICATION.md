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

A fee the firm charges once, only for the attempt that passes, is `pass_fee`. The report adds it once,
never per attempt. If the firm charges one but does not publish the amount, the file says
`pass_fee_unknown: true` and the report says so in words. Never put a guess in `pass_fee`.

- Topstep: $149 on the standard path, the same for 50K, 100K and 150K
  ([pricing page](https://help.topstep.com/en/articles/14289835-topstep-pricing-and-payment-questions), read 29 Dec 2026).
  The path without this fee costs more per month ($95 on a 50K) and is not modelled.
- Apex: charged once per account, amount not stated
  ([activation page](https://apextraderfunding.com/help-center/billing/pa-activation-process-deadline-explained/), read 29 Dec 2026).
  Some offers come without it.

## Payout rules (the `payout` part of each file)

Read on 27 December 2026. One payout option per firm: the standard one a trader gets without add-ons.

| Rule set | What is simulated for the first payout | Open question |
|---|---|---|
| FTMO 2-Step | 14 days after the first trade, any profit, 80% | |
| FTMO 1-Step | 14 days, best day at most half of total profit, 90% | The older rule (orders before 12 Oct 2026) counted winning days only |
| FundedNext Stellar 2-Step | 21 days, 80% | The 3-day and on-demand options are not modelled |
| The5ers New High Stakes | 14 days, minimum profit and cap by size, 80% | Read for 50K and 100K only. Other sizes get no answer. The cap is taken before the split |
| Eightcap Two Phase | 14 days, 5 trading days, one day fills at most half of the request, 80%, at least $100 | The rules do not say outright that the rest of a big day is only left out; their home page says so for another product |
| FundingPips 2 Step Standard | 14 days, at least 1% profit, 80% | Weekly (60%) and on-demand (100%) are not modelled |
| E8 One, 6% drawdown | Profit from 2% of the account, best day at most 40%, 80% | The split is from the product page, not the payout article |
| Topstep Express Funded, Standard | 5 days of $150 or more, half the balance up to a cap by size, 90% | |
| Apex end-of-day | 5 days above a minimum by size, best day under half, safety net stays in, cap by size, 100% | |

A size missing from `by_size` gives no answer. Never fill it in with a typical value.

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
