# Candor RealityCheck

Upload a trade history, see how often it passes nine prop firm challenges, which rule
ends it and what the retries would cost. Statistical simulation, not advice.

- Website: candorrealitycheck.com, the `site/` folder
- App: Streamlit, `app.py`

## Run

    pip install -r requirements.txt
    PAYMENT_MODE=mock streamlit run app.py

## Test

    pip install pytest
    python3 -m pytest -q
    node test_site.js

## Where things are

| File | What it does |
|---|---|
| `load_trades.py` | Reads MT4 and MT5 reports (XLSX, HTML) and CSV files |
| `*.json` | One rule set per file, see `VERIFICATION.md` |
| `engine.py` | The simulation. Read the note at the top first |
| `simulator.py`, `what_if.py` | Results per rule set, smaller positions, less edge |
| `report_builder.py`, `pdf_export.py` | The report and its PDF |
| `home_page.py` | The last page of both reports, for somebody who does not trade, in seven languages |
| `payments.py` | Checkout and license keys at Creem, see `CREEM_SETUP.md` |
| `build_site_data.py` | Writes the website's sample numbers from the engine |
| `site/` | The website. Upload this folder to Netlify as it is |
| `site/drawdown-calculator.html`, `site/payout-calculator.html` | Two free calculators, `site/tools.js`. Nothing typed there leaves the browser |
| `site/dig.js`, `site/home.js` | The moving scene and the rest of the home page. Plain canvas, no libraries. `node test_site.js` checks the numbers and the sentences |

`PAYMENT_MODE` is `mock` until a payment provider is connected. In that mode the full
report opens without a charge and the app says so.

Fonts: Besley and National Park, SIL Open Font License (`fonts/`).
