# E-Commerce Data Analysis & KPI Dashboard

> End-to-end analytics pipeline on a **50K+ row retail dataset**. Surfaces seasonal trends, top-performing SKUs, regional performance, and customer lifetime value through an interactive Plotly dashboard.

---

## Key outputs

- Top-performing categories by revenue, AOV, and customer rating
- Regional breakdown with discount vs revenue correlation
- Customer Lifetime Value (CLV) ranking of top 20 customers
- Monthly seasonal trend analysis
- Order status funnel (Delivered / Returned / Cancelled)

---

## Tech stack

`Python` `Pandas` `Plotly` `SQL (SQLite)` `NumPy` `Jupyter`

---

## Project structure

```
ecommerce-kpi-dashboard/
├── ecommerce_kpi_dashboard.py    # Full pipeline
├── requirements.txt
├── outputs/
│   ├── ecommerce_kpi_dashboard.html   # Interactive 6-panel Plotly dashboard
│   ├── top_categories.csv
│   ├── customer_lifetime_value.csv
│   └── regional_performance.csv
└── README.md
```

---

## SQL queries used

All aggregations are run via **SQLite in-memory** to mirror real-world BI workflows:

```sql
-- Top categories by revenue (delivered orders only)
SELECT category, SUM(revenue) AS total_revenue, AVG(rating) AS avg_rating
FROM orders
WHERE order_status = 'Delivered'
GROUP BY category
ORDER BY total_revenue DESC;

-- Customer Lifetime Value
SELECT customer_id, COUNT(order_id) AS total_orders,
       SUM(revenue) AS lifetime_value
FROM orders
GROUP BY customer_id
ORDER BY lifetime_value DESC;
```

---

## How to run

```bash
git clone https://github.com/Khushee16/ecommerce-kpi-dashboard
cd ecommerce-kpi-dashboard
pip install -r requirements.txt
python ecommerce_kpi_dashboard.py
```

Open `outputs/ecommerce_kpi_dashboard.html` in your browser for the interactive dashboard.

---

## Skills demonstrated

- End-to-end data pipeline (generate → clean → analyze → visualize)
- SQL aggregations for BI-style reporting
- Customer segmentation and CLV analysis
- Interactive multi-panel dashboard with drill-down filters
- Seasonal trend and discount impact analysis
