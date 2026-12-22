#!/usr/bin/env python3
"""Generate synthetic inventory & vendor PO CSVs and build a real multi-sheet Excel tracker (.xlsx).

Pure Python standard library — creates live Excel formulas (SUM, COUNTIF, SUMIF,
AVERAGEIF, IF) with bold styled headers, frozen panes, and proper column widths.
"""

import csv
import datetime
import os
import random
import zipfile
from xml.sax.saxutils import escape
import xml.etree.ElementTree as ET

random.seed(108)

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
EXCEL_DIR = os.path.join(BASE_DIR, "excel")
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(EXCEL_DIR, exist_ok=True)

INV_CSV = os.path.join(DATA_DIR, "inventory_stock.csv")
PO_CSV = os.path.join(DATA_DIR, "vendor_orders.csv")
XLSX_PATH = os.path.join(EXCEL_DIR, "Inventory_Vendor_KPI_Tracker.xlsx")

VENDORS = [
    ("VND-01", "Deccan Supply Co."),
    ("VND-02", "Kaveri Components"),
    ("VND-03", "Bharat Electronics Hub"),
    ("VND-04", "Sahyadri Packaging"),
    ("VND-05", "Narmada Logistics"),
    ("VND-06", "Coastal Tech Trade"),
]
CATEGORIES = ["IT Accessories", "Office Supplies", "Packaging", "Networking", "Spare Parts"]
WAREHOUSES = ["Hyderabad-WH1", "Hyderabad-WH2", "Bengaluru-WH1"]


def generate_csvs():
    inv_rows = []
    for i in range(1, 121):
        sku = f"SKU-{i:04d}"
        cat = random.choice(CATEGORIES)
        item = f"{cat.split()[0]} Item {i:03d}"
        wh = random.choice(WAREHOUSES)
        vendor_id, vendor_name = random.choice(VENDORS)
        reorder_pt = random.randint(20, 80)
        # Mix healthy, low-stock, and stockout rows realistically
        stock_roll = random.random()
        if stock_roll < 0.12:
            on_hand = 0
        elif stock_roll < 0.35:
            on_hand = random.randint(1, reorder_pt)
        else:
            on_hand = random.randint(reorder_pt + 5, reorder_pt * 3)
        unit_cost = round(random.uniform(120, 4500), 2)
        inv_rows.append([sku, item, cat, wh, vendor_id, vendor_name, on_hand, reorder_pt, unit_cost])

    with open(INV_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sku", "item_name", "category", "warehouse", "vendor_id", "vendor_name", "qty_on_hand", "reorder_point", "unit_cost_inr"])
        w.writerows(inv_rows)

    po_rows = []
    start = datetime.date(2025, 1, 1)
    for p in range(1, 251):
        po_id = f"PO-{p:04d}"
        vid, vname = random.choice(VENDORS)
        cat = random.choice(CATEGORIES)
        po_date = start + datetime.timedelta(days=random.randint(0, 340))
        lead_promised = random.randint(3, 12)
        promised = po_date + datetime.timedelta(days=lead_promised)
        # Different vendor reliability profiles
        late_prob = 0.15 if vid in ("VND-01", "VND-04") else (0.38 if vid == "VND-06" else 0.25)
        delay_days = random.randint(1, 7) if random.random() < late_prob else random.randint(-1, 0)
        actual = promised + datetime.timedelta(days=delay_days)
        qty_ordered = random.randint(10, 120)
        defect_rate_draw = random.random()
        qty_defective = random.randint(1, max(2, qty_ordered // 12)) if defect_rate_draw < 0.18 else 0
        unit_price = round(random.uniform(120, 4200), 2)
        po_rows.append([
            po_id, po_date.isoformat(), vid, vname, cat,
            promised.isoformat(), actual.isoformat(),
            max(0, delay_days), qty_ordered, qty_defective, unit_price,
        ])

    with open(PO_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["po_id", "po_date", "vendor_id", "vendor_name", "category", "promised_date", "actual_date", "delay_days", "qty_ordered", "qty_defective", "unit_price_inr"])
        w.writerows(po_rows)

    return inv_rows, po_rows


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
        cells = []
        ht = ' ht="22" customHeight="1"' if ri == 1 else ""
        for ci, val in enumerate(row, 1):
            ref = f"{col_letter(ci)}{ri}"
            st = 1 if ri == 1 else 0
            if styles_map and (ri, ci) in styles_map:
                st = styles_map[(ri, ci)]
            cells.append(cell_inline(ref, val, st))
        data_xml.append(f'<row r="{ri}"{ht}>{"".join(cells)}</row>')
    pane = f'<pane ySplit="{freeze_y}" topLeftCell="A{freeze_y + 1}" activePane="bottomLeft" state="frozen"/><selection pane="bottomLeft" activeCell="A{freeze_y + 1}" sqref="A{freeze_y + 1}"/>' if freeze_y > 0 else ""
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<dimension ref="A1:{col_letter(max_col)}{max_row}"/>'
        f'<sheetViews><sheetView workbookViewId="0">{pane}</sheetView></sheetViews>'
        f'<sheetFormatPr defaultRowHeight="15"/><cols>{cols_xml}</cols>'
        f'<sheetData>{"".join(data_xml)}</sheetData>'
        '</worksheet>'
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
    sheet_tags = "".join(
        f'<sheet name="{escape(name)}" sheetId="{i}" r:id="rId{i}"/>'
        for i, (name, _) in enumerate(sheets, 1)
    )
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
    # styles: 0=normal, 1=bold navy header white text, 2=bold label, 3=number #,##0.00, 4=percent 0.0%, 5=KPI value bold
    styles_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <numFmts count="2">
    <numFmt numFmtId="164" formatCode="#,##0.00"/>
    <numFmt numFmtId="165" formatCode="0.0%"/>
  </numFmts>
  <fonts count="4">
    <font><sz val="10"/><color rgb="FF1F2937"/><name val="Calibri"/></font>
    <font><b/><sz val="10"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>
    <font><b/><sz val="10"/><color rgb="FF1B365D"/><name val="Calibri"/></font>
    <font><b/><sz val="13"/><color rgb="FF1B365D"/><name val="Calibri"/></font>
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
  <cellXfs count="6">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
    <xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="center"/></xf>
    <xf numFmtId="0" fontId="2" fillId="3" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1"/>
    <xf numFmtId="164" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>
    <xf numFmtId="165" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>
    <xf numFmtId="0" fontId="3" fillId="3" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1"/>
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
    print(f"Created {out_path} ({os.path.getsize(out_path)} bytes)")


def main():
    inv_rows, po_rows = generate_csvs()

    # Sheet 2: Inventory (with formula columns Stock Value & Reorder Status!)
    inv_sheet_rows = [["SKU", "Item Name", "Category", "Warehouse", "Vendor ID", "Vendor Name", "Qty On Hand", "Reorder Point", "Unit Cost (INR)", "Stock Value (INR)", "Stock Status"]]
    for i, r in enumerate(inv_rows, 2):
        inv_sheet_rows.append(r + [
            f"=G{i}*I{i}",
            f'=IF(G{i}=0,"Stockout",IF(G{i}<=H{i},"Reorder Now","Healthy"))',
        ])

    # Sheet 3: Vendor_Orders (with formula columns PO Spend, On-Time Flag, Defect Rate)
    po_sheet_rows = [["PO ID", "PO Date", "Vendor ID", "Vendor Name", "Category", "Promised Date", "Actual Date", "Delay Days", "Qty Ordered", "Qty Defective", "Unit Price (INR)", "PO Value (INR)", "Delivery Status", "Defect Rate"]]
    for i, r in enumerate(po_rows, 2):
        po_sheet_rows.append(r + [
            f"=I{i}*K{i}",
            f'=IF(H{i}=0,"On Time","Late")',
            f"=IF(I{i}>0,J{i}/I{i},0)",
        ])

    # Sheet 4: Vendor_Scorecard (live COUNTIFS / SUMIF / AVERAGEIF formulas!)
    sc_rows = [["Vendor ID", "Vendor Name", "Total POs", "On-Time POs", "On-Time Delivery %", "Total Spend (INR)", "Defective Units", "Total Units", "Defect Rate %"]]
    last_po = len(po_rows) + 1
    for ri, (vid, vname) in enumerate(VENDORS, 2):
        sc_rows.append([
            vid,
            vname,
            f'=COUNTIF(Vendor_Orders!$C$2:$C${last_po},A{ri})',
            f'=COUNTIFS(Vendor_Orders!$C$2:$C${last_po},A{ri},Vendor_Orders!$M$2:$M${last_po},"On Time")',
            f'=IF(C{ri}>0,D{ri}/C{ri},0)',
            f'=SUMIF(Vendor_Orders!$C$2:$C${last_po},A{ri},Vendor_Orders!$L$2:$L${last_po})',
            f'=SUMIF(Vendor_Orders!$C$2:$C${last_po},A{ri},Vendor_Orders!$J$2:$J${last_po})',
            f'=SUMIF(Vendor_Orders!$C$2:$C${last_po},A{ri},Vendor_Orders!$I$2:$I${last_po})',
            f'=IF(H{ri}>0,G{ri}/H{ri},0)',
        ])

    # Sheet 1: Dashboard (KPI summary pulling live formulas from all other sheets!)
    last_inv = len(inv_rows) + 1
    dash_rows = [
        ["INVENTORY & VENDOR KPI DASHBOARD", "Live Excel Formulas — Refresh Automatically"],
        ["Metric", "Value", "Notes"],
        ["Total Active SKUs", f"=COUNTA(Inventory!A2:A{last_inv})", "Unique stock keeping units"],
        ["Healthy SKUs", f'=COUNTIF(Inventory!K2:K{last_inv},"Healthy")', "Above reorder point"],
        ["Low Stock (Reorder Now)", f'=COUNTIF(Inventory!K2:K{last_inv},"Reorder Now")', "At or below reorder point"],
        ["Stockout SKUs", f'=COUNTIF(Inventory!K2:K{last_inv},"Stockout")', "Zero units on hand"],
        ["Total Inventory Value (INR)", f"=SUM(Inventory!J2:J{last_inv})", "Qty on hand x unit cost"],
        ["Total Purchase Orders (2025)", f"=COUNTA(Vendor_Orders!A2:A{last_po})", "All vendor POs"],
        ["Total PO Spend (INR)", f"=SUM(Vendor_Orders!L2:L{last_po})", "Qty ordered x unit price"],
        ["Overall On-Time Delivery %", f'=COUNTIF(Vendor_Orders!M2:M{last_po},"On Time")/COUNTA(Vendor_Orders!A2:A{last_po})', "Delay days = 0"],
        ["Average Delay (Late POs, Days)", f'=AVERAGEIF(Vendor_Orders!H2:H{last_po},">0")', "Mean delay for late deliveries"],
        ["Overall Defect Rate %", f"=SUM(Vendor_Orders!J2:J{last_po})/SUM(Vendor_Orders!I2:I{last_po})", "Defective units / ordered units"],
    ]
    dash_styles = {
        (1, 1): 1, (1, 2): 1,
        (2, 1): 2, (2, 2): 2, (2, 3): 2,
        (7, 2): 3, (9, 2): 3, (10, 2): 4, (11, 2): 3, (12, 2): 4,
    }
    sc_styles = {}
    for ri in range(2, len(VENDORS) + 2):
        sc_styles[(ri, 5)] = 4
        sc_styles[(ri, 6)] = 3
        sc_styles[(ri, 9)] = 4
    po_styles = {(ri, 12): 3 for ri in range(2, last_po + 1)}
    for ri in range(2, last_po + 1):
        po_styles[(ri, 14)] = 4
    inv_styles = {(ri, 9): 3 for ri in range(2, last_inv + 1)}
    for ri in range(2, last_inv + 1):
        inv_styles[(ri, 10)] = 3

    sheets = [
        ("Dashboard", make_sheet_xml(dash_rows, [32, 20, 34], freeze_y=2, styles_map=dash_styles)),
        ("Inventory", make_sheet_xml(inv_sheet_rows, [11, 18, 16, 16, 11, 22, 12, 14, 15, 16, 14], freeze_y=1, styles_map=inv_styles)),
        ("Vendor_Orders", make_sheet_xml(po_sheet_rows, [10, 12, 10, 22, 15, 13, 13, 11, 12, 13, 14, 15, 14, 12], freeze_y=1, styles_map=po_styles)),
        ("Vendor_Scorecard", make_sheet_xml(sc_rows, [11, 22, 11, 12, 18, 18, 14, 12, 14], freeze_y=1, styles_map=sc_styles)),
    ]
    write_xlsx(sheets, XLSX_PATH)
    print(f"Wrote {len(inv_rows)} inventory rows -> {INV_CSV}")
    print(f"Wrote {len(po_rows)} vendor PO rows   -> {PO_CSV}")


if __name__ == "__main__":
    main()
