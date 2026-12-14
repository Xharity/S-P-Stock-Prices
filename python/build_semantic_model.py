"""Write the Power BI semantic model (TMDL) for the S&P 500 Stock Prices PBIP project.
Power Query loads the three model tables prepared by build_model.py; DAX measures carry every figure on the report."""
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SM = ROOT / "powerbi" / "project" / "SP500.SemanticModel"
DEF = SM / "definition"
(DEF / "tables").mkdir(parents=True, exist_ok=True)
DATA_FOLDER = r"C:\Users\BUSINESS-ANALSYT\Downloads\CY DATA\S &P Stock prices\Project\data\model" + "\\"
_rng = __import__("random").Random(2017)
u = lambda: str(uuid.UUID(int=_rng.getrandbits(128), version=4))  # noqa: E731
exec(open(Path(__file__).with_name("tmdl_helpers.py")).read())


def csv_m(file, types):
    t = ", ".join(f'{{"{c}", {ty}}}' for c, ty in types)
    return f"""
let
    Source = Csv.Document(File.Contents(DataFolder & "{file}"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Headers, {{{t}}}, "en-US")
in
    Typed
"""


STOCK_M = csv_m("stocks.csv", [("symbol", "type text"), ("first_date", "type date"), ("last_date", "type date"), ("trading_days", "Int64.Type"),
                               ("first_close", "type number"), ("last_close", "type number"), ("full_history", "type logical"),
                               ("unadjusted_event", "type logical"), ("ranked", "type logical"), ("four_year_change", "type number"),
                               ("ranking_group", "type text"),
                               ("volatility", "type number"), ("max_drawdown", "type number"), ("volatility_group", "type text"),
                               ("volatility_order", "Int64.Type"), ("gain_band", "type text"), ("gain_band_order", "Int64.Type"),
                               ("joined", "type logical"), ("join_year", "Int64.Type")])
YEAR_M = csv_m("stock_years.csv", [("symbol", "type text"), ("year", "Int64.Type"), ("year_change", "type number")])
INDEX_M = csv_m("market_index.csv", [("date", "type date"), ("index_value", "type number"), ("drawdown", "type number"),
                                     ("daily_change", "type number"), ("volume_m", "type number"), ("month", "type date"),
                                     ("busiest_rank", "Int64.Type"), ("busy_label", "type text"), ("year", "Int64.Type")])
SEG_M = csv_m("index_segments.csv", [("date", "type date"), ("segment", "type text"), ("direction", "type text"),
                                     ("index_value", "type number")])
HOLD_M = csv_m("holding_periods.csv", [("holding_period", "type text"), ("period_order", "Int64.Type"),
                                       ("index_loss_chance", "type number"), ("stock_loss_chance", "type number")])

R = "Stocks[ranked] = TRUE ()"
M = [measure("Companies", "COUNTROWS ( Stocks )", "#,0", "Market"),
     measure("Ranked Stocks", f"CALCULATE ( COUNTROWS ( Stocks ), {R} )", "#,0", "Market"),
     measure("Median Four Year Change", f"CALCULATE ( MEDIAN ( Stocks[four_year_change] ), {R} )", "0%", "Market"),
     measure("Share That Rose", f"DIVIDE ( CALCULATE ( COUNTROWS ( Stocks ), {R}, Stocks[four_year_change] > 0 ), [Ranked Stocks] )", "0%", "Market"),
     measure("Four Year Change", "SUM ( Stocks[four_year_change] )", "0%", "Stock"),
     measure("Median Year Change", "MEDIAN ( 'Stock Years'[year_change] )", "0.0%", "Year"),
     measure("Share Up In Year", "DIVIDE ( COUNTROWS ( FILTER ( 'Stock Years', 'Stock Years'[year_change] > 0 ) ), COUNTROWS ( 'Stock Years' ) )", "0%", "Year"),
     measure("Index Value", "SUM ( 'Market Index'[index_value] )", "0", "Index"),
     measure("Index End Value", "CALCULATE ( [Index Value], LASTDATE ( 'Market Index'[date] ) )", "0", "Index"),
     measure("Index Path", "SUM ( 'Index Segments'[index_value] )", "0", "Index"),
     measure("Index Gain", "DIVIDE ( [Index End Value], 100 ) - 1", "0%", "Index"),
     measure("Index Drawdown", "MIN ( 'Market Index'[drawdown] )", "0%", "Risk"),
     measure("Median Stock Fall", f"CALCULATE ( MEDIAN ( Stocks[max_drawdown] ), {R} )", "0%", "Risk"),
     measure("Share That Halved", f"DIVIDE ( CALCULATE ( COUNTROWS ( Stocks ), {R}, Stocks[max_drawdown] <= -0.5 ), [Ranked Stocks] )", "0%", "Risk"),
     measure("Index Loss Chance", "SUM ( 'Holding Periods'[index_loss_chance] )", "0%", "Risk"),
     measure("Stock Loss Chance", "SUM ( 'Holding Periods'[stock_loss_chance] )", "0%", "Risk"),
     measure("One Year Stock Loss Chance", "CALCULATE ( [Stock Loss Chance], 'Holding Periods'[holding_period] = \"1 year\" )", "0%", "Risk"),
     measure("Index Volatility", "STDEV.S ( 'Market Index'[daily_change] ) * SQRT ( 252 )", "0%", "Risk"),
     measure("Average Daily Volume", "DIVIDE ( AVERAGE ( 'Market Index'[volume_m] ), 1000 )", '0.0 "bn"', "Trading"),
     measure("Day Volume", "DIVIDE ( SUM ( 'Market Index'[volume_m] ), 1000 )", '0.0 "bn"', "Trading"),
     measure("Busiest Day Volume", "DIVIDE ( MAX ( 'Market Index'[volume_m] ), 1000 )", '0.0 "bn"', "Trading"),
     measure("Companies Joined", "CALCULATE ( COUNTROWS ( Stocks ), Stocks[joined] = TRUE () )", "#,0", "Trading")]
table("Stocks", [col("symbol", "string"), col("first_date", "dateTime", "Long Date"), col("last_date", "dateTime", "Long Date"),
                 col("trading_days", "int64", "0"), col("first_close", "double", "0.00"), col("last_close", "double", "0.00"),
                 col("full_history", "boolean"), col("unadjusted_event", "boolean"), col("ranked", "boolean"),
                 col("four_year_change", "double", "0%"), col("ranking_group", "string"),
                 col("volatility", "double", "0%"), col("max_drawdown", "double", "0%"),
                 col("volatility_group", "string", sort_by="volatility_order"), col("volatility_order", "int64", "0", hidden=True),
                 col("gain_band", "string", sort_by="gain_band_order"), col("gain_band_order", "int64", "0", hidden=True),
                 col("joined", "boolean"), col("join_year", "int64", "0")], STOCK_M, M)
table("Stock Years", [col("symbol", "string", hidden=True), col("year", "int64", "0"), col("year_change", "double", "0%")], YEAR_M)
table("Market Index", [col("date", "dateTime", "Long Date"), col("index_value", "double", "0"), col("drawdown", "double", "0%"),
                       col("daily_change", "double", "0.0%"), col("volume_m", "double", "#,0"), col("month", "dateTime", "mmm yyyy"),
                       col("busiest_rank", "int64", "0"), col("busy_label", "string"), col("year", "int64", "0")], INDEX_M)
table("Index Segments", [col("date", "dateTime", "Long Date"), col("segment", "string"), col("direction", "string"),
                         col("index_value", "double", "0")], SEG_M)
table("Holding Periods", [col("holding_period", "string", sort_by="period_order"), col("period_order", "int64", "0", hidden=True),
                          col("index_loss_chance", "double", "0%"), col("stock_loss_chance", "double", "0%")], HOLD_M)
(DEF / "relationships.tmdl").write_text(f"relationship {u()}\n\tfromColumn: 'Stock Years'.symbol\n\ttoColumn: Stocks.symbol\n")
(DEF / "expressions.tmdl").write_text(
    f'expression DataFolder = "{DATA_FOLDER}" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]\n'
    f"\tlineageTag: {u()}\n\n\tannotation PBI_ResultType = Text\n")
(DEF / "model.tmdl").write_text(
    "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: en-US\n"
    "\tdiscourageImplicitMeasures\n\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n"
    '\tannotation __PBI_TimeIntelligenceEnabled = 0\n\n\tannotation PBI_QueryOrder = ["DataFolder","Stocks","Stock Years","Market Index","Index Segments","Holding Periods"]\n\n'
    "ref table Stocks\nref table 'Stock Years'\nref table 'Market Index'\nref table 'Index Segments'\nref table 'Holding Periods'\n")
(DEF / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1600\n")
(SM / "definition.pbism").write_text('{\n  "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",\n  "version": "4.2",\n  "settings": {}\n}\n')
(SM / ".platform").write_text('{\n  "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",\n'
                              '  "metadata": {\n    "type": "SemanticModel",\n    "displayName": "SP500"\n  },\n'
                              f'  "config": {{\n    "version": "2.0",\n    "logicalId": "{u()}"\n  }}\n}}\n')
print("semantic model written")
