"""
build_pbip.py
Generates a complete, valid Power BI Project (.pbip) with:
  - Semantic Model (model.bim, TMSL compatibilityLevel 1567):
      * Claims table loaded from Claims.csv via Power Query M + helper columns
      * DimDate DAX calculated table (marked as Date Table)
      * _Measures table with 20 formatted DAX measures in 5 Display Folders
      * Star-schema relationship: Claims[ClaimDate] (*) -> DimDate[Date] (1)
  - Report (PBIR-Legacy report.json, 2 pages @ 1280x720):
      * Page 1: Executive Overview (banner, 4 slicers, 6 KPI cards, monthly combo chart,
                policy rejection bar, state claimed vs paid bar, policy x state matrix)
      * Page 2: Claims Explorer & Risk Deep Dive (banner, 4 slicers, status donut,
                claim-size band column chart, risk vs value scatter, detail table)
  - Standalone importable Power BI Theme JSON (powerbi/ClaimsTheme.json)
"""

import json
import uuid
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CSV_PATH = str((BASE_DIR / "Claims.csv").resolve())
PBI_DIR = BASE_DIR / "powerbi"
MODEL_DIR = PBI_DIR / "InsuranceClaims.SemanticModel"
REPORT_DIR = PBI_DIR / "InsuranceClaims.Report"


def det_guid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"insurance-claims-pbip.{seed}"))


def hex_name(seed: str) -> str:
    return uuid.uuid5(uuid.NAMESPACE_DNS, f"vis.{seed}").hex[:20]


# ---------------------------------------------------------------------------
# Color helpers for Power BI JSON expressions
# ---------------------------------------------------------------------------
def lit_str(val: str) -> dict:
    return {"expr": {"Literal": {"Value": f"'{val}'"}}}


def lit_bool(val: bool) -> dict:
    return {"expr": {"Literal": {"Value": "true" if val else "false"}}}


def lit_num(val) -> dict:
    return {"expr": {"Literal": {"Value": f"{val}D"}}}


def solid_color(hex_code: str) -> dict:
    return {"solid": {"color": lit_str(hex_code)}}


def col_ref(entity: str, prop: str, alias: str) -> dict:
    return {
        "Column": {
            "Expression": {"SourceRef": {"Source": alias}},
            "Property": prop,
        }
    }


def meas_ref(entity: str, prop: str, alias: str) -> dict:
    return {
        "Measure": {
            "Expression": {"SourceRef": {"Source": alias}},
            "Property": prop,
        }
    }


# ---------------------------------------------------------------------------
# Visual container builder
# ---------------------------------------------------------------------------
def make_card_style(title_text: str | None = None, show_title: bool = True, border_color: str = "#E2E8F0", bg_color: str = "#FFFFFF", radius: int = 8) -> dict:
    vc = {
        "background": [{"properties": {"show": lit_bool(True), "color": solid_color(bg_color), "transparency": lit_num(0)}}],
        "border": [{"properties": {"show": lit_bool(True), "color": solid_color(border_color), "radius": lit_num(radius)}}],
        "dropShadow": [{"properties": {"show": lit_bool(True), "color": solid_color("#0F172A"), "transparency": lit_num(92)}}],
        "title": [{
            "properties": {
                "show": lit_bool(show_title and bool(title_text)),
                "text": lit_str(title_text or ""),
                "fontColor": solid_color("#0F172A"),
                "fontSize": lit_num(11),
                "fontFamily": lit_str("Segoe UI Semibold"),
            }
        }],
    }
    return vc


def visual_container(
    seed: str,
    x: float, y: float, w: float, h: float, z: int,
    single_visual: dict,
    tab_order: int | None = None,
) -> dict:
    name = hex_name(seed)
    config = {
        "name": name,
        "layouts": [{
            "id": 0,
            "position": {
                "x": x, "y": y, "z": z,
                "width": w, "height": h,
                "tabOrder": tab_order if tab_order is not None else z,
            },
        }],
        "singleVisual": single_visual,
    }
    return {
        "x": x,
        "y": y,
        "z": z,
        "width": w,
        "height": h,
        "config": json.dumps(config, separators=(",", ":")),
        "filters": "[]",
        "tabOrder": tab_order if tab_order is not None else z,
    }


def make_textbox(seed: str, x, y, w, h, z, title: str, subtitle: str, bg="#1E3A5F", fg="#FFFFFF", sub_fg="#CBD5E1") -> dict:
    sv = {
        "visualType": "textbox",
        "drillFilterOtherVisuals": True,
        "objects": {
            "general": [{
                "properties": {
                    "paragraphs": [
                        {
                            "textRuns": [{
                                "value": title,
                                "textStyle": {"fontFamily": "Segoe UI Bold", "fontSize": "15pt", "fontWeight": "bold", "color": fg},
                            }]
                        },
                        {
                            "textRuns": [{
                                "value": subtitle,
                                "textStyle": {"fontFamily": "Segoe UI", "fontSize": "9.5pt", "color": sub_fg},
                            }]
                        },
                    ]
                }
            }]
        },
        "vcObjects": make_card_style(None, show_title=False, border_color=bg, bg_color=bg, radius=8),
    }
    return visual_container(seed, x, y, w, h, z, sv)


def make_slicer(seed: str, x, y, w, h, z, entity: str, column: str, header: str, mode: str = "Dropdown") -> dict:
    alias = "t"
    qref = f"{entity}.{column}"
    sv = {
        "visualType": "slicer",
        "projections": {"Values": [{"queryRef": qref, "active": True}]},
        "prototypeQuery": {
            "Version": 2,
            "From": [{"Name": alias, "Entity": entity, "Type": 0}],
            "Select": [{"Column": {"Expression": {"SourceRef": {"Source": alias}}, "Property": column}, "Name": qref}],
        },
        "drillFilterOtherVisuals": True,
        "objects": {
            "data": [{"properties": {"mode": lit_str(mode)}}],
            "general": [{"properties": {}}],
            "header": [{"properties": {"show": lit_bool(True), "text": lit_str(header), "fontColor": solid_color("#475569"), "textSize": lit_num(9), "bold": lit_bool(True)}}],
            "items": [{"properties": {"fontColor": solid_color("#0F172A"), "textSize": lit_num(9)}}],
        },
        "vcObjects": make_card_style(None, show_title=False, border_color="#E2E8F0", bg_color="#FFFFFF", radius=8),
    }
    return visual_container(seed, x, y, w, h, z, sv)


def make_kpi_card(seed: str, x, y, w, h, z, measure: str, label: str, accent_hex: str) -> dict:
    alias = "m"
    qref = f"_Measures.{measure}"
    sv = {
        "visualType": "card",
        "projections": {"Values": [{"queryRef": qref}]},
        "prototypeQuery": {
            "Version": 2,
            "From": [{"Name": alias, "Entity": "_Measures", "Type": 0}],
            "Select": [{"Measure": {"Expression": {"SourceRef": {"Source": alias}}, "Property": measure}, "Name": qref}],
        },
        "drillFilterOtherVisuals": True,
        "objects": {
            "labels": [{"properties": {"color": solid_color(accent_hex), "fontSize": lit_num(22), "fontFamily": lit_str("Segoe UI Bold"), "labelDisplayUnits": lit_num(0)}}],
            "categoryLabels": [{"properties": {"show": lit_bool(True), "color": solid_color("#64748B"), "fontSize": lit_num(9), "fontFamily": lit_str("Segoe UI Semibold")}}],
        },
        "vcObjects": make_card_style(label, show_title=False, border_color="#E2E8F0", bg_color="#FFFFFF", radius=8),
    }
    return visual_container(seed, x, y, w, h, z, sv)


def make_combo_monthly(seed: str, x, y, w, h, z) -> dict:
    sv = {
        "visualType": "lineStackedColumnComboChart",
        "projections": {
            "Category": [{"queryRef": "DimDate.MonthName", "active": True}],
            "Series": [{"queryRef": "Claims.Status"}],
            "Y": [{"queryRef": "_Measures.Total Claims"}],
            "Y2": [{"queryRef": "_Measures.Total Claimed INR"}],
        },
        "prototypeQuery": {
            "Version": 2,
            "From": [
                {"Name": "d", "Entity": "DimDate", "Type": 0},
                {"Name": "c", "Entity": "Claims", "Type": 0},
                {"Name": "m", "Entity": "_Measures", "Type": 0},
            ],
            "Select": [
                {**col_ref("DimDate", "MonthName", "d"), "Name": "DimDate.MonthName"},
                {**col_ref("Claims", "Status", "c"), "Name": "Claims.Status"},
                {**meas_ref("_Measures", "Total Claims", "m"), "Name": "_Measures.Total Claims"},
                {**meas_ref("_Measures", "Total Claimed INR", "m"), "Name": "_Measures.Total Claimed INR"},
            ],
            "OrderBy": [{"Direction": 1, "Expression": col_ref("DimDate", "MonthNum", "d")}],
        },
        "drillFilterOtherVisuals": True,
        "objects": {
            "legend": [{"properties": {"show": lit_bool(True), "position": lit_str("Top"), "fontSize": lit_num(8.5)}}],
            "labels": [{"properties": {"show": lit_bool(False)}}],
            "categoryAxis": [{"properties": {"showAxisTitle": lit_bool(False), "fontSize": lit_num(8.5)}}],
            "valueAxis": [{"properties": {"showAxisTitle": lit_bool(True), "titleText": lit_str("Claims"), "fontSize": lit_num(8.5)}}],
            "y2Axis": [{"properties": {"show": lit_bool(True), "showAxisTitle": lit_bool(True), "titleText": lit_str("Claimed (INR)"), "fontSize": lit_num(8.5)}}],
            "dataPoint": [
                {"properties": {"fill": solid_color("#0F766E")}, "selector": {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": {"Column": {"Expression": {"SourceRef": {"Entity": "Claims"}}, "Property": "Status"}}, "Right": {"Literal": {"Value": "'Paid'"}}}}}]}},
                {"properties": {"fill": solid_color("#DC2626")}, "selector": {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": {"Column": {"Expression": {"SourceRef": {"Entity": "Claims"}}, "Property": "Status"}}, "Right": {"Literal": {"Value": "'Rejected'"}}}}}]}},
                {"properties": {"fill": solid_color("#D97706")}, "selector": {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": {"Column": {"Expression": {"SourceRef": {"Entity": "Claims"}}, "Property": "Status"}}, "Right": {"Literal": {"Value": "'Pending'"}}}}}]}},
            ],
        },
        "vcObjects": make_card_style("Monthly Claim Volume by Status & Claimed Trend (INR)"),
    }
    return visual_container(seed, x, y, w, h, z, sv)


def make_policy_rejection_bar(seed: str, x, y, w, h, z) -> dict:
    sv = {
        "visualType": "clusteredBarChart",
        "projections": {
            "Category": [{"queryRef": "Claims.PolicyType", "active": True}],
            "Y": [
                {"queryRef": "_Measures.Rejection Rate %"},
                {"queryRef": "_Measures.Rejection Rate (Resolved) %"},
            ],
        },
        "prototypeQuery": {
            "Version": 2,
            "From": [
                {"Name": "c", "Entity": "Claims", "Type": 0},
                {"Name": "m", "Entity": "_Measures", "Type": 0},
            ],
            "Select": [
                {**col_ref("Claims", "PolicyType", "c"), "Name": "Claims.PolicyType"},
                {**meas_ref("_Measures", "Rejection Rate %", "m"), "Name": "_Measures.Rejection Rate %"},
                {**meas_ref("_Measures", "Rejection Rate (Resolved) %", "m"), "Name": "_Measures.Rejection Rate (Resolved) %"},
            ],
            "OrderBy": [{"Direction": 2, "Expression": meas_ref("_Measures", "Rejection Rate %", "m")}],
        },
        "drillFilterOtherVisuals": True,
        "objects": {
            "legend": [{"properties": {"show": lit_bool(True), "position": lit_str("Top"), "fontSize": lit_num(8.5)}}],
            "labels": [{"properties": {"show": lit_bool(True), "fontSize": lit_num(8.5)}}],
            "categoryAxis": [{"properties": {"showAxisTitle": lit_bool(False), "fontSize": lit_num(9)}}],
            "valueAxis": [{"properties": {"showAxisTitle": lit_bool(False), "fontSize": lit_num(8.5)}}],
            "dataPoint": [
                {"properties": {"fill": solid_color("#DC2626")}, "selector": {"metadata": "_Measures.Rejection Rate %"}},
                {"properties": {"fill": solid_color("#F97316")}, "selector": {"metadata": "_Measures.Rejection Rate (Resolved) %"}},
            ],
        },
        "vcObjects": make_card_style("Policy-wise Rejection Rate (All vs Resolved)"),
    }
    return visual_container(seed, x, y, w, h, z, sv)


def make_state_bar(seed: str, x, y, w, h, z) -> dict:
    sv = {
        "visualType": "clusteredBarChart",
        "projections": {
            "Category": [{"queryRef": "Claims.State", "active": True}],
            "Y": [
                {"queryRef": "_Measures.Total Claimed INR"},
                {"queryRef": "_Measures.Total Paid INR"},
            ],
        },
        "prototypeQuery": {
            "Version": 2,
            "From": [
                {"Name": "c", "Entity": "Claims", "Type": 0},
                {"Name": "m", "Entity": "_Measures", "Type": 0},
            ],
            "Select": [
                {**col_ref("Claims", "State", "c"), "Name": "Claims.State"},
                {**meas_ref("_Measures", "Total Claimed INR", "m"), "Name": "_Measures.Total Claimed INR"},
                {**meas_ref("_Measures", "Total Paid INR", "m"), "Name": "_Measures.Total Paid INR"},
            ],
            "OrderBy": [{"Direction": 2, "Expression": meas_ref("_Measures", "Total Claimed INR", "m")}],
        },
        "drillFilterOtherVisuals": True,
        "objects": {
            "legend": [{"properties": {"show": lit_bool(True), "position": lit_str("Top"), "fontSize": lit_num(8.5)}}],
            "labels": [{"properties": {"show": lit_bool(False)}}],
            "categoryAxis": [{"properties": {"showAxisTitle": lit_bool(False), "fontSize": lit_num(9)}}],
            "valueAxis": [{"properties": {"showAxisTitle": lit_bool(False), "fontSize": lit_num(8.5)}}],
            "dataPoint": [
                {"properties": {"fill": solid_color("#1E3A5F")}, "selector": {"metadata": "_Measures.Total Claimed INR"}},
                {"properties": {"fill": solid_color("#0F766E")}, "selector": {"metadata": "_Measures.Total Paid INR"}},
            ],
        },
        "vcObjects": make_card_style("Regional Claimed vs Paid Amount (INR)"),
    }
    return visual_container(seed, x, y, w, h, z, sv)


def make_policy_state_matrix(seed: str, x, y, w, h, z) -> dict:
    sv = {
        "visualType": "pivotTable",
        "projections": {
            "Rows": [{"queryRef": "Claims.PolicyType", "active": True}],
            "Columns": [{"queryRef": "Claims.State", "active": True}],
            "Values": [{"queryRef": "_Measures.Rejection Rate %"}],
        },
        "prototypeQuery": {
            "Version": 2,
            "From": [
                {"Name": "c", "Entity": "Claims", "Type": 0},
                {"Name": "m", "Entity": "_Measures", "Type": 0},
            ],
            "Select": [
                {**col_ref("Claims", "PolicyType", "c"), "Name": "Claims.PolicyType"},
                {**col_ref("Claims", "State", "c"), "Name": "Claims.State"},
                {**meas_ref("_Measures", "Rejection Rate %", "m"), "Name": "_Measures.Rejection Rate %"},
            ],
        },
        "drillFilterOtherVisuals": True,
        "objects": {
            "grid": [{"properties": {"textSize": lit_num(9.5)}}],
            "columnHeaders": [{"properties": {"bold": lit_bool(True), "fontColor": solid_color("#0F172A"), "backColor": solid_color("#F1F5F9")}}],
            "rowHeaders": [{"properties": {"bold": lit_bool(True), "fontColor": solid_color("#0F172A")}}],
            "subTotals": [{"properties": {"rowSubtotals": lit_bool(True), "columnSubtotals": lit_bool(True)}}],
        },
        "vcObjects": make_card_style("Policy × State Rejection Rate % Matrix"),
    }
    return visual_container(seed, x, y, w, h, z, sv)


def make_status_donut(seed: str, x, y, w, h, z) -> dict:
    sv = {
        "visualType": "donutChart",
        "projections": {
            "Category": [{"queryRef": "Claims.Status", "active": True}],
            "Y": [{"queryRef": "_Measures.Total Claims"}],
        },
        "prototypeQuery": {
            "Version": 2,
            "From": [
                {"Name": "c", "Entity": "Claims", "Type": 0},
                {"Name": "m", "Entity": "_Measures", "Type": 0},
            ],
            "Select": [
                {**col_ref("Claims", "Status", "c"), "Name": "Claims.Status"},
                {**meas_ref("_Measures", "Total Claims", "m"), "Name": "_Measures.Total Claims"},
            ],
        },
        "drillFilterOtherVisuals": True,
        "objects": {
            "legend": [{"properties": {"show": lit_bool(True), "position": lit_str("Right"), "fontSize": lit_num(9)}}],
            "labels": [{"properties": {"show": lit_bool(True), "fontSize": lit_num(8.5)}}],
            "dataPoint": [
                {"properties": {"fill": solid_color("#0F766E")}, "selector": {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": {"Column": {"Expression": {"SourceRef": {"Entity": "Claims"}}, "Property": "Status"}}, "Right": {"Literal": {"Value": "'Paid'"}}}}}]}},
                {"properties": {"fill": solid_color("#DC2626")}, "selector": {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": {"Column": {"Expression": {"SourceRef": {"Entity": "Claims"}}, "Property": "Status"}}, "Right": {"Literal": {"Value": "'Rejected'"}}}}}]}},
                {"properties": {"fill": solid_color("#D97706")}, "selector": {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": {"Column": {"Expression": {"SourceRef": {"Entity": "Claims"}}, "Property": "Status"}}, "Right": {"Literal": {"Value": "'Pending'"}}}}}]}},
            ],
        },
        "vcObjects": make_card_style("Claim Status Distribution"),
    }
    return visual_container(seed, x, y, w, h, z, sv)


def make_band_column(seed: str, x, y, w, h, z) -> dict:
    sv = {
        "visualType": "stackedColumnChart",
        "projections": {
            "Category": [{"queryRef": "Claims.ClaimSizeBand", "active": True}],
            "Series": [{"queryRef": "Claims.Status"}],
            "Y": [{"queryRef": "_Measures.Total Claims"}],
        },
        "prototypeQuery": {
            "Version": 2,
            "From": [
                {"Name": "c", "Entity": "Claims", "Type": 0},
                {"Name": "m", "Entity": "_Measures", "Type": 0},
            ],
            "Select": [
                {**col_ref("Claims", "ClaimSizeBand", "c"), "Name": "Claims.ClaimSizeBand"},
                {**col_ref("Claims", "Status", "c"), "Name": "Claims.Status"},
                {**meas_ref("_Measures", "Total Claims", "m"), "Name": "_Measures.Total Claims"},
            ],
            "OrderBy": [{"Direction": 1, "Expression": col_ref("Claims", "ClaimSizeBand", "c")}],
        },
        "drillFilterOtherVisuals": True,
        "objects": {
            "legend": [{"properties": {"show": lit_bool(True), "position": lit_str("Top"), "fontSize": lit_num(8.5)}}],
            "labels": [{"properties": {"show": lit_bool(True), "fontSize": lit_num(8)}}],
            "categoryAxis": [{"properties": {"showAxisTitle": lit_bool(False), "fontSize": lit_num(8.5)}}],
            "valueAxis": [{"properties": {"showAxisTitle": lit_bool(False), "fontSize": lit_num(8.5)}}],
            "dataPoint": [
                {"properties": {"fill": solid_color("#0F766E")}, "selector": {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": {"Column": {"Expression": {"SourceRef": {"Entity": "Claims"}}, "Property": "Status"}}, "Right": {"Literal": {"Value": "'Paid'"}}}}}]}},
                {"properties": {"fill": solid_color("#DC2626")}, "selector": {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": {"Column": {"Expression": {"SourceRef": {"Entity": "Claims"}}, "Property": "Status"}}, "Right": {"Literal": {"Value": "'Rejected'"}}}}}]}},
                {"properties": {"fill": solid_color("#D97706")}, "selector": {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": {"Column": {"Expression": {"SourceRef": {"Entity": "Claims"}}, "Property": "Status"}}, "Right": {"Literal": {"Value": "'Pending'"}}}}}]}},
            ],
        },
        "vcObjects": make_card_style("Claims by Size Band & Status"),
    }
    return visual_container(seed, x, y, w, h, z, sv)


def make_policy_scatter(seed: str, x, y, w, h, z) -> dict:
    sv = {
        "visualType": "scatterChart",
        "projections": {
            "Category": [{"queryRef": "Claims.PolicyType", "active": True}],
            "Series": [{"queryRef": "Claims.PolicyType"}],
            "X": [{"queryRef": "_Measures.Avg Claim INR"}],
            "Y": [{"queryRef": "_Measures.Rejection Rate (Resolved) %"}],
            "Size": [{"queryRef": "_Measures.Total Claims"}],
        },
        "prototypeQuery": {
            "Version": 2,
            "From": [
                {"Name": "c", "Entity": "Claims", "Type": 0},
                {"Name": "m", "Entity": "_Measures", "Type": 0},
            ],
            "Select": [
                {**col_ref("Claims", "PolicyType", "c"), "Name": "Claims.PolicyType"},
                {**meas_ref("_Measures", "Avg Claim INR", "m"), "Name": "_Measures.Avg Claim INR"},
                {**meas_ref("_Measures", "Rejection Rate (Resolved) %", "m"), "Name": "_Measures.Rejection Rate (Resolved) %"},
                {**meas_ref("_Measures", "Total Claims", "m"), "Name": "_Measures.Total Claims"},
            ],
        },
        "drillFilterOtherVisuals": True,
        "objects": {
            "legend": [{"properties": {"show": lit_bool(True), "position": lit_str("Top"), "fontSize": lit_num(8.5)}}],
            "categoryLabels": [{"properties": {"show": lit_bool(True), "fontSize": lit_num(8.5)}}],
            "valueAxis": [{"properties": {"showAxisTitle": lit_bool(True), "titleText": lit_str("Resolved Rej %")}}],
            "categoryAxis": [{"properties": {"showAxisTitle": lit_bool(True), "titleText": lit_str("Avg Claim (INR)")}}],
        },
        "vcObjects": make_card_style("Policy Risk Matrix: Avg Claim vs Resolved Rejection %"),
    }
    return visual_container(seed, x, y, w, h, z, sv)


def make_detail_table(seed: str, x, y, w, h, z) -> dict:
    cols = [
        ("ClaimID", False),
        ("ClaimDate", False),
        ("State", False),
        ("PolicyType", False),
        ("Status", False),
        ("ClaimedINR", True),
        ("PaidINR", True),
        ("SettlementRatio", False),
    ]
    selects = [
        {**col_ref("Claims", col, "c"), "Name": f"Claims.{col}"}
        for col, _ in cols
    ]
    sv = {
        "visualType": "tableEx",
        "projections": {
            "Values": [{"queryRef": f"Claims.{col}"} for col, _ in cols],
        },
        "prototypeQuery": {
            "Version": 2,
            "From": [{"Name": "c", "Entity": "Claims", "Type": 0}],
            "Select": selects,
            "OrderBy": [{"Direction": 2, "Expression": col_ref("Claims", "ClaimedINR", "c")}],
        },
        "drillFilterOtherVisuals": True,
        "objects": {
            "grid": [{"properties": {"textSize": lit_num(9), "rowPadding": lit_num(3)}}],
            "columnHeaders": [{"properties": {"bold": lit_bool(True), "fontColor": solid_color("#0F172A"), "backColor": solid_color("#F1F5F9")}}],
            "total": [{"properties": {"totals": lit_bool(True)}}],
        },
        "vcObjects": make_card_style("Claims Explorer (Sorted by Claimed INR Descending)"),
    }
    return visual_container(seed, x, y, w, h, z, sv)


# ---------------------------------------------------------------------------
# Semantic Model (TMSL model.bim)
# ---------------------------------------------------------------------------
def build_model_bim() -> dict:
    # Power Query M strings do not use backslash escapes; json.dumps handles JSON escaping.
    m_path = CSV_PATH
    m_expr = [
        "let",
        f'    Source = Csv.Document(File.Contents("{m_path}"), [Delimiter=",", Columns=8, Encoding=65001, QuoteStyle=QuoteStyle.None]),',
        '    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
        '    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{{"ClaimID", type text}, {"ClaimDate", type date}, {"YearMonth", type text}, {"State", type text}, {"PolicyType", type text}, {"Status", type text}, {"ClaimedINR", Int64.Type}, {"PaidINR", Int64.Type}}),',
        '    #"Trimmed Text" = Table.TransformColumns(#"Changed Type",{{"ClaimID", Text.Trim, type text}, {"State", Text.Trim, type text}, {"PolicyType", Text.Trim, type text}, {"Status", Text.Trim, type text}})',
        "in",
        '    #"Trimmed Text"',
    ]

    dim_date_dax = [
        "ADDCOLUMNS(",
        "    CALENDAR(DATE(2025, 1, 1), DATE(2025, 12, 31)),",
        '    "Year", YEAR([Date]),',
        '    "MonthNum", MONTH([Date]),',
        '    "MonthName", FORMAT([Date], "MMM"),',
        '    "YearMonth", FORMAT([Date], "YYYY-MM"),',
        '    "YearMonthSort", YEAR([Date]) * 100 + MONTH([Date]),',
        '    "Quarter", "Q" & QUARTER([Date]),',
        '    "YearQuarter", YEAR([Date]) & " Q" & QUARTER([Date])',
        ")",
    ]

    measures = [
        # 01 Volume
        ("Total Claims", "COUNTROWS('Claims')", "#,##0", "01 Volume"),
        ("Paid Claims", "CALCULATE([Total Claims], 'Claims'[Status] = \"Paid\")", "#,##0", "01 Volume"),
        ("Rejected Claims", "CALCULATE([Total Claims], 'Claims'[Status] = \"Rejected\")", "#,##0", "01 Volume"),
        ("Pending Claims", "CALCULATE([Total Claims], 'Claims'[Status] = \"Pending\")", "#,##0", "01 Volume"),
        ("Resolved Claims", "[Paid Claims] + [Rejected Claims]", "#,##0", "01 Volume"),
        # 02 Rates
        ("Rejection Rate %", "DIVIDE([Rejected Claims], [Total Claims], 0)", "0.00%", "02 Rates"),
        ("Rejection Rate (Resolved) %", "DIVIDE([Rejected Claims], [Resolved Claims], 0)", "0.00%", "02 Rates"),
        ("Approval Rate (Resolved) %", "DIVIDE([Paid Claims], [Resolved Claims], 0)", "0.00%", "02 Rates"),
        ("Pending Rate %", "DIVIDE([Pending Claims], [Total Claims], 0)", "0.00%", "02 Rates"),
        # 03 Financial
        ("Total Claimed INR", "SUM('Claims'[ClaimedINR])", "₹#,##0", "03 Financial"),
        ("Total Paid INR", "SUM('Claims'[PaidINR])", "₹#,##0", "03 Financial"),
        ("Pending Exposure INR", "CALCULATE([Total Claimed INR], 'Claims'[Status] = \"Pending\")", "₹#,##0", "03 Financial"),
        ("Rejected Value INR", "CALCULATE([Total Claimed INR], 'Claims'[Status] = \"Rejected\")", "₹#,##0", "03 Financial"),
        ("Payout Ratio %", "DIVIDE([Total Paid INR], [Total Claimed INR], 0)", "0.00%", "03 Financial"),
        ("Paid Settlement Ratio %", "VAR PaidClaimed = CALCULATE([Total Claimed INR], 'Claims'[Status] = \"Paid\") RETURN DIVIDE([Total Paid INR], PaidClaimed, 0)", "0.00%", "03 Financial"),
        ("Avg Claim INR", "AVERAGE('Claims'[ClaimedINR])", "₹#,##0", "03 Financial"),
        # 04 Time Intelligence
        ("Claims MoM %", "VAR PrevMonthClaims = CALCULATE([Total Claims], DATEADD(DimDate[Date], -1, MONTH)) RETURN DIVIDE([Total Claims] - PrevMonthClaims, PrevMonthClaims)", "+0.0%;-0.0%;0.0%", "04 Time Intelligence"),
        ("Claims YTD", "TOTALYTD([Total Claims], DimDate[Date])", "#,##0", "04 Time Intelligence"),
        # 05 Context
        ("Share of Claims %", "DIVIDE([Total Claims], CALCULATE([Total Claims], ALLSELECTED('Claims')), 0)", "0.0%", "05 Context"),
        ("Rejection vs Portfolio (pp)", "VAR PortfolioRate = CALCULATE([Rejection Rate %], ALL('Claims'[PolicyType], 'Claims'[State])) RETURN ([Rejection Rate %] - PortfolioRate) * 100", "+0.00;-0.00;0.00", "05 Context"),
    ]

    return {
        "compatibilityLevel": 1567,
        "model": {
            "culture": "en-IN",
            "dataAccessOptions": {"legacyRedirects": True, "returnErrorValuesAsNull": True},
            "defaultPowerBIDataSourceVersion": "powerBI_V3",
            "sourceQueryCulture": "en-IN",
            "tables": [
                {
                    "name": "Claims",
                    "lineageTag": det_guid("table.Claims"),
                    "columns": [
                        {"name": "ClaimID", "dataType": "string", "sourceColumn": "ClaimID", "lineageTag": det_guid("col.ClaimID"), "summarizeBy": "none"},
                        {"name": "ClaimDate", "dataType": "dateTime", "sourceColumn": "ClaimDate", "formatString": "yyyy-mm-dd", "lineageTag": det_guid("col.ClaimDate"), "summarizeBy": "none"},
                        {"name": "YearMonth", "dataType": "string", "sourceColumn": "YearMonth", "lineageTag": det_guid("col.YearMonth"), "summarizeBy": "none"},
                        {"name": "State", "dataType": "string", "sourceColumn": "State", "lineageTag": det_guid("col.State"), "summarizeBy": "none"},
                        {"name": "PolicyType", "dataType": "string", "sourceColumn": "PolicyType", "lineageTag": det_guid("col.PolicyType"), "summarizeBy": "none"},
                        {"name": "Status", "dataType": "string", "sourceColumn": "Status", "lineageTag": det_guid("col.Status"), "summarizeBy": "none"},
                        {"name": "ClaimedINR", "dataType": "int64", "sourceColumn": "ClaimedINR", "formatString": "₹#,##0", "lineageTag": det_guid("col.ClaimedINR"), "summarizeBy": "sum"},
                        {"name": "PaidINR", "dataType": "int64", "sourceColumn": "PaidINR", "formatString": "₹#,##0", "lineageTag": det_guid("col.PaidINR"), "summarizeBy": "sum"},
                        {
                            "name": "Quarter",
                            "type": "calculated",
                            "dataType": "string",
                            "expression": '"Q" & QUARTER(\'Claims\'[ClaimDate])',
                            "lineageTag": det_guid("col.Quarter"),
                            "summarizeBy": "none",
                        },
                        {
                            "name": "IsResolved",
                            "type": "calculated",
                            "dataType": "int64",
                            "expression": "IF('Claims'[Status] IN {\"Paid\", \"Rejected\"}, 1, 0)",
                            "lineageTag": det_guid("col.IsResolved"),
                            "summarizeBy": "sum",
                        },
                        {
                            "name": "SettlementRatio",
                            "type": "calculated",
                            "dataType": "double",
                            "formatString": "0.0%",
                            "expression": "IF('Claims'[Status] = \"Paid\", DIVIDE('Claims'[PaidINR], 'Claims'[ClaimedINR], 0), BLANK())",
                            "lineageTag": det_guid("col.SettlementRatio"),
                            "summarizeBy": "average",
                        },
                        {
                            "name": "ClaimSizeBand",
                            "type": "calculated",
                            "dataType": "string",
                            "expression": "SWITCH(TRUE(), 'Claims'[ClaimedINR] < 25000, \"1. Under 25K\", 'Claims'[ClaimedINR] < 75000, \"2. 25K - 75K\", 'Claims'[ClaimedINR] < 150000, \"3. 75K - 1.5L\", \"4. 1.5L+\")",
                            "lineageTag": det_guid("col.ClaimSizeBand"),
                            "summarizeBy": "none",
                        },
                    ],
                    "partitions": [
                        {
                            "name": "Claims-Partition",
                            "mode": "import",
                            "source": {"type": "m", "expression": m_expr},
                        }
                    ],
                },
                {
                    "name": "DimDate",
                    "dataCategory": "Time",
                    "lineageTag": det_guid("table.DimDate"),
                    "columns": [
                        {"name": "Date", "type": "calculatedTableColumn", "dataType": "dateTime", "isNameInferred": True, "isKey": True, "sourceColumn": "[Date]", "formatString": "yyyy-mm-dd", "lineageTag": det_guid("dd.Date"), "summarizeBy": "none"},
                        {"name": "Year", "type": "calculatedTableColumn", "dataType": "int64", "isNameInferred": True, "sourceColumn": "[Year]", "lineageTag": det_guid("dd.Year"), "summarizeBy": "none"},
                        {"name": "MonthNum", "type": "calculatedTableColumn", "dataType": "int64", "isNameInferred": True, "sourceColumn": "[MonthNum]", "lineageTag": det_guid("dd.MonthNum"), "summarizeBy": "none"},
                        {"name": "MonthName", "type": "calculatedTableColumn", "dataType": "string", "isNameInferred": True, "sourceColumn": "[MonthName]", "sortByColumn": "MonthNum", "lineageTag": det_guid("dd.MonthName"), "summarizeBy": "none"},
                        {"name": "YearMonth", "type": "calculatedTableColumn", "dataType": "string", "isNameInferred": True, "sourceColumn": "[YearMonth]", "sortByColumn": "YearMonthSort", "lineageTag": det_guid("dd.YearMonth"), "summarizeBy": "none"},
                        {"name": "YearMonthSort", "type": "calculatedTableColumn", "dataType": "int64", "isNameInferred": True, "sourceColumn": "[YearMonthSort]", "isHidden": True, "lineageTag": det_guid("dd.YearMonthSort"), "summarizeBy": "none"},
                        {"name": "Quarter", "type": "calculatedTableColumn", "dataType": "string", "isNameInferred": True, "sourceColumn": "[Quarter]", "lineageTag": det_guid("dd.Quarter"), "summarizeBy": "none"},
                        {"name": "YearQuarter", "type": "calculatedTableColumn", "dataType": "string", "isNameInferred": True, "sourceColumn": "[YearQuarter]", "lineageTag": det_guid("dd.YearQuarter"), "summarizeBy": "none"},
                    ],
                    "partitions": [
                        {
                            "name": "DimDate-Partition",
                            "mode": "import",
                            "source": {"type": "calculated", "expression": dim_date_dax},
                        }
                    ],
                },
                {
                    "name": "_Measures",
                    "lineageTag": det_guid("table.Measures"),
                    "columns": [
                        {
                            "name": "Placeholder",
                            "type": "calculatedTableColumn",
                            "dataType": "int64",
                            "isNameInferred": True,
                            "isHidden": True,
                            "sourceColumn": "[Value]",
                            "lineageTag": det_guid("m.Placeholder"),
                            "summarizeBy": "none",
                        }
                    ],
                    "measures": [
                        {
                            "name": name,
                            "expression": expr,
                            "formatString": fmt,
                            "displayFolder": folder,
                            "lineageTag": det_guid(f"meas.{name}"),
                        }
                        for name, expr, fmt, folder in measures
                    ],
                    "partitions": [
                        {
                            "name": "_Measures-Partition",
                            "mode": "import",
                            "source": {"type": "calculated", "expression": "DATATABLE(\"Value\", INTEGER, {{1}})"},
                        }
                    ],
                },
            ],
            "relationships": [
                {
                    "name": det_guid("rel.Claims.DimDate"),
                    "fromTable": "Claims",
                    "fromColumn": "ClaimDate",
                    "toTable": "DimDate",
                    "toColumn": "Date",
                }
            ],
            "annotations": [
                {"name": "PBI_QueryOrder", "value": '["Claims"]'},
                {"name": "__PBI_TimeIntelligenceEnabled", "value": "0"},
            ],
        },
    }


# ---------------------------------------------------------------------------
# Report Layout (PBIR-Legacy report.json)
# ---------------------------------------------------------------------------
def build_report_json() -> dict:
    # Page 1: Executive Overview (1280 x 720)
    p1_visuals = [
        # Header banner
        make_textbox(
            "p1.banner", 16, 12, 620, 56, 10,
            "Insurance Claims Analysis Dashboard",
            "FY 2025 Portfolio  ·  2,000 Claims  ·  4 Policy Categories  ·  6 Indian States",
        ),
        # 4 Top Slicers aligned to banner height
        make_slicer("p1.slicer.quarter", 648, 12, 130, 56, 20, "DimDate", "Quarter", "Quarter"),
        make_slicer("p1.slicer.policy", 788, 12, 156, 56, 30, "Claims", "PolicyType", "Policy Type"),
        make_slicer("p1.slicer.state", 954, 12, 160, 56, 40, "Claims", "State", "State"),
        make_slicer("p1.slicer.status", 1124, 12, 140, 56, 50, "Claims", "Status", "Status"),
        # 6 KPI Cards Row (y=80, h=86, gap=12, total=1248 => ~198 each)
        make_kpi_card("p1.kpi.total", 16, 80, 198, 86, 60, "Total Claims", "Total Claims", "#1E3A5F"),
        make_kpi_card("p1.kpi.claimed", 226, 80, 198, 86, 70, "Total Claimed INR", "Total Claimed", "#2563EB"),
        make_kpi_card("p1.kpi.paid", 436, 80, 198, 86, 80, "Total Paid INR", "Total Paid", "#0F766E"),
        make_kpi_card("p1.kpi.payout", 646, 80, 198, 86, 90, "Payout Ratio %", "Payout Ratio", "#0F766E"),
        make_kpi_card("p1.kpi.rej", 856, 80, 198, 86, 100, "Rejection Rate %", "Rejection Rate", "#DC2626"),
        make_kpi_card("p1.kpi.pending", 1066, 80, 198, 86, 110, "Pending Claims", "Pending Claims", "#D97706"),
        # Middle Row (y=178, h=266)
        make_combo_monthly("p1.chart.monthly", 16, 178, 748, 266, 120),
        make_policy_rejection_bar("p1.chart.policy", 776, 178, 488, 266, 130),
        # Bottom Row (y=456, h=250)
        make_state_bar("p1.chart.state", 16, 456, 592, 250, 140),
        make_policy_state_matrix("p1.chart.matrix", 620, 456, 644, 250, 150),
    ]

    # Page 2: Claims Explorer & Risk Deep Dive (1280 x 720)
    p2_visuals = [
        make_textbox(
            "p2.banner", 16, 12, 620, 56, 10,
            "Claims Explorer & Risk Deep Dive",
            "Size Bands  ·  Status Mix  ·  Policy Risk vs Value  ·  Claim-Level Audit Table",
        ),
        make_slicer("p2.slicer.policy", 648, 12, 150, 56, 20, "Claims", "PolicyType", "Policy Type"),
        make_slicer("p2.slicer.state", 808, 12, 150, 56, 30, "Claims", "State", "State"),
        make_slicer("p2.slicer.status", 968, 12, 136, 56, 40, "Claims", "Status", "Status"),
        make_slicer("p2.slicer.band", 1114, 12, 150, 56, 50, "Claims", "ClaimSizeBand", "Claim Size Band"),
        # Top Visuals Row (y=80, h=260)
        make_status_donut("p2.chart.donut", 16, 80, 380, 260, 60),
        make_band_column("p2.chart.bands", 408, 80, 424, 260, 70),
        make_policy_scatter("p2.chart.scatter", 844, 80, 420, 260, 80),
        # Detail Table (y=352, h=354)
        make_detail_table("p2.table.claims", 16, 352, 1248, 354, 90),
    ]

    page_config = {
        "objects": {
            "background": [{"properties": {"color": solid_color("#F3F5F9"), "transparency": lit_num(0)}}],
            "outspace": [{"properties": {"color": solid_color("#E2E8F0"), "transparency": lit_num(0)}}],
        }
    }

    report_config = {
        "version": "5.59",
        "activeSectionIndex": 0,
        "defaultDrillFilterOtherVisuals": True,
        "settings": {
            "useNewFilterPaneExperience": True,
            "allowChangeFilterTypes": True,
            "useStylableVisualContainerHeader": True,
            "queryLimitOption": 6,
            "exportDataMode": 1,
            "useDefaultAggregateDisplayName": True,
        },
        "objects": {
            "section": [{"properties": {"verticalAlignment": lit_str("Top")}}],
        },
    }

    return {
        "config": json.dumps(report_config, separators=(",", ":")),
        "layoutOptimization": 0,
        "filters": "[]",
        "sections": [
            {
                "id": 0,
                "name": "ReportSectionOverview",
                "displayName": "Executive Overview",
                "filters": "[]",
                "ordinal": 0,
                "visualContainers": p1_visuals,
                "config": json.dumps(page_config, separators=(",", ":")),
                "displayOption": 1,
                "width": 1280,
                "height": 720,
            },
            {
                "id": 1,
                "name": "ReportSectionExplorer",
                "displayName": "Claims Explorer",
                "filters": "[]",
                "ordinal": 1,
                "visualContainers": p2_visuals,
                "config": json.dumps(page_config, separators=(",", ":")),
                "displayOption": 1,
                "width": 1280,
                "height": 720,
            },
        ],
    }


def build_theme_json() -> dict:
    return {
        "name": "Insurance Claims Executive Theme",
        "dataColors": [
            "#0F766E",  # Paid / Teal
            "#DC2626",  # Rejected / Coral Red
            "#D97706",  # Pending / Amber
            "#1E3A5F",  # Primary Navy
            "#2563EB",  # Accent Blue
            "#64748B",  # Slate
            "#0D9488",
            "#F97316",
        ],
        "background": "#F3F5F9",
        "foreground": "#0F172A",
        "tableAccent": "#1E3A5F",
        "good": "#0F766E",
        "neutral": "#D97706",
        "bad": "#DC2626",
        "maximum": "#DC2626",
        "center": "#FEF3C7",
        "minimum": "#DCFCE7",
        "textClasses": {
            "callout": {"fontFace": "Segoe UI Bold", "fontSize": 22, "color": "#0F172A"},
            "title": {"fontFace": "Segoe UI Semibold", "fontSize": 11, "color": "#0F172A"},
            "header": {"fontFace": "Segoe UI Semibold", "fontSize": 10, "color": "#475569"},
            "label": {"fontFace": "Segoe UI", "fontSize": 9, "color": "#334155"},
        },
        "visualStyles": {
            "*": {
                "*": {
                    "background": [{"show": True, "color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}],
                    "border": [{"show": True, "color": {"solid": {"color": "#E2E8F0"}}, "radius": 8}],
                    "dropShadow": [{"show": True, "color": {"solid": {"color": "#0F172A"}}, "transparency": 92}],
                }
            }
        },
    }


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def main() -> None:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Root .pbip file
    pbip = {
        "version": "1.0",
        "artifacts": [{"report": {"path": "InsuranceClaims.Report"}}],
        "settings": {"enableAutoRecovery": True},
    }
    write_json(PBI_DIR / "InsuranceClaims.pbip", pbip)

    # 2. Semantic Model files
    pbism = {
        "version": "1.0",
        "settings": {},
    }
    write_json(MODEL_DIR / "definition.pbism", pbism)
    write_json(MODEL_DIR / "model.bim", build_model_bim())

    # 3. Report files
    pbir = {
        "version": "1.0",
        "datasetReference": {
            "byPath": {"path": "../InsuranceClaims.SemanticModel"},
            "byConnection": None,
        },
    }
    write_json(REPORT_DIR / "definition.pbir", pbir)
    write_json(REPORT_DIR / "report.json", build_report_json())

    # 4. Standalone importable theme
    write_json(PBI_DIR / "ClaimsTheme.json", build_theme_json())

    print("Successfully generated Power BI Project at:")
    print(f"  {PBI_DIR / 'InsuranceClaims.pbip'}")
    print(f"  {MODEL_DIR / 'model.bim'}")
    print(f"  {REPORT_DIR / 'report.json'}")
    print(f"  {PBI_DIR / 'ClaimsTheme.json'}")


if __name__ == "__main__":
    main()
