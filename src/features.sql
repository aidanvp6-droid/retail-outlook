-- One record per observable month and sector. Only backward-looking windows.
CREATE VIEW features AS
WITH history AS (
  SELECT series, sector, month AS origin, sales_millions AS current_sales,
         lag(sales_millions,12) OVER w AS last_year,
         lag(sales_millions,24) OVER w AS two_years,
         lag(sales_millions,11) OVER w AS base1,
         lag(sales_millions,10) OVER w AS base2,
         lag(sales_millions,9) OVER w AS base3,
         sum(sales_millions) OVER (w ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS sales3,
         sum(sales_millions) OVER (w ROWS BETWEEN 5 PRECEDING AND CURRENT ROW) AS sales6,
         sum(sales_millions) OVER (w ROWS BETWEEN 11 PRECEDING AND CURRENT ROW) AS sales12
  FROM sales WINDOW w AS (PARTITION BY series ORDER BY month)
), changes AS (
  SELECT *,
         current_sales*1.0/last_year-1 AS yoy,
         last_year*1.0/two_years-1 AS old_yoy,
         sales3*1.0/lag(sales3,12) OVER w-1 AS growth3,
         sales6*1.0/lag(sales6,12) OVER w-1 AS growth6,
         sales12*1.0/lag(sales12,12) OVER w-1 AS growth12
  FROM history WINDOW w AS (PARTITION BY series ORDER BY origin)
)
SELECT * FROM changes WHERE two_years IS NOT NULL;
