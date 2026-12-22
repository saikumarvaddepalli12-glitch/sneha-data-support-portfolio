-- E-Commerce Sales & Customer Churn Analytics (SQL Queries)
-- Compatible with PostgreSQL / MySQL 8+ / SQLite (minor date syntax notes included)

-- 1. Create clean table matching data/cleaned_ecommerce_orders.csv
CREATE TABLE ecommerce_orders (
    order_id         VARCHAR(20) PRIMARY KEY,
    order_date       DATE NOT NULL,
    order_month      CHAR(7) NOT NULL,
    customer_id      VARCHAR(20) NOT NULL,
    customer_name    VARCHAR(100),
    city             VARCHAR(60),
    state            VARCHAR(60),
    category         VARCHAR(50),
    product_name     VARCHAR(120),
    quantity         INT NOT NULL CHECK (quantity > 0),
    unit_price_inr   DECIMAL(10, 2) NOT NULL,
    unit_cost_inr    DECIMAL(10, 2) NOT NULL,
    discount_pct     DECIMAL(5, 2) DEFAULT 0,
    gross_sales_inr  DECIMAL(12, 2) NOT NULL,
    net_revenue_inr  DECIMAL(12, 2) NOT NULL,
    profit_inr       DECIMAL(12, 2) NOT NULL,
    sales_channel    VARCHAR(40),
    payment_mode     VARCHAR(40),
    order_status     VARCHAR(30)
);

-- 2. Headline KPIs (Delivered Orders Only)
SELECT
    COUNT(*) AS delivered_orders,
    ROUND(SUM(net_revenue_inr), 2) AS net_revenue_inr,
    ROUND(SUM(profit_inr), 2) AS total_profit_inr,
    ROUND(100.0 * SUM(profit_inr) / NULLIF(SUM(net_revenue_inr), 0), 2) AS profit_margin_pct,
    ROUND(AVG(net_revenue_inr), 2) AS avg_order_value_inr
FROM ecommerce_orders
WHERE order_status = 'Delivered';

-- 3. Monthly Revenue & Month-over-Month (MoM) Growth %
WITH monthly AS (
    SELECT
        order_month,
        SUM(net_revenue_inr) AS revenue
    FROM ecommerce_orders
    WHERE order_status = 'Delivered'
    GROUP BY order_month
)
SELECT
    order_month,
    ROUND(revenue, 2) AS revenue_inr,
    ROUND(LAG(revenue) OVER (ORDER BY order_month), 2) AS prev_month_revenue,
    ROUND(
        100.0 * (revenue - LAG(revenue) OVER (ORDER BY order_month))
        / NULLIF(LAG(revenue) OVER (ORDER BY order_month), 0),
        2
    ) AS mom_growth_pct
FROM monthly
ORDER BY order_month;

-- 4. Revenue, Profit & Return Rate by Product Category
SELECT
    category,
    COUNT(*) AS total_orders,
    SUM(CASE WHEN order_status = 'Delivered' THEN net_revenue_inr ELSE 0 END) AS delivered_revenue_inr,
    SUM(CASE WHEN order_status = 'Delivered' THEN profit_inr ELSE 0 END) AS delivered_profit_inr,
    ROUND(100.0 * SUM(CASE WHEN order_status = 'Returned' THEN 1 ELSE 0 END) / COUNT(*), 2) AS return_rate_pct
FROM ecommerce_orders
GROUP BY category
ORDER BY delivered_revenue_inr DESC;

-- 5. Top 5 Best-Selling Products per Category (Window Function)
WITH product_sales AS (
    SELECT
        category,
        product_name,
        SUM(quantity) AS units_sold,
        ROUND(SUM(net_revenue_inr), 2) AS revenue_inr,
        RANK() OVER (PARTITION BY category ORDER BY SUM(net_revenue_inr) DESC) AS rnk
    FROM ecommerce_orders
    WHERE order_status = 'Delivered'
    GROUP BY category, product_name
)
SELECT category, product_name, units_sold, revenue_inr
FROM product_sales
WHERE rnk <= 5
ORDER BY category, rnk;

-- 6. Customer Recency, Frequency, Monetary (RFM) & Churn Flag (>90 days inactive as of 2025-12-31)
-- Note: For SQLite use CAST(julianday('2025-12-31') - julianday(MAX(order_date)) AS INT)
WITH customer_stats AS (
    SELECT
        customer_id,
        MAX(order_date) AS last_order_date,
        COUNT(*) AS total_orders,
        ROUND(SUM(CASE WHEN order_status = 'Delivered' THEN net_revenue_inr ELSE 0 END), 2) AS total_spend_inr
    FROM ecommerce_orders
    GROUP BY customer_id
)
SELECT
    customer_id,
    last_order_date,
    (DATE '2025-12-31' - last_order_date) AS days_since_last_order,
    total_orders,
    total_spend_inr,
    CASE
        WHEN (DATE '2025-12-31' - last_order_date) > 90 THEN 'Churned'
        WHEN (DATE '2025-12-31' - last_order_date) BETWEEN 45 AND 90 THEN 'At Risk'
        ELSE 'Active'
    END AS customer_segment
FROM customer_stats
ORDER BY days_since_last_order DESC;

-- 7. Overall Churn Rate % & Repeat Purchase Rate %
WITH customer_summary AS (
    SELECT
        customer_id,
        COUNT(*) AS order_cnt,
        MAX(order_date) AS last_order_date
    FROM ecommerce_orders
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS total_customers,
    SUM(CASE WHEN order_cnt >= 2 THEN 1 ELSE 0 END) AS repeat_customers,
    ROUND(100.0 * SUM(CASE WHEN order_cnt >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS repeat_rate_pct,
    SUM(CASE WHEN (DATE '2025-12-31' - last_order_date) > 90 THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(100.0 * SUM(CASE WHEN (DATE '2025-12-31' - last_order_date) > 90 THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customer_summary;

-- 8. Sales Channel Performance & Average Discount
SELECT
    sales_channel,
    COUNT(*) AS orders,
    ROUND(AVG(discount_pct), 2) AS avg_discount_pct,
    ROUND(SUM(CASE WHEN order_status = 'Delivered' THEN net_revenue_inr ELSE 0 END), 2) AS delivered_revenue_inr
FROM ecommerce_orders
GROUP BY sales_channel
ORDER BY delivered_revenue_inr DESC;

-- 9. City-Wise Revenue & Order Cancellation %
SELECT
    city,
    COUNT(*) AS total_orders,
    ROUND(SUM(CASE WHEN order_status = 'Delivered' THEN net_revenue_inr ELSE 0 END), 2) AS delivered_revenue_inr,
    ROUND(100.0 * SUM(CASE WHEN order_status = 'Cancelled' THEN 1 ELSE 0 END) / COUNT(*), 2) AS cancel_rate_pct
FROM ecommerce_orders
GROUP BY city
ORDER BY delivered_revenue_inr DESC;

-- 10. Payment Mode Share
SELECT
    payment_mode,
    COUNT(*) AS order_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_pct
FROM ecommerce_orders
GROUP BY payment_mode
ORDER BY order_count DESC;
