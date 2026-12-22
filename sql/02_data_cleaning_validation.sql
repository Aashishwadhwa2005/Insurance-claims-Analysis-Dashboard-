-- =============================================================================
-- 02_data_cleaning_validation.sql
-- Insurance Claims Analysis Dashboard
-- Purpose: Comprehensive data-quality audit + cleaned analytical view
-- Expected result on Claims.csv: 0 anomalies across all 10 hard validation rules
-- =============================================================================

-- 1. Consolidated Data Quality Audit Suite (one row per rule)
SELECT '01_null_or_blank_fields' AS check_name,
       COUNT(*) AS issue_count,
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END AS result
FROM stg_claims
WHERE ClaimID    IS NULL OR TRIM(ClaimID)    = ''
   OR ClaimDate  IS NULL OR TRIM(ClaimDate)  = ''
   OR YearMonth  IS NULL OR TRIM(YearMonth)  = ''
   OR State      IS NULL OR TRIM(State)      = ''
   OR PolicyType IS NULL OR TRIM(PolicyType) = ''
   OR Status     IS NULL OR TRIM(Status)     = ''
   OR ClaimedINR IS NULL OR TRIM(ClaimedINR) = ''
   OR PaidINR    IS NULL OR TRIM(PaidINR)    = ''

UNION ALL

SELECT '02_duplicate_claim_ids',
       COUNT(*) - COUNT(DISTINCT TRIM(ClaimID)),
       CASE WHEN COUNT(*) - COUNT(DISTINCT TRIM(ClaimID)) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM stg_claims

UNION ALL

SELECT '03_leading_or_trailing_whitespace',
       COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM stg_claims
WHERE ClaimID    != TRIM(ClaimID)
   OR ClaimDate  != TRIM(ClaimDate)
   OR YearMonth  != TRIM(YearMonth)
   OR State      != TRIM(State)
   OR PolicyType != TRIM(PolicyType)
   OR Status     != TRIM(Status)

UNION ALL

SELECT '04_yearmonth_mismatch_vs_claimdate',
       COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM stg_claims
WHERE TRIM(YearMonth) != SUBSTR(TRIM(ClaimDate), 1, 7)

UNION ALL

SELECT '05_invalid_status_domain',
       COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM stg_claims
WHERE TRIM(Status) NOT IN ('Paid', 'Rejected', 'Pending')

UNION ALL

SELECT '06_non_positive_claimed_amount',
       COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM stg_claims
WHERE CAST(ClaimedINR AS REAL) <= 0

UNION ALL

SELECT '07_negative_or_excess_payout',
       COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM stg_claims
WHERE CAST(PaidINR AS REAL) < 0
   OR CAST(PaidINR AS REAL) > CAST(ClaimedINR AS REAL)

UNION ALL

SELECT '08_paid_status_with_zero_payout',
       COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM stg_claims
WHERE TRIM(Status) = 'Paid' AND CAST(PaidINR AS REAL) <= 0

UNION ALL

SELECT '09_unpaid_status_with_positive_payout',
       COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM stg_claims
WHERE TRIM(Status) IN ('Rejected', 'Pending') AND CAST(PaidINR AS REAL) > 0

UNION ALL

SELECT '10_paid_claim_ratio_outside_65_to_100_pct',
       COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM stg_claims
WHERE TRIM(Status) = 'Paid'
  AND (
      CAST(PaidINR AS REAL) / CAST(ClaimedINR AS REAL) < 0.65
      OR CAST(PaidINR AS REAL) / CAST(ClaimedINR AS REAL) > 1.00
  );

-- 2. Populate typed production table after cleaning/standardization
DELETE FROM fact_claims;
INSERT INTO fact_claims (
    ClaimID, ClaimDate, YearMonth, State, PolicyType, Status, ClaimedINR, PaidINR
)
SELECT DISTINCT
    UPPER(TRIM(ClaimID)),
    TRIM(ClaimDate),
    SUBSTR(TRIM(ClaimDate), 1, 7),
    TRIM(State),
    TRIM(PolicyType),
    TRIM(Status),
    CAST(TRIM(ClaimedINR) AS INTEGER),
    CAST(TRIM(PaidINR) AS INTEGER)
FROM stg_claims
WHERE TRIM(ClaimID) <> ''
  AND CAST(TRIM(ClaimedINR) AS INTEGER) > 0;

-- 3. Analytical view with derived helper columns for Power BI / reporting
DROP VIEW IF EXISTS vw_claims_clean;
CREATE VIEW vw_claims_clean AS
SELECT
    ClaimID,
    ClaimDate,
    YearMonth,
    CAST(SUBSTR(ClaimDate, 1, 4) AS INTEGER) AS ClaimYear,
    CAST(SUBSTR(ClaimDate, 6, 2) AS INTEGER) AS ClaimMonthNum,
    'Q' || ((CAST(SUBSTR(ClaimDate, 6, 2) AS INTEGER) - 1) / 3 + 1) AS Quarter,
    State,
    PolicyType,
    Status,
    CASE WHEN Status IN ('Paid', 'Rejected') THEN 1 ELSE 0 END AS IsResolved,
    ClaimedINR,
    PaidINR,
    ClaimedINR - PaidINR AS GapINR,
    ROUND(CAST(PaidINR AS REAL) / NULLIF(ClaimedINR, 0), 4) AS SettlementRatio,
    CASE
        WHEN ClaimedINR <  25000 THEN '1. Under 25K'
        WHEN ClaimedINR <  75000 THEN '2. 25K - 75K'
        WHEN ClaimedINR < 150000 THEN '3. 75K - 1.5L'
        ELSE '4. 1.5L+'
    END AS ClaimSizeBand
FROM fact_claims;
