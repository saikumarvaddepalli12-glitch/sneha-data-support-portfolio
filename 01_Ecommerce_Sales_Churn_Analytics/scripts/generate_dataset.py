#!/usr/bin/env python3
"""Generate a realistic messy e-commerce orders CSV for portfolio cleaning & SQL/BI analysis."""

import csv
import datetime
import os
import random

random.seed(42)

OUT_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "raw_ecommerce_orders.csv")
os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)

CATEGORIES = {
    "Electronics": [("Wireless Earbuds", 1899), ("USB-C Hub", 1299), ("Bluetooth Speaker", 2499), ("Mechanical Keyboard", 3299)],
    "Home & Kitchen": [("Electric Kettle", 1199), ("Water Bottle 1L", 599), ("Air Fryer 4L", 4999), ("Desk Lamp", 899)],
    "Apparel": [("Cotton T-Shirt", 499), ("Running Shoes", 2799), ("Backpack 30L", 1499), ("Denim Jacket", 2199)],
    "Personal Care": [("Hair Dryer", 1099), ("Electric Trimmer", 1399), ("Skincare Kit", 1599)],
}

CITIES = [
    ("Hyderabad", "Telangana"), (" hyderabad ", "Telangana"), ("Bengaluru", "Karnataka"),
    ("Chennai", "Tamil Nadu"), ("Pune", "Maharashtra"), ("Mumbai", "Maharashtra"),
    ("Delhi", "Delhi"), ("Kolkata", "West Bengal"),
]
CHANNELS = ["Web", "Mobile App", "mobile app", "Marketplace"]
PAYMENTS = ["UPI", "Credit Card", "Debit Card", "COD", "Net Banking"]
STATUSES = ["Delivered", "Delivered", "Delivered", "Delivered", "Returned", "Cancelled"]

# Create 140 customers with distinct order histories (some stop ordering >90 days ago -> churned!)
customers = []
start_date = datetime.date(2025, 1, 1)
end_date = datetime.date(2025, 12, 31)

for cid in range(1, 141):
    name = f"Customer_{cid:03d}"
    signup = start_date + datetime.timedelta(days=random.randint(0, 180))
    city, state = random.choice([c for c in CITIES if c[0] == c[0].strip()])
    # ~35% of customers stop buying before Sep 2025 (churn risk group)
    is_churned = random.random() < 0.35
    customers.append((f"CUST-{cid:04d}", name, city, state, signup, is_churned))

rows = []
order_num = 1001
for _ in range(485):
    cid, cname, city, state, signup, is_churned = random.choice(customers)
    max_day = datetime.date(2025, 9, 15) if is_churned else end_date
    if max_day <= signup:
        max_day = signup + datetime.timedelta(days=15)
    order_date = signup + datetime.timedelta(days=random.randint(0, (max_day - signup).days))

    cat = random.choice(list(CATEGORIES.keys()))
    product, base_price = random.choice(CATEGORIES[cat])
    qty = random.choices([1, 2, 3, 4], weights=[60, 25, 10, 5])[0]
    discount_pct = random.choice([0, 0, 5, 10, 15, 20])
    cost_price = round(base_price * random.uniform(0.55, 0.72), 2)
    channel = random.choice(CHANNELS)
    payment = random.choice(PAYMENTS)
    status = random.choice(STATUSES)

    # Inject realistic data quality defects (~5-8% dirty rows) for cleaning script
    date_str = order_date.strftime("%Y-%m-%d")
    if random.random() < 0.06:
        date_str = order_date.strftime("%d/%m/%Y")  # mixed date format
    if random.random() < 0.04:
        city = f"  {city.lower()}  "  # casing & extra whitespace
    if random.random() < 0.03:
        discount_pct = ""  # missing discount
    if random.random() < 0.025:
        payment = ""  # missing payment mode
    if random.random() < 0.02:
        qty = -qty  # invalid negative qty to catch during validation

    rows.append([
        f"ORD-{order_num}", date_str, cid, cname, city, state,
        cat, product, qty, base_price, cost_price, discount_pct,
        channel, payment, status,
    ])
    order_num += 1

# Inject 15 duplicate rows intentionally
for dup in random.sample(rows, 15):
    rows.append(dup[:])

random.shuffle(rows)

headers = [
    "order_id", "order_date", "customer_id", "customer_name", "city", "state",
    "category", "product_name", "quantity", "unit_price_inr", "unit_cost_inr",
    "discount_pct", "sales_channel", "payment_mode", "order_status",
]

with open(OUT_PATH, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(headers)
    writer.writerows(rows)

print(f"Wrote {len(rows)} raw rows (incl. duplicates & dirty fields) to {OUT_PATH}")
