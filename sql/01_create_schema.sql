-- =====================================================================
-- 01  Schema for the S&P 500 Stock Prices model (DuckDB)
--     stg_prices    one row per symbol and trading day, as delivered
--     dim_stock     one row per company, with its history checks
--     fact_price    cleaned daily closing prices
-- =====================================================================
CREATE OR REPLACE TABLE stg_prices (
    symbol VARCHAR, date DATE, open DOUBLE, high DOUBLE, low DOUBLE, close DOUBLE, volume BIGINT
);

CREATE OR REPLACE TABLE dim_stock (
    symbol            VARCHAR PRIMARY KEY,
    first_date        DATE,
    last_date         DATE,
    trading_days      INTEGER,
    first_close       DOUBLE,
    last_close        DOUBLE,
    full_history      BOOLEAN,
    unadjusted_event  BOOLEAN,
    ranked            BOOLEAN,
    four_year_change  DOUBLE
);

CREATE OR REPLACE TABLE fact_price (
    symbol VARCHAR, date DATE, year INTEGER, close DOUBLE
);
