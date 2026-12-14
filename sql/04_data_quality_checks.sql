-- =====================================================================
-- 04  Data quality checks
--     Blocking: the build stops if any fails.
--     Flag: reported to the reader, does not stop the build.
-- =====================================================================
SELECT * FROM (
    SELECT 'Blocking' AS level, 'Price rows loaded match the source rows' AS check_name,
           ABS((SELECT COUNT(*) FROM fact_price) - (SELECT COUNT(*) FROM stg_prices WHERE close IS NOT NULL)) AS issues
    UNION ALL SELECT 'Blocking', 'No duplicate symbol and date rows',
           (SELECT COUNT(*) - COUNT(DISTINCT (symbol, date)) FROM fact_price)
    UNION ALL SELECT 'Blocking', 'No zero or negative closing prices',
           (SELECT COUNT(*) FROM fact_price WHERE close <= 0)
    UNION ALL SELECT 'Blocking', 'Every ranked stock trades on every index day',
           (SELECT COUNT(*) FROM v_index WHERE date NOT IN (SELECT date FROM fact_price))
    UNION ALL SELECT 'Flag', 'Rows where high is below low (close not affected)',
           (SELECT COUNT(*) FROM stg_prices WHERE high < low)
    UNION ALL SELECT 'Flag', 'Rows missing open, high or low',
           (SELECT COUNT(*) FROM stg_prices WHERE open IS NULL OR high IS NULL OR low IS NULL)
    UNION ALL SELECT 'Flag', 'Rows with a missing closing price',
           (SELECT COUNT(*) FROM stg_prices WHERE close IS NULL)
    UNION ALL SELECT 'Flag', 'Companies without a full price history',
           (SELECT COUNT(*) FROM dim_stock WHERE NOT full_history)
    UNION ALL SELECT 'Flag', 'Companies with unadjusted corporate actions',
           (SELECT COUNT(*) FROM dim_stock WHERE unadjusted_event)
) ORDER BY level, check_name;
