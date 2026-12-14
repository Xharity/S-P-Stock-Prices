-- =====================================================================
-- 03  Analysis views behind every figure on the report
-- =====================================================================
CREATE OR REPLACE VIEW v_overall AS
SELECT COUNT(*) AS companies,
       COUNT(*) FILTER (WHERE ranked) AS ranked_stocks,
       MEDIAN(four_year_change) FILTER (WHERE ranked) AS median_four_year_change,
       AVG(CASE WHEN four_year_change > 0 THEN 1.0 ELSE 0 END) FILTER (WHERE ranked) AS share_that_rose
FROM dim_stock;

CREATE OR REPLACE VIEW v_stock_year AS
SELECT p.symbol, p.year, ARG_MAX(close, date) / ARG_MIN(close, date) - 1 AS year_change
FROM fact_price p JOIN dim_stock s USING (symbol)
WHERE s.ranked
GROUP BY p.symbol, p.year;

CREATE OR REPLACE VIEW v_year AS
SELECT year, MEDIAN(year_change) AS median_year_change,
       AVG(CASE WHEN year_change > 0 THEN 1.0 ELSE 0 END) AS share_up
FROM v_stock_year GROUP BY year ORDER BY year;

-- Equal weight index: every ranked stock starts at 1 on the first day, the index is the average times 100
CREATE OR REPLACE VIEW v_index AS
SELECT p.date, AVG(p.close / s.first_close) * 100 AS index_value
FROM fact_price p JOIN dim_stock s USING (symbol)
WHERE s.ranked
GROUP BY p.date ORDER BY p.date;

CREATE OR REPLACE VIEW v_ranking AS
SELECT symbol, four_year_change,
       RANK() OVER (ORDER BY four_year_change DESC) AS rank_best,
       RANK() OVER (ORDER BY four_year_change ASC)  AS rank_worst
FROM dim_stock WHERE ranked;

CREATE OR REPLACE VIEW v_exclusions AS
SELECT
    COUNT(*) FILTER (WHERE NOT ranked) AS excluded,
    COUNT(*) FILTER (WHERE unadjusted_event AND full_history) AS unadjusted_only,
    COUNT(*) FILTER (WHERE NOT full_history AND NOT unadjusted_event) AS incomplete_only,
    COUNT(*) FILTER (WHERE NOT full_history AND unadjusted_event) AS in_both_groups
FROM dim_stock;
