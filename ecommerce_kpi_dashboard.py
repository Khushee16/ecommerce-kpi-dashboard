"""
E-Commerce Data Analysis & KPI Dashboard
==========================================
End-to-end analytics pipeline on a 50K+ row retail dataset.
Surfaces seasonal trends, top-performing SKUs, and customer lifetime value.

Author: Khushi Khatri
Stack : Python, Pandas, Plotly, SQL (SQLite), Jupyter
"""

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import sqlite3, os, warnings
warnings.filterwarnings("ignore")

np.random.seed(42)
os.makedirs("outputs", exist_ok=True)


# ── 1. Data Generation ────────────────────────────────────────────────────────
def generate_ecommerce_data(n=50_000):
    categories = ["Electronics","Fashion","Home & Living","Beauty","Sports","Books","Toys","Food"]
    regions    = ["North","South","East","West","Central"]
    statuses   = ["Delivered","Returned","Cancelled","Processing"]

    df = pd.DataFrame({
        "order_id"       : np.arange(1, n + 1),
        "customer_id"    : np.random.randint(1000, 15000, n),
        "date"           : pd.to_datetime(
                              np.random.choice(pd.date_range("2022-01-01","2023-12-31"), n)),
        "category"       : np.random.choice(categories, n, p=[.20,.18,.15,.12,.10,.10,.08,.07]),
        "region"         : np.random.choice(regions, n),
        "order_status"   : np.random.choice(statuses, n, p=[.72,.12,.08,.08]),
        "quantity"       : np.random.randint(1, 6, n),
        "unit_price"     : np.round(np.random.exponential(45, n) + 9.99, 2),
        "discount_pct"   : np.round(np.random.choice([0,.05,.10,.15,.20,.25], n,
                                    p=[.40,.20,.15,.12,.08,.05]), 2),
        "shipping_cost"  : np.round(np.random.uniform(2.99, 19.99, n), 2),
        "rating"         : np.random.choice([1,2,3,4,5], n, p=[.03,.07,.15,.35,.40]),
    })

    df["revenue"]     = (df["unit_price"] * df["quantity"] * (1 - df["discount_pct"])).round(2)
    df["profit"]      = (df["revenue"] * np.random.uniform(0.15, 0.45, n)).round(2)
    df["month"]       = df["date"].dt.month
    df["quarter"]     = df["date"].dt.quarter
    df["week"]        = df["date"].dt.isocalendar().week.astype(int)
    df["day_of_week"] = df["date"].dt.day_name()

    # Introduce missing values
    df.loc[np.random.choice(df.index, 600, replace=False), "rating"]  = np.nan
    df.loc[np.random.choice(df.index, 300, replace=False), "revenue"] = np.nan
    return df


# ── 2. Cleaning ───────────────────────────────────────────────────────────────
def clean_data(df):
    print("DATA QUALITY REPORT")
    print("-" * 40)
    print(f"Raw rows      : {len(df):,}")
    print(f"Missing values:\n{df.isnull().sum()[df.isnull().sum()>0]}")

    df["rating"].fillna(df["rating"].median(), inplace=True)
    df["revenue"].fillna(df["revenue"].median(), inplace=True)
    df = df[df["revenue"] > 0]
    print(f"\nClean rows    : {len(df):,}")
    return df


# ── 3. SQL-style analysis via SQLite ──────────────────────────────────────────
def sql_analysis(df):
    conn = sqlite3.connect(":memory:")
    df.to_sql("orders", conn, index=False, if_exists="replace")

    queries = {
        "top_categories": """
            SELECT category,
                   ROUND(SUM(revenue), 2)        AS total_revenue,
                   COUNT(order_id)               AS total_orders,
                   ROUND(AVG(revenue), 2)        AS avg_order_value,
                   ROUND(AVG(rating), 2)         AS avg_rating
            FROM orders
            WHERE order_status = 'Delivered'
            GROUP BY category
            ORDER BY total_revenue DESC
        """,
        "regional_performance": """
            SELECT region,
                   ROUND(SUM(revenue), 2)   AS total_revenue,
                   COUNT(DISTINCT customer_id) AS unique_customers,
                   ROUND(AVG(discount_pct)*100, 1) AS avg_discount_pct
            FROM orders
            GROUP BY region
            ORDER BY total_revenue DESC
        """,
        "clv": """
            SELECT customer_id,
                   COUNT(order_id)            AS total_orders,
                   ROUND(SUM(revenue), 2)     AS lifetime_value,
                   ROUND(AVG(revenue), 2)     AS avg_order_value,
                   MAX(date)                  AS last_purchase
            FROM orders
            WHERE order_status = 'Delivered'
            GROUP BY customer_id
            ORDER BY lifetime_value DESC
            LIMIT 20
        """,
    }

    results = {}
    for name, q in queries.items():
        results[name] = pd.read_sql_query(q, conn)

    conn.close()
    return results


# ── 4. Feature Engineering ────────────────────────────────────────────────────
def compute_kpis(df):
    delivered = df[df["order_status"] == "Delivered"]
    kpis = {
        "Total Revenue ($)"      : f"${df['revenue'].sum():,.0f}",
        "Total Orders"           : f"{len(df):,}",
        "Avg Order Value ($)"    : f"${df['revenue'].mean():.2f}",
        "Return Rate (%)"        : f"{(df['order_status']=='Returned').mean()*100:.1f}%",
        "Cancellation Rate (%)"  : f"{(df['order_status']=='Cancelled').mean()*100:.1f}%",
        "Avg Rating"             : f"{df['rating'].mean():.2f} / 5",
        "Total Profit ($)"       : f"${df['profit'].sum():,.0f}",
        "Profit Margin (%)"      : f"{df['profit'].sum()/df['revenue'].sum()*100:.1f}%",
    }
    print("\nKEY PERFORMANCE INDICATORS")
    print("-" * 40)
    for k, v in kpis.items():
        print(f"{k:<28} {v}")
    return kpis


# ── 5. Interactive Dashboard ──────────────────────────────────────────────────
def build_dashboard(df, sql_results):
    fig = make_subplots(
        rows=3, cols=2,
        subplot_titles=(
            "Revenue by Category",
            "Monthly Revenue Trend",
            "Regional Revenue Breakdown",
            "Order Status Distribution",
            "Top SKU Categories — Avg Order Value",
            "Revenue vs Discount % Correlation",
        ),
        specs=[
            [{"type":"bar"},    {"type":"scatter"}],
            [{"type":"bar"},    {"type":"pie"}],
            [{"type":"bar"},    {"type":"scatter"}],
        ]
    )

    cat_df  = sql_results["top_categories"]
    reg_df  = sql_results["regional_performance"]

    # 1 Revenue by category
    fig.add_trace(go.Bar(x=cat_df["category"], y=cat_df["total_revenue"],
                         marker_color="#1a5fa8", name="Revenue"), row=1, col=1)

    # 2 Monthly revenue trend
    monthly = df.groupby("month")["revenue"].sum().reset_index()
    fig.add_trace(go.Scatter(x=monthly["month"], y=monthly["revenue"],
                             mode="lines+markers", line=dict(color="#e05c2a", width=2),
                             name="Monthly"), row=1, col=2)

    # 3 Regional revenue
    fig.add_trace(go.Bar(x=reg_df["region"], y=reg_df["total_revenue"],
                         marker_color="#1D9E75", name="Region"), row=2, col=1)

    # 4 Order status pie
    status_counts = df["order_status"].value_counts()
    fig.add_trace(go.Pie(labels=status_counts.index, values=status_counts.values,
                         hole=0.3, name="Status"), row=2, col=2)

    # 5 Avg order value by category
    fig.add_trace(go.Bar(x=cat_df["category"], y=cat_df["avg_order_value"],
                         marker_color="#7F77DD", name="AOV"), row=3, col=1)

    # 6 Revenue vs Discount scatter (sample)
    sample = df.sample(2000)
    fig.add_trace(go.Scatter(x=sample["discount_pct"]*100, y=sample["revenue"],
                             mode="markers", marker=dict(size=4, color="#378ADD", opacity=0.5),
                             name="Rev vs Disc"), row=3, col=2)

    fig.update_layout(
        height=1000,
        title_text="E-Commerce KPI Dashboard — Khushi Khatri",
        showlegend=False,
        font=dict(family="Arial", size=12),
    )

    fig.write_html("outputs/ecommerce_kpi_dashboard.html")
    print("\n✅ Interactive dashboard saved → outputs/ecommerce_kpi_dashboard.html")
    return fig


# ── Main ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("🚀 E-Commerce KPI Analytics Pipeline\n")

    df = generate_ecommerce_data(50_000)
    df = clean_data(df)

    compute_kpis(df)

    sql_results = sql_analysis(df)
    print("\nTop Categories by Revenue:")
    print(sql_results["top_categories"].to_string(index=False))

    print("\nTop 10 Customers by Lifetime Value:")
    print(sql_results["clv"].head(10).to_string(index=False))

    build_dashboard(df, sql_results)

    # Save outputs
    sql_results["top_categories"].to_csv("outputs/top_categories.csv", index=False)
    sql_results["clv"].to_csv("outputs/customer_lifetime_value.csv", index=False)
    sql_results["regional_performance"].to_csv("outputs/regional_performance.csv", index=False)
    print("✅ CSV reports saved to outputs/")
    print("\n✅ All done!")
