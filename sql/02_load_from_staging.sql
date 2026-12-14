-- =====================================================================
-- 02  Load the model tables from staging
--     Six companies have prices that are not adjusted for a spin off or
--     share split. They stay in the data but are kept out of rankings and
--     the index, so a corporate action is not read as a price fall.
-- =====================================================================
INSERT INTO fact_price
SELECT symbol, date, YEAR(date), close FROM stg_prices WHERE close IS NOT NULL;

INSERT INTO dim_stock
WITH s AS (
    SELECT symbol, MIN(date) AS first_date, MAX(date) AS last_date, COUNT(*) AS trading_days,
           ARG_MIN(close, date) AS first_close, ARG_MAX(close, date) AS last_close
    FROM fact_price GROUP BY symbol
), m AS (SELECT MAX(trading_days) AS max_days FROM s)
SELECT s.symbol, first_date, last_date, trading_days, first_close, last_close,
       trading_days = max_days AS full_history,
       s.symbol IN ('DISCA', 'DISCK', 'BAX', 'EBAY', 'NI', 'BHGE') AS unadjusted_event,
       trading_days = max_days AND s.symbol NOT IN ('DISCA', 'DISCK', 'BAX', 'EBAY', 'NI', 'BHGE') AS ranked,
       last_close / first_close - 1 AS four_year_change
FROM s, m;
