#!/usr/bin/env python3
"""Clean raw e-commerce orders and compute sales + customer churn KPIs.

Uses pure Python standard library so it runs anywhere with zero installs.
Outputs:
  - data/cleaned_ecommerce_orders.csv
  - outputs/summary_report.txt
"""

import csv
import datetime
import os
from collections import Counter, defaultdict

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
RAW_PATH = os.path.join(BASE_DIR, "data", "raw_ecommerce_orders.csv")
CLEAN_PATH = os.path.join(BASE_DIR, "data", "cleaned_ecommerce_orders.csv")
REPORT_PATH = os.path.join(BASE_DIR, "outputs", "summary_report.txt")
os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)

AS_OF_DATE = datetime.date(2025, 12, 31)
CHURN_THRESHOLD_DAYS = 90


def parse_date(val: str) -> datetime.date | None:
    val = val.strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.datetime.strptime(val, fmt).date()
        except ValueError:
            continue
    return None


def main() -> None:
    seen_ids: set[str] = set()
    cleaned_rows: list[dict] = []
    stats = Counter()

    with open(RAW_PATH, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            stats["raw_rows"] += 1
            oid = row["order_id"].strip()
            if oid in seen_ids:
                stats["duplicates_removed"] += 1
                continue
            seen_ids.add(oid)

            dt = parse_date(row["order_date"])
            if dt is None:
                stats["bad_dates_dropped"] += 1
                continue

            try:
                qty = int(row["quantity"].strip())
            except ValueError:
                stats["bad_qty_fixed"] += 1
                continue
            if qty <= 0:
                qty = abs(qty)
                stats["negative_qty_corrected"] += 1

            unit_price = float(row["unit_price_inr"])
            unit_cost = float(row["unit_cost_inr"])

            raw_disc = row["discount_pct"].strip()
            if raw_disc == "":
                disc_pct = 0.0
                stats["missing_discount_filled_0"] += 1
            else:
                disc_pct = float(raw_disc)

            payment = row["payment_mode"].strip()
            if payment == "":
                payment = "Unknown"
                stats["missing_payment_filled"] += 1

            city = row["city"].strip().title()
            channel = row["sales_channel"].strip().title()
            status = row["order_status"].strip().title()

            gross_sales = round(qty * unit_price, 2)
            net_revenue = round(gross_sales * (1.0 - disc_pct / 100.0), 2)
            total_cost = round(qty * unit_cost, 2)
            profit = round(net_revenue - total_cost, 2)

            cleaned_rows.append({
                "order_id": oid,
                "order_date": dt.isoformat(),
                "order_month": dt.strftime("%Y-%m"),
                "customer_id": row["customer_id"].strip(),
                "customer_name": row["customer_name"].strip(),
                "city": city,
                "state": row["state"].strip(),
                "category": row["category"].strip(),
                "product_name": row["product_name"].strip(),
                "quantity": qty,
                "unit_price_inr": f"{unit_price:.2f}",
                "unit_cost_inr": f"{unit_cost:.2f}",
                "discount_pct": f"{disc_pct:.1f}",
                "gross_sales_inr": f"{gross_sales:.2f}",
                "net_revenue_inr": f"{net_revenue:.2f}",
                "profit_inr": f"{profit:.2f}",
                "sales_channel": channel,
                "payment_mode": payment,
                "order_status": status,
            })

    cleaned_rows.sort(key=lambda r: (r["order_date"], r["order_id"]))

    fieldnames = list(cleaned_rows[0].keys())
    with open(CLEAN_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(cleaned_rows)

    # KPI & Churn analysis (Delivered orders count toward recognized revenue)
    delivered = [r for r in cleaned_rows if r["order_status"] == "Delivered"]
    total_rev = sum(float(r["net_revenue_inr"]) for r in delivered)
    total_profit = sum(float(r["profit_inr"]) for r in delivered)
    margin_pct = (total_profit / total_rev * 100.0) if total_rev else 0.0
    aov = total_rev / len(delivered) if delivered else 0.0

    cat_rev = defaultdict(float)
    cat_profit = defaultdict(float)
    city_rev = defaultdict(float)
    status_counts = Counter(r["order_status"] for r in cleaned_rows)

    last_order_by_cust: dict[str, datetime.date] = {}
    orders_by_cust = Counter()
    for r in cleaned_rows:
        cid = r["customer_id"]
        dt = datetime.date.fromisoformat(r["order_date"])
        orders_by_cust[cid] += 1
        if cid not in last_order_by_cust or dt > last_order_by_cust[cid]:
            last_order_by_cust[cid] = dt

    for r in delivered:
        cat_rev[r["category"]] += float(r["net_revenue_inr"])
        cat_profit[r["category"]] += float(r["profit_inr"])
        city_rev[r["city"]] += float(r["net_revenue_inr"])

    total_customers = len(last_order_by_cust)
    repeat_customers = sum(1 for c in orders_by_cust.values() if c >= 2)
    churned_customers = sum(
        1 for dt in last_order_by_cust.values()
        if (AS_OF_DATE - dt).days > CHURN_THRESHOLD_DAYS
    )
    churn_rate = (churned_customers / total_customers * 100.0) if total_customers else 0.0
    repeat_rate = (repeat_customers / total_customers * 100.0) if total_customers else 0.0

    lines = [
        "E-COMMERCE SALES & CUSTOMER CHURN ANALYSIS REPORT",
        f"As of Date: {AS_OF_DATE.isoformat()} (Churn window: >{CHURN_THRESHOLD_DAYS} days inactive)",
        "=" * 58,
        "1. DATA CLEANING SUMMARY",
        f"   Raw rows read              : {stats['raw_rows']}",
        f"   Duplicates removed         : {stats['duplicates_removed']}",
        f"   Negative qty corrected     : {stats['negative_qty_corrected']}",
        f"   Missing discounts -> 0%    : {stats['missing_discount_filled_0']}",
        f"   Missing payments -> Unknown: {stats['missing_payment_filled']}",
        f"   Clean rows exported        : {len(cleaned_rows)}",
        "",
        "2. SALES KPIs (DELIVERED ORDERS)",
        f"   Delivered orders           : {len(delivered)} / {len(cleaned_rows)}",
        f"   Returned orders            : {status_counts['Returned']}",
        f"   Cancelled orders           : {status_counts['Cancelled']}",
        f"   Net Revenue (INR)          : {total_rev:,.2f}",
        f"   Total Profit (INR)         : {total_profit:,.2f}",
        f"   Profit Margin (%)          : {margin_pct:.2f}%",
        f"   Average Order Value (INR)  : {aov:,.2f}",
        "",
        "3. CUSTOMER RETENTION & CHURN",
        f"   Unique active buyers (2025): {total_customers}",
        f"   Repeat buyers (2+ orders)  : {repeat_customers} ({repeat_rate:.1f}%)",
        f"   Churned buyers (>90 days)  : {churned_customers} ({churn_rate:.1f}%)",
        "",
        "4. REVENUE & PROFIT BY CATEGORY (DELIVERED)",
    ]
    for cat, rev in sorted(cat_rev.items(), key=lambda x: -x[1]):
        prof = cat_profit[cat]
        lines.append(f"   {cat:<16}: Revenue INR {rev:>11,.2f} | Profit INR {prof:>10,.2f}")

    lines.append("")
    lines.append("5. TOP CITIES BY DELIVERED REVENUE")
    for city, rev in sorted(city_rev.items(), key=lambda x: -x[1])[:5]:
        lines.append(f"   {city:<16}: INR {rev:>11,.2f}")

    report = "\n".join(lines) + "\n"
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write(report)
    print(report)
    print(f"Saved cleaned CSV -> {CLEAN_PATH}")
    print(f"Saved report      -> {REPORT_PATH}")


if __name__ == "__main__":
    main()
