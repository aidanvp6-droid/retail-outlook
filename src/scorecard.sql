CREATE VIEW scorecard AS
SELECT sector, horizon, COUNT(*) AS trials,
       SUM(ABS(forecast-actual))/SUM(actual) AS wape,
       SUM(ABS(seasonal-actual))*1.0/SUM(actual) AS seasonal_wape,
       SUM(forecast-actual)/SUM(actual) AS bias,
       AVG(actual BETWEEN lower AND upper) AS coverage
FROM backtest GROUP BY sector, horizon;
