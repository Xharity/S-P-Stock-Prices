# S&P 500 Stock Prices Analysis

## Project Overview

The objective of this project is to analyse four years of daily share prices for the companies in the S&P 500 and find out how the market behaved from January 2014 to December 2017. I wanted to answer five things: how many stocks ended higher and by how much, which year broke the pattern, which companies gained and lost the most, how often investors could have lost money along the way, and how trading activity behaved when the market fell.

The data covers 505 companies over 1,007 trading days, from 2 January 2014 to 29 December 2017, in 497,472 daily price records.

![Dashboard](images/report_page1.png)

## Scope of the Project

### Data Collection

The dataset is one CSV file with one row for each company and trading day: the ticker symbol, the date, and the opening, high, low and closing price with the volume traded.

### Tools and Technologies

Data Source: CSV file of daily prices

ETL Tools: Power Query, SQL (DuckDB) and Python for data preparation

Data Modelling: a company table (Stocks) linked to a company and year table (Stock Years), with a daily index and trading table (Market Index), the index split into rising and falling stretches for the coloured line (Index Segments), and a holding period table (Holding Periods)

Visualization Tool: Power BI project (PBIP)

### Data Cleaning and Transformation

1. Counted the trading days for each company. 479 companies have a price on all 1,007 days. The other 26 are missing prices on some days, so they do not have a full four year history.
2. Found six companies whose prices are not adjusted for a spin off or share split: DISCA, DISCK, BAX, EBAY, NI and BHGE. Their price drops are corporate actions, not real losses, so I kept them in the data but left them out of the rankings and the index.
3. BHGE is in both groups, so 31 companies are left out in total and 474 are compared.
4. Calculated each company's four year price change from its first to its last closing price.
5. Calculated each company's price change within each calendar year, from the first to the last close of that year.
6. Built a daily equal weight price index. Every one of the 474 stocks starts at 1 on 2 January 2014, the index is the average across the stocks, and it is multiplied by 100 so it starts at 100.
7. Tagged the ten largest gains and the ten largest falls as Top 10 and Bottom 10 for the leaders and laggards page.
8. Measured risk for each stock: its volatility (how much the price moved day to day, annualised) and its deepest fall from a previous high. I split the 474 stocks into four equal groups by volatility.
9. Measured the index's fall from its previous high each day, and the chance of losing money if you bought on any trading day and held for 1 month, 3 months, 6 months, 1 year or 2 years, for the index and for a single stock.
10. Added up the shares traded each day across all 505 companies to track trading activity, and marked the five busiest days.
11. Flagged the 22 companies whose prices start after 2 January 2014 as companies that joined during the period.
12. Ran four data quality checks that must pass before the report is built: all price rows loaded, no duplicate company and date, no zero or negative closing price, and every index day has prices behind it.
13. Five things are flagged for the reader: 26 companies without a full history, 6 with unadjusted corporate actions, 11 rows missing an open, high or low price, and one row (AOS, 19 May 2014) where the high is below the low. The analysis uses closing prices only, so these rows do not change any result.

### Analysis Areas

How many stocks ended the four years higher, and what was the typical gain?

How did the market move from year to year, and which year broke the pattern?

What share of stocks rose in each year?

Which companies gained the most, and which lost the most?

How far did the market fall along the way, and how often would an investor have lost money?

Did calmer stocks or more volatile stocks do better?

How did trading activity change, and what happened on the busiest days?

How many companies joined during the period, and what does the data leave out?

### Key Metrics

Four year price change: last closing price divided by first closing price, minus one

Median price gain across the 474 stocks compared

Share of stocks that rose

Median price change and share of stocks rising in each year

Equal weight price index and its gain over the period

Largest index fall from a previous high, and the typical stock's fall from its own high

Chance of a loss by holding period, for the index and for a single stock

Volatility, for each stock and for the index each year

Average shares traded per day and the busiest days

Companies that joined during the period

### Power BI Features I Used

Power Query: one DataFolder parameter loads the four model tables, so the report refreshes from any computer.

Data Modelling: Stocks links to Stock Years on the ticker symbol, so filtering by company also filters its yearly results. Market Index holds the daily index, its fall from the previous high and the shares traded. Holding Periods holds the chance of a loss for each length of time held. Sort columns keep the volatility groups, gain bands and holding periods in their natural order.

DAX: 21 measures, including the median price gain, the share of stocks that rose, the equal weight gain, the largest index fall, the typical stock fall, the share of stocks that halved, the chance of a loss, index volatility, average shares traded per day and the companies that joined.

Report Design: five pages on an ash canvas with a dark header naming the data set and a mustard rule under it. Mustard is the main colour for the KPIs, the bars, the headings and the card borders, with a deeper mustard on the bar that tells the story, such as NVIDIA, Chesapeake Energy and 2015. The one exception is the index line on the Market overview page, which reads like a trading screen: green for months that rose and red for months that fell. Each visual sits in its own card with the insight written under it.

![Data model](images/model_powerbi_view.png)

To open the report: open `powerbi/project/SP500.pbip` in Power BI Desktop, set the DataFolder parameter to this repository's `data/model/` folder, then click Refresh.

## Insights

1. Four in five stocks ended higher. Of the 474 stocks compared, 81% ended the four years higher, and the median price gain was 47%.
2. The equal weight price index rose 55%. Starting at 100, it ended 2014 at 117 and closed 2015 at 118, then rose to 130 in 2016 and 155 in 2017.
3. 2015 was the only year the median stock fell. The median price change was +16.1% in 2014, −0.4% in 2015, +13.4% in 2016 and +15.3% in 2017.
4. Fewer than half of stocks rose in 2015. The share fell from 81% in 2014 to 49% in 2015, then recovered to 75% in both 2016 and 2017.
5. The ten strongest performers each more than tripled in price. NVIDIA led at +1,120%, ending at about 12 times its starting price, followed by Broadcom at +388% and Electronic Arts at +360%.
6. The ten weakest stocks each lost more than half their value. Chesapeake Energy fell 85% and Range Resources 79%. Mattel, down 68%, and Viacom, down 65%, had the largest falls outside energy.
7. Six of the ten largest falls were oil and gas producers or oilfield service companies.

![Leaders and laggards](images/report_page2.png)

8. Losses were common along the way, even in a rising market. The index peaked at 123 on 17 August 2015 and fell to 104 on 11 February 2016, 15% lower, and did not regain its high until 7 June 2016. At that low, 45% of stocks were below their January 2014 price.
9. The typical stock fell 32% from its own high at some point in the four years, and 15% of stocks halved from a high.
10. Holding longer cut the chance of a loss. Bought on any day and held for a year, the index lost money 14% of the time and a single stock 34%. Held for two years, the index never lost money, but a single stock still did 31% of the time.
11. Calmer stocks gained more than volatile ones. The calmest quarter of stocks rose a median 51% and 97% ended higher. The most volatile quarter rose a median 15%, and only 52% ended higher.
12. Most stocks gained, but 92 lost money over four years. 155 rose by up to 50%, 144 by 50% to 100% and 83 more than doubled, while 82 lost up to half and 10 lost more than half.

![Risk of losing money](images/report_page3.png)

13. Trading surged on the days the market fell hardest. An average of 2.1 billion shares traded each day. The two busiest days were also the two biggest daily falls in the index: on 24 August 2015 it fell 4.1% on 4.6 billion shares, and on 24 June 2016 it fell 3.7% on 4.4 billion. Four of the five busiest days were falling days.
14. Trading peaked during the market fall, at 3.1 billion shares a day in January 2016 and 2.9 billion in February, against 2.0 billion in 2014. It fell back to 2.0 billion in 2017.
15. 2017 was the calmest year by far. Index volatility rose from 12% in 2014 to 15% in 2015 and 14% in 2016, then halved to 7% in 2017.
16. 22 companies joined during the four years: 5 in 2014, 7 in 2015, 4 in 2016 and 6 in 2017. No company that left the index is in the data.

![Trading and new companies](images/report_page4.png)

## Recommendations

These are proposals for what to investigate next.

1. Use the equal weight price index as a reference for the 474 stock comparison. Break 2015 down by month and track the share of stocks rising to see when the weakness spread.
2. Add sector classifications. Compare median price changes and the share of stocks falling in each sector to see whether energy weakness extended beyond the bottom ten.
3. Report risk next to return. Track the fall from the previous high and the chance of a loss alongside gains, and judge holdings over two years or more.
4. Watch daily trading volume as an early sign of stress, and compare each stock's volatility with its return before ranking it.
5. Add the companies that left the index and verify split and spin off adjustments before recalculating the rankings.

![Findings and actions](images/report_page5.png)

## How I Checked the Numbers

I loaded the raw prices into DuckDB and wrote SQL views for each analysis question, using window functions for the rankings and the equal weight index. I then wrote a Python script that recalculates 77 figures from the raw CSV with pandas and compares each one with the SQL results and with the number shown in the report. All 77 matched.

To run it:

```bash
pip install duckdb pandas
cd python
python build_model.py           # prepares data/model/*.csv for Power BI
python build_database.py        # builds the database and runs the quality checks
python validate_findings.py     # checks 77 figures and stops on any mismatch
python build_semantic_model.py  # Power BI semantic model
python build_report.py          # Power BI report pages
```

## Notes

Price changes use closing prices and exclude dividends.

The four year rankings and the equal weight index use 474 stocks with a complete, comparable price history. The index starts at 100 on 2 January 2014.

The data only holds companies that were in the index at the end of 2017. Companies that were dropped, for example after large falls, are not in it, so the results lean towards survivors and look better than the full market did.

Volatility is the standard deviation of daily price changes, multiplied by the square root of 252 trading days to give a yearly figure.

The chance of a loss counts every trading day as a possible start, and checks whether the price was lower after the length of time held.

The data has no sector column. The energy grouping in the insights comes from the companies' known lines of business, not from the data set.

[Connect with me on LinkedIn](https://www.linkedin.com/in/umoh-charity-7065a5105/)
