"""
build_dashboard.py
Reads Claims.csv and builds a self-contained, zero-dependency, interactive
Power BI-style HTML dashboard at dashboard/index.html (works offline via file://).
"""

import csv
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CSV_PATH = BASE_DIR / "Claims.csv"
OUT_PATH = BASE_DIR / "dashboard" / "index.html"


def main() -> None:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with CSV_PATH.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    states = sorted({r["State"] for r in rows})
    policies = sorted({r["PolicyType"] for r in rows})
    statuses = ["Paid", "Rejected", "Pending"]
    state_idx = {s: i for i, s in enumerate(states)}
    policy_idx = {p: i for i, p in enumerate(policies)}
    status_idx = {s: i for i, s in enumerate(statuses)}

    # Compact numeric tuple array: [ClaimID, ClaimDate, YearMonth, StateIdx, PolicyIdx, StatusIdx, ClaimedINR, PaidINR]
    compact = [
        [
            r["ClaimID"],
            r["ClaimDate"],
            r["YearMonth"],
            state_idx[r["State"]],
            policy_idx[r["PolicyType"]],
            status_idx[r["Status"]],
            int(r["ClaimedINR"]),
            int(r["PaidINR"]),
        ]
        for r in rows
    ]

    payload = {
        "states": states,
        "policies": policies,
        "statuses": statuses,
        "rows": compact,
    }
    data_json = json.dumps(payload, separators=(",", ":"))

    html = HTML_TEMPLATE.replace("__CLAIMS_DATA_JSON__", data_json)
    OUT_PATH.write_text(html, encoding="utf-8")
    size_kb = OUT_PATH.stat().st_size / 1024
    print(f"Generated {OUT_PATH} ({size_kb:.1f} KB, {len(compact)} claims embedded).")


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Insurance Claims Analysis Dashboard</title>
  <style>
    :root {
      --bg: #f3f5f9;
      --surface: #ffffff;
      --surface-2: #f8fafc;
      --border: #e2e8f0;
      --border-strong: #cbd5e1;
      --text: #0f172a;
      --text-muted: #475569;
      --text-soft: #64748b;
      --navy: #1e3a5f;
      --blue: #2563eb;
      --paid: #0f766e;
      --paid-bg: #ccfbf1;
      --paid-soft: rgba(15, 118, 110, 0.12);
      --rejected: #dc2626;
      --rejected-bg: #fee2e2;
      --rejected-soft: rgba(220, 38, 38, 0.12);
      --pending: #d97706;
      --pending-bg: #fef3c7;
      --pending-soft: rgba(217, 119, 6, 0.14);
      --shadow: 0 1px 3px rgba(15, 23, 42, 0.06), 0 1px 2px rgba(15, 23, 42, 0.04);
      --shadow-md: 0 8px 24px rgba(15, 23, 42, 0.12);
      --radius: 12px;
      --radius-sm: 8px;
      --heat-low: #dcfce7;
      --heat-mid: #fef3c7;
      --heat-high: #fecaca;
      --heat-severe: #fca5a5;
    }

    [data-theme="dark"] {
      --bg: #0b1120;
      --surface: #111827;
      --surface-2: #1e293b;
      --border: #263245;
      --border-strong: #334155;
      --text: #f1f5f9;
      --text-muted: #cbd5e1;
      --text-soft: #94a3b8;
      --navy: #60a5fa;
      --blue: #60a5fa;
      --paid: #2dd4bf;
      --paid-bg: rgba(45, 212, 191, 0.16);
      --paid-soft: rgba(45, 212, 191, 0.16);
      --rejected: #f87171;
      --rejected-bg: rgba(248, 113, 113, 0.18);
      --rejected-soft: rgba(248, 113, 113, 0.18);
      --pending: #fbbf24;
      --pending-bg: rgba(251, 191, 36, 0.16);
      --pending-soft: rgba(251, 191, 36, 0.16);
      --shadow: 0 1px 3px rgba(0, 0, 0, 0.35);
      --shadow-md: 0 12px 32px rgba(0, 0, 0, 0.55);
      --heat-low: rgba(16, 185, 129, 0.22);
      --heat-mid: rgba(245, 158, 11, 0.26);
      --heat-high: rgba(239, 68, 68, 0.32);
      --heat-severe: rgba(220, 38, 38, 0.48);
    }

    * { box-sizing: border-box; margin: 0; padding: 0; }
    html, body {
      font-family: "Segoe UI", system-ui, -apple-system, BlinkMacSystemFont, Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.45;
      -webkit-font-smoothing: antialiased;
    }

    .app {
      max-width: 1480px;
      margin: 0 auto;
      padding: 16px 20px 36px;
    }

    /* Header */
    .topbar {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 14px;
    }
    .brand {
      display: flex;
      align-items: center;
      gap: 12px;
    }
    .brand-icon {
      width: 40px;
      height: 40px;
      border-radius: 10px;
      background: linear-gradient(135deg, #1e3a5f 0%, #0f766e 100%);
      display: grid;
      place-items: center;
      color: #fff;
      font-weight: 800;
      font-size: 16px;
      letter-spacing: -0.5px;
      flex-shrink: 0;
    }
    .brand h1 {
      font-size: 19px;
      font-weight: 700;
      letter-spacing: -0.02em;
    }
    .brand p {
      font-size: 12.5px;
      color: var(--text-soft);
    }
    .topbar-actions {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }
    .badge-pass {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      background: var(--paid-soft);
      color: var(--paid);
      border: 1px solid rgba(15, 118, 110, 0.25);
      padding: 6px 11px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
      transition: transform 0.12s ease;
    }
    .badge-pass:hover { transform: translateY(-1px); }
    .dot-green { width: 7px; height: 7px; border-radius: 50%; background: var(--paid); }
    .btn {
      background: var(--surface);
      color: var(--text);
      border: 1px solid var(--border);
      padding: 6px 12px;
      border-radius: var(--radius-sm);
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
      box-shadow: var(--shadow);
      transition: background 0.15s, border-color 0.15s;
    }
    .btn:hover { background: var(--surface-2); border-color: var(--border-strong); }
    .btn-primary {
      background: var(--navy);
      color: #fff;
      border-color: transparent;
    }
    [data-theme="dark"] .btn-primary { color: #0b1120; }
    .btn-primary:hover { opacity: 0.92; background: var(--navy); }

    /* Filter Bar */
    .filters {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 12px 14px;
      box-shadow: var(--shadow);
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 12px 18px;
      margin-bottom: 14px;
    }
    .filter-group {
      display: flex;
      align-items: center;
      gap: 6px;
      flex-wrap: wrap;
    }
    .filter-label {
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--text-soft);
      margin-right: 2px;
    }
    .pill-group {
      display: inline-flex;
      background: var(--surface-2);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 2px;
      gap: 2px;
    }
    .pill {
      border: none;
      background: transparent;
      color: var(--text-muted);
      padding: 4px 9px;
      border-radius: 6px;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
      transition: background 0.12s, color 0.12s;
    }
    .pill:hover { color: var(--text); }
    .pill.active {
      background: var(--surface);
      color: var(--text);
      box-shadow: 0 1px 2px rgba(15, 23, 42, 0.12);
    }
    select, input[type="search"] {
      background: var(--surface-2);
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 5px 10px;
      font-size: 12.5px;
      font-weight: 500;
      outline: none;
    }
    select:focus, input[type="search"]:focus { border-color: var(--blue); }
    .filter-summary {
      margin-left: auto;
      font-size: 12px;
      color: var(--text-soft);
      font-variant-numeric: tabular-nums;
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .active-chips {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin-bottom: 12px;
    }
    .chip {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      background: var(--surface);
      border: 1px solid var(--border-strong);
      border-radius: 999px;
      padding: 2px 9px;
      font-size: 11.5px;
      font-weight: 600;
      color: var(--text-muted);
    }
    .chip button {
      background: none;
      border: none;
      color: var(--text-soft);
      cursor: pointer;
      font-size: 13px;
      line-height: 1;
      padding: 0 1px;
    }
    .chip button:hover { color: var(--rejected); }

    /* KPI Strip */
    .kpi-grid {
      display: grid;
      grid-template-columns: repeat(6, minmax(0, 1fr));
      gap: 12px;
      margin-bottom: 14px;
    }
    @media (max-width: 1200px) { .kpi-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
    @media (max-width: 640px) { .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }

    .kpi-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 13px 15px;
      box-shadow: var(--shadow);
      position: relative;
      overflow: hidden;
    }
    .kpi-card::before {
      content: "";
      position: absolute;
      left: 0; top: 0; right: 0;
      height: 3px;
      background: var(--accent, var(--navy));
    }
    .kpi-title {
      font-size: 11.5px;
      font-weight: 600;
      color: var(--text-soft);
      text-transform: uppercase;
      letter-spacing: 0.04em;
      margin-bottom: 6px;
    }
    .kpi-value {
      font-size: 24px;
      font-weight: 800;
      letter-spacing: -0.02em;
      font-variant-numeric: tabular-nums;
      line-height: 1.15;
    }
    .kpi-sub {
      margin-top: 5px;
      font-size: 11.5px;
      color: var(--text-muted);
      font-variant-numeric: tabular-nums;
    }

    /* Insights Strip */
    .insights-bar {
      background: var(--surface);
      border: 1px solid var(--border);
      border-left: 4px solid var(--blue);
      border-radius: var(--radius);
      padding: 10px 15px;
      margin-bottom: 14px;
      box-shadow: var(--shadow);
      font-size: 12.5px;
      color: var(--text-muted);
      display: flex;
      flex-wrap: wrap;
      gap: 6px 20px;
      align-items: center;
    }
    .insights-bar strong { color: var(--text); }
    .insight-tag {
      font-size: 10.5px;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--blue);
    }

    /* Chart Grid */
    .grid-2 {
      display: grid;
      grid-template-columns: 1.45fr 1fr;
      gap: 14px;
      margin-bottom: 14px;
    }
    .grid-equal {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 14px;
      margin-bottom: 14px;
    }
    .grid-3 {
      display: grid;
      grid-template-columns: 0.9fr 1.1fr;
      gap: 14px;
      margin-bottom: 14px;
    }
    @media (max-width: 1024px) {
      .grid-2, .grid-equal, .grid-3 { grid-template-columns: 1fr; }
    }

    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 15px 16px;
      box-shadow: var(--shadow);
      display: flex;
      flex-direction: column;
      min-width: 0;
    }
    .card-header {
      display: flex;
      flex-wrap: wrap;
      align-items: flex-start;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 10px;
    }
    .card-title {
      font-size: 14px;
      font-weight: 700;
      letter-spacing: -0.01em;
    }
    .card-subtitle {
      font-size: 11.5px;
      color: var(--text-soft);
      margin-top: 1px;
    }
    .legend-row {
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      font-size: 11.5px;
      color: var(--text-muted);
      margin-top: 6px;
    }
    .legend-item { display: inline-flex; align-items: center; gap: 5px; }
    .swatch { width: 10px; height: 10px; border-radius: 3px; display: inline-block; }

    /* SVG & Interactive Bars */
    .chart-wrap { width: 100%; overflow-x: auto; position: relative; }
    svg text { font-family: inherit; user-select: none; }
    .clickable { cursor: pointer; }
    .bar-hover:hover { opacity: 0.84; }

    /* Policy / State Horizontal Bars */
    .metric-list { display: flex; flex-direction: column; gap: 11px; margin-top: 4px; }
    .metric-row {
      padding: 8px 10px;
      border-radius: 8px;
      border: 1px solid transparent;
      cursor: pointer;
      transition: background 0.12s, border-color 0.12s;
    }
    .metric-row:hover { background: var(--surface-2); border-color: var(--border); }
    .metric-row.selected { background: var(--surface-2); border-color: var(--blue); }
    .metric-row-top {
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      font-size: 12.5px;
      margin-bottom: 5px;
      gap: 8px;
    }
    .metric-name { font-weight: 700; }
    .metric-stats { font-variant-numeric: tabular-nums; font-size: 12px; color: var(--text-muted); }
    .dual-bar-track {
      height: 10px;
      background: var(--surface-2);
      border-radius: 999px;
      overflow: hidden;
      position: relative;
      border: 1px solid var(--border);
    }
    .bar-fill {
      height: 100%;
      border-radius: 999px;
      transition: width 0.25s ease;
    }
    .mini-meta {
      margin-top: 4px;
      display: flex;
      justify-content: space-between;
      font-size: 11px;
      color: var(--text-soft);
      font-variant-numeric: tabular-nums;
    }

    /* Heatmap */
    .heatmap-table {
      width: 100%;
      border-collapse: separate;
      border-spacing: 5px;
      font-size: 12px;
      font-variant-numeric: tabular-nums;
    }
    .heatmap-table th {
      font-size: 11px;
      font-weight: 700;
      color: var(--text-soft);
      padding: 4px 2px;
      text-align: center;
    }
    .heatmap-table th.row-head {
      text-align: left;
      padding-right: 8px;
      color: var(--text);
      font-size: 12px;
    }
    .heat-cell {
      border-radius: 7px;
      text-align: center;
      padding: 10px 4px;
      font-weight: 700;
      cursor: pointer;
      border: 2px solid transparent;
      transition: transform 0.1s, border-color 0.12s;
      color: #0f172a;
    }
    [data-theme="dark"] .heat-cell { color: #f8fafc; }
    .heat-cell:hover { transform: scale(1.04); border-color: var(--text); }
    .heat-cell.selected { border-color: var(--blue); box-shadow: 0 0 0 1px var(--blue); }
    .heat-cell small { display: block; font-size: 10px; font-weight: 500; opacity: 0.78; margin-top: 1px; }

    /* Table */
    .table-controls {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 10px;
    }
    .table-scroll {
      overflow-x: auto;
      margin-top: 10px;
      border: 1px solid var(--border);
      border-radius: 8px;
    }
    table.data-table {
      width: 100%;
      border-collapse: collapse;
      font-size: 12.5px;
      font-variant-numeric: tabular-nums;
    }
    table.data-table th {
      background: var(--surface-2);
      color: var(--text-soft);
      font-weight: 700;
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      padding: 9px 12px;
      text-align: left;
      border-bottom: 1px solid var(--border);
      cursor: pointer;
      white-space: nowrap;
      user-select: none;
    }
    table.data-table th:hover { color: var(--text); }
    table.data-table th.num, table.data-table td.num { text-align: right; }
    table.data-table td {
      padding: 8px 12px;
      border-bottom: 1px solid var(--border);
      white-space: nowrap;
    }
    table.data-table tr:last-child td { border-bottom: none; }
    table.data-table tbody tr:hover { background: var(--surface-2); }
    .status-pill {
      display: inline-block;
      padding: 2px 9px;
      border-radius: 999px;
      font-size: 11px;
      font-weight: 700;
    }
    .status-Paid { background: var(--paid-bg); color: var(--paid); }
    .status-Rejected { background: var(--rejected-bg); color: var(--rejected); }
    .status-Pending { background: var(--pending-bg); color: var(--pending); }

    .pagination {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-top: 10px;
      font-size: 12px;
      color: var(--text-soft);
      flex-wrap: wrap;
      gap: 8px;
    }

    /* Tooltip */
    #tooltip {
      position: fixed;
      pointer-events: none;
      background: rgba(15, 23, 42, 0.96);
      color: #f8fafc;
      padding: 9px 12px;
      border-radius: 8px;
      font-size: 12px;
      line-height: 1.45;
      box-shadow: var(--shadow-md);
      z-index: 9999;
      opacity: 0;
      transition: opacity 0.08s ease;
      max-width: 260px;
      font-variant-numeric: tabular-nums;
    }
    #tooltip .tt-title { font-weight: 700; margin-bottom: 3px; color: #fff; }
    #tooltip .tt-row { display: flex; justify-content: space-between; gap: 14px; }

    /* Modal */
    .modal-backdrop {
      position: fixed;
      inset: 0;
      background: rgba(15, 23, 42, 0.55);
      display: none;
      place-items: center;
      padding: 20px;
      z-index: 10000;
    }
    .modal-backdrop.open { display: grid; }
    .modal {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 14px;
      max-width: 680px;
      width: 100%;
      max-height: 85vh;
      overflow-y: auto;
      padding: 20px 22px;
      box-shadow: var(--shadow-md);
    }
    .modal h2 { font-size: 16px; margin-bottom: 4px; }
    .modal p.lead { font-size: 12.5px; color: var(--text-soft); margin-bottom: 12px; }
    .audit-table { width: 100%; border-collapse: collapse; font-size: 12.5px; }
    .audit-table th, .audit-table td {
      padding: 7px 10px;
      border-bottom: 1px solid var(--border);
      text-align: left;
    }
    .audit-table th { font-size: 11px; text-transform: uppercase; color: var(--text-soft); }
    .pass-chip {
      background: var(--paid-bg); color: var(--paid);
      padding: 2px 8px; border-radius: 999px; font-weight: 700; font-size: 11px;
    }
    .empty-state {
      text-align: center;
      padding: 36px 16px;
      color: var(--text-soft);
      font-size: 13px;
    }
    footer {
      text-align: center;
      font-size: 11.5px;
      color: var(--text-soft);
      margin-top: 18px;
    }
  </style>
</head>
<body>
  <div class="app">
    <header class="topbar">
      <div class="brand">
        <div class="brand-icon">IC</div>
        <div>
          <h1>Insurance Claims Analysis Dashboard</h1>
          <p>Interactive FY 2025 Portfolio &middot; 2,000 Claims &middot; 4 Policy Categories &middot; 6 States</p>
        </div>
      </div>
      <div class="topbar-actions">
        <button class="badge-pass" id="openAuditBtn" title="View SQL & Excel Data Validation Audit">
          <span class="dot-green"></span> 10/10 SQL Checks PASS
        </button>
        <button class="btn" id="themeBtn" title="Toggle light/dark theme">Dark Mode</button>
        <button class="btn btn-primary" id="resetBtn">Reset Filters</button>
      </div>
    </header>

    <section class="filters" aria-label="Dashboard slicers">
      <div class="filter-group">
        <span class="filter-label">Quarter</span>
        <div class="pill-group" id="quarterPills">
          <button class="pill active" data-q="ALL">All</button>
          <button class="pill" data-q="Q1">Q1</button>
          <button class="pill" data-q="Q2">Q2</button>
          <button class="pill" data-q="Q3">Q3</button>
          <button class="pill" data-q="Q4">Q4</button>
        </div>
      </div>

      <div class="filter-group">
        <span class="filter-label">Policy</span>
        <select id="policySelect"><option value="ALL">All Policies</option></select>
      </div>

      <div class="filter-group">
        <span class="filter-label">State</span>
        <select id="stateSelect"><option value="ALL">All States</option></select>
      </div>

      <div class="filter-group">
        <span class="filter-label">Month</span>
        <select id="monthSelect"><option value="ALL">All Months</option></select>
      </div>

      <div class="filter-group">
        <span class="filter-label">Status</span>
        <div class="pill-group" id="statusPills">
          <button class="pill active" data-s="ALL">All</button>
          <button class="pill" data-s="Paid">Paid</button>
          <button class="pill" data-s="Rejected">Rejected</button>
          <button class="pill" data-s="Pending">Pending</button>
        </div>
      </div>

      <div class="filter-summary">
        <span id="filterCount">Showing 2,000 of 2,000 claims</span>
      </div>
    </section>

    <div class="active-chips" id="activeChips"></div>

    <section class="kpi-grid" id="kpiGrid"></section>

    <section class="insights-bar" id="insightsBar"></section>

    <section class="grid-2">
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Monthly Claim Volume &amp; Trend</div>
            <div class="card-subtitle">Stacked claim count by status with overlay trend line (click a month to filter)</div>
          </div>
          <div class="pill-group" id="trendLineToggle">
            <button class="pill active" data-mode="claimed">Claimed &#8377;</button>
            <button class="pill" data-mode="paid">Paid &#8377;</button>
            <button class="pill" data-mode="rejRes">Resolved Rej %</button>
          </div>
        </div>
        <div class="chart-wrap" id="monthlyChart"></div>
        <div class="legend-row" id="monthlyLegend"></div>
      </div>

      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Policy-wise Rejection Patterns</div>
            <div class="card-subtitle">All-claims rejection % vs resolved-only % (click to cross-filter)</div>
          </div>
          <div class="pill-group" id="policyRateMode">
            <button class="pill active" data-pm="all">All %</button>
            <button class="pill" data-pm="resolved">Resolved %</button>
          </div>
        </div>
        <div class="metric-list" id="policyChart"></div>
      </div>
    </section>

    <section class="grid-equal">
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Regional (State) Comparison</div>
            <div class="card-subtitle">Click any state to filter dashboard visuals</div>
          </div>
          <select id="stateMetricSelect" aria-label="State chart metric">
            <option value="rejAll">Rejection Rate (All %)</option>
            <option value="rejRes">Rejection Rate (Resolved %)</option>
            <option value="claimed">Total Claimed (&#8377;)</option>
            <option value="paid">Total Paid (&#8377;)</option>
            <option value="payout">Payout Ratio (%)</option>
            <option value="count">Claim Volume</option>
          </select>
        </div>
        <div class="metric-list" id="stateChart"></div>
      </div>

      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Policy &times; State Rejection Heatmap</div>
            <div class="card-subtitle">Click any cell to cross-filter Policy &amp; State together</div>
          </div>
          <div class="pill-group" id="heatmapMode">
            <button class="pill active" data-hm="all">All %</button>
            <button class="pill" data-hm="resolved">Resolved %</button>
          </div>
        </div>
        <div class="chart-wrap" id="heatmapChart"></div>
        <div class="legend-row">
          <span class="legend-item"><span class="swatch" style="background:var(--heat-low)"></span> &lt; 15%</span>
          <span class="legend-item"><span class="swatch" style="background:var(--heat-mid)"></span> 15–22%</span>
          <span class="legend-item"><span class="swatch" style="background:var(--heat-high)"></span> 22–30%</span>
          <span class="legend-item"><span class="swatch" style="background:var(--heat-severe)"></span> 30%+</span>
        </div>
      </div>
    </section>

    <section class="grid-3">
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Claim Status Breakdown</div>
            <div class="card-subtitle">Click a status slice to filter</div>
          </div>
        </div>
        <div class="chart-wrap" id="statusDonut"></div>
      </div>

      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Claim Size Distribution &amp; Payout Mix</div>
            <div class="card-subtitle">Claim counts and rejection rate across value bands (INR)</div>
          </div>
        </div>
        <div class="chart-wrap" id="bandChart"></div>
      </div>
    </section>

    <section class="card">
      <div class="card-header">
        <div>
          <div class="card-title">Claims Explorer</div>
          <div class="card-subtitle">Click column headers to sort &middot; Search by Claim ID, Policy, State, or Status</div>
        </div>
        <div class="table-controls">
          <input type="search" id="searchInput" placeholder="Search Claim ID (e.g. C0144)..." />
          <button class="btn" id="exportCsvBtn">Export Filtered CSV</button>
        </div>
      </div>
      <div class="table-scroll">
        <table class="data-table">
          <thead>
            <tr id="tableHead">
              <th data-col="0">Claim ID</th>
              <th data-col="1">Date</th>
              <th data-col="3">State</th>
              <th data-col="4">Policy</th>
              <th data-col="5">Status</th>
              <th data-col="6" class="num">Claimed (&#8377;)</th>
              <th data-col="7" class="num">Paid (&#8377;)</th>
              <th data-col="8" class="num">Settlement %</th>
            </tr>
          </thead>
          <tbody id="tableBody"></tbody>
        </table>
      </div>
      <div class="pagination">
        <span id="pageInfo"></span>
        <div style="display:flex;gap:6px;">
          <button class="btn" id="prevPage">Prev</button>
          <button class="btn" id="nextPage">Next</button>
        </div>
      </div>
    </section>

    <footer>
      Data Source: <code>Claims.csv</code> (2,000 synthetic claims, FY 2025) &middot; Offline self-contained HTML preview matching the SQL &amp; Power BI DAX model.
    </footer>
  </div>

  <div id="tooltip" role="tooltip"></div>

  <div class="modal-backdrop" id="auditModal">
    <div class="modal">
      <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:12px;">
        <div>
          <h2>SQL &amp; Excel Data Validation Audit</h2>
          <p class="lead">Results from running <code>sql/02_data_cleaning_validation.sql</code> against all 2,000 rows of <code>Claims.csv</code>.</p>
        </div>
        <button class="btn" id="closeAuditBtn">Close</button>
      </div>
      <table class="audit-table">
        <thead>
          <tr><th>Validation Rule</th><th>Issues Found</th><th>Status</th></tr>
        </thead>
        <tbody>
          <tr><td>01. Null or blank fields across all 8 columns</td><td>0</td><td><span class="pass-chip">PASS</span></td></tr>
          <tr><td>02. Duplicate ClaimID values</td><td>0</td><td><span class="pass-chip">PASS</span></td></tr>
          <tr><td>03. Leading / trailing whitespace issues</td><td>0</td><td><span class="pass-chip">PASS</span></td></tr>
          <tr><td>04. YearMonth mismatch vs ClaimDate prefix</td><td>0</td><td><span class="pass-chip">PASS</span></td></tr>
          <tr><td>05. Invalid Status domain (expected Paid/Rejected/Pending)</td><td>0</td><td><span class="pass-chip">PASS</span></td></tr>
          <tr><td>06. Non-positive ClaimedINR (&le; 0)</td><td>0</td><td><span class="pass-chip">PASS</span></td></tr>
          <tr><td>07. Negative PaidINR or PaidINR &gt; ClaimedINR</td><td>0</td><td><span class="pass-chip">PASS</span></td></tr>
          <tr><td>08. Paid status with PaidINR = 0</td><td>0</td><td><span class="pass-chip">PASS</span></td></tr>
          <tr><td>09. Rejected/Pending status with PaidINR &gt; 0</td><td>0</td><td><span class="pass-chip">PASS</span></td></tr>
          <tr><td>10. Paid settlement ratio outside 65%–100%</td><td>0</td><td><span class="pass-chip">PASS</span></td></tr>
        </tbody>
      </table>
      <p style="margin-top:12px;font-size:12px;color:var(--text-muted);">
        <strong>Outlier Note:</strong> 105 claims exceed the IQR upper fence (~&#8377;2.86 L–&#8377;2.87 L), all belonging to <strong>Home</strong> insurance (max &#8377;3,48,300). These are legitimate high-value property claims and are retained in KPIs.
      </p>
    </div>
  </div>

  <script>
    const RAW = __CLAIMS_DATA_JSON__;
    const STATES = RAW.states;
    const POLICIES = RAW.policies;
    const STATUSES = RAW.statuses;
    const ALL_ROWS = RAW.rows; // [ClaimID, ClaimDate, YearMonth, StateIdx, PolicyIdx, StatusIdx, ClaimedINR, PaidINR]
    const MONTHS = [...new Set(ALL_ROWS.map(r => r[2]))].sort();
    const MONTH_LABELS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
    const COLORS = {
      paid: "#0f766e",
      rejected: "#dc2626",
      pending: "#d97706",
      blue: "#2563eb",
      navy: "#1e3a5f"
    };

    const state = {
      quarter: "ALL",
      policy: "ALL",
      region: "ALL",
      month: "ALL",
      status: "ALL",
      search: "",
      trendMode: "claimed",
      policyRateMode: "all",
      stateMetric: "rejAll",
      heatmapMode: "all",
      sortCol: 1,
      sortDir: "desc",
      page: 1,
      pageSize: 15
    };

    // Formatters (Indian numbering system)
    const fmtNum = n => Math.round(n).toLocaleString("en-IN");
    const fmtINR = n => "₹" + Math.round(n).toLocaleString("en-IN");
    const fmtShortINR = n => {
      const abs = Math.abs(n);
      if (abs >= 1e7) return "₹" + (n / 1e7).toFixed(2) + " Cr";
      if (abs >= 1e5) return "₹" + (n / 1e5).toFixed(2) + " L";
      if (abs >= 1e3) return "₹" + (n / 1e3).toFixed(1) + "K";
      return "₹" + Math.round(n);
    };
    const fmtPct = (v, d = 1) => (isFinite(v) ? v.toFixed(d) : "0.0") + "%";
    const getQuarter = ym => "Q" + (Math.floor((parseInt(ym.slice(5, 7), 10) - 1) / 3) + 1);
    const shortMonth = ym => MONTH_LABELS[parseInt(ym.slice(5, 7), 10) - 1] || ym;

    // Tooltip helpers
    const tt = document.getElementById("tooltip");
    function showTip(e, title, pairs) {
      tt.innerHTML = `<div class="tt-title">${title}</div>` +
        pairs.map(([k, v]) => `<div class="tt-row"><span style="opacity:.78">${k}</span><strong>${v}</strong></div>`).join("");
      tt.style.opacity = "1";
      moveTip(e);
    }
    function moveTip(e) {
      const pad = 14;
      let x = e.clientX + pad;
      let y = e.clientY + pad;
      if (x + tt.offsetWidth > window.innerWidth - 10) x = e.clientX - tt.offsetWidth - pad;
      if (y + tt.offsetHeight > window.innerHeight - 10) y = e.clientY - tt.offsetHeight - pad;
      tt.style.left = Math.max(8, x) + "px";
      tt.style.top = Math.max(8, y) + "px";
    }
    function hideTip() { tt.style.opacity = "0"; }

    // Populate dropdowns
    const policySelect = document.getElementById("policySelect");
    POLICIES.forEach((p, i) => policySelect.insertAdjacentHTML("beforeend", `<option value="${i}">${p}</option>`));
    const stateSelect = document.getElementById("stateSelect");
    STATES.forEach((s, i) => stateSelect.insertAdjacentHTML("beforeend", `<option value="${i}">${s}</option>`));
    const monthSelect = document.getElementById("monthSelect");
    MONTHS.forEach(m => monthSelect.insertAdjacentHTML("beforeend", `<option value="${m}">${shortMonth(m)} 2025 (${m})</option>`));

    function getFilteredRows(ignoreSearch = false) {
      const q = state.search.trim().toLowerCase();
      return ALL_ROWS.filter(r => {
        if (state.quarter !== "ALL" && getQuarter(r[2]) !== state.quarter) return false;
        if (state.policy !== "ALL" && String(r[4]) !== String(state.policy)) return false;
        if (state.region !== "ALL" && String(r[3]) !== String(state.region)) return false;
        if (state.month !== "ALL" && r[2] !== state.month) return false;
        if (state.status !== "ALL" && STATUSES[r[5]] !== state.status) return false;
        if (!ignoreSearch && q) {
          const hay = `${r[0]} ${r[1]} ${STATES[r[3]]} ${POLICIES[r[4]]} ${STATUSES[r[5]]}`.toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      });
    }

    function agg(rows) {
      let paid = 0, rej = 0, pen = 0, claimed = 0, paidAmt = 0, paidClaimed = 0, penExp = 0, rejVal = 0;
      for (const r of rows) {
        const s = r[5], cl = r[6], pd = r[7];
        claimed += cl;
        paidAmt += pd;
        if (s === 0) { paid++; paidClaimed += cl; }
        else if (s === 1) { rej++; rejVal += cl; }
        else { pen++; penExp += cl; }
      }
      const n = rows.length;
      const resolved = paid + rej;
      return {
        n, paid, rej, pen, resolved, claimed, paidAmt, paidClaimed, penExp, rejVal,
        payoutRatio: claimed ? (paidAmt / claimed) * 100 : 0,
        settlementRatio: paidClaimed ? (paidAmt / paidClaimed) * 100 : 0,
        rejAll: n ? (rej / n) * 100 : 0,
        rejRes: resolved ? (rej / resolved) * 100 : 0,
        penRate: n ? (pen / n) * 100 : 0,
        avgClaim: n ? claimed / n : 0
      };
    }

    function renderChips() {
      const chips = [];
      if (state.quarter !== "ALL") chips.push(["Quarter: " + state.quarter, () => state.quarter = "ALL"]);
      if (state.month !== "ALL") chips.push(["Month: " + shortMonth(state.month) + " 2025", () => state.month = "ALL"]);
      if (state.policy !== "ALL") chips.push(["Policy: " + POLICIES[state.policy], () => state.policy = "ALL"]);
      if (state.region !== "ALL") chips.push(["State: " + STATES[state.region], () => state.region = "ALL"]);
      if (state.status !== "ALL") chips.push(["Status: " + state.status, () => state.status = "ALL"]);
      const el = document.getElementById("activeChips");
      el.innerHTML = "";
      chips.forEach(([label, fn]) => {
        const span = document.createElement("span");
        span.className = "chip";
        span.innerHTML = `${label} <button aria-label="Remove filter">&times;</button>`;
        span.querySelector("button").onclick = () => { fn(); state.page = 1; syncControls(); render(); };
        el.appendChild(span);
      });
    }

    function renderKPIs(m) {
      const cards = [
        { title: "Total Claims", val: fmtNum(m.n), sub: `${fmtNum(m.paid)} paid &middot; ${fmtNum(m.rej)} rejected`, accent: "var(--navy)" },
        { title: "Total Claimed", val: fmtShortINR(m.claimed), sub: `Avg claim: ${fmtShortINR(m.avgClaim)}`, accent: "var(--blue)" },
        { title: "Total Paid", val: fmtShortINR(m.paidAmt), sub: `Rejected value: ${fmtShortINR(m.rejVal)}`, accent: "var(--paid)" },
        { title: "Payout Ratio", val: fmtPct(m.payoutRatio, 2), sub: `Paid settlement: ${fmtPct(m.settlementRatio, 2)}`, accent: "var(--paid)" },
        { title: "Rejection Rate", val: fmtPct(m.rejAll, 2), sub: `Resolved only: ${fmtPct(m.rejRes, 2)}`, accent: "var(--rejected)" },
        { title: "Pending Claims", val: fmtNum(m.pen), sub: `Exposure: ${fmtShortINR(m.penExp)} (${fmtPct(m.penRate, 1)})`, accent: "var(--pending)" }
      ];
      document.getElementById("kpiGrid").innerHTML = cards.map(c => `
        <div class="kpi-card" style="--accent:${c.accent}">
          <div class="kpi-title">${c.title}</div>
          <div class="kpi-value">${c.val}</div>
          <div class="kpi-sub">${c.sub}</div>
        </div>
      `).join("");
    }

    function renderInsights(rows, m) {
      const el = document.getElementById("insightsBar");
      if (!rows.length) {
        el.innerHTML = `<span class="insight-tag">Insights</span> No claims match the current filter selection.`;
        return;
      }
      const byPolicy = POLICIES.map((p, i) => ({ name: p, ...agg(rows.filter(r => r[4] === i)) })).filter(x => x.n > 0);
      const topRejPol = [...byPolicy].sort((a, b) => b.rejAll - a.rejAll)[0];
      const topValPol = [...byPolicy].sort((a, b) => b.claimed - a.claimed)[0];

      const byState = STATES.map((s, i) => ({ name: s, ...agg(rows.filter(r => r[3] === i)) })).filter(x => x.n > 0);
      const topRejState = [...byState].sort((a, b) => b.rejAll - a.rejAll)[0];

      const novDecPen = rows.filter(r => r[5] === 2 && (r[2] === "2025-11" || r[2] === "2025-12")).length;
      const novDecShare = m.pen ? (novDecPen / m.pen) * 100 : 0;

      el.innerHTML = `
        <span class="insight-tag">Key Insights</span>
        <span>Highest rejection policy: <strong>${topRejPol.name} (${fmtPct(topRejPol.rejAll, 1)} all / ${fmtPct(topRejPol.rejRes, 1)} resolved)</strong></span>
        <span>Top claim exposure: <strong>${topValPol.name} (${fmtShortINR(topValPol.claimed)}, ${fmtPct(m.claimed ? topValPol.claimed / m.claimed * 100 : 0, 1)} share)</strong></span>
        <span>Highest rejection state: <strong>${topRejState.name} (${fmtPct(topRejState.rejAll, 1)})</strong></span>
        ${m.pen > 0 ? `<span>Nov–Dec backlog: <strong>${novDecPen} of ${m.pen} pending (${fmtPct(novDecShare, 1)})</strong></span>` : ""}
      `;
    }

    function renderMonthlyChart(rows) {
      const container = document.getElementById("monthlyChart");
      const activeMonths = MONTHS;
      const data = activeMonths.map(ym => ({ ym, label: shortMonth(ym), ...agg(rows.filter(r => r[2] === ym)) }));
      const maxCount = Math.max(10, ...data.map(d => d.n));
      const mode = state.trendMode;
      const lineVals = data.map(d => mode === "claimed" ? d.claimed : mode === "paid" ? d.paidAmt : d.rejRes);
      const maxLine = Math.max(1, ...lineVals) * (mode === "rejRes" ? 1.2 : 1.15);

      const W = 720, H = 265, padL = 42, padR = 54, padT = 18, padB = 34;
      const plotW = W - padL - padR, plotH = H - padT - padB;
      const step = plotW / data.length;
      const barW = Math.min(34, step * 0.62);

      let svg = `<svg viewBox="0 0 ${W} ${H}" width="100%" height="265" aria-label="Monthly claim volume and trend chart">`;
      // Grid lines
      for (let i = 0; i <= 4; i++) {
        const y = padT + (plotH * i) / 4;
        const val = Math.round(maxCount * (1 - i / 4));
        const rVal = maxLine * (1 - i / 4);
        const rLabel = mode === "rejRes" ? rVal.toFixed(0) + "%" : (rVal / 1e5 >= 100 ? (rVal / 1e7).toFixed(1) + "Cr" : (rVal / 1e5).toFixed(0) + "L");
        svg += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="var(--border)" stroke-dasharray="${i === 4 ? "" : "3,3"}" />`;
        svg += `<text x="${padL - 7}" y="${y + 4}" text-anchor="end" font-size="10.5" fill="var(--text-soft)">${val}</text>`;
        svg += `<text x="${W - padR + 7}" y="${y + 4}" text-anchor="start" font-size="10.5" fill="var(--blue)">${rLabel}</text>`;
      }

      // Stacked Bars
      const pts = [];
      data.forEach((d, i) => {
        const cx = padL + i * step + step / 2;
        const x = cx - barW / 2;
        const isDim = state.month !== "ALL" && state.month !== d.ym;
        const opacity = isDim ? 0.28 : 1;

        const hPaid = (d.paid / maxCount) * plotH;
        const hRej = (d.rej / maxCount) * plotH;
        const hPen = (d.pen / maxCount) * plotH;

        const yPaid = padT + plotH - hPaid;
        const yRej = yPaid - hRej;
        const yPen = yRej - hPen;

        svg += `<g class="clickable bar-hover" opacity="${opacity}" data-ym="${d.ym}">`;
        if (hPaid > 0) svg += `<rect x="${x}" y="${yPaid}" width="${barW}" height="${hPaid}" fill="${COLORS.paid}" rx="2"/>`;
        if (hRej > 0) svg += `<rect x="${x}" y="${yRej}" width="${barW}" height="${hRej}" fill="${COLORS.rejected}" rx="1"/>`;
        if (hPen > 0) svg += `<rect x="${x}" y="${yPen}" width="${barW}" height="${hPen}" fill="${COLORS.pending}" rx="2"/>`;
        // Invisible hit rect for easy hover/click
        svg += `<rect x="${cx - step / 2}" y="${padT}" width="${step}" height="${plotH + padB}" fill="transparent"/>`;
        svg += `</g>`;
        svg += `<text x="${cx}" y="${H - 12}" text-anchor="middle" font-size="11" font-weight="${state.month === d.ym ? "700" : "500"}" fill="${state.month === d.ym ? "var(--blue)" : "var(--text-soft)"}">${d.label}</text>`;

        const ly = padT + plotH - (lineVals[i] / maxLine) * plotH;
        pts.push([cx, ly, d]);
      });

      // Trend line overlay
      const pathD = pts.map((p, i) => `${i === 0 ? "M" : "L"}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" ");
      svg += `<path d="${pathD}" fill="none" stroke="var(--blue)" stroke-width="2.4" stroke-linejoin="round" pointer-events="none"/>`;
      pts.forEach(([cx, ly, d]) => {
        if (d.n > 0) {
          svg += `<circle cx="${cx}" cy="${ly}" r="3.8" fill="var(--surface)" stroke="var(--blue)" stroke-width="2.2" pointer-events="none"/>`;
        }
      });
      svg += `</svg>`;
      container.innerHTML = svg;

      container.querySelectorAll("g[data-ym]").forEach(g => {
        const ym = g.dataset.ym;
        const d = data.find(x => x.ym === ym);
        g.addEventListener("mouseenter", e => showTip(e, `${d.label} 2025 (${ym})`, [
          ["Total Claims", fmtNum(d.n)],
          ["Paid / Rej / Pen", `${d.paid} / ${d.rej} / ${d.pen}`],
          ["Claimed INR", fmtShortINR(d.claimed)],
          ["Paid INR", fmtShortINR(d.paidAmt)],
          ["Rejection (All)", fmtPct(d.rejAll, 1)],
          ["Rejection (Resolved)", fmtPct(d.rejRes, 1)]
        ]));
        g.addEventListener("mousemove", moveTip);
        g.addEventListener("mouseleave", hideTip);
        g.addEventListener("click", () => {
          state.month = state.month === ym ? "ALL" : ym;
          state.page = 1;
          syncControls();
          render();
        });
      });

      const lineLabel = mode === "claimed" ? "Claimed ₹" : mode === "paid" ? "Paid ₹" : "Resolved Rejection %";
      document.getElementById("monthlyLegend").innerHTML = `
        <span class="legend-item"><span class="swatch" style="background:${COLORS.paid}"></span> Paid</span>
        <span class="legend-item"><span class="swatch" style="background:${COLORS.rejected}"></span> Rejected</span>
        <span class="legend-item"><span class="swatch" style="background:${COLORS.pending}"></span> Pending</span>
        <span class="legend-item"><span class="swatch" style="background:var(--blue);height:3px;width:14px;border-radius:2px;"></span> ${lineLabel}</span>
      `;
    }

    function renderPolicyChart(rows) {
      const container = document.getElementById("policyChart");
      const mode = state.policyRateMode;
      const items = POLICIES.map((p, i) => ({ name: p, idx: i, ...agg(rows.filter(r => r[4] === i)) }))
        .sort((a, b) => (mode === "all" ? b.rejAll - a.rejAll : b.rejRes - a.rejRes));
      const maxVal = Math.max(10, ...items.map(d => mode === "all" ? d.rejAll : d.rejRes));

      container.innerHTML = items.map(d => {
        const rate = mode === "all" ? d.rejAll : d.rejRes;
        const barColor = rate >= 25 ? COLORS.rejected : rate >= 18 ? COLORS.pending : COLORS.paid;
        const selected = String(state.policy) === String(d.idx) ? "selected" : "";
        return `
          <div class="metric-row ${selected}" data-pi="${d.idx}">
            <div class="metric-row-top">
              <span class="metric-name">${d.name}</span>
              <span class="metric-stats"><strong>${fmtPct(rate, 2)}</strong> (${d.rej} rej / ${d.n} claims)</span>
            </div>
            <div class="dual-bar-track">
              <div class="bar-fill" style="width:${(rate / maxVal) * 100}%;background:${barColor}"></div>
            </div>
            <div class="mini-meta">
              <span>Claimed: ${fmtShortINR(d.claimed)} &middot; Avg: ${fmtShortINR(d.avgClaim)}</span>
              <span>Payout: ${fmtPct(d.payoutRatio, 1)} &middot; Pending: ${d.pen}</span>
            </div>
          </div>
        `;
      }).join("");

      container.querySelectorAll(".metric-row").forEach(el => {
        const idx = el.dataset.pi;
        const d = items.find(x => String(x.idx) === idx);
        el.addEventListener("mouseenter", e => showTip(e, `${d.name} Insurance`, [
          ["Claims", `${d.n} (${d.paid} paid, ${d.rej} rej, ${d.pen} pen)`],
          ["Rej % (All / Resolved)", `${fmtPct(d.rejAll, 2)} / ${fmtPct(d.rejRes, 2)}`],
          ["Total Claimed", fmtINR(d.claimed)],
          ["Total Paid", fmtINR(d.paidAmt)],
          ["Avg Claim", fmtINR(d.avgClaim)]
        ]));
        el.addEventListener("mousemove", moveTip);
        el.addEventListener("mouseleave", hideTip);
        el.addEventListener("click", () => {
          state.policy = String(state.policy) === idx ? "ALL" : idx;
          state.page = 1;
          syncControls();
          render();
        });
      });
    }

    function renderStateChart(rows) {
      const container = document.getElementById("stateChart");
      const metric = state.stateMetric;
      const items = STATES.map((s, i) => ({ name: s, idx: i, ...agg(rows.filter(r => r[3] === i)) }));
      const valOf = d => ({
        rejAll: d.rejAll, rejRes: d.rejRes, claimed: d.claimed, paid: d.paidAmt, payout: d.payoutRatio, count: d.n
      })[metric];
      const fmtOf = v => {
        if (metric === "rejAll" || metric === "rejRes" || metric === "payout") return fmtPct(v, 2);
        if (metric === "claimed" || metric === "paid") return fmtShortINR(v);
        return fmtNum(v);
      };
      items.sort((a, b) => valOf(b) - valOf(a));
      const maxVal = Math.max(1, ...items.map(valOf));

      container.innerHTML = items.map(d => {
        const v = valOf(d);
        const color = (metric === "rejAll" || metric === "rejRes")
          ? (v >= 20 ? COLORS.rejected : v >= 17 ? COLORS.pending : COLORS.paid)
          : (metric === "payout" || metric === "paid") ? COLORS.paid : COLORS.blue;
        const selected = String(state.region) === String(d.idx) ? "selected" : "";
        return `
          <div class="metric-row ${selected}" data-si="${d.idx}">
            <div class="metric-row-top">
              <span class="metric-name">${d.name}</span>
              <span class="metric-stats"><strong>${fmtOf(v)}</strong></span>
            </div>
            <div class="dual-bar-track">
              <div class="bar-fill" style="width:${(v / maxVal) * 100}%;background:${color}"></div>
            </div>
            <div class="mini-meta">
              <span>${d.n} claims (${d.rej} rej &middot; ${d.pen} pen)</span>
              <span>Paid: ${fmtShortINR(d.paidAmt)} (${fmtPct(d.payoutRatio, 1)})</span>
            </div>
          </div>
        `;
      }).join("");

      container.querySelectorAll(".metric-row").forEach(el => {
        const idx = el.dataset.si;
        const d = items.find(x => String(x.idx) === idx);
        el.addEventListener("mouseenter", e => showTip(e, d.name, [
          ["Claims", `${d.n} (${d.paid} paid, ${d.rej} rej, ${d.pen} pen)`],
          ["Rej % (All / Resolved)", `${fmtPct(d.rejAll, 2)} / ${fmtPct(d.rejRes, 2)}`],
          ["Claimed / Paid", `${fmtShortINR(d.claimed)} / ${fmtShortINR(d.paidAmt)}`],
          ["Payout Ratio", fmtPct(d.payoutRatio, 2)]
        ]));
        el.addEventListener("mousemove", moveTip);
        el.addEventListener("mouseleave", hideTip);
        el.addEventListener("click", () => {
          state.region = String(state.region) === idx ? "ALL" : idx;
          state.page = 1;
          syncControls();
          render();
        });
      });
    }

    function renderHeatmap() {
      // Heatmap uses Quarter/Month/Status filters but keeps all Policy×State cells visible for easy click switching
      const baseRows = ALL_ROWS.filter(r => {
        if (state.quarter !== "ALL" && getQuarter(r[2]) !== state.quarter) return false;
        if (state.month !== "ALL" && r[2] !== state.month) return false;
        if (state.status !== "ALL" && STATUSES[r[5]] !== state.status) return false;
        return true;
      });
      const mode = state.heatmapMode;
      const cellData = [];

      let html = `<table class="heatmap-table"><thead><tr><th class="row-head">Policy</th>`;
      STATES.forEach(s => { html += `<th>${s === "Tamil Nadu" ? "T. Nadu" : s === "Maharashtra" ? "Mahar." : s}</th>`; });
      html += `</tr></thead><tbody>`;

      POLICIES.forEach((p, pi) => {
        html += `<tr><th class="row-head">${p}</th>`;
        STATES.forEach((s, si) => {
          const d = agg(baseRows.filter(r => r[4] === pi && r[3] === si));
          const val = mode === "all" ? d.rejAll : d.rejRes;
          const bg = d.n === 0 ? "var(--surface-2)"
            : val >= 30 ? "var(--heat-severe)"
            : val >= 22 ? "var(--heat-high)"
            : val >= 15 ? "var(--heat-mid)"
            : "var(--heat-low)";
          const selected = String(state.policy) === String(pi) && String(state.region) === String(si) ? "selected" : "";
          cellData.push({ pi, si, p, s, d });
          html += `<td><div class="heat-cell ${selected}" data-pi="${pi}" data-si="${si}" style="background:${bg}">${d.n ? fmtPct(val, 0) : "–"}<small>${d.rej}/${d.n}</small></div></td>`;
        });
        html += `</tr>`;
      });
      html += `</tbody></table>`;
      const container = document.getElementById("heatmapChart");
      container.innerHTML = html;

      container.querySelectorAll(".heat-cell").forEach(cell => {
        const pi = +cell.dataset.pi, si = +cell.dataset.si;
        const item = cellData.find(x => x.pi === pi && x.si === si);
        cell.addEventListener("mouseenter", e => showTip(e, `${item.p} &times; ${item.s}`, [
          ["Claims", `${item.d.n}`],
          ["Rejected", `${item.d.rej}`],
          ["Rej % (All)", fmtPct(item.d.rejAll, 2)],
          ["Rej % (Resolved)", fmtPct(item.d.rejRes, 2)],
          ["Claimed INR", fmtShortINR(item.d.claimed)]
        ]));
        cell.addEventListener("mousemove", moveTip);
        cell.addEventListener("mouseleave", hideTip);
        cell.addEventListener("click", () => {
          const same = String(state.policy) === String(pi) && String(state.region) === String(si);
          state.policy = same ? "ALL" : String(pi);
          state.region = same ? "ALL" : String(si);
          state.page = 1;
          syncControls();
          render();
        });
      });
    }

    function renderStatusDonut(m) {
      const container = document.getElementById("statusDonut");
      const segs = [
        { name: "Paid", count: m.paid, amt: m.paidAmt, color: COLORS.paid },
        { name: "Rejected", count: m.rej, amt: m.rejVal, color: COLORS.rejected },
        { name: "Pending", count: m.pen, amt: m.penExp, color: COLORS.pending }
      ];
      const total = Math.max(1, m.n);
      const R = 66, stroke = 24, C = 2 * Math.PI * R;
      let offset = 0;

      let svg = `<div style="display:flex;align-items:center;justify-content:center;gap:20px;flex-wrap:wrap;padding:6px 0;">
        <svg viewBox="0 0 180 180" width="176" height="176" aria-label="Status breakdown donut">
          <circle cx="90" cy="90" r="${R}" fill="none" stroke="var(--surface-2)" stroke-width="${stroke}"/>`;

      segs.forEach(s => {
        if (s.count <= 0) return;
        const len = (s.count / total) * C;
        const dim = state.status !== "ALL" && state.status !== s.name ? 0.25 : 1;
        svg += `<circle class="clickable" data-st="${s.name}" cx="90" cy="90" r="${R}" fill="none"
          stroke="${s.color}" stroke-width="${stroke}" opacity="${dim}"
          stroke-dasharray="${len.toFixed(2)} ${C.toFixed(2)}"
          stroke-dashoffset="${(-offset).toFixed(2)}"
          transform="rotate(-90 90 90)"/>`;
        offset += len;
      });
      svg += `<text x="90" y="86" text-anchor="middle" font-size="22" font-weight="800" fill="var(--text)">${fmtNum(m.n)}</text>
              <text x="90" y="104" text-anchor="middle" font-size="11" fill="var(--text-soft)">Claims</text></svg>
        <div style="display:flex;flex-direction:column;gap:10px;min-width:150px;">`;

      segs.forEach(s => {
        const pct = m.n ? (s.count / m.n) * 100 : 0;
        svg += `<div class="clickable" data-st="${s.name}" style="display:flex;align-items:center;gap:8px;font-size:12.5px;">
          <span class="swatch" style="background:${s.color};width:11px;height:11px;"></span>
          <div>
            <div><strong>${s.name}</strong> &middot; ${fmtNum(s.count)} (${fmtPct(pct, 1)})</div>
            <div style="font-size:11px;color:var(--text-soft);">${s.name === "Paid" ? "Paid: " : "Value: "}${fmtShortINR(s.amt)}</div>
          </div>
        </div>`;
      });
      svg += `</div></div>`;
      container.innerHTML = svg;

      container.querySelectorAll("[data-st]").forEach(el => {
        el.addEventListener("click", () => {
          const st = el.dataset.st;
          state.status = state.status === st ? "ALL" : st;
          state.page = 1;
          syncControls();
          render();
        });
      });
    }

    function renderBandChart(rows) {
      const container = document.getElementById("bandChart");
      const bands = [
        { label: "< ₹25K", test: v => v < 25000 },
        { label: "₹25K–75K", test: v => v >= 25000 && v < 75000 },
        { label: "₹75K–1.5L", test: v => v >= 75000 && v < 150000 },
        { label: "₹1.5L+", test: v => v >= 150000 }
      ].map(b => ({ label: b.label, ...agg(rows.filter(r => b.test(r[6]))) }));

      const maxN = Math.max(10, ...bands.map(b => b.n));
      const W = 520, H = 195, padL = 40, padR = 16, padT = 22, padB = 34;
      const plotW = W - padL - padR, plotH = H - padT - padB;
      const step = plotW / bands.length;
      const barW = Math.min(64, step * 0.56);

      let svg = `<svg viewBox="0 0 ${W} ${H}" width="100%" height="195" aria-label="Claim size distribution">`;
      for (let i = 0; i <= 3; i++) {
        const y = padT + (plotH * i) / 3;
        svg += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="var(--border)" stroke-dasharray="${i === 3 ? "" : "3,3"}"/>`;
        svg += `<text x="${padL - 7}" y="${y + 4}" text-anchor="end" font-size="10.5" fill="var(--text-soft)">${Math.round(maxN * (1 - i / 3))}</text>`;
      }
      bands.forEach((b, i) => {
        const cx = padL + i * step + step / 2;
        const x = cx - barW / 2;
        const hPaid = (b.paid / maxN) * plotH;
        const hRej = (b.rej / maxN) * plotH;
        const hPen = (b.pen / maxN) * plotH;
        const yPaid = padT + plotH - hPaid;
        const yRej = yPaid - hRej;
        const yPen = yRej - hPen;

        svg += `<g class="bar-hover" data-bi="${i}">`;
        if (hPaid > 0) svg += `<rect x="${x}" y="${yPaid}" width="${barW}" height="${hPaid}" fill="${COLORS.paid}" rx="2"/>`;
        if (hRej > 0) svg += `<rect x="${x}" y="${yRej}" width="${barW}" height="${hRej}" fill="${COLORS.rejected}" rx="1"/>`;
        if (hPen > 0) svg += `<rect x="${x}" y="${yPen}" width="${barW}" height="${hPen}" fill="${COLORS.pending}" rx="2"/>`;
        svg += `<text x="${cx}" y="${Math.max(12, yPen - 6)}" text-anchor="middle" font-size="11" font-weight="700" fill="var(--text)">${b.n}</text>`;
        svg += `</g>`;
        svg += `<text x="${cx}" y="${H - 12}" text-anchor="middle" font-size="11.5" fill="var(--text-muted)">${b.label}</text>`;
      });
      svg += `</svg>`;
      container.innerHTML = svg;

      container.querySelectorAll("g[data-bi]").forEach(g => {
        const b = bands[+g.dataset.bi];
        g.addEventListener("mouseenter", e => showTip(e, `Band: ${b.label}`, [
          ["Total Claims", fmtNum(b.n)],
          ["Paid / Rej / Pen", `${b.paid} / ${b.rej} / ${b.pen}`],
          ["Rejection Rate", fmtPct(b.rejAll, 1)],
          ["Claimed INR", fmtShortINR(b.claimed)],
          ["Payout Ratio", fmtPct(b.payoutRatio, 1)]
        ]));
        g.addEventListener("mousemove", moveTip);
        g.addEventListener("mouseleave", hideTip);
      });
    }

    function renderTable(rows) {
      const col = state.sortCol;
      const dir = state.sortDir === "asc" ? 1 : -1;
      const sorted = [...rows].sort((a, b) => {
        let va, vb;
        if (col === 8) {
          va = a[6] ? a[7] / a[6] : 0;
          vb = b[6] ? b[7] / b[6] : 0;
        } else if (col === 3) { va = STATES[a[3]]; vb = STATES[b[3]]; }
        else if (col === 4) { va = POLICIES[a[4]]; vb = POLICIES[b[4]]; }
        else if (col === 5) { va = STATUSES[a[5]]; vb = STATUSES[b[5]]; }
        else { va = a[col]; vb = b[col]; }
        if (typeof va === "string") return va.localeCompare(vb) * dir;
        return (va - vb) * dir;
      });

      const totalPages = Math.max(1, Math.ceil(sorted.length / state.pageSize));
      if (state.page > totalPages) state.page = totalPages;
      const start = (state.page - 1) * state.pageSize;
      const pageRows = sorted.slice(start, start + state.pageSize);

      const tbody = document.getElementById("tableBody");
      if (!pageRows.length) {
        tbody.innerHTML = `<tr><td colspan="8" class="empty-state">No claims match your current filters or search query.</td></tr>`;
      } else {
        tbody.innerHTML = pageRows.map(r => {
          const st = STATUSES[r[5]];
          const ratio = r[6] ? (r[7] / r[6]) * 100 : 0;
          return `<tr>
            <td><strong>${r[0]}</strong></td>
            <td>${r[1]}</td>
            <td>${STATES[r[3]]}</td>
            <td>${POLICIES[r[4]]}</td>
            <td><span class="status-pill status-${st}">${st}</span></td>
            <td class="num">${fmtNum(r[6])}</td>
            <td class="num">${fmtNum(r[7])}</td>
            <td class="num">${st === "Paid" ? fmtPct(ratio, 1) : "—"}</td>
          </tr>`;
        }).join("");
      }

      document.getElementById("pageInfo").textContent = sorted.length
        ? `Showing ${start + 1}–${Math.min(start + state.pageSize, sorted.length)} of ${fmtNum(sorted.length)} matching claims (Page ${state.page} of ${totalPages})`
        : "0 matching claims";
      document.getElementById("prevPage").disabled = state.page <= 1;
      document.getElementById("nextPage").disabled = state.page >= totalPages;

      document.querySelectorAll("#tableHead th").forEach(th => {
        const c = +th.dataset.col;
        const base = th.textContent.replace(/ [▲▼]$/, "");
        th.textContent = c === state.sortCol ? `${base} ${state.sortDir === "asc" ? "▲" : "▼"}` : base;
      });
    }

    function syncControls() {
      policySelect.value = state.policy;
      stateSelect.value = state.region;
      monthSelect.value = state.month;
      document.querySelectorAll("#quarterPills .pill").forEach(b => b.classList.toggle("active", b.dataset.q === state.quarter));
      document.querySelectorAll("#statusPills .pill").forEach(b => b.classList.toggle("active", b.dataset.s === state.status));
    }

    function render() {
      const chartRows = getFilteredRows(true);
      const tableRows = getFilteredRows(false);
      const metrics = agg(chartRows);

      document.getElementById("filterCount").textContent =
        `Showing ${fmtNum(chartRows.length)} of ${fmtNum(ALL_ROWS.length)} claims`;
      renderChips();
      renderKPIs(metrics);
      renderInsights(chartRows, metrics);
      renderMonthlyChart(chartRows);
      renderPolicyChart(chartRows);
      renderStateChart(chartRows);
      renderHeatmap();
      renderStatusDonut(metrics);
      renderBandChart(chartRows);
      renderTable(tableRows);
    }

    // Event bindings
    document.querySelectorAll("#quarterPills .pill").forEach(b => {
      b.onclick = () => { state.quarter = b.dataset.q; state.month = "ALL"; state.page = 1; syncControls(); render(); };
    });
    document.querySelectorAll("#statusPills .pill").forEach(b => {
      b.onclick = () => { state.status = b.dataset.s; state.page = 1; syncControls(); render(); };
    });
    policySelect.onchange = e => { state.policy = e.target.value; state.page = 1; render(); };
    stateSelect.onchange = e => { state.region = e.target.value; state.page = 1; render(); };
    monthSelect.onchange = e => { state.month = e.target.value; state.quarter = "ALL"; state.page = 1; syncControls(); render(); };
    document.getElementById("stateMetricSelect").onchange = e => { state.stateMetric = e.target.value; renderStateChart(getFilteredRows(true)); };
    document.getElementById("searchInput").oninput = e => { state.search = e.target.value; state.page = 1; renderTable(getFilteredRows(false)); };

    document.querySelectorAll("#trendLineToggle .pill").forEach(b => {
      b.onclick = () => {
        document.querySelectorAll("#trendLineToggle .pill").forEach(x => x.classList.remove("active"));
        b.classList.add("active");
        state.trendMode = b.dataset.mode;
        renderMonthlyChart(getFilteredRows(true));
      };
    });
    document.querySelectorAll("#policyRateMode .pill").forEach(b => {
      b.onclick = () => {
        document.querySelectorAll("#policyRateMode .pill").forEach(x => x.classList.remove("active"));
        b.classList.add("active");
        state.policyRateMode = b.dataset.pm;
        renderPolicyChart(getFilteredRows(true));
      };
    });
    document.querySelectorAll("#heatmapMode .pill").forEach(b => {
      b.onclick = () => {
        document.querySelectorAll("#heatmapMode .pill").forEach(x => x.classList.remove("active"));
        b.classList.add("active");
        state.heatmapMode = b.dataset.hm;
        renderHeatmap();
      };
    });

    document.querySelectorAll("#tableHead th").forEach(th => {
      th.onclick = () => {
        const c = +th.dataset.col;
        if (state.sortCol === c) state.sortDir = state.sortDir === "asc" ? "desc" : "asc";
        else { state.sortCol = c; state.sortDir = c >= 6 ? "desc" : "asc"; }
        renderTable(getFilteredRows(false));
      };
    });
    document.getElementById("prevPage").onclick = () => { if (state.page > 1) { state.page--; renderTable(getFilteredRows(false)); } };
    document.getElementById("nextPage").onclick = () => { state.page++; renderTable(getFilteredRows(false)); };

    document.getElementById("resetBtn").onclick = () => {
      state.quarter = "ALL"; state.policy = "ALL"; state.region = "ALL"; state.month = "ALL";
      state.status = "ALL"; state.search = ""; state.page = 1;
      document.getElementById("searchInput").value = "";
      syncControls();
      render();
    };

    document.getElementById("exportCsvBtn").onclick = () => {
      const rows = getFilteredRows(false);
      const header = "ClaimID,ClaimDate,YearMonth,State,PolicyType,Status,ClaimedINR,PaidINR";
      const body = rows.map(r => [r[0], r[1], r[2], STATES[r[3]], POLICIES[r[4]], STATUSES[r[5]], r[6], r[7]].join(","));
      const blob = new Blob([[header, ...body].join("\n")], { type: "text/csv;charset=utf-8;" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "filtered_claims.csv";
      a.click();
      URL.revokeObjectURL(a.href);
    };

    // Theme toggle
    const themeBtn = document.getElementById("themeBtn");
    themeBtn.onclick = () => {
      const cur = document.documentElement.getAttribute("data-theme");
      const next = cur === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      themeBtn.textContent = next === "dark" ? "Light Mode" : "Dark Mode";
      render();
    };

    // Modal
    const modal = document.getElementById("auditModal");
    document.getElementById("openAuditBtn").onclick = () => modal.classList.add("open");
    document.getElementById("closeAuditBtn").onclick = () => modal.classList.remove("open");
    modal.addEventListener("click", e => { if (e.target === modal) modal.classList.remove("open"); });

    // Initial render
    render();
  </script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
