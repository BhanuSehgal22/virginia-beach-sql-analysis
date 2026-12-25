#!/usr/bin/env python3
"""
Build the Excel workbook virginia_beach_permits.xlsx from the cleaned
SQLite table created by scripts/load_sqlite.py.

Sheets
  Summary        key numbers, all calculated with live formulas
  Volume         permits by year, permit type and month, with formulas
  Time to Issue  days from application to issue, with formulas
  Charts         native Excel charts
  Permits        one row per permit (the cleaned table)
  Notes          definitions, cleaning rules, data limits, source

Usage:
    python3 scripts/load_sqlite.py
    python3 scripts/build_workbook.py
"""
import sqlite3
from datetime import date
from pathlib import Path

from openpyxl.worksheet.properties import PageSetupProperties
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.chart.marker import Marker
from openpyxl.formatting.rule import DataBarRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.formula import ArrayFormula

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "permits.db"
OUT = ROOT / "virginia_beach_permits.xlsx"

NAVY = "1F3A5F"
TEAL = "2A7F8E"
GREY = "666666"
thin = Side(style="thin", color="C9D3DF")
BOX = Border(bottom=thin)

H_FONT = Font(bold=True, color="FFFFFF")
H_FILL = PatternFill("solid", fgColor=NAVY)
TITLE = Font(bold=True, size=16, color=NAVY)
SECTION = Font(bold=True, size=12, color=NAVY)
NOTE = Font(italic=True, size=9, color=GREY)


def header_row(ws, row, labels, start_col=1):
    for i, lab in enumerate(labels):
        c = ws.cell(row=row, column=start_col + i, value=lab)
        c.font = H_FONT
        c.fill = H_FILL
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[row].height = 32


def to_date(s):
    return date.fromisoformat(s) if s else None


def main() -> None:
    con = sqlite3.connect(DB)
    permits = con.execute(
        """
        SELECT permit_number, permit_code, permit_type, construction_type, work_type,
               status, application_date, issue_date, final_date, zip, location_rows
        FROM permits
        ORDER BY application_date, permit_number
        """
    ).fetchall()
    years = [r[0] for r in con.execute(
        "SELECT DISTINCT application_year FROM permits ORDER BY 1")]
    types = [r[0] for r in con.execute(
        "SELECT permit_type FROM permits GROUP BY permit_type ORDER BY COUNT(*) DESC, permit_type")]
    months = [r[0] for r in con.execute(
        "SELECT DISTINCT application_month FROM permits ORDER BY 1")]
    last_date = con.execute("SELECT MAX(application_date) FROM permits").fetchone()[0]
    con.close()

    n = len(permits)
    first, last = 2, n + 1  # data rows on the Permits sheet
    ny = len(years)

    wb = Workbook()
    ws_sum = wb.active
    ws_sum.title = "Summary"
    ws_vol = wb.create_sheet("Volume")
    ws_time = wb.create_sheet("Time to Issue")
    ws_chart = wb.create_sheet("Charts")
    ws_data = wb.create_sheet("Permits")
    ws_notes = wb.create_sheet("Notes")

    # ---------------------------------------------------------------- Permits
    cols = ["permit_number", "permit_code", "permit_type", "construction_type",
            "work_type", "status", "application_date", "issue_date", "final_date",
            "zip", "location_rows", "application_year", "days_to_issue",
            "follow_up_days"]
    ws_data.append(cols)
    for c in ws_data[1]:
        c.font = H_FONT
        c.fill = H_FILL
    for i, p in enumerate(permits, start=2):
        (num, code, ptype, ctype, wtype, status, app, iss, fin, zip_, loc) = p
        ws_data.append([
            num, code, ptype, ctype, wtype, status,
            to_date(app), to_date(iss), to_date(fin), zip_, loc,
            f"=YEAR(G{i})",
            f'=IF(H{i}="","",H{i}-G{i})',
            f"=Snapshot-G{i}",
        ])
    for r in range(first, last + 1):
        ws_data.cell(r, 7).number_format = "yyyy-mm-dd"
        ws_data.cell(r, 8).number_format = "yyyy-mm-dd"
        ws_data.cell(r, 9).number_format = "yyyy-mm-dd"
        ws_data.cell(r, 12).number_format = "0"
    widths = [18, 13, 19, 18, 25, 16, 16, 13, 13, 8, 14, 16, 14, 15]
    for i, w in enumerate(widths, start=1):
        ws_data.column_dimensions[get_column_letter(i)].width = w
    ws_data.freeze_panes = "B2"
    ws_data.auto_filter.ref = f"A1:N{last}"

    wb.defined_names["Snapshot"] = DefinedName("Snapshot", attr_text="Notes!$C$5")

    P = "Permits!"

    def rng(col):
        return f"{P}${col}${first}:${col}${last}"

    TYPE = rng("C")
    NUM, APP = rng("A"), rng("G")
    YR, DAYS, FUP = rng("L"), rng("M"), rng("N")

    # ---------------------------------------------------------------- Summary
    ws = ws_sum
    ws["A1"] = "Virginia Beach building permit applications, 2023 to 2026"
    ws["A1"].font = TITLE
    ws["A2"] = ("Every number on this sheet is a formula that reads the Permits sheet. "
                "Source: City of Virginia Beach Open Data Portal.")
    ws["A2"].font = NOTE
    ws.column_dimensions["A"].width = 62
    for col in "BCDE":
        ws.column_dimensions[col].width = 19

    r = 4
    ws.cell(r, 1, "Overview").font = SECTION
    r += 1
    header_row(ws, r, ["Measure", "Value"])
    overview = [
        ("Permits (distinct permit numbers)", f"=COUNTA({NUM})", "#,##0"),
        ("First application date", f"=MIN({APP})", "yyyy-mm-dd"),
        ("Last application date (snapshot date)", f"=MAX({APP})", "yyyy-mm-dd"),
        ("Permits with an issue date", f"=COUNT({DAYS})", "#,##0"),
        ("Median days from application to issue", f"=MEDIAN({DAYS})", "0.0"),
        ("Average days from application to issue", f"=AVERAGE({DAYS})", "0.0"),
        ("Share issued the same day", f"=COUNTIF({DAYS},0)/COUNT({DAYS})", "0.0%"),
        ("Share issued within 7 days", f'=COUNTIFS({DAYS},">=0",{DAYS},"<=7")/COUNT({DAYS})', "0.0%"),
    ]
    for label, formula, fmt in overview:
        r += 1
        ws.cell(r, 1, label).border = BOX
        c = ws.cell(r, 2, formula)
        c.number_format = fmt
        c.border = BOX

    r += 2
    ws.cell(r, 1, "Applications, January 1 to December 18 of each year (like-for-like)").font = SECTION
    r += 1
    header_row(ws, r, ["Year", "Permits", "Change vs prior year", "% change"])
    start = r + 1
    for i, y in enumerate(years):
        r += 1
        ws.cell(r, 1, y).number_format = "0"
        ws.cell(r, 2, f'=SUMPRODUCT(({YR}={y})*(TEXT({APP},"mm-dd")<="12-18"))').number_format = "#,##0"
        if i > 0:
            ws.cell(r, 3, f"=B{r}-B{r-1}").number_format = "+#,##0;-#,##0"
            ws.cell(r, 4, f"=B{r}/B{r-1}-1").number_format = "+0.0%;-0.0%"
    end = r
    r += 1
    ws.cell(r, 1, f"Change {years[0]} to {years[-1]}, same period").font = Font(bold=True)
    ws.cell(r, 3, f"=B{end}-B{start}").number_format = "+#,##0;-#,##0"
    ws.cell(r, 4, f"=B{end}/B{start}-1").number_format = "+0.0%;-0.0%"
    r += 1
    ws.cell(r, 1, "2026 ends on December 18, so full calendar years cannot be compared with 2026.").font = NOTE

    r += 2
    ws.cell(r, 1, "Building permits: days from application to issue").font = SECTION
    r += 1
    header_row(ws, r, ["Group", "Issued permits", "Median days", "Average days", "Share within 7 days"])
    groups = [
        ("Commercial building permits", "D", "Commercial"),
        ("Residential building permits", "D", "Residential"),
        ("New building permits (all)", "E", "New"),
    ]
    for label, col, val in groups:
        r += 1
        g = rng(col)
        ws.cell(r, 1, label)
        ws.cell(r, 2, f'=COUNTIFS({TYPE},"Building",{g},"{val}",{DAYS},">=0")').number_format = "#,##0"
        ws.cell(r, 3, ArrayFormula(
            f"C{r}", f'=MEDIAN(IF(({TYPE}="Building")*({g}="{val}")*({DAYS}<>""),{DAYS}))'
        )).number_format = "0.0"
        ws.cell(r, 4, f'=AVERAGEIFS({DAYS},{TYPE},"Building",{g},"{val}")').number_format = "0.0"
        ws.cell(r, 5, f'=COUNTIFS({TYPE},"Building",{g},"{val}",{DAYS},">=0",{DAYS},"<=7")/B{r}').number_format = "0.0%"

    r += 2
    ws.cell(r, 1, "Utility permits issued within 30 days of application").font = SECTION
    r += 1
    header_row(ws, r, ["Application year", "Applications followed 30+ days",
                       "Issued within 30 days", "Share"])
    for y in years:
        r += 1
        ws.cell(r, 1, y).number_format = "0"
        ws.cell(r, 2, f'=COUNTIFS({TYPE},"Utility",{YR},{y},{FUP},">=30")').number_format = "#,##0"
        ws.cell(r, 3, f'=COUNTIFS({TYPE},"Utility",{YR},{y},{FUP},">=30",{DAYS},">=0",{DAYS},"<=30")').number_format = "#,##0"
        ws.cell(r, 4, f"=C{r}/B{r}").number_format = "0.0%"
    r += 1
    ws.cell(r, 1, "Only applications filed at least 30 days before the snapshot date are counted, so every").font = NOTE
    r += 1
    ws.cell(r, 1, "application had a full 30 days in which it could be issued.").font = NOTE
    ws.sheet_view.showGridLines = False

    # ---------------------------------------------------------------- Volume
    ws = ws_vol
    ws["A1"] = "Application volume"
    ws["A1"].font = TITLE
    ws.column_dimensions["A"].width = 22
    for col in "BCDEFG":
        ws.column_dimensions[col].width = 13

    ws["A3"] = "Permits by application year and permit type"
    ws["A3"].font = SECTION
    header_row(ws, 4, ["Permit type"] + [str(y) for y in years] + ["Total", "Share of all"])
    row0 = 5
    tot_col = get_column_letter(2 + ny)
    for i, t in enumerate(types):
        rr = row0 + i
        ws.cell(rr, 1, t)
        for j, y in enumerate(years):
            ws.cell(rr, 2 + j, f'=COUNTIFS({TYPE},$A{rr},{YR},{y})').number_format = "#,##0"
        last_year_col = get_column_letter(1 + ny)
        ws.cell(rr, 2 + ny, f"=SUM(B{rr}:{last_year_col}{rr})").number_format = "#,##0"
        ws.cell(rr, 3 + ny, f"={tot_col}{rr}/SUM(${tot_col}${row0}:${tot_col}${row0 + len(types) - 1})").number_format = "0.0%"
    tr = row0 + len(types)
    ws.cell(tr, 1, "Total").font = Font(bold=True)
    for j in range(ny + 2):
        col = get_column_letter(2 + j)
        c = ws.cell(tr, 2 + j, f"=SUM({col}{row0}:{col}{tr-1})")
        c.font = Font(bold=True)
        c.number_format = "0.0%" if j == ny + 1 else "#,##0"

    base_col = 3 + ny + 2
    ws.cell(3, base_col, "Change by permit type, 2023 to 2025 (full years)").font = SECTION
    header_row(ws, 4, ["Permit type", "2023", "2025", "Change", "% change"], start_col=base_col)
    bc = get_column_letter(base_col)
    for i, t in enumerate(types):
        rr = row0 + i
        ws.cell(rr, base_col, f"=A{rr}")
        ws.cell(rr, base_col + 1, f'=COUNTIFS({TYPE},{bc}{rr},{YR},2023)').number_format = "#,##0"
        ws.cell(rr, base_col + 2, f'=COUNTIFS({TYPE},{bc}{rr},{YR},2025)').number_format = "#,##0"
        c1, c2 = get_column_letter(base_col + 1), get_column_letter(base_col + 2)
        ws.cell(rr, base_col + 3, f"={c2}{rr}-{c1}{rr}").number_format = "+#,##0;-#,##0"
        ws.cell(rr, base_col + 4, f'=IF({c1}{rr}=0,"n/a",{c2}{rr}/{c1}{rr}-1)').number_format = "+0.0%;-0.0%"
    for k, w in enumerate([22, 10, 10, 10, 11]):
        ws.column_dimensions[get_column_letter(base_col + k)].width = w

    m0 = tr + 3
    ws.cell(m0, 1, "Permits by application month").font = SECTION
    header_row(ws, m0 + 1, ["Month", "Permits"])
    for i, m in enumerate(months):
        rr = m0 + 2 + i
        y, mo = m.split("-")
        ws.cell(rr, 1, date(int(y), int(mo), 1)).number_format = "mmm yyyy"
        ws.cell(rr, 2, f'=COUNTIFS({APP},">="&A{rr},{APP},"<"&EDATE(A{rr},1))').number_format = "#,##0"
    month_first, month_last = m0 + 2, m0 + 1 + len(months)
    ws.cell(month_last + 1, 1, "December 2026 is partial: the data ends on December 18, 2026.").font = NOTE
    ws.freeze_panes = "B5"
    ws.sheet_view.showGridLines = False

    # ---------------------------------------------------------------- Time to Issue
    ws = ws_time
    ws["A1"] = "Days from application to issue"
    ws["A1"].font = TITLE
    ws["A2"] = "Calendar days. Complaint records have no issue date and are not included."
    ws["A2"].font = NOTE
    ws.column_dimensions["A"].width = 22
    for col in "BCDEF":
        ws.column_dimensions[col].width = 14
    header_row(ws, 4, ["Permit type", "Issued permits", "Median days", "Average days",
                       "Share same day", "Share within 7 days"])
    t0 = 5
    for i, t in enumerate(types):
        rr = t0 + i
        ws.cell(rr, 1, t)
        ws.cell(rr, 2, f'=COUNTIFS({TYPE},$A{rr},{DAYS},">=0")').number_format = "#,##0"
        ws.cell(rr, 3, ArrayFormula(
            f"C{rr}", f'=IF(B{rr}=0,"",MEDIAN(IF(({TYPE}=$A{rr})*({DAYS}<>""),{DAYS})))'
        )).number_format = "0.0"
        ws.cell(rr, 4, f'=IF(B{rr}=0,"n/a",AVERAGEIFS({DAYS},{TYPE},$A{rr}))').number_format = "0.0"
        ws.cell(rr, 5, f'=IF(B{rr}=0,"n/a",COUNTIFS({TYPE},$A{rr},{DAYS},0)/B{rr})').number_format = "0.0%"
        ws.cell(rr, 6, f'=IF(B{rr}=0,"n/a",COUNTIFS({TYPE},$A{rr},{DAYS},">=0",{DAYS},"<=7")/B{rr})').number_format = "0.0%"
    tl = t0 + len(types) - 1
    ws.conditional_formatting.add(
        f"C{t0}:C{tl}", DataBarRule(start_type="num", start_value=0, end_type="max", color=TEAL))

    u0 = tl + 3
    ws.cell(u0, 1, "Share issued within 30 days, by application year").font = SECTION
    ws.cell(u0 + 1, 1, "Applications filed at least 30 days before the snapshot date only.").font = NOTE
    header_row(ws, u0 + 2, ["Permit type"] + [str(y) for y in years])
    for i, t in enumerate(types):
        rr = u0 + 3 + i
        ws.cell(rr, 1, t)
        for j, y in enumerate(years):
            denom = f'COUNTIFS({TYPE},$A{rr},{YR},{y},{FUP},">=30")'
            numer = f'COUNTIFS({TYPE},$A{rr},{YR},{y},{FUP},">=30",{DAYS},">=0",{DAYS},"<=30")'
            # Complaint records never carry an issue date, so the share is not meaningful.
            ws.cell(rr, 2 + j, f'=IF(OR($A{rr}="Complaint",{denom}=0),"n/a",{numer}/{denom})').number_format = "0.0%"
    util_row = u0 + 3 + types.index("Utility")

    hb = u0 + 3 + len(types) + 2
    ws.cell(hb, 1, "Chart data: Utility permits").font = NOTE
    header_row(ws, hb + 1, ["Application year", "Share issued within 30 days"])
    for j, y in enumerate(years):
        ws.cell(hb + 2 + j, 1, y).number_format = "0"
        src = get_column_letter(2 + j)
        ws.cell(hb + 2 + j, 2, f"={src}{util_row}").number_format = "0.0%"
    ws.sheet_view.showGridLines = False

    # ---------------------------------------------------------------- Charts
    ws = ws_chart
    ws["A1"] = "Charts"
    ws["A1"].font = TITLE
    ws.sheet_view.showGridLines = False

    line = LineChart()
    line.title = "Permit applications per month, Jan 2023 - Dec 2026"
    line.y_axis.title = "Permits"
    line.height = 9
    line.width = 22
    data = Reference(ws_vol, min_col=2, min_row=m0 + 1, max_row=month_last)
    cats = Reference(ws_vol, min_col=1, min_row=month_first, max_row=month_last)
    line.add_data(data, titles_from_data=True)
    line.set_categories(cats)
    line.legend = None
    s = line.series[0]
    s.graphicalProperties.line.solidFill = NAVY
    s.graphicalProperties.line.width = 22000
    s.marker = Marker(symbol=None)
    s.smooth = False
    line.x_axis.number_format = "mmm yyyy"
    line.x_axis.majorUnit = 3
    ws.add_chart(line, "A3")

    bar = BarChart()
    bar.type = "bar"
    bar.title = "Median days from application to issue, by permit type"
    bar.height = 10
    bar.width = 22
    data = Reference(ws_time, min_col=3, min_row=4, max_row=tl)
    cats = Reference(ws_time, min_col=1, min_row=t0, max_row=tl)
    bar.add_data(data, titles_from_data=True)
    bar.set_categories(cats)
    bar.legend = None
    bar.series[0].graphicalProperties.solidFill = TEAL
    ws.add_chart(bar, "A22")

    ub = BarChart()
    ub.type = "col"
    ub.title = "Utility permits issued within 30 days, by application year"
    ub.height = 9
    ub.width = 16
    data = Reference(ws_time, min_col=2, min_row=hb + 1, max_row=hb + 1 + ny)
    cats = Reference(ws_time, min_col=1, min_row=hb + 2, max_row=hb + 1 + ny)
    ub.add_data(data, titles_from_data=True)
    ub.set_categories(cats)
    ub.legend = None
    ub.series[0].graphicalProperties.solidFill = NAVY
    ub.y_axis.number_format = "0%"
    ub.y_axis.scaling.max = 1
    ub.dLbls = DataLabelList()
    ub.dLbls.showVal = True
    ub.dLbls.showSerName = False
    ub.dLbls.showCatName = False
    ub.dLbls.showLegendKey = False
    ub.dLbls.numFmt = "0.0%"
    ws.add_chart(ub, "A43")

    # ---------------------------------------------------------------- Notes
    ws = ws_notes
    ws.column_dimensions["A"].width = 3
    ws.column_dimensions["B"].width = 30
    ws.column_dimensions["C"].width = 100
    ws["B1"] = "Notes"
    ws["B1"].font = TITLE
    notes = [
        ("Snapshot date", to_date(last_date)),
        ("Source", "City of Virginia Beach Open Data Portal, Building Permits Applications"),
        ("Source page", "https://data.virginiabeach.gov/maps/15292e05ab3a42d5984e6033b2f6a6d4"),
        ("Retrieved", "December 24, 2026"),
        ("Rows in source", "115,072 rows; 112,679 distinct permit numbers"),
        ("Grain of this workbook", "One row per permit. Repeated permit numbers are one permit listed at several locations."),
        ("Days to issue", "Issue date minus application date, in calendar days."),
        ("Follow-up days", "Snapshot date minus application date. Used to count only applications that had time to be issued."),
        ("Complaint records", "Complaint records never have an issue date, so they are excluded from time-to-issue results."),
        ("Status labels", "'Closed' was the usual finished status in 2023-2024; 'Final' replaced it from late 2025. Status is not compared across years."),
        ("Partial year", "2026 runs from January 1 to December 18 only."),
        ("Columns removed", "CreatedBy, work description, street address, unit, parcel id (GPIN), city and state."),
    ]
    for i, (k, v) in enumerate(notes, start=5):
        ws.cell(i, 2, k).font = Font(bold=True)
        c = ws.cell(i, 3, v)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        if k == "Snapshot date":
            c.number_format = "yyyy-mm-dd"
    d = 5 + len(notes) + 1
    ws.cell(d, 2, "Disclaimer").font = Font(bold=True)
    ws.cell(d, 3, (
        "The data made available here has been modified for use from its original source, which is the "
        "City of Virginia Beach. Neither the City of Virginia Beach nor the Office of the Chief Information "
        "Officer (CIO) makes any claims as to the completeness, timeliness, accuracy or content of any data "
        "contained in this application; makes any representation of any kind, including, but not limited to, "
        "warranty of the accuracy or fitness for a particular use; nor are any such warranties to be implied "
        "or inferred with respect to the information or data furnished herein. The data is subject to change "
        "as modifications and updates are complete. It is understood that the information contained in the "
        "web feed is being used at one's own risk.")).alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[d].height = 120
    ws.sheet_view.showGridLines = False

    # Print each summary sheet on one landscape page.
    for ws in (ws_sum, ws_time, ws_chart, ws_notes):
        ws.page_setup.orientation = "landscape"
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 1
        ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    wb.save(OUT)
    print(f"Wrote {OUT} ({n:,} permits)")


if __name__ == "__main__":
    main()
