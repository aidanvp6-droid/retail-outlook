# Data sources and assumptions

The U.S. Census Bureau [Monthly Retail Trade Survey](https://www.census.gov/retail/index.html) provides the observations, accessed through Federal Reserve Bank of St. Louis FRED table data on December 22, 2026. This project includes a fixed historical extract. The figures may be revised later.

| Short name | Census series | Source table |
| --- | --- | --- |
| Apparel | Retail Sales: Clothing Stores | [MRTSSM4481USN](https://fred.stlouisfed.org/data/MRTSSM4481USN) |
| Footwear | Retail Sales: Shoe Stores | [MRTSSM4482USN](https://fred.stlouisfed.org/data/MRTSSM4482USN) |
| Sporting goods | Retail Sales: Sporting Goods Stores | [MRTSSM45111USN](https://fred.stlouisfed.org/data/MRTSSM45111USN) |
| Electronics | Retail Sales: Electronics and Appliance Stores | [MRTSSM443USN](https://fred.stlouisfed.org/data/MRTSSM443USN) |
| Home improvement | Retail Sales: Building Materials and Garden Equipment and Supplies Dealers | [MRTSSM444USN](https://fred.stlouisfed.org/data/MRTSSM444USN) |
| Furniture | Retail Sales: Furniture and Home Furnishings Stores | [MRTSSM442USN](https://fred.stlouisfed.org/data/MRTSSM442USN) |

## Data contract

* Each series has 418 consecutive monthly rows, January 1992 through October 2026. Each month uses the first day as a label.
* `sales_millions` is nominal U.S. sales in millions of dollars before seasonal adjustment. A month is a reporting period. It does not indicate the publication date.
* These six selected store categories do not represent all U.S. retail. Figures describe establishments, so a clothing store can sell shoes. The industry classification determines the sector.
* `data/census.csv` is the only training source. The November 2026 to January 2027 estimates are issued from the October observation, also for months that have already begun at release time. This is a historical simulation.
* `data/inventory.csv` is a separate illustrative 18-product inventory ledger. All SKU names, quantities, unit costs, pack sizes, inbound units and order decisions are fictional. No employer data is used.
* `prior_units` denotes simulated November 2025 units. On-hand and inbound counts are assumed available to cover November 2026 demand. Unit cost is in whole USD. The model equates the sector's dollar growth with each item's unit growth as an explicit simplification.

## Reproduce and inspect

Run the Python pipeline to create the local SQLite database before querying it. The source CSV is preserved without a network dependency. Its SHA-256 checksum is `b5b28ef77070c56aa33e54f26a1a0be11a373c85f1ba819585f8ec69df185755`. Verify the row count, calendar and uniqueness before building. Updating the snapshot requires rolling the dates in the pipeline, tests and interface together.

```sql
SELECT sector, COUNT(*) AS observations, MIN(month), MAX(month)
FROM sales GROUP BY sector;
SELECT sector, horizon, ROUND(wape*100, 2) AS model_error_pct,
       ROUND(seasonal_wape*100, 2) AS benchmark_error_pct
FROM scorecard ORDER BY horizon, model_error_pct DESC;
```
