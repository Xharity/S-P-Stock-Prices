"""
Generate the Power BI report (PBIR) for the S&P 500 Stock Prices PBIP project.
Design: a wine banner naming the data set on every page, white cards with a thin rose edge on a warm grey page,
wine for favourable answers and greys for unfavourable ones. Insight text sits below each visual, in Aptos.
Run after build_semantic_model.py; validate with: powerbi-report-author validate powerbi/project/SP500.Report
"""
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REP = ROOT / "powerbi" / "project" / "SP500.Report"
DEFN = REP / "definition"
PAGES = DEFN / "pages"
RES = REP / "StaticResources" / "RegisteredResources"
VC_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.4.0/schema.json"
PAGE_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json"
INK, SUB, WINE, ROSE, BLUSH = "#FFFFFF", "#E2E2E2", "#D4A537", "#E9CF7E", "#FFFFFF"
ORANGE = "#D4A537"
PETROL_DEEP, PETROL_SOFT = "#000000", "#D4A537"
CARD = "#3A3A3A"
HL = "#8C6414"
BORDER = "#D4A537"
GREY_DARK, GREY_LIGHT, PAGE_BG, EDGE = "#8A8A8A", "#B8B8B8", "#2B2B2B", "#3A3A3A"
FONT = "Aptos, 'Segoe UI', sans-serif"  # Aptos first; Segoe UI only if Aptos is not installed on the machine
W, H = 1600, 1000
THEME = "MarketMustard.json"
DATASET = "S&P 500 Stock Prices"
SCOPE = "Daily prices for 505 companies, January 2014 to December 2017"


def lit(v):
    if isinstance(v, bool):
        s = "true" if v else "false"
    elif isinstance(v, int):
        s = f"{v}L"
    elif isinstance(v, float):
        s = f"{v}D"
    else:
        s = "'" + str(v).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": s}}}


def color(hexv):
    return {"solid": {"color": lit(hexv)}}


def props(**kw):
    return [{"properties": dict(kw)}]


def col(entity, prop):
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def mea(entity, prop):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def proj(field):
    kind = "Column" if "Column" in field else "Measure"
    e, p = field[kind]["Expression"]["SourceRef"]["Entity"], field[kind]["Property"]
    return {"field": field, "queryRef": f"{e}.{p}", "nativeQueryRef": p}


def bool_filter(entity, prop, value):
    return {"name": "f", "field": col(entity, prop), "type": "Categorical",
            "filter": {"Version": 2, "From": [{"Name": "d", "Entity": entity, "Type": 0}],
                       "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": prop}}],
                                                        "Values": [[lit(value)["expr"]]]}}}]}}


def resource(name):
    return {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources", "PackageType": 1, "ItemName": name}}}


def scope(entity, column, value):
    v = f"{value}L" if isinstance(value, int) else "'" + str(value).replace("'", "''") + "'"
    return {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0,
                                                 "Left": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": column}},
                                                 "Right": {"Literal": {"Value": v}}}}}]}


NO_CHROME = {"title": props(show=lit(False)), "background": props(show=lit(False)), "border": props(show=lit(False)),
             "dropShadow": props(show=lit(False)), "padding": props(top=lit(0.0), bottom=lit(0.0), left=lit(0.0), right=lit(0.0))}


class Page:
    def __init__(self, name, display):
        self.id, self.display, self.visuals, self.z, self.nf, self.accents = name, display, [], 0, 0, []

    def add(self, vtype, x, y, w, h, visual):
        self.z += 1000
        vid = f"{self.id[:12]}v{self.z // 1000:03d}"
        visual["visualType"] = vtype
        self.visuals.append({"$schema": VC_SCHEMA, "name": vid,
                             "position": {"x": x, "y": y, "z": self.z, "height": h, "width": w, "tabOrder": self.z},
                             "visual": visual})
        return self.visuals[-1]

    def shape(self, x, y, w, h, fill, radius=0.0):
        return self.add("shape", x, y, w, h, {
            "objects": {"shape": props(tileShape=lit("rectangle")),
                        "fill": [{"properties": {"fillColor": color(fill), "transparency": lit(0.0)}, "selector": {"id": "default"}}],
                        "outline": props(show=lit(False))},
            "visualContainerObjects": {"title": props(show=lit(False)), "background": props(show=lit(False)),
                                       "border": props(show=lit(False)), "dropShadow": props(show=lit(False))}})

    def text(self, x, y, w, h, paragraphs, card=None):
        """paragraphs: list of lists of (text, size, bold, colour). card: background colour for a boxed text."""
        paras = [{"textRuns": [{"value": t, "textStyle": {"fontSize": f"{s}pt", "fontWeight": "bold" if b else "normal",
                                                          "color": c, "fontFamily": FONT}} for t, s, b, c in runs]}
                 for runs in paragraphs]
        vco = {"background": props(show=lit(False)), "border": props(show=lit(False)), "dropShadow": props(show=lit(False)),
               "padding": props(top=lit(2.0), bottom=lit(2.0), left=lit(4.0), right=lit(4.0))}
        if card:
            vco["background"] = props(show=lit(True), color=color(card), transparency=lit(0.0))
            vco["border"] = props(show=lit(True), color=color(BORDER), radius=lit(12.0), width=lit(1.0))
            vco["dropShadow"] = props(show=lit(True), color=color(PETROL_DEEP), transparency=lit(40.0), position=lit("Outer"), preset=lit("Custom"), shadowBlur=lit(16.0), shadowDistance=lit(3.0), angle=lit(90.0))
            vco["padding"] = props(top=lit(10.0), bottom=lit(8.0), left=lit(22.0), right=lit(16.0))
        return self.add("textbox", x, y, w, h, {"objects": {"general": props(paragraphs=paras)}, "visualContainerObjects": vco})

    def insight(self, x, y, w, h, text, alert=False, size=None):
        self.accents.append((x, y, h, ORANGE if alert else PETROL_SOFT))
        return self.text(x, y, w, h, [[(text, size or 14, True, INK)]], card=CARD)

    def chart(self, vtype, x, y, w, h, title, subtitle, query, objects=None, filters=None, sort=None):
        vis = {"query": {"queryState": query},
               "objects": objects or {},
               "visualContainerObjects": {
                   "title": props(show=lit(True), text=lit(title), fontSize=lit(16.0), bold=lit(True), fontColor=color(INK),
                                  fontFamily=lit(FONT)),
                   "subTitle": props(show=lit(True), text=lit(subtitle), fontSize=lit(12.0), fontColor=color(SUB),
                                     fontFamily=lit(FONT))}}
        if sort:
            vis["query"]["sortDefinition"] = sort
        v = self.add(vtype, x, y, w, h, vis)
        if filters:
            for f in filters:
                self.nf += 1
                f["name"] = f"{self.id[:12]}f{self.nf:03d}"
            v["filterConfig"] = {"filters": filters}
        return v

    def image(self, x, y, w, h, name, title=None):
        vco = dict(NO_CHROME)
        if title:
            vco = {"title": props(show=lit(True), text=lit(title), fontSize=lit(16.0), bold=lit(True), fontColor=color(INK), fontFamily=lit(FONT)),
                   "background": props(show=lit(True), color=color(CARD), transparency=lit(0.0))}
        return self.add("image", x, y, w, h, {
            "objects": {"general": props(imageUrl=resource(name)), "imageScaling": props(imageScalingType=lit("Fit"))},
            "visualContainerObjects": vco})

    def write(self):
        d = PAGES / self.id
        if d.exists():
            shutil.rmtree(d)
        (d / "visuals").mkdir(parents=True)
        bg = f"bg_{self.id}.png"
        page = {"$schema": PAGE_SCHEMA, "name": self.id, "displayName": self.display, "displayOption": "FitToPage",
                "height": H, "width": W,
                "objects": {"background": props(image={"image": {"name": lit(bg), "url": resource(bg), "scaling": lit("Fit")}},
                                                transparency=lit(0.0)),
                            "outspace": props(color=color(PAGE_BG))}}
        (d / "page.json").write_text(json.dumps(page, indent=2))
        for v in self.visuals:
            (d / "visuals" / v["name"]).mkdir()
            (d / "visuals" / v["name"] / "visual.json").write_text(json.dumps(v, indent=2))


def labels(size=12.0, colour=INK):
    return {"labels": props(show=lit(True), fontSize=lit(size), color=color(colour), bold=lit(True), fontFamily=lit(FONT))}


def header(pg, section, title, lede):
    """Wine banner naming the data set on every page, then the page headline and its story."""
    pg.text(40, 18, 1206, 46, [[(DATASET, 20, True, "#FFFFFF"), (f"      {SCOPE}      {section}", 12, False, "#BDBDBD")]])
    pg.text(1250, 14, 330, 54, [[("Prepared by ", 12, False, "#BDBDBD"), ("Charity Umoh", 12, True, "#FFFFFF")],
                                [("Business Analyst, Business Intelligence", 12, False, "#FFFFFF")]])
    pg.text(40, 86, 1520, 48, [[(title, 22, True, ORANGE)]])
    if lede:
        pg.text(40, 130, 1520, 64, [[(lede, 14, False, SUB)]])


def kpi_card(pg, x, y, w, h, measure, label, size=30.0, colour=None):
    pg.add("cardVisual", x, y, w, h, {
        "query": {"queryState": {"Data": {"projections": [proj(mea("Stocks", measure))]}}},
        "objects": {
            "value": [{"properties": {"fontSize": lit(size), "bold": lit(True), "labelDisplayUnits": {"expr": {"Literal": {"Value": "1D"}}},
                                      "fontColor": color(colour or WINE), "fontFamily": lit(FONT)}, "selector": {"id": "default"}}],
            "label": [{"properties": {"fontSize": lit(13.0), "bold": lit(True), "fontColor": color(SUB), "textWrap": lit(True),
                                      "fontFamily": lit(FONT)}, "selector": {"id": "default"}},
                      {"properties": {"text": lit(label)}, "selector": {"metadata": f"Stocks.{measure}"}}],
            "accentBar": [{"properties": {"show": lit(True), "color": color(ORANGE), "position": lit("Bottom"), "width": lit(6)},
                           "selector": {"id": "default"}}],
            "fillCustom": [{"properties": {"show": lit(True), "fillColor": color(CARD), "transparency": lit(0.0)},
                            "selector": {"id": "default"}}],
            "shapeCustomRectangle": [{"properties": {"tileShape": lit("rectangleRoundedByPixel"), "rectangleRoundedCurve": lit(12)}}]},
        "visualContainerObjects": NO_CHROME})



S = "Stocks"
UP, UP_DEEP, DOWN, DOWN_DEEP = "#3FAE6A", "#1E7A45", "#E0574B", "#A3302A"


def paint(objs, entity, column, mapping):
    """Colour named categories, for example rises green and falls red."""
    for value, c in mapping.items():
        objs["dataPoint"].append({"properties": {"fill": color(c)}, "selector": scope(entity, column, value)})
    return objs


asc = lambda field: {"field": field, "direction": "Ascending"}  # noqa: E731
desc = lambda field: {"field": field, "direction": "Descending"}  # noqa: E731


def bars(entity=None, column=None, highlight=None, axis_end=None, axis_start=0.0, fill=PETROL_SOFT, hl=HL):
    objs = labels(12.0)
    objs["dataPoint"] = [{"properties": {"fill": color(fill)}}]
    if highlight is not None:
        objs["dataPoint"].append({"properties": {"fill": color(hl)}, "selector": scope(entity, column, highlight)})
    objs["valueAxis"] = props(show=lit(False), start=lit(axis_start), **({"end": lit(axis_end)} if axis_end else {}))
    objs["categoryAxis"] = props(fontSize=lit(12.0), labelColor=color(INK), fontFamily=lit(FONT), gridlineShow=lit(False))
    return objs


def named(field, name):
    p = proj(field)
    p["displayName"] = name
    return p


def text_filter(entity, prop, value):
    f = bool_filter(entity, prop, True)
    f["filter"]["Where"][0]["Condition"]["In"]["Values"] = [[lit(value)["expr"]]]
    return f


# ================================================================ Page 1  Market overview
p1 = Page("marketoverview001", "Market overview")
header(p1, "Market overview", "Four in five stocks ended higher, with 2015 the exception",
       "From January 2014 to December 2017, 81% of the 474 stocks in the four year comparison ended higher, and the median price gain "
       "was 47%. The equal weight price index rose 55%. In 2015, gains stalled across the group. Only 49% of stocks rose, and the "
       "median stock slipped 0.4%.")
for i, (m, label, c) in enumerate([("Ranked Stocks", "Stocks compared", None), ("Median Four Year Change", "Median price gain", None),
                                   ("Share That Rose", "Stocks that rose", None), ("Index Gain", "Equal weight gain", None)]):
    kpi_card(p1, 40 + i * 384, 196, 368, 104, m, label, colour=c)
import pandas as _pd
_segs = _pd.read_csv(ROOT / "data/model/index_segments.csv")[["segment", "direction"]].drop_duplicates()
line_objs = paint({"dataPoint": []}, "Index Segments", "segment",
                  {r.segment: (UP if r.direction == "Rising" else DOWN) for r in _segs.itertuples()})
line_objs.update({
             "lineStyles": props(strokeWidth=lit(3)),
             "categoryAxis": props(fontSize=lit(12.0), labelColor=color(INK), fontFamily=lit(FONT), gridlineShow=lit(False)),
             "valueAxis": props(fontSize=lit(12.0), labelColor=color(INK), fontFamily=lit(FONT), start=lit(80.0)),
             "legend": props(show=lit(False))})
p1.chart("lineChart", 40, 316, 1000, 556, "The index gained 55% over four years, with little movement in 2015",
         "Equal weight index of 474 stocks, 2 January 2014 = 100. Green for months that rose, red for months that fell",
         {"Category": {"projections": [dict(proj(col("Index Segments", "date")), active=True)]},
          "Series": {"projections": [proj(col("Index Segments", "segment"))]},
          "Y": {"projections": [named(mea(S, "Index Path"), "Index")]}},
         objects=line_objs)
p1.insight(40, 884, 1000, 94, "Starting at 100 in January 2014, the index ended that year at 117 and closed 2015 at 118. It then rose to 130 "
           "in 2016 and 155 in 2017.")
p1.chart("clusteredColumnChart", 1056, 316, 504, 272, "2015 was the only year the median stock fell",
         "Median price change of stocks in each year",
         {"Category": {"projections": [dict(proj(col("Stock Years", "year")), active=True)]},
          "Y": {"projections": [proj(mea(S, "Median Year Change"))]}},
         objects=bars("Stock Years", "year", 2015, axis_start=-0.05), sort={"sort": [asc(col("Stock Years", "year"))], "isDefaultSort": False})
p1.insight(1056, 598, 504, 84, "The median price change was +16.1% in 2014, −0.4% in 2015, +13.4% in 2016 and +15.3% in 2017.", alert=True)
p1.chart("clusteredColumnChart", 1056, 692, 504, 188, "Fewer than half of stocks rose in 2015",
         "Share of stocks that ended each year higher",
         {"Category": {"projections": [dict(proj(col("Stock Years", "year")), active=True)]},
          "Y": {"projections": [proj(mea(S, "Share Up In Year"))]}},
         objects=bars("Stock Years", "year", 2015, axis_end=1.1), sort={"sort": [asc(col("Stock Years", "year"))], "isDefaultSort": False})
p1.insight(1056, 890, 504, 88, "The share fell from 81% in 2014 to 49% in 2015, then recovered to 75% in both 2016 and 2017.")

# ================================================================ Page 2  Leaders and laggards
p2 = Page("leaderslaggards02", "Leaders and laggards")
header(p2, "Leaders and laggards", "NVIDIA gained 1,120%, and energy made up six of the ten biggest declines",
       "The ten strongest performers each more than tripled in price, led by NVIDIA at +1,120%, Broadcom at +388% and Electronic Arts "
       "at +360%. At the other end, the ten weakest stocks each lost more than half their value. Six were oil and gas producers or "
       "oilfield service companies.")
p2.chart("clusteredBarChart", 40, 196, 752, 676, "NVIDIA was the clear leader",
         "Ten largest price changes, January 2014 to December 2017",
         {"Category": {"projections": [dict(proj(col(S, "symbol")), active=True)]}, "Y": {"projections": [proj(mea(S, "Four Year Change"))]}},
         objects=bars(S, "symbol", "NVDA", fill=WINE), filters=[text_filter(S, "ranking_group", "Top 10")],
         sort={"sort": [desc(mea(S, "Four Year Change"))], "isDefaultSort": False})
p2.insight(40, 884, 752, 94, "Its share price ended the period at about 12 times its starting level. Broadcom and Electronic Arts "
           "followed, with gains of 388% and 360%.", alert=True)
p2.chart("clusteredBarChart", 808, 196, 752, 676, "Chesapeake Energy and Range Resources fell the most",
         "Ten largest price falls, January 2014 to December 2017",
         {"Category": {"projections": [dict(proj(col(S, "symbol")), active=True)]}, "Y": {"projections": [proj(mea(S, "Four Year Change"))]}},
         objects=bars(S, "symbol", "CHK", fill=PETROL_SOFT, hl=HL), filters=[text_filter(S, "ranking_group", "Bottom 10")],
         sort={"sort": [asc(mea(S, "Four Year Change"))], "isDefaultSort": False})
p2.insight(808, 884, 752, 94, "Chesapeake declined 85% and Range Resources fell 79%. Mattel, down 68%, and Viacom, down 65%, "
           "recorded the largest declines outside energy.")

# ================================================================ Page 4  Risk of losing money
MI, HP = "Market Index", "Holding Periods"


def in_filter(entity, prop, values):
    f = bool_filter(entity, prop, values[0])
    f["filter"]["Where"][0]["Condition"]["In"]["Values"] = [[lit(v)["expr"]] for v in values]
    return f


def cols(highlight=None, entity=None, column=None, fill=WINE, axis_start=None, axis_end=None, size=12.0):
    o = bars(entity, column, highlight, axis_end=axis_end, axis_start=axis_start if axis_start is not None else 0.0, fill=fill)
    o["labels"] = labels(size)["labels"]
    if axis_start is None:
        o["valueAxis"] = props(show=lit(False))
    return o


p4 = Page("riskoflosing04", "Risk of losing money")
header(p4, "Risk of losing money", "Losses were common along the way, even in a rising market",
       "The index fell 15% from its high in August 2015 to its low in February 2016, and the typical stock fell 32% from its own "
       "high at some point. Holding longer cut the risk: the index lost money over 14% of one year periods and none of the two "
       "year periods.")
for i_, (m, label) in enumerate([("Index Drawdown", "Largest index fall"), ("Median Stock Fall", "Typical stock fall from its high"),
                                 ("Share That Halved", "Stocks that halved from a high"),
                                 ("One Year Stock Loss Chance", "Single stock loss chance, 1 year")]):
    kpi_card(p4, 40 + i_ * 384, 196, 368, 104, m, label)
dd_objs = {"dataPoint": [{"properties": {"fill": color(WINE)}}, {"properties": {"fill": color(WINE)}, "selector": {"metadata": "Stocks.Index Drawdown"}}], "lineStyles": props(strokeWidth=lit(2)),
           "categoryAxis": props(fontSize=lit(12.0), labelColor=color(INK), fontFamily=lit(FONT)),
           "valueAxis": props(fontSize=lit(12.0), labelColor=color(INK), fontFamily=lit(FONT)), "legend": props(show=lit(False))}
p4.chart("lineChart", 40, 316, 1000, 272, "The index fell 15% from August 2015 to February 2016",
         "How far the equal weight index sat below its previous high each day",
         {"Category": {"projections": [dict(proj(col(MI, "date")), active=True)]}, "Y": {"projections": [proj(mea(S, "Index Drawdown"))]}},
         objects=dd_objs)
p4.insight(40, 598, 1000, 84, "The index peaked at 123 on 17 August 2015 and hit 104 on 11 February 2016, 15% lower. At that low, 45% of "
           "stocks were below their January 2014 price. The index did not regain its high until 7 June 2016.", alert=True)
p4.chart("clusteredColumnChart", 40, 692, 1000, 206, "Most stocks gained, but 92 lost money over four years",
         "Number of stocks by four year price change",
         {"Category": {"projections": [dict(proj(col(S, "gain_band")), active=True)]}, "Y": {"projections": [proj(mea(S, "Ranked Stocks"))]}},
         objects=cols("Lost over half", S, "gain_band"), filters=[bool_filter(S, "ranked", True)],
         sort={"sort": [asc(col(S, "gain_band"))], "isDefaultSort": False})
p4.insight(40, 908, 1000, 70, "155 stocks rose by up to 50% and 144 by 50% to 100%. 83 more than doubled, while 82 lost up to half "
           "and 10 lost more than half.")
hold_objs = cols()
hold_objs["dataPoint"] = [{"properties": {"fill": color(WINE)}, "selector": {"metadata": f"{S}.Index Loss Chance"}},
                          {"properties": {"fill": color(HL)}, "selector": {"metadata": f"{S}.Stock Loss Chance"}}]
hold_objs["legend"] = props(show=lit(True), position=lit("Top"), labelColor=color(INK), fontSize=lit(12.0), fontFamily=lit(FONT))
p4.chart("clusteredColumnChart", 1056, 316, 504, 272, "Holding longer cut the chance of a loss",
         "Share of holding periods that ended lower, by length held",
         {"Category": {"projections": [dict(proj(col(HP, "holding_period")), active=True)]},
          "Y": {"projections": [named(mea(S, "Index Loss Chance"), "Index"), named(mea(S, "Stock Loss Chance"), "Single stock")]}},
         objects=hold_objs, sort={"sort": [asc(col(HP, "holding_period"))], "isDefaultSort": False})
p4.insight(1056, 598, 504, 84, "Held a year, the index lost money 14% of the time and a single stock 34%. Held two years: 0% "
           "against 31%.", size=13)
p4.chart("clusteredColumnChart", 1056, 692, 504, 206, "Calmer stocks gained more than volatile ones",
         "Median four year change, stocks in four equal groups by volatility",
         {"Category": {"projections": [dict(proj(col(S, "volatility_group")), active=True)]},
          "Y": {"projections": [proj(mea(S, "Median Four Year Change"))]}},
         objects=cols("Most volatile quarter", S, "volatility_group"), filters=[bool_filter(S, "ranked", True)],
         sort={"sort": [asc(col(S, "volatility_group"))], "isDefaultSort": False})
p4.insight(1056, 908, 504, 70, "Calmest quarter: up 51%, 97% ended higher. Most volatile: up 15%, 52% ended "
           "higher.", alert=True, size=13)

# ================================================================ Page 5  Trading activity and new companies
p5 = Page("tradingactiv05", "Trading and new companies")
header(p5, "Trading activity and new companies", "Trading surged on the days the market fell hardest",
       "An average of 2.1 billion shares traded each day. The two busiest days, 24 August 2015 and 24 June 2016, were also the two "
       "biggest daily falls in the index. 22 companies joined the data partway through the four years.")
for i_, (m, label) in enumerate([("Average Daily Volume", "Shares traded per day"), ("Busiest Day Volume", "Busiest day, 24 August 2015"),
                                 ("Index Volatility", "Index volatility, four years"), ("Companies Joined", "Companies that joined")]):
    kpi_card(p5, 40 + i_ * 384, 196, 368, 104, m, label)
mv = cols(axis_start=0.0)
mv["valueAxis"] = props(show=lit(True), start=lit(0.0), fontSize=lit(12.0), labelColor=color(INK), fontFamily=lit(FONT))
mv["labels"] = props(show=lit(False))
mv["categoryAxis"] = props(fontSize=lit(12.0), labelColor=color(INK), fontFamily=lit(FONT), gridlineShow=lit(False))
p5.chart("clusteredColumnChart", 40, 316, 1000, 272, "Trading peaked in January 2016, during the market fall",
         "Average shares traded per day in each month, billions",
         {"Category": {"projections": [dict(proj(col(MI, "month")), active=True)]}, "Y": {"projections": [proj(mea(S, "Average Daily Volume"))]}},
         objects=mv, sort={"sort": [asc(col(MI, "month"))], "isDefaultSort": False})
p5.insight(40, 598, 1000, 84, "Daily trading averaged 3.1 billion shares in January 2016 and 2.9 billion in February, against 2.0 "
           "billion in 2014. It fell back to 2.0 billion in 2017 as prices rose steadily.", alert=True)
p5.chart("clusteredColumnChart", 40, 692, 1000, 206, "2017 was the calmest year by far",
         "Index volatility in each year: how much the index moved day to day, annualised",
         {"Category": {"projections": [dict(proj(col(MI, "year")), active=True)]}, "Y": {"projections": [proj(mea(S, "Index Volatility"))]}},
         objects=cols(2017, MI, "year"), sort={"sort": [asc(col(MI, "year"))], "isDefaultSort": False})
p5.insight(40, 908, 1000, 70, "Volatility rose from 12% in 2014 to 15% in 2015 and 14% in 2016, then halved to 7% in 2017.")
busy = cols("24 Aug 2015", MI, "busy_label", axis_start=0.0)
busy["valueAxis"] = props(show=lit(False), start=lit(0.0))
p5.chart("clusteredBarChart", 1056, 316, 504, 272, "Four of the five busiest days were falling days",
         "Shares traded on the five busiest days, billions",
         {"Category": {"projections": [dict(proj(col(MI, "busy_label")), active=True)]}, "Y": {"projections": [proj(mea(S, "Day Volume"))]}},
         objects=busy, filters=[in_filter(MI, "busiest_rank", [1, 2, 3, 4, 5])],
         sort={"sort": [desc(mea(S, "Day Volume"))], "isDefaultSort": False})
p5.insight(1056, 598, 504, 84, "24 Aug 2015: index down 4.1% on 4.6bn shares. 24 Jun 2016: down 3.7% on 4.4bn. Only 10 "
           "Nov 2016 rose.", size=13)
p5.chart("clusteredColumnChart", 1056, 692, 504, 206, "22 companies joined during the four years",
         "Companies whose prices start after 2 January 2014, by year",
         {"Category": {"projections": [dict(proj(col(S, "join_year")), active=True)]}, "Y": {"projections": [proj(mea(S, "Companies Joined"))]}},
         objects=cols(2015, S, "join_year"), filters=[bool_filter(S, "joined", True)],
         sort={"sort": [asc(col(S, "join_year"))], "isDefaultSort": False})
p5.insight(1056, 908, 504, 70, "5 joined in 2014, 7 in 2015, 4 in 2016, 6 in 2017. None that left are in the "
           "data.", alert=True, size=13)

# ================================================================ Page 3  Findings
p3 = Page("findingsactions003", "Findings and actions")
header(p3, "Findings and proposed actions", "What to investigate next", "")
pairs = [
    ("Most stocks gained over four years, while gains stalled in 2015.",
     "Use the equal weight price index as a reference for the 474 stock comparison. Break 2015 down by month and track the "
     "share of stocks rising to see when the weakness spread."),
    ("Energy accounted for six of the ten largest declines.",
     "Add sector classifications. Compare median price changes and the share of stocks falling in each sector to see whether "
     "energy weakness extended beyond the bottom ten."),
    ("The index fell 15% in six months, and a single stock lost money over a year 34% of the time.",
     "Report risk next to return. Track the fall from the previous high and the chance of a loss alongside gains, and judge "
     "holdings over two years or more."),
    ("Trading spiked on the biggest falling days, and calmer stocks gained more than volatile ones.",
     "Watch daily trading volume as an early sign of stress, and compare each stock's volatility with its return before "
     "ranking it."),
    ("Some histories were incomplete or unadjusted, and no companies that left the index are in the data.",
     "Add the companies that left the index and verify split and spin off adjustments before recalculating the rankings.")]
p3.text(40, 142, 600, 36, [[("Finding", 18, True, ORANGE)]])
p3.text(660, 142, 900, 36, [[("Proposed next step", 18, True, ORANGE)]])
y = 180
for f, a in pairs:
    p3.text(40, y, 600, 96, [[(f, 15, True, INK)]], card=CARD)
    p3.accents.append((40, y, 96, ORANGE))
    p3.text(660, y, 900, 96, [[(a, 15, True, INK)]], card=CARD)
    y += 104
p3.text(40, y + 8, 1520, 140, [[("How I built it", 20, True, ORANGE)],
                               [("I used Python to review 497,472 daily price records and prepare company level results, annual "
                                 "comparisons, the daily equal weight price index, volatility, falls from previous highs, loss chances by "
                                 "holding period and daily trading volume. I loaded those tables into Power BI with Power Query, used DAX "
                                 "for the reported measures, and checked every figure against Python and SQL.", 15, False, INK)]], card=CARD)
p3.text(40, y + 156, 1520, 128, [[("Reporting note", 20, True, ORANGE)],
                                 [("Price changes use closing prices and exclude dividends. The rankings, index and risk measures use "
                                   "474 stocks with a complete, comparable price history. The index starts at 100 on 2 January 2014. The "
                                   "data only holds companies in the index at the end of 2017.", 15, False, INK)]], card=CARD)
# ================================================================ Theme, report.json, pages.json
PAGES.mkdir(parents=True, exist_ok=True)
for old in PAGES.iterdir():
    if old.is_dir():
        shutil.rmtree(old)
ALL = (p1, p2, p4, p5, p3)
for pg in ALL:
    pg.write()
(PAGES / "pages.json").write_text(json.dumps({
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
    "pageOrder": [p.id for p in ALL], "activePageName": p1.id}, indent=2))
RES.mkdir(parents=True, exist_ok=True)
for f in RES.iterdir():
    f.unlink()
theme = {
    "name": THEME,
    "dataColors": [WINE, ROSE, HL, GREY_LIGHT, GREY_DARK, "#8A6D2A"],
    "background": CARD, "foreground": INK, "tableAccent": ORANGE,
    "textClasses": {"label": {"fontFace": FONT, "color": INK, "fontSize": 12},
                    "title": {"fontFace": FONT, "color": INK, "fontSize": 16},
                    "callout": {"fontFace": FONT, "color": WINE, "fontSize": 24}},
    "visualStyles": {"*": {"*": {
        "background": [{"show": True, "color": {"solid": {"color": CARD}}, "transparency": 0}],
        "border": [{"show": True, "color": {"solid": {"color": BORDER}}, "radius": 12, "width": 1}],
        "dropShadow": [{"show": True, "color": {"solid": {"color": PETROL_DEEP}}, "transparency": 40, "position": "Outer",
                        "preset": "Custom", "shadowBlur": 16, "shadowDistance": 3, "angle": 90}],
        "visualHeader": [{"show": False}],
        "padding": [{"top": 12, "bottom": 8, "left": 14, "right": 14}],
        "valueAxis": [{"gridlineColor": {"solid": {"color": "#555555"}}, "labelColor": {"solid": {"color": INK}}}],
        "categoryAxis": [{"labelColor": {"solid": {"color": INK}}}]}}},
}
(RES / THEME).write_text(json.dumps(theme, indent=2))
from make_background import draw_background
for pg in ALL:
    draw_background(RES / f"bg_{pg.id}.png", pg.accents)
rep = json.loads((DEFN / "report.json").read_text())
rep["themeCollection"]["customTheme"] = {"name": THEME, "reportVersionAtImport": rep["themeCollection"]["baseTheme"]["reportVersionAtImport"],
                                         "type": "RegisteredResources"}
rep["resourcePackages"] = [p for p in rep["resourcePackages"] if p["name"] != "RegisteredResources"] + [{
    "name": "RegisteredResources", "type": "RegisteredResources", "items": [{"name": THEME, "path": THEME, "type": "CustomTheme"}]
             + [{"name": f"bg_{pg.id}.png", "path": f"bg_{pg.id}.png", "type": "Image"} for pg in ALL]}]
(DEFN / "report.json").write_text(json.dumps(rep, indent=2))
print("report written")
