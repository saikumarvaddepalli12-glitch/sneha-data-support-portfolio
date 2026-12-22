-- Automated Inventory & Vendor KPI Tracker (SQL Queries)

CREATE TABLE inventory_stock (
    sku           VARCHAR(20) PRIMARY KEY,
    item_name     VARCHAR(100),
    category      VARCHAR(50),
    warehouse     VARCHAR(40),
    vendor_id     VARCHAR(20),
    vendor_name   VARCHAR(80),
    qty_on_hand   INT NOT NULL,
    reorder_point INT NOT NULL,
    unit_cost_inr DECIMAL(10, 2) NOT NULL
);

CREATE TABLE vendor_orders (
    po_id          VARCHAR(20) PRIMARY KEY,
    po_date        DATE NOT NULL,
    vendor_id      VARCHAR(20),
    vendor_name    VARCHAR(80),
    category       VARCHAR(50),
    promised_date  DATE NOT NULL,
    actual_date    DATE NOT NULL,
    delay_days     INT DEFAULT 0,
    qty_ordered    INT NOT NULL,
    qty_defective  INT DEFAULT 0,
    unit_price_inr DECIMAL(10, 2) NOT NULL
);

-- 1. Stockout & Low-Stock Reorder Alert List
SELECT
    sku, item_name, warehouse, vendor_name,
    qty_on_hand, reorder_point,
    (reorder_point - qty_on_hand) AS units_short,
    CASE
        WHEN qty_on_hand = 0 THEN 'Stockout'
        WHEN qty_on_hand <= reorder_point THEN 'Reorder Now'
        ELSE 'Healthy'
    END AS stock_status
FROM inventory_stock
WHERE qty_on_hand <= reorder_point
ORDER BY qty_on_hand ASC, units_short DESC;

-- 2. Inventory Valuation by Warehouse & Category
SELECT
    warehouse,
    category,
    COUNT(*) AS sku_count,
    SUM(qty_on_hand) AS total_units,
    ROUND(SUM(qty_on_hand * unit_cost_inr), 2) AS stock_value_inr
FROM inventory_stock
GROUP BY warehouse, category
ORDER BY stock_value_inr DESC;

-- 3. Vendor Performance Scorecard (On-Time Delivery %, Spend, Defect Rate %)
SELECT
    vendor_id,
    vendor_name,
    COUNT(*) AS total_pos,
    SUM(CASE WHEN delay_days = 0 THEN 1 ELSE 0 END) AS on_time_pos,
    ROUND(100.0 * SUM(CASE WHEN delay_days = 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS otd_pct,
    ROUND(SUM(qty_ordered * unit_price_inr), 2) AS total_spend_inr,
    ROUND(100.0 * SUM(qty_defective) / NULLIF(SUM(qty_ordered), 0), 2) AS defect_rate_pct,
    ROUND(AVG(CASE WHEN delay_days > 0 THEN delay_days END), 2) AS avg_late_days
FROM vendor_orders
GROUP BY vendor_id, vendor_name
ORDER BY otd_pct DESC, defect_rate_pct ASC;

-- 4. Monthly Procurement Spend Trend
SELECT
    SUBSTR(CAST(po_date AS VARCHAR(10)), 1, 7) AS po_month,
    COUNT(*) AS pos_raised,
    ROUND(SUM(qty_ordered * unit_price_inr), 2) AS spend_inr,
    ROUND(100.0 * SUM(CASE WHEN delay_days > 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS late_po_pct
FROM vendor_orders
GROUP BY po_month
ORDER BY po_month;

-- 5. Worst-Performing Vendors by Late Deliveries (Window Rank)
WITH late_summary AS (
    SELECT
        vendor_name,
        SUM(CASE WHEN delay_days > 0 THEN 1 ELSE 0 END) AS late_orders,
        COUNT(*) AS total_orders,
        ROUND(100.0 * SUM(CASE WHEN delay_days > 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS late_rate_pct
    FROM vendor_orders
    GROUP BY vendor_name
)
SELECT
    RANK() OVER (ORDER BY late_rate_pct DESC) AS risk_rank,
    vendor_name, late_orders, total_orders, late_rate_pct
FROM late_summary;

-- 6. High-Value Stock at Risk (Below Reorder Point Ranked by Cost)
SELECT
    sku, item_name, vendor_name, qty_on_hand, reorder_point,
    ROUND((reorder_point * 2 - qty_on_hand) * unit_cost_inr, 2) AS est_restock_cost_inr
FROM inventory_stock
WHERE qty_on_hand <= reorder_point
ORDER BY est_restock_cost_inr DESC
LIMIT 15;
