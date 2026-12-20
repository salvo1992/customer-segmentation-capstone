"""Generate the self-contained capstone notebook from readable sections."""
from pathlib import Path
import nbformat as nbf

root = Path(__file__).parent
cells = []
def md(text):
    cells.append(nbf.v4.new_markdown_cell(text.strip()))
def code(text, tags=None):
    cells.append(nbf.v4.new_code_cell(text.strip(), metadata={"tags": tags or []}))

md("""
# Customer Segmentation Study
**Salvatore Di Maria | Data Analysis Capstone**

A reproducible study of Online Retail II (UK-based online gift retailer, December 2009–December 2011).

**Business questions**
1. Which customers and clusters account for at least 80% of modeled merchandise sales?
2. How large are the Champions and At Risk segments?
3. Which differentiated campaigns should the retailer test?

**Data source:** D. Chen (2012), [Online Retail II, UCI](https://doi.org/10.24432/C5CG6D), CC BY 4.0. No external customer data is used. The analysis covers all countries in the supplied workbook, not just UK residents.
""")
md("""
## 1. Setup and extraction
Use the original two-sheet workbook. Read it with pandas, concatenate the sheets, and normalize column names. The local ZIP is preferred; otherwise download the exact supplied URL. The installation cell is intended for Colab or Jupyter.
""")
code("""%pip install -q pandas==2.2.3 numpy==2.3.5 scikit-learn==1.8.0 openpyxl==3.1.5 plotly==7.2.0 dash==4.5.2""",["install"])
code("""
from pathlib import Path
from urllib.request import urlretrieve
from zipfile import ZipFile
from io import BytesIO
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score
from threadpoolctl import threadpool_limits
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, dcc, html, Input, Output
from IPython.display import display

DATA_URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
DATA_PATH = Path("data/raw/online_retail_ii.zip")
OUTPUT = Path("outputs")
OUTPUT.mkdir(exist_ok=True)
SEED = 42

def read_transactions(path=DATA_PATH):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        urlretrieve(DATA_URL, path)
    with ZipFile(path) as archive:
        workbook = next(name for name in archive.namelist() if name.lower().endswith(".xlsx"))
        sheets = pd.read_excel(BytesIO(archive.read(workbook)), sheet_name=None)
    display(pd.DataFrame({"Sheet": list(sheets), "Rows": [len(s) for s in sheets.values()]}))
    return pd.concat(sheets.values(), ignore_index=True)

raw = read_transactions()
print(f"Raw transactions: {len(raw):,} | Columns: {raw.shape[1]}")
display(raw.isna().sum().to_frame("Missing values"))
""",["extract"])
md("""
## 2. ETL and data quality
Each row is an invoice line, not necessarily a customer or an order. We retain genuine alphanumeric item codes; exclude known fees, adjustments, vouchers and test products; and keep a row-by-row reason count.

A cancellation invoice (prefix C) or negative quantity is excluded from purchase RFM. We calculate the value of negative-quantity merchandise returns from rows captured before excluding missing or invalid customer IDs. Positive prices and quantities are required for sales. Missing IDs cannot be imputed reliably, so anonymous sales are excluded from segmentation but counted for coverage.

**Revenue definition:** gross merchandise sales (GBP), after exact duplicate removal, not accounting revenue or profit. Returns are reported separately and are not subtracted from the primary RFM monetary value. Exact duplicates have no line ID, so their removal is an explicit assumption.
""")
code("""
def clean_transactions(raw):
    df = raw.rename(columns={"Invoice": "InvoiceNo", "Price": "UnitPrice", "Customer ID": "CustomerID"}).copy()
    required = ["InvoiceNo", "StockCode", "Description", "Quantity", "InvoiceDate", "UnitPrice", "CustomerID", "Country"]
    assert set(required).issubset(df)
    audit = []
    def remove(label, mask):
        nonlocal df
        audit.append((label, int(mask.sum())))
        df = df.loc[~mask].copy()

    remove("Exact duplicate rows", df.duplicated())
    df["InvoiceNo"] = df["InvoiceNo"].astype("string").str.strip().str.upper()
    df["StockCode"] = df["StockCode"].astype("string").str.strip().str.upper()
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce")
    df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce")
    df["UnitPrice"] = pd.to_numeric(df["UnitPrice"], errors="coerce")
    df["CustomerID"] = pd.to_numeric(df["CustomerID"], errors="coerce")
    invalid = df[["InvoiceNo", "StockCode", "InvoiceDate", "Quantity", "UnitPrice"]].isna().any(axis=1)
    remove("Invalid or missing transaction fields", invalid)
    # These codes are administrative, not physical product sales.
    admin = {"POST", "DOT", "M", "C2", "C3", "D", "S", "BANK CHARGES", "ADJUST", "ADJUST2", "AMAZONFEE", "CRUK", "B"}
    non_merch = df["StockCode"].isin(admin) | df["StockCode"].str.startswith(("GIFT_", "TEST"), na=False)
    remove("Administrative / voucher / test codes", non_merch)
    remove("Non-positive unit prices or zero quantity", (df["UnitPrice"] <= 0) | (df["Quantity"] == 0))
    df["TotalSpend"] = df["Quantity"] * df["UnitPrice"]
    cancelled = df["InvoiceNo"].str.startswith("C", na=False) | (df["Quantity"] < 0)
    returns = df.loc[cancelled].copy()
    remove("Cancelled / negative quantity lines", cancelled)
    all_gross = float(df["TotalSpend"].sum())
    anonymous = df["CustomerID"].isna() | (df["CustomerID"] <= 0) | (df["CustomerID"] % 1 != 0)
    anonymous_gross = float(df.loc[anonymous, "TotalSpend"].sum())
    remove("Missing or invalid customer IDs", anonymous)
    df["CustomerID"] = df["CustomerID"].astype("int64")
    audit.append(("Retained purchase lines", len(df)))
    assert sum(count for _, count in audit) == len(raw)
    assert (df["TotalSpend"] > 0).all() and df["CustomerID"].notna().all()
    return df, pd.DataFrame(audit, columns=["Stage", "Rows"]), {
        "all_gross": all_gross, "anonymous_gross": anonymous_gross,
        "negative_returns_gbp": float(-returns.loc[returns["Quantity"] < 0, "TotalSpend"].sum()),
        "cancelled_lines": len(returns)
    }

sales, audit, coverage = clean_transactions(raw)
display(audit)
print(f"Identified gross sales: £{sales.TotalSpend.sum():,.2f}")
print(f"All eligible gross sales: £{coverage['all_gross']:,.2f}")
print(f"Anonymous sales: £{coverage['anonymous_gross']:,.2f}")
print(f"Observed negative-quantity returns: £{coverage['negative_returns_gbp']:,.2f}")
""",["clean"])
md("""
## 3. Exploratory analysis and feature engineering
RFM converts transactions into one row per customer:
- **Recency (R):** days since the most recent purchase, using the day after the last observed purchase as the reference date. Lower is better.
- **Frequency (F):** number of distinct purchase invoices (not product lines).
- **Monetary (M):** sum of Quantity × UnitPrice for eligible purchases.

Inspect distributions and medians; retain genuine high-value customers. Log1p compresses long right tails without deleting legitimate high spenders.
""")
code("""
reference_date = sales["InvoiceDate"].max().normalize() + pd.Timedelta(days=1)

def make_rfm(sales, reference_date):
    customers = sales.groupby("CustomerID").agg(
        LastPurchase=("InvoiceDate", "max"),
        Frequency=("InvoiceNo", "nunique"),
        Monetary=("TotalSpend", "sum"),
        MedianUnitPrice=("UnitPrice", "median"),
    )
    customers["Recency"] = (reference_date - customers["LastPurchase"].dt.normalize()).dt.days
    return customers

rfm = make_rfm(sales, reference_date)
features = ["Recency", "Frequency", "Monetary"]
assert np.isclose(rfm["Monetary"].sum(), sales["TotalSpend"].sum())
assert (rfm[features] > 0).all().all()
print("Reference date:", reference_date.date())
display(rfm[features].describe().round(2))
display(rfm[features].skew().round(2).to_frame("Skewness"))
""",["rfm"])
md("""
## 4. Clustering method and validation
K-means partitions customers into K groups by minimizing within-cluster squared Euclidean distances to centroids. We use only log-transformed RFM variables, then apply StandardScaler so pounds, days and invoice counts do not dominate because of their units.

Compare K=2–6 with inertia and silhouette score (range −1 to 1). We choose the highest silhouette among K=3–6 to allow at least three actionable groups, with K=2 shown as a baseline. This is a declared, business-driven restriction, not a supervised accuracy measure. The seed and 20 initializations help reproducibility. Silhouette uses a fixed random sample of up to 3,000 customers for speed.
""")
code("""
def cluster_customers(rfm):
    transformed = np.log1p(rfm[features])
    scaler = StandardScaler()
    X = scaler.fit_transform(transformed)
    experiments, models = [], {}
    with threadpool_limits(limits=2):
        for k in range(2, 7):
            model = KMeans(n_clusters=k, random_state=SEED, n_init=20)
            labels = model.fit_predict(X)
            score = silhouette_score(X, labels, sample_size=min(3000, len(X)), random_state=SEED)
            experiments.append({"K": k, "Inertia": model.inertia_, "Silhouette": score})
            models[k] = model
    metrics = pd.DataFrame(experiments)
    k = int(metrics.loc[metrics["K"] >= 3].sort_values(["Silhouette", "K"], ascending=[False, True]).iloc[0]["K"])
    return X, scaler, models[k], metrics, k

X, scaler, model, metrics, selected_k = cluster_customers(rfm)
rfm["Cluster"] = model.labels_
display(metrics.round(4))
print("Selected K:", selected_k)
""",["cluster"])
md("""
## 5. Cluster profiles and business labels
K-means assigns arbitrary integer labels; we name groups after comparing their RFM medians. Champions have the strongest combined low-recency, high-frequency, high-spend profile. At Risk is the highest-recency group excluding Champions; this describes inactivity, not a validated prediction of churn. For the two remaining groups, use descriptive labels reflecting observed purchasing behavior (not predictions).
""")
code("""
def name_clusters(rfm):
    medians = rfm.groupby("Cluster")[features].median()
    strength = medians["Recency"].rank(ascending=False) + medians["Frequency"].rank() + medians["Monetary"].rank()
    champions = strength.idxmax()
    at_risk = medians.drop(index=champions)["Recency"].idxmax()
    names = {int(champions): "Champions", int(at_risk): "At Risk"}
    remaining = medians.drop(index=[champions, at_risk]).sort_values("Monetary", ascending=False)
    for i, cluster in enumerate(remaining.index, start=1):
        names[int(cluster)] = {1: "Cooling regulars", 2: "Recent light buyers"}.get(i, f"Core group {i}")
    return names

names = name_clusters(rfm)
rfm["Segment"] = rfm["Cluster"].map(names)

# Product-price and catalog-newness proxies, kept OUT of the clustering features.
price_benchmark = float(sales["UnitPrice"].median())
product_first_seen = sales.groupby("StockCode")["InvoiceDate"].transform("min")
warmup_end = sales["InvoiceDate"].min() + pd.Timedelta(days=30)
profile_lines = sales[["CustomerID", "UnitPrice", "InvoiceDate"]].copy()
profile_lines["LowPrice"] = profile_lines["UnitPrice"] <= price_benchmark
profile_lines["RecentlyObserved"] = ((sales["InvoiceDate"] - product_first_seen).dt.days < 30).astype(float)
# Exclude the first 30 days: a product already sold before the dataset began could look new.
profile_lines.loc[profile_lines["InvoiceDate"] < warmup_end, "RecentlyObserved"] = np.nan
proxies = profile_lines.groupby("CustomerID")[["LowPrice", "RecentlyObserved"]].mean()
rfm = rfm.join(proxies)
summary = rfm.groupby("Segment").agg(
    Customers=("Monetary", "size"), GrossSales=("Monetary", "sum"),
    MedianRecency=("Recency", "median"), MedianFrequency=("Frequency", "median"),
    MedianMonetary=("Monetary", "median"), MedianUnitPrice=("MedianUnitPrice", "median"),
    LowPriceShare=("LowPrice", "mean"), NewItemShare=("RecentlyObserved", "mean"),
    NewItemCoverage=("RecentlyObserved", "count")
).sort_values("GrossSales", ascending=False)
summary["CustomerShare"] = summary["Customers"] / len(rfm)
summary["RevenueShare"] = summary["GrossSales"] / rfm["Monetary"].sum()
summary["CumulativeRevenueShare"] = summary["RevenueShare"].cumsum()
display(summary.round(3))
print(f"Low-price line benchmark: £{price_benchmark:.2f} per unit")
""",["profile"])
md("""
## 6. Answer the strategic questions
The 80% threshold is measured exactly by sorting individual customers by gross spend and finding the minimum number needed to cross 80%. Separately, rank entire clusters by gross sales and identify the smallest prefix reaching 80%; a whole-cluster target may overshoot.

The primary denominator is eligible identified merchandise gross sales. We also calculate the threshold against all eligible merchandise gross sales (including anonymous purchases) as a sensitivity check. Anonymous customer sales and returns prevent equating this with total accounting revenue. We disclose the fraction of all eligible gross sales covered by customer IDs.

Lower-priced purchases and recently observed items are behavioral proxies, not evidence of price elasticity or a preference for fashion. Small between-cluster differences should be treated as weak evidence. A/B tests are proposed, not forecast outcomes.
""")
code("""
ranked = rfm.sort_values("Monetary", ascending=False).copy()
ranked["CumulativeRevenueShare"] = ranked["Monetary"].cumsum() / ranked["Monetary"].sum()
n80 = int(np.searchsorted(ranked["CumulativeRevenueShare"].to_numpy(), 0.8) + 1)
clusters80 = int(np.searchsorted(summary["CumulativeRevenueShare"].to_numpy(), 0.8) + 1)
top_clusters = summary.head(clusters80)
all_target = 0.8 * coverage["all_gross"]
all_n80 = int(np.searchsorted(ranked["Monetary"].cumsum().to_numpy(), all_target) + 1) if ranked["Monetary"].sum() >= all_target else None
all_k80 = int(np.searchsorted(summary["GrossSales"].cumsum().to_numpy(), all_target) + 1) if summary["GrossSales"].sum() >= all_target else None
top_customer_mix = ranked.head(n80).groupby("Segment")["Monetary"].agg(["size", "sum"]).sort_values("sum", ascending=False)
identified_coverage = rfm["Monetary"].sum() / coverage["all_gross"]

print(f"80% threshold: {n80:,} customers ({n80/len(rfm):.1%}), yielding {ranked.iloc[n80-1]['CumulativeRevenueShare']:.2%} of identified gross sales.")
print(f"Whole-cluster threshold: {', '.join(top_clusters.index)} ({top_clusters.RevenueShare.sum():.1%} of identified sales).")
print(f"Coverage of all eligible gross sales: {identified_coverage:.1%}")
if all_n80 is not None:
    print(f"To reach 80% of ALL eligible gross sales (including anonymous purchases): {all_n80:,} identified customers ({all_n80/len(rfm):.1%}); whole clusters: {', '.join(summary.head(all_k80).index)} ({summary.head(all_k80).GrossSales.sum()/coverage['all_gross']:.1%} of all eligible gross sales).")
else:
    print("Identified customers cannot reach 80% of all eligible gross sales.")
display(top_customer_mix.rename(columns={"size":"Customers", "sum":"GrossSales"}).round(2))
for segment in ["Champions", "At Risk"]:
    print(f"{segment}: {summary.loc[segment, 'Customers']:,} customers ({summary.loc[segment, 'CustomerShare']:.1%}); median recency {summary.loc[segment, 'MedianRecency']:.0f} days.")

price_group = summary["LowPriceShare"].idxmax()
new_group = summary["NewItemShare"].idxmax()
print(f"Highest low-price line share: {price_group} ({summary.loc[price_group, 'LowPriceShare']:.1%}).")
print(f"Highest newly observed item share: {new_group} ({summary.loc[new_group, 'NewItemShare']:.1%}).")
print(f"Proxy ranges: low price {summary.LowPriceShare.min():.1%}–{summary.LowPriceShare.max():.1%}; new items {summary.NewItemShare.min():.1%}–{summary.NewItemShare.max():.1%}.")
print("Test value bundles for the low-price proxy group and early-access product launches for the new-item proxy group. If groups overlap, randomize campaign exposure rather than claiming distinct personas.")

# Export aggregate results only, without individual customer identifiers.
summary.to_csv(OUTPUT / "cluster_summary.csv")
audit.to_csv(OUTPUT / "etl_audit.csv", index=False)
metrics.to_csv(OUTPUT / "model_selection.csv", index=False)
top_customer_mix.to_csv(OUTPUT / "top_80_customer_mix.csv")
import json
facts = {
    "raw_rows": len(raw), "purchase_lines": len(sales), "customers": len(rfm),
    "gross_sales": float(rfm.Monetary.sum()), "identified_coverage": float(identified_coverage),
    "reference_date": str(reference_date.date()), "k": selected_k,
    "silhouette": float(metrics.loc[metrics.K == selected_k, "Silhouette"].iloc[0]),
    "n80": n80, "top80_share": float(n80 / len(rfm)),
    "top80_revenue": float(ranked.iloc[n80-1]["CumulativeRevenueShare"]),
    "whole_clusters": top_clusters.index.tolist(), "whole_cluster_revenue": float(top_clusters.RevenueShare.sum()),
    "all_n80": all_n80, "all_whole_clusters": summary.head(all_k80).index.tolist() if all_k80 else [], "all_whole_cluster_share": float(summary.head(all_k80).GrossSales.sum()/coverage["all_gross"]) if all_k80 else None,
    "price_benchmark": price_benchmark, "price_group": price_group, "new_group": new_group, **coverage
}
(OUTPUT / "facts.json").write_text(json.dumps(facts, indent=2))
""",["business"])
md("""
## 7. Interactive dashboard (Plotly & Dash)
A single selector highlights a customer segment. The Pareto curve is kept company-wide within the identified-sale scope, so changing the filter never changes its denominator. The profile chart uses medians and the segment detail retains actual GBP values. No customer identifiers are exposed.
""")
code("""
PALETTE = ["#147D80", "#E0A14A", "#4361A0", "#A45D72", "#6F8F59", "#7B70AC"]
COLORS = dict(zip(summary.index, PALETTE))
BACKGROUND = "#F2F5F7"
INK = "#162B3A"

TEAL, GOLD, BLUE, ROSE = PALETTE[:4]
config = {"responsive": True, "displayModeBar": False, "scrollZoom": False}

def style_fig(fig):
    fig.update_layout(template="plotly_white", margin=dict(l=12, r=16, t=18, b=12),
                      font=dict(family="Arial", color=INK, size=12),
                      showlegend=False, dragmode=False)
    fig.update_xaxes(automargin=True, fixedrange=True)
    fig.update_yaxes(automargin=True, fixedrange=True)
    return fig

def pareto_figure():
    x = np.arange(1, len(ranked)+1)/len(ranked)
    y = ranked["CumulativeRevenueShare"]
    fig = go.Figure(go.Scatter(x=x, y=y, mode="lines", line=dict(color=TEAL, width=3),
                              hovertemplate="%{x:.1%} of customers<br>%{y:.1%} of sales<extra></extra>"))
    fig.add_hline(y=.8, line_dash="dash", line_color=GOLD)
    fig.add_vline(x=x[n80-1], line_dash="dot", line_color=BLUE)
    fig.add_scatter(x=[x[n80-1]], y=[y.iloc[n80-1]], mode="markers",
                    marker=dict(size=11, color=BLUE), hovertemplate=f"{n80:,} customers<extra></extra>")
    fig.update_xaxes(title="Customers by spend", tickformat=".0%", nticks=6)
    fig.update_yaxes(title="Identified sales", tickformat=".0%", range=[0,1.05])
    return style_fig(fig)

def share_chart(measures, limit):
    fig = go.Figure()
    for field, label, color in measures:
        fig.add_bar(y=summary.index, x=summary[field], name=label, orientation="h",
                    marker_color=color, texttemplate="%{x:.1%}", textposition="outside",
                    textfont_size=12, cliponaxis=False,
                    hovertemplate=label+"<br>%{y}: %{x:.2%}<extra></extra>")
    fig.update_layout(barmode="group", bargap=.32)
    fig.update_xaxes(range=[0,limit], tickformat=".0%", nticks=4)
    fig.update_yaxes(autorange="reversed", tickmode="array", tickvals=summary.index,
                     ticktext=[s.replace(" light ", "<br>light ") for s in summary.index])
    return style_fig(fig).update_layout(margin_r=44)

shares = [("CustomerShare","Customers",BLUE), ("RevenueShare","Identified sales",TEAL)]
proxies = [("LowPriceShare","Low price",GOLD), ("NewItemShare","Recently observed",TEAL)]

def profile_figure(segment):
    profile = summary if segment == "All segments" else summary.loc[[segment]]
    fig = go.Figure(go.Scatter(
        x=profile.MedianRecency, y=profile.MedianFrequency, text=profile.index, mode="markers",
        marker=dict(color=[COLORS[s] for s in profile.index], size=profile.MedianMonetary,
                    sizemode="area", sizeref=2*summary.MedianMonetary.max()/52**2, opacity=.9),
        hovertemplate="%{text}<br>%{x} days · %{y} invoices<br>£%{marker.size:,.2f}<extra></extra>"))
    # Reserve room for the largest bubble even in a narrow notebook frame.
    for axis, title, maximum in [(fig.update_xaxes,"Days since purchase",summary.MedianRecency.max()),
                                 (fig.update_yaxes,"Distinct invoices",summary.MedianFrequency.max())]:
        axis(title=title, range=[-.14*maximum, 1.14*maximum], tick0=0, nticks=5)
    return style_fig(fig)

best_k = int(metrics.loc[metrics.Silhouette.idxmax(), "K"])
scores = metrics.set_index("K").Silhouette
def model_figure():
    fig = go.Figure(go.Scatter(x=metrics.K, y=metrics.Silhouette, mode="lines+markers",
        line=dict(color="#97ACBB"), marker=dict(size=8, color=INK),
        hovertemplate="K = %{x}<br>Silhouette %{y:.4f}<extra></extra>"))
    for k, label, color in [(best_k,"Peak",BLUE), (selected_k,"Selected",TEAL)]:
        fig.add_scatter(x=[k], y=[scores[k]], mode="markers", marker=dict(size=14,color=color),
                        hovertemplate=label+" · K = %{x}<br>%{y:.4f}<extra></extra>")
        fig.add_annotation(x=k, y=scores[k], text=f"<b>{label} K={k} · {scores[k]:.3f}</b>",
                           showarrow=False, yshift=22, xanchor="left" if k==best_k else "center",
                           font_color=color)
    fig.update_xaxes(title="Number of clusters (K)", dtick=1)
    fig.update_yaxes(title="Silhouette", range=[scores.min()-.015, scores.max()+.03])
    return style_fig(fig)

def note(text):
    return html.P(text, style={"fontSize":14,"lineHeight":1.5,"color":"#41596A","margin":"8px 0"})

def key(items):
    return html.Div([html.Span([html.Span("● ",style={"color":color}),label])
                     for label,color in items], style={"display":"flex","flexWrap":"wrap",
                     "gap":"6px 16px","fontSize":13,"marginTop":10})

def graph(fig, **props):
    return dcc.Graph(figure=fig, config=config, responsive=True,
                     style={"height":"320px","minWidth":0}, **props)

panel = {"background":"white","padding":"clamp(10px, 2vw, 22px)","borderRadius":14,"minWidth":0}
grid = {"display":"grid","gridTemplateColumns":"repeat(auto-fit,minmax(min(100%,440px),1fr))","gap":16}
def heading(text):
    return html.H2(text, style={"fontSize":20,"margin":0,"lineHeight":1.25})

def card(label, value):
    return html.Div([html.Strong(value,style={"fontSize":"clamp(21px, 3vw, 28px)"}),
                     html.Div(label,style={"fontSize":14,"marginTop":6})],style=panel)

def rfm_table():
    rows = []
    for name,row in summary.iterrows():
        rows.append(html.Tr([
            html.Th([html.Span("● ",style={"color":COLORS[name]}),name],scope="row",
                    style={"textAlign":"left","padding":"12px 0"}),
            html.Td(f"{row.MedianRecency:g}"), html.Td(f"{row.MedianFrequency:g}"),
            html.Td(f"£{row.MedianMonetary:,.2f}")],
            style={"borderTop":"1px solid #DCE5EB"}))
    return html.Table([html.Thead(html.Tr([
        html.Th("Segment",style={"width":"32%","textAlign":"left"}),
        html.Th("Days",style={"width":"15%"}),html.Th("Invoices"),html.Th("Spend",style={"width":"29%"})])),
        html.Tbody(rows)],style={"width":"100%","borderCollapse":"collapse","textAlign":"right",
        "fontSize":"clamp(12px, 2vw, 14px)","fontVariantNumeric":"tabular-nums","lineHeight":1.4})

titles = ["Revenue concentration","Customers and sales","Median RFM profile",
          "Campaign hypotheses","Choosing the cluster count"]
figures = [pareto_figure(),share_chart(shares,1),profile_figure("All segments"),
           share_chart(proxies,.6),model_figure()]
rationale = (f"K = {best_k} has the highest silhouette score. We chose K = {selected_k} to separate "
             "retention, reactivation and repeat-purchase opportunities across four customer groups.")
hypothesis = ("These behaviors suggest campaign tests. They do not establish customer preferences. "
              f"Low price means £{price_benchmark:.2f} or less per unit. We count an item as recently observed for "
              "the first 30 days from its first recorded sale.")
scope = (f"Identified customers account for £{rfm.Monetary.sum()/1e6:.2f}m of £{coverage['all_gross']/1e6:.2f}m "
         f"in eligible gross sales ({identified_coverage:.1%}). The total includes anonymous purchases. "
         "Sales shares below use only identified sales.")
app = Dash(__name__)
app.title = "Retail Customer Segmentation"
app.layout = html.Main([
    html.Header([html.Small("ONLINE RETAIL II   /   DEC 2009 – DEC 2011",style={"color":"#A7DADC","letterSpacing":1}),
                 html.H1("Customer segmentation",style={"fontSize":"clamp(25px,4vw,36px)","margin":"10px 0 0"})],
                style={**panel,"background":INK,"color":"white","padding":22}),
    heading("Study overview · all customers with an ID"),
    html.Div([card("Customers",f"{len(rfm):,}"),card("Identified sales",f"£{rfm.Monetary.sum()/1e6:.2f}m"),
              card("Customers generating 80% of identified sales",f"{n80/len(rfm):.1%}"),
              card("Selected clusters",str(selected_k))],
             style={"display":"grid","gridTemplateColumns":"repeat(auto-fit,minmax(min(100%,125px),1fr))","gap":10}),
    html.Div([html.Strong(f"{identified_coverage:.1%} sales coverage",style={"color":"#105E61"}),note(scope)],
             style={**panel,"background":"#E1F2F1","borderLeft":f"4px solid {TEAL}"}),
    html.Div([
        html.Section([heading(titles[0]),note(f"Ranked by spend, the top {n80:,} customers generate 80% of identified sales."),
                      graph(figures[0])],style=panel),
        html.Section([heading(titles[1]),key([(label,c) for _,label,c in shares]),graph(figures[1])],style=panel)
    ],style=grid),
    html.Div([
        html.Section([heading("Segment explorer"),note("The selection updates only this summary and bubble chart."),
            html.Label("Customer segment",htmlFor="segment-picker",style={"fontSize":14}),
            dcc.Dropdown(["All segments"]+summary.index.tolist(),"All segments",id="segment-picker",
                         clearable=False, searchable=False, maxHeight=320),
            html.Div(id="segment-detail",role="status",style={"marginTop":12,"fontWeight":600,"lineHeight":1.5}),
            note("Bubble area represents median gross spend. Scales stay fixed."),
            graph(figures[2],id="segment-profile")],style={**panel,"borderTop":f"4px solid {TEAL}"}),
        html.Section([heading("RFM medians · all segments"),
                      note("Days since last purchase, distinct invoices and total gross spend per customer."),
                      rfm_table()],style=panel)
    ],style=grid),
    html.Div([
        html.Section([heading(titles[3]),note("Mean share of purchase lines per customer, by segment."),
                      key([(label,c) for _,label,c in proxies]),graph(figures[3]),note(hypothesis)],style=panel),
        html.Section([heading(titles[4]),note("Higher silhouette scores indicate better cluster separation."),
                      graph(figures[4]),note(rationale)],style=panel)
    ],style=grid),
    note("Source: Chen (2012), Online Retail II, UCI (CC BY 4.0). Gross sales exclude cancellations and fees.")
],style={"maxWidth":1200,"margin":"auto","padding":"clamp(6px,1.5vw,20px)","background":BACKGROUND,
         "display":"grid","gridTemplateColumns":"minmax(0,1fr)","gap":16,"fontFamily":"Arial, sans-serif","color":INK})

@app.callback(Output("segment-profile", "figure"), Output("segment-detail", "children"), Input("segment-picker", "value"))
def update_segment(segment):
    if segment == "All segments":
        return profile_figure(segment), f"{len(rfm):,} customers · £{rfm.Monetary.sum():,.0f} gross sales"
    row = summary.loc[segment]
    details = f"{row.Customers:,.0f} customers ({row.CustomerShare:.1%}) · £{row.GrossSales:,.0f} gross sales · {row.MedianRecency:g} median days since purchase"
    return profile_figure(segment), details

# Reproducible, interactive HTML snapshot with the five analytical figures.
captions = [scope, "Blue: customers. Teal: identified sales.", "Bubble area represents median gross spend.",
            "Gold: low price. Teal: recently observed. " + hypothesis, rationale]
parts = [f"<h2>{title}</h2><p>{caption}</p>" + fig.to_html(
    full_html=False, include_plotlyjs=(i==0), config=config, default_height="350px")
    for i,(title,caption,fig) in enumerate(zip(titles,captions,figures))]
(OUTPUT/"dashboard_snapshot.html").write_text("<html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'><meta name='viewport' content='width=device-width, initial-scale=1'><title>Retail customer segmentation</title></head><body style='font-family:Arial;max-width:1100px;margin:auto'><h1>Customer segmentation</h1><p>Identified gross merchandise sales, December 2009–December 2011</p>"+"".join(parts)+"</body></html>",encoding="utf-8")
# Verify Dash routes and callback logic before launching.
assert app.server.test_client().get("/").status_code == 200
assert app.server.test_client().get("/_dash-layout").status_code == 200
for segment in ["All segments"] + summary.index.tolist():
    assert update_segment(segment)[1]
print("Dashboard built successfully. Run the next cell to display it inline.")
""",["dashboard"])
code("""
# Run interactively in Colab or Jupyter. Choose another port if 8050 is occupied.
app.run(jupyter_mode="inline", port=8050, debug=False, jupyter_height=950)
""",["interactive"])
md("""
## 8. Recommendations, limitations and responsible use
- **Champions:** protect loyalty with early access and recognition; track repeat purchase rate and incremental gross margin.
- **At Risk:** test a timed win-back campaign; compare reactivation against a randomized holdout.
- **Low-price proxy:** test value bundles or a carefully budgeted promotion; track conversion and incremental profit, not just spend.
- **New-item proxy:** test launch emails and new-product recommendations; track uplift versus a control group.

Limitations: historical transaction data, no actual acquisition cost, margin, demographic data, preference labels or confirmed churn. Some customers are wholesalers; anonymous sales are not attributable. Returns are measured separately rather than matched to the originating invoice. The observation window is fixed; a less recent purchase may reflect seasonality or incomplete observation, not churn. Clusters are descriptive, and the number of groups is a business interpretation. Exact duplicate removal is an assumption. Do not publish customer identifiers, join outside profiles, or assume campaign consent from a transaction record.

### References
- Chen, D. (2012). *Online Retail II* [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D
- Scikit-learn: [K-means clustering](https://scikit-learn.org/stable/modules/clustering.html#k-means), [StandardScaler](https://scikit-learn.org/stable/modules/generated/sklearn.preprocessing.StandardScaler.html), [silhouette score](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.silhouette_score.html).
- Plotly: [Dash in Jupyter environments](https://dash.plotly.com/dash-in-jupyter).
""")

nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"},"language_info":{"name":"python"},"colab":{"provenance":[]}})
nbf.validate(nb)
nbf.write(nb, root/"customer_segmentation.ipynb")
