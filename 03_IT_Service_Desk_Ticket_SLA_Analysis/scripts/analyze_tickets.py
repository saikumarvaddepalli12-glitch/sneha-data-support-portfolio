#!/usr/bin/env python3
"""Generate synthetic L1 IT Service Desk tickets, compute SLA KPIs, and build Excel workbook (.xlsx)."""

import csv
import datetime
import os
import random
import zipfile
from collections import Counter, defaultdict
from xml.sax.saxutils import escape
import xml.etree.ElementTree as ET

random.seed(77)

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
EXCEL_DIR = os.path.join(BASE_DIR, "excel")
OUT_DIR = os.path.join(BASE_DIR, "outputs")
for d in (DATA_DIR, EXCEL_DIR, OUT_DIR):
    os.makedirs(d, exist_ok=True)

CSV_PATH = os.path.join(DATA_DIR, "service_desk_tickets.csv")
XLSX_PATH = os.path.join(EXCEL_DIR, "Service_Desk_SLA_Tracker.xlsx")
REPORT_PATH = os.path.join(OUT_DIR, "sla_summary_report.txt")

PRIORITIES = [
    ("P1 - Critical", 2.0, 6),
    ("P2 - High", 4.0, 18),
    ("P3 - Medium", 8.0, 48),
    ("P4 - Low", 24.0, 28),
]
CATEGORIES = [
    "Password / MFA Reset",
    "Outlook / MS Teams Issue",
    "Wi-Fi / VPN Connectivity",
    "Software Install / Access",
    "Slow Laptop / Hardware",
    "Account Lockout / Permissions",
]
CHANNELS = ["Phone", "Email", "Self-Service Portal", "MS Teams Chat"]
AGENTS = ["Agent_A", "Agent_B", "Agent_C", "Agent_D", "Agent_E"]


def col_letter(idx: int) -> str:
    s = ""
    while idx > 0:
        idx, rem = divmod(idx - 1, 26)
        s = chr(65 + rem) + s
    return s


def cell_inline(ref: str, val, style: int = 0) -> str:
    if isinstance(val, str) and val.startswith("="):
        return f'<c r="{ref}" s="{style}"><f>{escape(val[1:])}</f></c>'
    if isinstance(val, (int, float)):
        return f'<c r="{ref}" s="{style}"><v>{val}</v></c>'
    return f'<c r="{ref}" t="inlineStr" s="{style}"><is><t>{escape(str(val))}</t></is></c>'


def make_sheet_xml(rows: list[list], widths: list[float], freeze_y: int = 1, styles_map: dict | None = None) -> str:
    max_col = max(len(r) for r in rows) if rows else 1
    max_row = len(rows)
    cols_xml = "".join(f'<col min="{i}" max="{i}" width="{w}" customWidth="1"/>' for i, w in enumerate(widths, 1))
    data_xml = []
    for ri, row in enumerate(rows, 1):
        ht = ' ht="22" customHeight="1"' if ri == 1 else ""
        cells = []
        for ci, val in enumerate(row, 1):
            st = 1 if ri == 1 else 0
            if styles_map and (ri, ci) in styles_map:
                st = styles_map[(ri, ci)]
            cells.append(cell_inline(f"{col_letter(ci)}{ri}", val, st))
        data_xml.append(f'<row r="{ri}"{ht}>{"".join(cells)}</row>')
    pane = f'<pane ySplit="{freeze_y}" topLeftCell="A{freeze_y + 1}" activePane="bottomLeft" state="frozen"/><selection pane="bottomLeft" activeCell="A{freeze_y + 1}" sqref="A{freeze_y + 1}"/>'
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<dimension ref="A1:{col_letter(max_col)}{max_row}"/>'
        f'<sheetViews><sheetView workbookViewId="0">{pane}</sheetView></sheetViews>'
        f'<sheetFormatPr defaultRowHeight="15"/><cols>{cols_xml}</cols>'
        f'<sheetData>{"".join(data_xml)}</sheetData></worksheet>'
    )


def write_xlsx(sheets: list[tuple[str, str]], out_path: str) -> None:
    overrides = "".join(
        f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        for i in range(1, len(sheets) + 1)
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
        f"{overrides}</Types>"
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        '</Relationships>'
    )
    sheet_tags = "".join(f'<sheet name="{escape(n)}" sheetId="{i}" r:id="rId{i}"/>' for i, (n, _) in enumerate(sheets, 1))
    wb_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<sheets>{sheet_tags}</sheets></workbook>'
    )
    wb_rels_items = "".join(
        f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>'
        for i in range(1, len(sheets) + 1)
    ) + f'<Relationship Id="rId{len(sheets) + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
    wb_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f"{wb_rels_items}</Relationships>"
    )
    styles_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <numFmts count="2">
    <numFmt numFmtId="164" formatCode="#,##0.00"/>
    <numFmt numFmtId="165" formatCode="0.0%"/>
  </numFmts>
  <fonts count="3">
    <font><sz val="10"/><color rgb="FF1F2937"/><name val="Calibri"/></font>
    <font><b/><sz val="10"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>
    <font><b/><sz val="10"/><color rgb="FF1B365D"/><name val="Calibri"/></font>
  </fonts>
  <fills count="4">
    <fill><patternFill patternType="none"/></fill>
    <fill><patternFill patternType="gray125"/></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FF1B365D"/><bgColor indexed="64"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFEAF0F7"/><bgColor indexed="64"/></patternFill></fill>
  </fills>
  <borders count="2">
    <border><left/><right/><top/><bottom/><diagonal/></border>
    <border><left/><right/><top/><bottom style="thin"><color rgb="FFCBD5E1"/></bottom><diagonal/></border>
  </borders>
  <cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
  <cellXfs count="5">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
    <xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="center"/></xf>
    <xf numFmtId="0" fontId="2" fillId="3" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1"/>
    <xf numFmtId="164" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>
    <xf numFmtId="165" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>
  </cellXfs>
  <cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
</styleSheet>"""

    parts = {
        "[Content_Types].xml": content_types,
        "_rels/.rels": root_rels,
        "xl/workbook.xml": wb_xml,
        "xl/_rels/workbook.xml.rels": wb_rels,
        "xl/styles.xml": styles_xml,
    }
    for i, (_, xml_str) in enumerate(sheets, 1):
        parts[f"xl/worksheets/sheet{i}.xml"] = xml_str
    for k, v in parts.items():
        ET.fromstring(v.encode("utf-8"))
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for k, v in parts.items():
            z.writestr(k, v.encode("utf-8"))


def main():
    start = datetime.date(2025, 10, 1)
    p_names = [p[0] for p in PRIORITIES]
    p_weights = [p[2] for p in PRIORITIES]
    p_sla = {p[0]: p[1] for p in PRIORITIES}

    tickets = []
    for i in range(1, 401):
        tid = f"INC-{10000 + i}"
        created_date = start + datetime.timedelta(days=random.randint(0, 91))
        created_hour = random.choices(range(8, 22), weights=[5, 12, 16, 14, 10, 7, 12, 14, 10, 6, 4, 3, 2, 1])[0]
        prio = random.choices(p_names, weights=p_weights)[0]
        sla_hrs = p_sla[prio]
        cat = random.choices(CATEGORIES, weights=[26, 22, 18, 12, 10, 12])[0]
        channel = random.choices(CHANNELS, weights=[38, 24, 18, 20])[0]
        agent = random.choice(AGENTS)

        # Realistic resolution times (~85% meet SLA, ~15% breach)
        if random.random() < 0.85:
            res_hrs = round(random.uniform(0.25, sla_hrs * 0.92), 2)
        else:
            res_hrs = round(random.uniform(sla_hrs * 1.05, sla_hrs * 1.95), 2)

        # Escalated ~18% (hardware / permissions / persistent VPN)
        escalated = "Yes" if (cat in ("Slow Laptop / Hardware", "Wi-Fi / VPN Connectivity") and random.random() < 0.30) or random.random() < 0.08 else "No"
        reopened = "Yes" if random.random() < 0.07 else "No"
        csat = random.choices([5, 4, 3, 2, 1], weights=[42, 34, 14, 6, 4])[0] if res_hrs <= sla_hrs else random.choices([5, 4, 3, 2, 1], weights=[12, 22, 30, 22, 14])[0]

        tickets.append([
            tid, created_date.isoformat(), f"{created_hour:02d}:00", prio, cat,
            channel, agent, sla_hrs, res_hrs,
            "Met" if res_hrs <= sla_hrs else "Breached",
            escalated, reopened, csat,
        ])

    with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["ticket_id", "created_date", "created_hour", "priority", "category", "channel", "assigned_agent", "sla_target_hrs", "resolution_hrs", "sla_status", "escalated_l2", "reopened", "csat_score"])
        w.writerows(tickets)

    # Summary stats report
    total = len(tickets)
    met = sum(1 for t in tickets if t[9] == "Met")
    breached = total - met
    avg_res = sum(t[8] for t in tickets) / total
    avg_csat = sum(t[12] for t in tickets) / total
    esc_cnt = sum(1 for t in tickets if t[10] == "Yes")
    reopen_cnt = sum(1 for t in tickets if t[11] == "Yes")
    by_cat = defaultdict(list)
    by_prio = defaultdict(list)
    for t in tickets:
        by_cat[t[4]].append(t)
        by_prio[t[3]].append(t)

    lines = [
        "IT SERVICE DESK TICKET & SLA RESOLUTION REPORT (Q4 2025)",
        "=" * 58,
        f"Total L1 Tickets          : {total}",
        f"SLA Met                   : {met} ({met / total * 100:.1f}%)",
        f"SLA Breached              : {breached} ({breached / total * 100:.1f}%)",
        f"Average Resolution (MTTR) : {avg_res:.2f} hrs",
        f"Escalated to Tier-2       : {esc_cnt} ({esc_cnt / total * 100:.1f}%)",
        f"Reopened Tickets          : {reopen_cnt} ({reopen_cnt / total * 100:.1f}%)",
        f"Average CSAT Score (1-5)  : {avg_csat:.2f}",
        "",
        "BY PRIORITY",
    ]
    for pr in p_names:
        grp = by_prio[pr]
        m = sum(1 for t in grp if t[9] == "Met")
        mttr = sum(t[8] for t in grp) / len(grp)
        lines.append(f"  {pr:<15}: {len(grp):>3} tickets | SLA Met {m / len(grp) * 100:>5.1f}% | Avg MTTR {mttr:>5.2f} hrs")
    lines.append("")
    lines.append("BY CATEGORY (Sorted by Volume)")
    for cat, grp in sorted(by_cat.items(), key=lambda x: -len(x[1])):
        m = sum(1 for t in grp if t[9] == "Met")
        lines.append(f"  {cat:<30}: {len(grp):>3} tickets | SLA Met {m / len(grp) * 100:>5.1f}%")

    report = "\n".join(lines) + "\n"
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write(report)
    print(report)

    # Build multi-sheet Excel workbook with live formulas
    last_t = len(tickets) + 1
    t_rows = [["Ticket ID", "Created Date", "Hour", "Priority", "Category", "Channel", "Agent", "SLA Target (Hrs)", "Resolution (Hrs)", "SLA Status", "Escalated L2", "Reopened", "CSAT (1-5)"]]
    for i, t in enumerate(tickets, 2):
        row = t[:]
        row[9] = f'=IF(I{i}<=H{i},"Met","Breached")'
        t_rows.append(row)

    cat_rows = [["Category", "Total Tickets", "SLA Met", "SLA Breached", "SLA Compliance %", "Avg Resolution (Hrs)", "Avg CSAT"]]
    for ri, cat in enumerate(CATEGORIES, 2):
        cat_rows.append([
            cat,
            f'=COUNTIF(Tickets!$E$2:$E${last_t},A{ri})',
            f'=COUNTIFS(Tickets!$E$2:$E${last_t},A{ri},Tickets!$J$2:$J${last_t},"Met")',
            f'=COUNTIFS(Tickets!$E$2:$E${last_t},A{ri},Tickets!$J$2:$J${last_t},"Breached")',
            f'=IF(B{ri}>0,C{ri}/B{ri},0)',
            f'=AVERAGEIF(Tickets!$E$2:$E${last_t},A{ri},Tickets!$I$2:$I${last_t})',
            f'=AVERAGEIF(Tickets!$E$2:$E${last_t},A{ri},Tickets!$M$2:$M${last_t})',
        ])

    dash_rows = [
        ["IT SERVICE DESK & SLA DASHBOARD", "Q4 2025 — Live Excel Formulas"],
        ["Metric", "Value", "Target / Note"],
        ["Total L1 Tickets", f"=COUNTA(Tickets!A2:A{last_t})", "400 Q4 sample incidents"],
        ["SLA Met Tickets", f'=COUNTIF(Tickets!J2:J{last_t},"Met")', "Resolved within priority SLA"],
        ["SLA Breached Tickets", f'=COUNTIF(Tickets!J2:J{last_t},"Breached")', "Exceeded priority SLA"],
        ["SLA Compliance %", f'=COUNTIF(Tickets!J2:J{last_t},"Met")/COUNTA(Tickets!A2:A{last_t})', "Target >= 90%"],
        ["Average Resolution Time (Hrs)", f"=AVERAGE(Tickets!I2:I{last_t})", "Overall MTTR"],
        ["Tier-2 Escalation Rate %", f'=COUNTIF(Tickets!K2:K{last_t},"Yes")/COUNTA(Tickets!A2:A{last_t})', "Target <= 20%"],
        ["Ticket Reopen Rate %", f'=COUNTIF(Tickets!L2:L{last_t},"Yes")/COUNTA(Tickets!A2:A{last_t})', "Target <= 5%"],
        ["Average CSAT (1-5)", f"=AVERAGE(Tickets!M2:M{last_t})", "Target >= 4.2"],
    ]
    d_styles = {(1, 1): 1, (1, 2): 1, (2, 1): 2, (2, 2): 2, (2, 3): 2, (6, 2): 4, (7, 2): 3, (8, 2): 4, (9, 2): 4, (10, 2): 3}
    c_styles = {}
    for ri in range(2, len(CATEGORIES) + 2):
        c_styles[(ri, 5)] = 4
        c_styles[(ri, 6)] = 3
        c_styles[(ri, 7)] = 3

    sheets = [
        ("Dashboard", make_sheet_xml(dash_rows, [32, 18, 30], freeze_y=2, styles_map=d_styles)),
        ("Tickets", make_sheet_xml(t_rows, [12, 13, 8, 14, 28, 18, 10, 16, 16, 12, 12, 11, 11], freeze_y=1)),
        ("Category_Summary", make_sheet_xml(cat_rows, [28, 13, 10, 13, 18, 20, 12], freeze_y=1, styles_map=c_styles)),
    ]
    write_xlsx(sheets, XLSX_PATH)
    print(f"Created {XLSX_PATH} ({os.path.getsize(XLSX_PATH)} bytes)")
    print(f"Created {CSV_PATH}")


if __name__ == "__main__":
    main()
