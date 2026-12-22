# 03 — IT Service Desk Ticket & SLA Resolution Analysis

**Tools:** Microsoft Excel / Power BI · SQL · L1 Troubleshooting SOP

## What This Project Includes
- `data/service_desk_tickets.csv` — 400 realistic Q4 2025 L1 IT Service Desk tickets (`P1–P4`, category, channel, agent, SLA target, resolution hours, escalation, reopen, CSAT)
- `excel/Service_Desk_SLA_Tracker.xlsx` — **Ready-to-open Excel workbook** with 3 sheets:
  1. **Dashboard** — live SLA compliance %, MTTR, escalation rate, reopen rate, and CSAT
  2. **Tickets** — all 400 rows with `IF` formula computing `Met` vs `Breached`
  3. **Category_Summary** — `COUNTIF`, `COUNTIFS`, and `AVERAGEIF` breakdown per incident category
- `sql/service_desk_sla_queries.sql` — 7 SQL queries (SLA compliance, priority breakdown, breach drivers, agent workload, channel share, peak hours, breach impact on CSAT)
- `docs/L1_Troubleshooting_SOP.md` — practical L1 troubleshooting playbook (logging checklist, SLA matrix, Password/MFA, Outlook/Teams, Wi-Fi/VPN, Slow Laptop, Tier-2 escalation rules)
- `outputs/sla_summary_report.txt` — exact computed KPI report

## How to Run
```bash
python3 scripts/analyze_tickets.py
```

## Power BI Visual Layout (Optional Import of `service_desk_tickets.csv`)
- KPI Cards: `Total Tickets`, `SLA Compliance %`, `Avg MTTR (hrs)`, `Tier-2 Escalation %`, `Avg CSAT`
- Clustered bar: Ticket Volume & Breaches by `category`
- Column chart: `created_hour` ticket volume (identifies peak staffing hours)
- Table: Agent SLA compliance % and CSAT comparison
