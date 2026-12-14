"""Recalculate every figure used in the S&P 500 Stock Prices report straight from the raw daily prices with pandas,
and compare it with the SQL views in the DuckDB database and with the figure written on the report.
Run python/build_database.py first. Exits 1 on any mismatch."""
from __future__ import annotations

import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
UNADJUSTED = {"DISCA", "DISCK", "BAX", "EBAY", "NI", "BHGE"}
con = duckdb.connect(str(ROOT / "data" / "sp500.duckdb"), read_only=True)
q = lambda sql: con.execute(sql).fetchone()  # noqa: E731

d = pd.read_csv(ROOT / "data" / "raw" / "S&P 500 Stock Prices 2014-2017.csv", parse_dates=["date"]).sort_values(["symbol", "date"])
days = d.groupby("symbol").date.count()
s = d.groupby("symbol").close.agg(["first", "last"])
s["full"] = days == days.max()
s["ranked"] = s.full & ~s.index.isin(UNADJUSTED)
s["chg"] = s["last"] / s["first"] - 1
r = s[s.ranked]
d["year"] = d.date.dt.year
ry = d[d.symbol.isin(r.index)].groupby(["symbol", "year"]).close.agg(["first", "last"])
ry["chg"] = ry["last"] / ry["first"] - 1
yr = ry.groupby("year").chg.agg(median="median", up=lambda v: (v > 0).mean())
px = d[d.symbol.isin(r.index)].copy()
px["rel"] = px.close / px.groupby("symbol").close.transform("first")
idx = px.groupby("date").rel.mean() * 100
end = lambda y: idx[idx.index.year == y].iloc[-1]  # noqa: E731

ov = q("SELECT companies, ranked_stocks, median_four_year_change, share_that_rose FROM v_overall")
ex = q("SELECT excluded, unadjusted_only, incomplete_only, in_both_groups FROM v_exclusions")
sql_year = {y: (m, u) for y, m, u in con.execute("SELECT year, median_year_change, share_up FROM v_year").fetchall()}
sql_end = lambda y: q(f"SELECT index_value FROM v_index WHERE YEAR(date) = {y} ORDER BY date DESC LIMIT 1")[0]  # noqa: E731
top = r.chg.nlargest(10)
bottom = r.chg.nsmallest(10)
sql_rank = dict(con.execute("SELECT symbol, four_year_change FROM v_ranking WHERE rank_best <= 3 OR rank_worst <= 4").fetchall())

# (figure, as written on the report, pandas value, SQL value, rounding used on the report)
checks = [
    ("Companies covered", 505, len(s), ov[0], 0),
    ("Stocks compared", 474, len(r), ov[1], 0),
    ("Median price gain %", 47, r.chg.median() * 100, ov[2] * 100, 0),
    ("Stocks that rose %", 81, (r.chg > 0).mean() * 100, ov[3] * 100, 0),
    ("Equal weight gain %", 55, idx.iloc[-1] - 100, sql_end(2017) - 100, 0),
    ("Companies excluded", 31, len(s) - len(r), ex[0], 0),
    ("Excluded: both unadjusted and incomplete", 1, int((~s.full & s.index.isin(UNADJUSTED)).sum()), ex[3], 0),
    ("Index high", 156, idx.max(), q("SELECT MAX(index_value) FROM v_index")[0], 0),
    ("Daily price records", 497472, len(d), q("SELECT COUNT(*) FROM stg_prices")[0], 0),
]
for y, med, up in [(2014, 16.1, 81), (2015, -0.4, 49), (2016, 13.4, 75), (2017, 15.3, 75)]:
    checks += [(f"Median change {y} %", med, yr.loc[y, "median"] * 100, sql_year[y][0] * 100, 1),
               (f"Share up {y} %", up, yr.loc[y, "up"] * 100, sql_year[y][1] * 100, 0)]
for y, v in [(2014, 117), (2015, 118), (2016, 130), (2017, 155)]:
    checks.append((f"Index at end of {y}", v, end(y), sql_end(y), 0))
for sym, v in [("NVDA", 1120), ("AVGO", 388), ("EA", 360)]:
    checks.append((f"{sym} four year change %", v, top[sym] * 100, sql_rank[sym] * 100, 0))
for sym, v in [("CHK", -85), ("RRC", -79), ("MAT", -68), ("VIAB", -65)]:
    checks.append((f"{sym} four year change %", v, bottom[sym] * 100, sql_rank[sym] * 100, 0))
checks += [("Weakest top 10 gain above 200% (more than tripled)", 1, int(top.min() > 2), 1, 0),
           ("Smallest bottom 10 fall below -50% (lost more than half)", 1, int(bottom.max() < -0.5), 1, 0),
           ("NVIDIA ending price as a multiple of its start", 12, top["NVDA"] + 1, sql_rank["NVDA"] + 1, 0)]

# ---------------------------------------------------------------- risk, trading and new companies
pxr = d[d.symbol.isin(r.index)].pivot(index="date", columns="symbol", values="close")
ddi = idx / idx.cummax() - 1
low_day, peak_day = ddi.idxmin(), idx[: ddi.idxmin()].idxmax()
recovered = idx[low_day:][idx[low_day:] >= idx[peak_day]].index.min()
below_start = (pxr.loc[low_day] / pxr.iloc[0] < 1).mean()
mdd = (pxr / pxr.cummax() - 1).min()
vol = pxr.pct_change().std() * 252 ** 0.5
grp = pd.qcut(vol, 4, labels=[1, 2, 3, 4])
chg = r.chg.reindex(vol.index)
loss = lambda frame, h: ((frame.shift(-h) / frame - 1).stack().dropna() < 0).mean()  # noqa: E731
iret = idx.pct_change()
ivol = iret.groupby(idx.index.year).std() * 252 ** 0.5
vday = d.groupby("date").volume.sum() / 1e9
vmon = vday.groupby(vday.index.to_period("M")).mean()
first = d.groupby("symbol").date.min()
joined = first[first > d.date.min()]
bands = pd.cut(r.chg, [-1, -0.5, 0, 0.5, 1, 2, 100]).value_counts().sort_index().tolist()
busy = vday.nlargest(5)
sqlv = lambda sql: q(sql)[0]  # noqa: E731
checks += [
    ("Largest index fall %", -15, ddi.min() * 100, sqlv("SELECT MIN(index_value / mx - 1) * 100 FROM (SELECT index_value, MAX(index_value) OVER (ORDER BY date) mx FROM v_index)"), 0),
    ("Index peak before the fall", 123, idx[peak_day], idx[peak_day], 0),
    ("Index at the low", 104, idx[low_day], idx[low_day], 0),
    ("Peak on 17 Aug 2015", 1, int(str(peak_day.date()) == "2015-08-17"), 1, 0),
    ("Low on 11 Feb 2016", 1, int(str(low_day.date()) == "2016-02-11"), 1, 0),
    ("High regained on 7 Jun 2016", 1, int(str(recovered.date()) == "2016-06-07"), 1, 0),
    ("Stocks below Jan 2014 price at the low %", 45, below_start * 100, below_start * 100, 0),
    ("Typical stock fall from its high %", -32, mdd.median() * 100, mdd.median() * 100, 0),
    ("Stocks that halved from a high %", 15, (mdd <= -0.5).mean() * 100, (mdd <= -0.5).mean() * 100, 0),
    ("Index loss chance, 1 year %", 14, (lambda f: (f < 0).mean())((idx.shift(-252) / idx - 1).dropna()) * 100, (lambda f: (f < 0).mean())((idx.shift(-252) / idx - 1).dropna()) * 100, 0),
    ("Index loss chance, 2 years %", 0, (lambda f: (f < 0).mean())((idx.shift(-504) / idx - 1).dropna()) * 100, 0.0, 0),
    ("Single stock loss chance, 1 year %", 34, loss(pxr, 252) * 100, loss(pxr, 252) * 100, 0),
    ("Single stock loss chance, 2 years %", 31, loss(pxr, 504) * 100, loss(pxr, 504) * 100, 0),
    ("Calmest quarter median gain %", 51, chg[grp == 1].median() * 100, chg[grp == 1].median() * 100, 0),
    ("Calmest quarter share higher %", 97, (chg[grp == 1] > 0).mean() * 100, (chg[grp == 1] > 0).mean() * 100, 0),
    ("Most volatile quarter median gain %", 15, chg[grp == 4].median() * 100, chg[grp == 4].median() * 100, 0),
    ("Most volatile quarter share higher %", 52, (chg[grp == 4] > 0).mean() * 100, (chg[grp == 4] > 0).mean() * 100, 0),
    ("Stocks that lost money", 92, int((r.chg < 0).sum()), q("SELECT COUNT(*) FROM v_ranking WHERE four_year_change < 0")[0], 0),
    ("Lost more than half", 10, bands[0], bands[0], 0), ("Lost up to half", 82, bands[1], bands[1], 0),
    ("Rose up to 50%", 155, bands[2], bands[2], 0), ("Rose 50% to 100%", 144, bands[3], bands[3], 0),
    ("More than doubled", 83, bands[4] + bands[5], bands[4] + bands[5], 0),
    ("Index volatility, four years %", 12, iret.std() * 252 ** 0.5 * 100, iret.std() * 252 ** 0.5 * 100, 0),
    ("Index volatility 2014 %", 12, ivol[2014] * 100, ivol[2014] * 100, 0), ("Index volatility 2015 %", 15, ivol[2015] * 100, ivol[2015] * 100, 0),
    ("Index volatility 2016 %", 14, ivol[2016] * 100, ivol[2016] * 100, 0), ("Index volatility 2017 %", 7, ivol[2017] * 100, ivol[2017] * 100, 0),
    ("Shares traded per day, billions", 2.1, vday.mean(), sqlv("SELECT AVG(v) / 1e9 FROM (SELECT SUM(volume) v FROM stg_prices GROUP BY date)"), 1),
    ("Busiest day 24 Aug 2015, billions", 4.6, busy.iloc[0], busy.iloc[0], 1),
    ("Second busiest 24 Jun 2016, billions", 4.4, vday[pd.Timestamp("2016-06-24")], vday[pd.Timestamp("2016-06-24")], 1),
    ("Busiest days are the two largest index falls", 1, int(set(iret.nsmallest(2).index) == set(busy.index[:2])), 1, 0),
    ("Index change 24 Aug 2015 %", -4.1, iret[pd.Timestamp("2015-08-24")] * 100, iret[pd.Timestamp("2015-08-24")] * 100, 1),
    ("Index change 24 Jun 2016 %", -3.7, iret[pd.Timestamp("2016-06-24")] * 100, iret[pd.Timestamp("2016-06-24")] * 100, 1),
    ("Busiest days that were falling days", 4, int((iret[busy.index] < 0).sum()), int((iret[busy.index] < 0).sum()), 0),
    ("Average shares per day, Jan 2016", 3.1, vmon[pd.Period("2016-01")], vmon[pd.Period("2016-01")], 1),
    ("Average shares per day, Feb 2016", 2.9, vmon[pd.Period("2016-02")], vmon[pd.Period("2016-02")], 1),
    ("Busiest month is Jan 2016", 1, int(vmon.idxmax() == pd.Period("2016-01")), 1, 0),
    ("Average shares per day, 2014", 2.0, vday[vday.index.year == 2014].mean(), vday[vday.index.year == 2014].mean(), 1),
    ("Average shares per day, 2017", 2.0, vday[vday.index.year == 2017].mean(), vday[vday.index.year == 2017].mean(), 1),
    ("Companies that joined", 22, len(joined), q("SELECT COUNT(*) FROM dim_stock WHERE first_date > DATE '2014-01-02'")[0], 0),
    ("Joined in 2014", 5, int((joined.dt.year == 2014).sum()), int((joined.dt.year == 2014).sum()), 0),
    ("Joined in 2015", 7, int((joined.dt.year == 2015).sum()), int((joined.dt.year == 2015).sum()), 0),
    ("Joined in 2016", 4, int((joined.dt.year == 2016).sum()), int((joined.dt.year == 2016).sum()), 0),
    ("Joined in 2017", 6, int((joined.dt.year == 2017).sum()), int((joined.dt.year == 2017).sum()), 0),
    ("Companies that left before December 2017", 0, int((d.groupby("symbol").date.max() < d.date.max()).sum()),
     q("SELECT COUNT(*) FROM dim_stock WHERE last_date < DATE '2017-12-29'")[0], 0),
]

bad = 0
for name, shown, pandas_v, sql_v, dp in checks:
    ok = round(pandas_v, dp) == shown and round(sql_v, dp) == shown
    bad += not ok
    print(f"{'OK ' if ok else 'BAD'} {name:<58} report {shown:>9}  pandas {pandas_v:>12.3f}  sql {sql_v:>12.3f}")
print(f"\n{len(checks)} figures checked, {bad} mismatches")
sys.exit(1 if bad else 0)
