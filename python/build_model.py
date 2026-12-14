"""Prepare the S&P 500 model tables (2014 to 2017) for Power BI.
Stocks with a full price history are ranked. Six stocks whose prices are not adjusted for a spin off or share split
(DISCA, DISCK, BAX, EBAY, NI, BHGE) are left out of rankings and the market index, so a corporate action is not read as a loss."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
UNADJUSTED = ["DISCA", "DISCK", "BAX", "EBAY", "NI", "BHGE"]
d = pd.read_csv(ROOT / "data/raw/S&P 500 Stock Prices 2014-2017.csv", parse_dates=["date"]).sort_values(["symbol", "date"])
days = d.groupby("symbol").date.count()
full = days[days == days.max()].index
s = d.groupby("symbol").agg(first_date=("date", "min"), last_date=("date", "max"), trading_days=("date", "count"),
                            first_close=("close", "first"), last_close=("close", "last")).reset_index()
s["full_history"] = s.symbol.isin(full)
s["unadjusted_event"] = s.symbol.isin(UNADJUSTED)
s["ranked"] = s.full_history & ~s.unadjusted_event
s["four_year_change"] = s.last_close / s.first_close - 1
d["year"] = d.date.dt.year
y = d[d.symbol.isin(s.loc[s.ranked, "symbol"])].groupby(["symbol", "year"]).close.agg(["first", "last"]).reset_index()
y["year_change"] = y["last"] / y["first"] - 1
r = d[d.symbol.isin(s.loc[s.ranked, "symbol"])].copy()
r["rel"] = r.close / r.groupby("symbol").close.transform("first")
idx = r.groupby("date").rel.mean().mul(100).reset_index(name="index_value")
top = s[s.ranked].nlargest(10, "four_year_change").symbol
bottom = s[s.ranked].nsmallest(10, "four_year_change").symbol
s["ranking_group"] = s.symbol.map(lambda x: "Top 10" if x in set(top) else ("Bottom 10" if x in set(bottom) else "Other"))
# Risk: day to day volatility (annualised) and the deepest fall from a previous high, for ranked stocks
px = d[d.symbol.isin(s.loc[s.ranked, "symbol"])].pivot(index="date", columns="symbol", values="close")
vol = px.pct_change().std() * (252 ** 0.5)
mdd = (px / px.cummax() - 1).min()
s["volatility"] = s.symbol.map(vol)
s["max_drawdown"] = s.symbol.map(mdd)
groups = ["Calmest quarter", "Second quarter", "Third quarter", "Most volatile quarter"]
q = pd.qcut(s.loc[s.ranked, "volatility"], 4, labels=groups)
s["volatility_group"] = s.symbol.map(dict(zip(s.loc[s.ranked, "symbol"], q.astype(str))))
s["volatility_order"] = s.volatility_group.map({g: i + 1 for i, g in enumerate(groups)})
bands = [(-1, -0.5, "Lost over half"), (-0.5, 0, "Lost up to half"), (0, 0.5, "Up to 50%"), (0.5, 1, "50% to 100%"),
         (1, 2, "Doubled to tripled"), (2, 100, "More than tripled")]
def band(v):
    for i, (lo, hi, name) in enumerate(bands):
        if lo < v <= hi:
            return name, i + 1
s[["gain_band", "gain_band_order"]] = s.four_year_change.apply(lambda v: pd.Series(band(v)))
s.loc[~s.ranked, ["gain_band", "gain_band_order"]] = [None, None]
# Companies that joined: first price after the first trading day in the data
s["joined"] = s.first_date > d.date.min()
s["join_year"] = s.first_date.dt.year.where(s.joined).astype("Int64")
for c in ("volatility_order", "gain_band_order"):
    s[c] = s[c].astype("Int64")
s.to_csv(ROOT / "data/model/stocks.csv", index=False)
y[["symbol", "year", "year_change"]].to_csv(ROOT / "data/model/stock_years.csv", index=False)
idx["drawdown"] = idx.index_value / idx.index_value.cummax() - 1
idx["daily_change"] = idx.index_value.pct_change()
vol_day = d.groupby("date").volume.sum().div(1e6)  # all 505 companies, millions of shares
idx["volume_m"] = idx.date.map(vol_day)
idx["month"] = idx.date.dt.to_period("M").dt.to_timestamp()
idx["year"] = idx.date.dt.year
busy = idx.nlargest(5, "volume_m")
idx["busiest_rank"] = idx.date.map(dict(zip(busy.date, range(1, 6)))).astype("Int64")
idx["busy_label"] = idx.date.dt.strftime("%#d %b %Y" if __import__("os").name == "nt" else "%-d %b %Y").where(idx.busiest_rank.notna())
# Colour the index line like a stock chart: each month green if it closed higher than the month before, red if lower.
# Consecutive months moving the same way form one segment. Each segment also starts on the last day of the month
# before it, so the coloured pieces join up into one unbroken line.
month_end = idx.groupby("month").index_value.last()
month_up = (month_end > month_end.shift(1).fillna(100.0))
run = (month_up != month_up.shift()).cumsum()
seg_rows = []
for run_id, months in month_up.groupby(run):
    up = bool(months.iloc[0])
    seg = f"{'Rise' if up else 'Fall'} {run_id:02d}"
    days = idx[idx.month.isin(months.index)]
    prev = idx[idx.date < days.date.min()].tail(1)
    for _, r in pd.concat([prev, days]).iterrows():
        seg_rows.append({"date": r.date, "segment": seg, "direction": "Rising" if up else "Falling", "index_value": r.index_value})
segments = pd.DataFrame(seg_rows)
segments.to_csv(ROOT / "data/model/index_segments.csv", index=False)
idx.to_csv(ROOT / "data/model/market_index.csv", index=False)
print("rising months", int(month_up.sum()), "falling months", int((~month_up).sum()), "segments", segments.segment.nunique())
# Chance of losing money by how long the money was held, bought on any trading day
lv = idx.set_index("date").index_value
rows = []
for order, (days_held, name) in enumerate([(21, "1 month"), (63, "3 months"), (126, "6 months"), (252, "1 year"), (504, "2 years")], 1):
    fi = (lv.shift(-days_held) / lv - 1).dropna()
    fs = (px.shift(-days_held) / px - 1).stack().dropna()
    rows.append({"holding_period": name, "period_order": order, "index_loss_chance": (fi < 0).mean(), "stock_loss_chance": (fs < 0).mean()})
pd.DataFrame(rows).to_csv(ROOT / "data/model/holding_periods.csv", index=False)
k = s[s.ranked]
print(pd.read_csv(ROOT / "data/model/holding_periods.csv").round(3))
print("joined", int(s.joined.sum()), s[s.joined].join_year.value_counts().sort_index().to_dict())
print(s[s.ranked].groupby("volatility_group").four_year_change.agg(["median", lambda v: (v > 0).mean(), "count"]))
print(s[s.ranked].gain_band.value_counts())
print("max index fall", round(idx.drawdown.min(), 3), "median stock fall", round(s.max_drawdown.median(), 3), "halved", round((s.loc[s.ranked, "max_drawdown"] <= -0.5).mean(), 3))
print(idx[idx.busiest_rank.notna()][["date", "volume_m", "daily_change", "busy_label"]])
print("symbols", len(s), "ranked", len(k), "median", round(k.four_year_change.median(), 4), "up", round((k.four_year_change > 0).mean(), 4))
print(y.groupby("year").year_change.agg(["median", lambda v: (v > 0).mean()]).round(4))
print("top", k.nlargest(10, "four_year_change")[["symbol", "four_year_change"]].round(3).values.tolist())
print("bottom", k.nsmallest(10, "four_year_change")[["symbol", "four_year_change"]].round(3).values.tolist())
