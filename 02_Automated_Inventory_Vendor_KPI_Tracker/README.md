# 02 — Automated Inventory & Vendor KPI Tracker

**Tools:** Advanced Excel (Live Formulas + VBA Macro) · SQL

## What This Project Includes
- `data/inventory_stock.csv` — 120 SKU stock rows across 3 warehouses
- `data/vendor_orders.csv` — 250 vendor purchase orders with promised vs actual delivery dates and defects
- `excel/Inventory_Vendor_KPI_Tracker.xlsx` — **Ready-to-open Excel workbook** with 4 sheets:
  1. **Dashboard** — live `COUNTA`, `COUNTIF`, `SUM`, and `AVERAGEIF` KPI cards
  2. **Inventory** — row-level `Stock Value (INR)` and `IF` reorder flags (`Healthy`, `Reorder Now`, `Stockout`)
  3. **Vendor_Orders** — PO spend, on-time vs late status, and defect rate formulas
  4. **Vendor_Scorecard** — live `COUNTIF`, `COUNTIFS`, and `SUMIF` vendor comparison table
- `vba/refresh_and_flag_stock.bas` — VBA macro to highlight stockouts in red, low stock in amber, auto-fit columns, and pop up a weekly count alert
- `sql/inventory_vendor_queries.sql` — 6 SQL queries for reorder alerts, valuation, vendor scorecard, monthly spend, late-delivery ranking, and restock cost

## How to Rebuild
```bash
python3 scripts/build_tracker_xlsx.py
```
Then open `excel/Inventory_Vendor_KPI_Tracker.xlsx` in Excel, Google Sheets, or LibreOffice.
*(Optional in Excel: add Pivot Tables / Slicers on `Warehouse`, `Category`, and `Vendor Name`, and import `vba/refresh_and_flag_stock.bas` via `Alt + F11 -> Insert -> Module`.)*
