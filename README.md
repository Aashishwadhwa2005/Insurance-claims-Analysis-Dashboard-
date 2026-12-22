# Insurance Claims Analysis Dashboard

**Tools:** Power BI · SQL · Excel · DAX · HTML/SVG Interactive Preview

An end-to-end analytics project analyzing **2,000 synthetic insurance claims** across **4 policy categories** (`Health`, `Home`, `Motor`, `Travel`), **6 Indian states** (`Delhi`, `Gujarat`, `Karnataka`, `Maharashtra`, `Rajasthan`, `Tamil Nadu`), and **12 months (Jan–Dec 2025)**.

> **Live Preview:** Double-click [`dashboard/index.html`](dashboard/index.html) in any browser — it is completely self-contained (works offline via `file://` with zero external CDN dependencies) and mirrors the Power BI cross-filtering model.

---

## Executive KPIs (FY 2025)

| Metric | Value | Notes |
|--------|-------|-------|
| **Total Claims** | **2,000** | `1,434` Paid · `383` Rejected · `183` Pending |
| **Total Claimed** | **₹19.79 Cr** (`₹197,857,300`) | Avg: `₹98,929` · Median: `₹71,900` |
| **Total Paid** | **₹12.01 Cr** (`₹120,055,523`) | Avg paid claim: `₹83,721` |
| **Overall Payout Ratio** | **60.68%** | Paid claims settle at **82.07%** of claimed value (`65%–100%` range) |
| **Rejection Rate (All Claims)** | **19.15%** | **21.08%** on resolved claims (`Paid + Rejected`) |
| **Pending Claims & Exposure** | **183 (9.15%)** | **₹1.59 Cr** (`₹15,909,400`) locked in open claims |
| **Rejected Claim Value** | **₹3.57 Cr** (`₹35,654,700`) | 18.02% of total claimed value |

---

## Key Analytical Insights

1. **Travel Policies Drive Rejection Risk**
   - `Travel` has the highest rejection rate at **28.91% of all claims** (**32.92% of resolved claims**, 133/460), the highest pending rate (**12.17%**, 56 claims), and the lowest payout ratio (**47.84%**).
   - In contrast, `Motor` (**14.29%**) and `Health` (**14.96%**) have roughly half the rejection rate.
2. **Home Policies Drive Half the Financial Exposure**
   - `Home` claims represent **27.1% of volume** (542 claims) but **49.98% of claimed value** (`₹9.89 Cr`) and **49.54% of payouts** (`₹5.95 Cr`), averaging **`₹1,82,454` per claim**.
   - All **15 highest-value claims** (`₹3.44 L – ₹3.48 L`) and all **105 IQR outliers** belong to `Home` insurance.
3. **Regional Rejection Hotspots**
   - **Gujarat** records the highest overall rejection rate (**21.29%**, 76/357) and highest claimed exposure (`₹3.71 Cr`), followed by **Maharashtra** (**20.56%**, 73/355).
   - **Karnataka** achieves the lowest rejection rate (**14.71%**, 49/333) and highest total payout (`₹2.16 Cr`, **63.24%** payout ratio).
   - Worst Policy × State segments: **Travel × Gujarat (34.29% all / 37.50% resolved)** and **Travel × Maharashtra (32.98% all / 36.05% resolved)**.
4. **Monthly Peak & Year-End Pending Backlog**
   - Peak claim volume and payouts occurred in **October 2025** (`194 claims`, `₹1.99 Cr` claimed, `₹1.27 Cr` paid); lowest in **April 2025** (`145 claims`, `₹1.45 Cr` claimed).
   - **November (`38`) and December (`54`) hold 92 of the 183 pending claims (50.27%)** and `₹69.58 L` (**43.74%**) of pending exposure. Because of this year-end cutoff backlog, December's raw rejection rate looks artificially low (**13.97%**); measured over *resolved* claims, it is **20.00%** — consistent with the full-year resolved rate (**21.08%**).

### Policy-wise Breakdown

| Policy | Claims | Paid | Rejected | Pending | Rej % (All) | Rej % (Resolved) | Claimed (₹) | Paid (₹) | Payout % |
|--------|-------:|-----:|---------:|--------:|------------:|-----------------:|------------:|---------:|---------:|
| **Travel** | 460 | 271 | 133 | 56 | **28.91%** | **32.92%** | 15,280,700 | 7,309,913 | 47.84% |
| **Home** | 542 | 394 | 104 | 44 | 19.19% | 20.88% | 98,890,200 | 59,476,394 | 60.14% |
| **Health** | 508 | 390 | 76 | 42 | 14.96% | 16.31% | 52,190,900 | 33,507,951 | 64.20% |
| **Motor** | 490 | 379 | 70 | 41 | 14.29% | 15.59% | 31,495,500 | 19,761,265 | 62.74% |

---

## Project Structure

```text
Insurance Claims Analysis Dashboard/
├── Claims.csv                           # Source dataset (2,000 synthetic claims, FY 2025)
├── README.md                            # Project documentation & verified findings
├── dashboard/
│   └── index.html                       # Self-contained interactive HTML/SVG dashboard preview
├── dax/
│   └── measures.dax                     # DimDate table + 18 DAX measures (5 display folders)
├── docs/
│   └── powerbi_and_excel_guide.md       # Excel validation checklist & Power BI build blueprint
├── powerbi/
│   ├── InsuranceClaims.pbip             # Open directly in Power BI Desktop (Save As .pbix)
│   ├── ClaimsTheme.json                 # Standalone importable Power BI JSON theme
│   ├── InsuranceClaims.SemanticModel/   # TMSL model.bim (M load, DimDate, 20 DAX measures)
│   └── InsuranceClaims.Report/          # 2-page PBIR-Legacy report.json (24 visuals)
├── scripts/
│   ├── verify_sql.py                    # Runs all SQL scripts against Claims.csv in SQLite
│   ├── build_dashboard.py               # Compiles Claims.csv into dashboard/index.html
│   └── build_pbip.py                    # Generates the Power BI Desktop project (.pbip)
└── sql/
    ├── 01_schema_and_load.sql           # Staging & typed fact table DDL + indexes
    ├── 02_data_cleaning_validation.sql  # 10-rule QA audit suite + vw_claims_clean view
    └── 03_analytical_queries.sql        # KPI, policy, regional, MoM, hotspot & IQR queries
```

---

## Data Validation Summary

All **10 hard SQL/Excel integrity checks pass with `0` anomalies** on `Claims.csv`:

- No nulls/blanks, duplicate `ClaimID`s, or whitespace issues
- `YearMonth` matches `ClaimDate` prefix across all 2,000 rows
- Strict status domain (`Paid`, `Rejected`, `Pending`)
- `ClaimedINR > 0` and `0 <= PaidINR <= ClaimedINR`
- `Paid` claims always have `PaidINR > 0` (settlement ratio `65.00%–100.00%`)
- `Rejected` and `Pending` claims always have `PaidINR = 0`

Run the automated SQL verifier anytime:

```powershell
python "scripts/verify_sql.py"
```

---

## Resume Bullets (Data-Backed)

> **Insurance Claims Analysis Dashboard** | *Power BI, SQL, Excel, DAX*
> - Developed an interactive dashboard analyzing **2,000 insurance claims (`₹19.79 Cr` claimed, `₹12.01 Cr` paid)** across **4 policy categories** and **6 Indian states**.
> - Engineered a **10-rule SQL & Excel data-validation pipeline** (nulls, duplicates, date alignment, payout bounds, and status logic) achieving **100% pass rate** and flagging **105 high-value Home claim outliers**.
> - Authored **18 DAX measures** (plus a `DimDate` table) covering claim volumes, rejection rates (all vs. resolved), payout/settlement ratios, pending exposure, and MoM trends.
> - Uncovered **Travel as the top rejection driver (`28.9%` all / `32.9%` resolved; peaking at `34.3%` in Gujarat)** and a **50.3% Nov–Dec pending backlog (`92/183` open claims)** distorting raw year-end rates.
