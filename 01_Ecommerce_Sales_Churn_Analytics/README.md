# 01 — E-Commerce Sales & Customer Churn Analytics

**Tools:** Python · SQL · Power BI / Tableau

## What This Project Does
Takes 500 raw e-commerce orders containing real-world quality issues (duplicate order IDs, mixed date formats, extra spaces/lowercase city names, missing discount/payment fields, and negative quantities), cleans them in Python, runs SQL analytics, and defines a clean Power BI / Tableau dashboard layout to track revenue, margins, returns, and customer churn (`>90 days` inactive).

## How to Run Locally
```bash
python3 scripts/generate_dataset.py
python3 scripts/clean_and_analyze.py
```
Outputs:
- `data/cleaned_ecommerce_orders.csv` — clean dataset ready for SQL / Power BI / Tableau
- `outputs/summary_report.txt` — exact computed KPIs and cleaning counts

## Power BI / Tableau Dashboard Layout (2 Pages)
**Page 1 — Sales & Margin Overview**
- Top KPI cards: `Net Revenue (INR)`, `Total Profit (INR)`, `Profit Margin %`, `Average Order Value`, `Delivered Orders`
- Slicers: `order_month`, `city`, `category`, `sales_channel`
- Visuals:
  - Line chart: Monthly Net Revenue (`order_month` vs `SUM(net_revenue_inr)`)
  - Clustered bar chart: Revenue vs Profit by `category`
  - Donut chart: Orders by `order_status` (`Delivered`, `Returned`, `Cancelled`)
  - Horizontal bar chart: Top 5 Cities by Delivered Revenue

**Page 2 — Customer Churn & Retention**
- Top KPI cards: `Total Customers`, `Repeat Buyer Rate %`, `Churned Customers (>90d)`, `Churn Rate %`
- Visuals:
  - Bar chart: Customer Segment (`Active`, `At Risk`, `Churned`)
  - Scatter plot: Order Frequency vs Total Spend (highlights high-value at-risk buyers)
  - Table: At-risk / churned buyers sorted by `days_since_last_order` for follow-up campaigns

### Starter Power BI DAX Measures
```dax
Net Revenue = CALCULATE(SUM(ecommerce_orders[net_revenue_inr]), ecommerce_orders[order_status] = "Delivered")
Total Profit = CALCULATE(SUM(ecommerce_orders[profit_inr]), ecommerce_orders[order_status] = "Delivered")
Profit Margin % = DIVIDE([Total Profit], [Net Revenue], 0)
AOV = DIVIDE([Net Revenue], CALCULATE(COUNTROWS(ecommerce_orders), ecommerce_orders[order_status] = "Delivered"), 0)
Return Rate % = DIVIDE(CALCULATE(COUNTROWS(ecommerce_orders), ecommerce_orders[order_status] = "Returned"), COUNTROWS(ecommerce_orders), 0)
```
