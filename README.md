# Retail Sales Forecasting & Inventory Planning

**[Open the Retail Outlook demo](https://aidanvp6-droid.github.io/projects/retail-outlook/)** · [Aidan Paul’s portfolio](https://aidanvp6-droid.github.io/)

A retail buyer needs to place orders in full cases under a fixed budget. This project uses public U.S. sales data to forecast six retail sectors, then tests purchasing decisions for a fictional 18-product store.

**Python · SQLite · pandas · scikit-learn · JavaScript · discrete optimization**

![Weighted error was 2.92% for ridge, 2.96% for recent growth and 4.27% for last year.](docs/summary.svg)

## Try the demo

[Launch the interactive demo](https://aidanvp6-droid.github.io/projects/retail-outlook/) in your browser. For offline use, open [Retail-Outlook.html](Retail-Outlook.html) on GitHub, select **Download raw file**, and open the downloaded file in your browser.

Try the **Sporting goods** filter, then open **Inventory plan** and lower the spending limit to $20,000. The store now falls 481 units short of its target.

## What a buyer can take away

The model estimates $93.17 billion of November 2026 sales across the six selected U.S. retail sectors, compared with $89.40 billion a year earlier. A national signal can inform a store scenario. It needs store-level demand, price and availability information before it can justify a real purchase.

The sample store has 18 fictional SKUs. Under a $30,000 budget and a 10% buffer, the default plan spends $29,968 on 1,218 units with 265 target units still uncovered. Review the largest remaining gaps and compare alternative spending limits. If margins or customer priorities differ substantially, replace the equal-unit objective with margin-weighted shortage costs.

## Budget decision

[Try a $10,000 cut](https://aidanvp6-droid.github.io/projects/retail-outlook/#budget) · [Read the case study](https://aidanvp6-droid.github.io/cases/retail-outlook/)

With the default 10% safety buffer, a 50% markup on base unit costs and a monthly 2% carrying charge on stock above target, the scenario planner produces the following estimates.

| Case | Spend | Short of target | Short of demand | Gross margin at risk | Extra holding cost |
|---|---:|---:|---:|---:|---:|
| $30k base | $29,968 | 265 | 197 | $6,057 | $57.88 |
| $20k budget | $19,964 | 481 | 346 | $9,509 | $55.12 |
| 25% demand increase | $29,984 | 1,084 | 792 | $20,285 | $0.56 |
| 15% cost increase | $29,982.80 | 346 | 246 | $5,060.30 | $64.35 |

The model assumes lost sales for units below demand. Dollar exposure multiplies these units by retail price less current cost. Increasing cost can reduce the margin per missed sale even as the shortage worsens. The simulator keeps prices fixed and applies a common supplier cost shock, allowing exact whole-pack optimization in base dollars after scaling the ceiling down. Compare customer service, cash and margin together. The largest financial exposure guides the recommendation separately from the unit objective.

## Second model

The existing ridge pipeline stays in place. A research comparison searches eleven weights in 10-point increments between ridge and gradient boosting using validation WAPE alone. The 60/40 blend scored 3.95% on validation and 2.90% on the same historical test against 2.92% for ridge. Earlier analysis already examined this test window. The small difference needs confirmation on later months before changing models. [Inspect the comparison](https://aidanvp6-droid.github.io/projects/retail-outlook/#test) by sector, or compare the blend and forecast columns in the CSVs.

## Evidence

[Data inventory, provenance and SQL examples](docs/sources.md) · [Test predictions](results/backtest.csv) · [Scorecard](results/scorecard.csv) · [Forecast](results/outlook.csv)

| Method | Validation WAPE | Test WAPE |
| --- | ---: | ---: |
| Same month last year | 4.67% | 4.27% |
| Last year scaled by recent three-month growth | 4.61% | 2.96% |
| **Ridge regression** | **4.01%** | **2.92%** |
| Gradient boosting | 4.02% | 2.96% |

Weighted absolute percentage error (WAPE) equals the sum of absolute dollar errors divided by total actual dollars. The final 612 comparisons cover 34 target months, six sectors and three forecast horizons. These comparisons overlap and are correlated. A large sector contributes more weight than a small one.

Ridge reduced WAPE by 31.6% relative to the seasonal comparison. Against recent momentum the improvement was only 1.4% in relative terms, about 0.04 percentage points. Momentum even had lower apparel error. The practical recommendation is to retain that simple model as a continuing comparison. No significance or commercial savings are claimed.

## How it works

1. **Load and validate.** The Python pipeline checks 2,508 sector-month observations, creates a unique SQLite index and calculates trailing windows using [SQL](src/features.sql).
2. **Construct examples.** Each origin forecasts months 1, 2 and 3 directly. Inputs include year-over-year growth, rolling three-, six- and twelve-month changes, sector, forecast horizon, cross-sector momentum and seasonal shape. Growth features are clipped to ±30% and training targets to ±35%. Assess predictions against unmodified actuals.
3. **Avoid future leakage.** The validation fit sees labels through October 2021. Validation targets run January 2022 through October 2023. Select the smallest WAPE before the final test. Refit through October 2023, freeze coefficients and supply only features observable by each test origin. Test targets run January 2024 through October 2026. A test mutates all later sales to confirm earlier features are unchanged.
4. **Forecast.** Refit through October 2026. Multiply prior-year sales by one plus the predicted growth. For uncertainty, use validation percentiles 10 and 90 of actual divided by forecast at each horizon. The range covered 80.56% of individual test outcomes. Ranges summed across sectors are illustrative.
5. **Allocate inventory.** Scale each product's prior-year units by its sector's predicted growth and a user shock. Round to units, add the safety buffer, round up, then deduct on-hand and inbound stock. A multiple-choice knapsack solver considers full packs up to each target, maximizes shortage units covered, then minimizes spend. Overfilled packs add no extra objective benefit. It favors inexpensive units and assumes immediate delivery.

Historical figures are revised data from a single snapshot. The test does not recreate publication lags. Production forecasting would require point-in-time vintages and additional store data. SKU decisions are a simulation, separate from the reported sector sales accuracy.

## Rebuild locally

Use Python 3.12 in this directory. The HTML works without any installation. The commands below recreate the generated files and local database.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python src/forecast.py
python -m unittest discover -s tests -v
node tests/test_dashboard.js
```

The last command uses Node.js 22 or newer for logic checks. It compares the allocation with exhaustive search on a smaller example. The [CI workflow](.github/workflows/verify.yml) is configured for this folder as its own repository. Python generates all reports, including `results/retail.sqlite`. The source template alone requires an injected data payload.

## Optional Power BI exercise

Import `results/backtest.csv` as **backtest**, set month and origin to dates and horizon to whole number. Add the [six draft DAX measures](docs/power-bi.dax) individually. Make a matrix of sector by horizon using Model WAPE and Prior Year WAPE. For actual versus forecast lines select one horizon to avoid counting actual sales three times. Reconcile unfiltered WAPE to 2.92%. These measures are a starting point for a separate Power BI report. The included dashboard runs in HTML.

## Implementation note

This is an AI-assisted portfolio prototype. ChatGPT generated the implementation, tests and documentation under user direction. The predictive methods run locally with scikit-learn. No hosted model or commercial system is required.
