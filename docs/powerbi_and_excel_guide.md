# Excel Cleaning & Power BI Build Guide

Step-by-step guide to reproduce the **Insurance Claims Analysis Dashboard** in Microsoft Excel and Power BI Desktop using [`Claims.csv`](../Claims.csv).

---

## Part 1: Excel Data Cleaning & Validation Checklist

Open `Claims.csv` in Excel (save working copy as `Claims_Cleaned.xlsx`, formatting the range as an Excel Table named `tblClaims` via `Ctrl + T`).

| # | Check | Excel Formula / Action | Expected Result |
|---|-------|------------------------|-----------------|
| 1 | Row count & blank check | `=COUNTA(A2:A2001)` and `=COUNTBLANK(A2:H2001)` | `2000` rows, `0` blanks |
| 2 | Duplicate `ClaimID` | `=COUNTIF($A$2:$A$2001, A2)>1` or *Data → Remove Duplicates* | `0` duplicates |
| 3 | Trim whitespace | Helper check: `=SUMPRODUCT(--(D2:F2001<>TRIM(D2:F2001)))` | `0` mismatches |
| 4 | Date & `YearMonth` consistency | `=SUMPRODUCT(--(C2:C2001<>TEXT(B2:B2001,"yyyy-mm")))` | `0` mismatches |
| 5 | Valid `Status` values | Filter dropdown on `Status` / Data Validation list: `Paid,Rejected,Pending` | Only 3 values |
| 6 | Positive `ClaimedINR` & non-negative `PaidINR` | `=COUNTIF(G2:G2001,"<=0")`, `=COUNTIF(H2:H2001,"<0")` | `0`, `0` |
| 7 | `PaidINR <= ClaimedINR` | `=SUMPRODUCT(--(H2:H2001>G2:G2001))` | `0` |
| 8 | Business rule: Paid ↔ `PaidINR > 0` | `=COUNTIFS(F2:F2001,"Paid",H2:H2001,"<=0")` | `0` |
| 9 | Business rule: Unpaid ↔ `PaidINR = 0` | `=COUNTIFS(F2:F2001,"<>Paid",H2:H2001,">0")` | `0` |
| 10 | Settlement ratio bounds (`65%–100%`) | Add column `=IF(F2="Paid",H2/G2,"")` → check `MIN` / `MAX` | `0.65` – `1.00` |

**Optional Excel Helper Columns:**
- `Quarter`: `="Q"&ROUNDUP(MONTH([@ClaimDate])/3,0)`
- `IsResolved`: `=IF(OR([@Status]="Paid",[@Status]="Rejected"),1,0)`
- `ClaimSizeBand`: `=IFS([@ClaimedINR]<25000,"1. Under 25K",[@ClaimedINR]<75000,"2. 25K - 75K",[@ClaimedINR]<150000,"3. 75K - 1.5L",TRUE,"4. 1.5L+")`

**Quick Excel Sanity PivotTable:**
- Rows: `PolicyType` | Values: `Count of ClaimID`, `Sum of ClaimedINR`, `Sum of PaidINR` | Columns: `Status`
- Confirm totals match: **2,000 claims**, **₹197,857,300 claimed**, **₹120,055,523 paid**.

---

## Part 2: Power BI Data Model & Power Query

### 1. Load Data
1. **Home → Get Data → Text/CSV** → select `Claims.csv` (or connect to SQL Server / PostgreSQL / SQLite `vw_claims_clean`).
2. In **Power Query Editor**:
   - Confirm data types: `ClaimID` (Text), `ClaimDate` (Date), `YearMonth` (Text), `State` (Text), `PolicyType` (Text), `Status` (Text), `ClaimedINR` (Whole Number), `PaidINR` (Whole Number).
   - Apply `Text.Trim` on `ClaimID`, `State`, `PolicyType`, `Status`.
   - Rename query to `Claims`.
   - **Close & Apply**.

### 2. Star-Schema Relationships
Create a **Calculated Table** named `DimDate` using the formula at the top of [`dax/measures.dax`](../dax/measures.dax), then mark it as a Date Table (`DimDate[Date]`).

```text
DimDate[Date] (1) ────────── (*) Claims[ClaimDate]
```

> **Tip:** Sort `DimDate[MonthName]` by `DimDate[MonthNum]`, and sort `DimDate[YearMonth]` by `DimDate[YearMonthSort]` so monthly charts render chronologically (`Jan → Dec`) instead of alphabetically.

### 3. Add Measures Table
1. **Home → Enter Data** → create a blank table named `_Measures`.
2. Add each DAX measure from [`dax/measures.dax`](../dax/measures.dax) and assign it to its Display Folder (`01 Volume`, `02 Rates`, `03 Financial`, `04 Time Intelligence`, `05 Context`).
3. Hide the placeholder `Column1` in `_Measures` so it displays as a calculator icon at the top of the Data pane.

---

## Part 3: Recommended Report Layout (2 Pages + Drill-through)

### Canvas & Theme Palette
- **Page size:** 16:9 (`1280 × 720 px`), soft neutral canvas `#F4F6F9`, crisp white cards `#FFFFFF` with `8px` corner radius and subtle `#E2E8F0` border.
- **Semantic colors:**
  - Paid / Healthy: **Teal** `#0F766E`
  - Rejected / Risk: **Coral Red** `#DC2626`
  - Pending / Backlog: **Amber** `#D97706`
  - Claimed / Primary Accent: **Deep Navy/Slate** `#1E3A5F`
  - Secondary Accent: **Steel Blue** `#2563EB`

### Page 1 — Executive Overview
- **Top Header Bar:** Title, subtitle (`FY 2025 · 2,000 Claims · 4 Policies · 6 States`), and horizontal slicers: `Quarter`, `PolicyType`, `State`, `Status` + a `Reset Filters` bookmark button.
- **KPI Strip (6 Cards):**
  1. `Total Claims` (`2,000`)
  2. `Total Claimed INR` (`₹19.79 Cr`)
  3. `Total Paid INR` (`₹12.01 Cr`)
  4. `Payout Ratio %` (`60.68%` | subtitle: Paid Settlement `82.07%`)
  5. `Rejection Rate %` (`19.15%` | subtitle: Resolved `21.08%`)
  6. `Pending Claims` (`183` | subtitle: Exposure `₹1.59 Cr`)
- **Middle Row:**
  - Left (60%): **Combo Chart** — *Monthly Claim Volume & Claimed Value* (`DimDate[MonthName]` on X-axis, stacked bars by `Status`, line overlay `Total Claimed INR`).
  - Right (40%): **Clustered Horizontal Bar** — *Rejection Rate by Policy Type* (compare `Rejection Rate %` vs `Rejection Rate (Resolved) %`, highlighting `Travel` at `28.91% / 32.92%`).
- **Bottom Row:**
  - Left (50%): **Clustered Bar** — *Claims & Payout by State* (`Total Claimed INR` vs `Total Paid INR`, sorted descending).
  - Right (50%): **Matrix Heatmap** — *Policy × State Rejection Rate %* (conditional formatting background gradient `#ECFDF5 → #FEF3C7 → #FEE2E2`).

### Page 2 — Claims Explorer & Risk Deep Dive
- **Visual 1:** Histogram/Column chart of `Total Claims` by `ClaimSizeBand` (from `vw_claims_clean` or calculated column).
- **Visual 2:** Scatter plot of `Avg Claim INR` (X) vs `Rejection Rate (Resolved) %` (Y), bubble size = `Total Claims`, legend = `PolicyType`.
- **Visual 3:** Interactive Detail Table (`ClaimID`, `ClaimDate`, `State`, `PolicyType`, `Status`, `ClaimedINR`, `PaidINR`, `Settlement Ratio`) with conditional status pills and **Export Data** enabled.
- **Page Interactions:** Enable cross-filtering (`Filter` rather than `Highlight`) across all visuals on Page 1.

---

## Part 4: Publishing & Refresh Tips
1. Configure a clean **Reset Filters** bookmark (*View → Bookmarks → Add*, uncheck *Data* only if you want visuals preserved; leave *Data* checked to reset slicers).
2. Add a custom **Tooltip Page** (`320 × 200 px`) showing `Paid Claims`, `Rejected Claims`, `Pending Claims`, `Pending Exposure INR`, and `Paid Settlement Ratio %` when hovering over any Policy, State, or Month bar.
3. Publish to **Power BI Service** and share read-only link or export PDF snapshot for portfolio presentation.
