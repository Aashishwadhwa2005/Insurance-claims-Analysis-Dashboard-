-- =============================================================================
-- 03_analytical_queries.sql
-- Insurance Claims Analysis Dashboard
-- Purpose: Core business KPIs, rejection patterns, regional & monthly trends
-- Prerequisite: Run 01_schema_and_load.sql and 02_data_cleaning_validation.sql
-- =============================================================================

-- Q1. Executive KPI Summary
SELECT
    COUNT(*)                                                                AS total_claims,
    SUM(CASE WHEN Status = 'Paid'     THEN 1 ELSE 0 END)                   AS paid_claims,
    SUM(CASE WHEN Status = 'Rejected' THEN 1 ELSE 0 END)                   AS rejected_claims,
    SUM(CASE WHEN Status = 'Pending'  THEN 1 ELSE 0 END)                   AS pending_claims,
    SUM(ClaimedINR)                                                         AS total_claimed_inr,
    SUM(PaidINR)                                                            AS total_paid_inr,
    SUM(CASE WHEN Status = 'Pending'  THEN ClaimedINR ELSE 0 END)          AS pending_exposure_inr,
    SUM(CASE WHEN Status = 'Rejected' THEN ClaimedINR ELSE 0 END)          AS rejected_value_inr,
    ROUND(100.0 * SUM(PaidINR) / SUM(ClaimedINR), 2)                       AS overall_payout_ratio_pct,
    ROUND(100.0 * SUM(CASE WHEN Status = 'Paid' THEN PaidINR ELSE 0 END)
          / SUM(CASE WHEN Status = 'Paid' THEN ClaimedINR ELSE 0 END), 2)  AS paid_settlement_ratio_pct,
    ROUND(100.0 * SUM(CASE WHEN Status = 'Rejected' THEN 1 ELSE 0 END)
          / COUNT(*), 2)                                                    AS rejection_rate_all_pct,
    ROUND(100.0 * SUM(CASE WHEN Status = 'Rejected' THEN 1 ELSE 0 END)
          / NULLIF(SUM(IsResolved), 0), 2)                                  AS rejection_rate_resolved_pct,
    ROUND(100.0 * SUM(CASE WHEN Status = 'Pending' THEN 1 ELSE 0 END)
          / COUNT(*), 2)                                                    AS pending_rate_pct
FROM vw_claims_clean;

-- Q2. Policy-wise Rejection Patterns & Financial Exposure
SELECT
    PolicyType,
    COUNT(*)                                                                AS total_claims,
    SUM(CASE WHEN Status = 'Paid'     THEN 1 ELSE 0 END)                   AS paid_claims,
    SUM(CASE WHEN Status = 'Rejected' THEN 1 ELSE 0 END)                   AS rejected_claims,
    SUM(CASE WHEN Status = 'Pending'  THEN 1 ELSE 0 END)                   AS pending_claims,
    ROUND(100.0 * SUM(CASE WHEN Status = 'Rejected' THEN 1 ELSE 0 END)
          / COUNT(*), 2)                                                    AS rejection_rate_all_pct,
    ROUND(100.0 * SUM(CASE WHEN Status = 'Rejected' THEN 1 ELSE 0 END)
          / NULLIF(SUM(IsResolved), 0), 2)                                  AS rejection_rate_resolved_pct,
    ROUND(100.0 * SUM(CASE WHEN Status = 'Pending' THEN 1 ELSE 0 END)
          / COUNT(*), 2)                                                    AS pending_rate_pct,
    SUM(ClaimedINR)                                                         AS total_claimed_inr,
    ROUND(AVG(ClaimedINR), 0)                                               AS avg_claimed_inr,
    SUM(PaidINR)                                                            AS total_paid_inr,
    ROUND(100.0 * SUM(PaidINR) / SUM(ClaimedINR), 2)                       AS payout_ratio_pct
FROM vw_claims_clean
GROUP BY PolicyType
ORDER BY rejection_rate_all_pct DESC;

-- Q3. Regional (State-wise) Performance Summary
SELECT
    State,
    COUNT(*)                                                                AS total_claims,
    SUM(CASE WHEN Status = 'Paid'     THEN 1 ELSE 0 END)                   AS paid_claims,
    SUM(CASE WHEN Status = 'Rejected' THEN 1 ELSE 0 END)                   AS rejected_claims,
    SUM(CASE WHEN Status = 'Pending'  THEN 1 ELSE 0 END)                   AS pending_claims,
    ROUND(100.0 * SUM(CASE WHEN Status = 'Rejected' THEN 1 ELSE 0 END)
          / COUNT(*), 2)                                                    AS rejection_rate_all_pct,
    ROUND(100.0 * SUM(CASE WHEN Status = 'Rejected' THEN 1 ELSE 0 END)
          / NULLIF(SUM(IsResolved), 0), 2)                                  AS rejection_rate_resolved_pct,
    SUM(ClaimedINR)                                                         AS total_claimed_inr,
    SUM(PaidINR)                                                            AS total_paid_inr,
    ROUND(100.0 * SUM(PaidINR) / SUM(ClaimedINR), 2)                       AS payout_ratio_pct
FROM vw_claims_clean
GROUP BY State
ORDER BY rejection_rate_all_pct DESC;

-- Q4. Monthly Claim Trends with Month-over-Month (MoM) Volume Change
WITH monthly AS (
    SELECT
        YearMonth,
        COUNT(*)                                                                AS total_claims,
        SUM(CASE WHEN Status = 'Paid'     THEN 1 ELSE 0 END)                   AS paid_claims,
        SUM(CASE WHEN Status = 'Rejected' THEN 1 ELSE 0 END)                   AS rejected_claims,
        SUM(CASE WHEN Status = 'Pending'  THEN 1 ELSE 0 END)                   AS pending_claims,
        SUM(ClaimedINR)                                                         AS total_claimed_inr,
        SUM(PaidINR)                                                            AS total_paid_inr,
        ROUND(100.0 * SUM(CASE WHEN Status = 'Rejected' THEN 1 ELSE 0 END)
              / COUNT(*), 2)                                                    AS rejection_rate_all_pct,
        ROUND(100.0 * SUM(CASE WHEN Status = 'Rejected' THEN 1 ELSE 0 END)
              / NULLIF(SUM(IsResolved), 0), 2)                                  AS rejection_rate_resolved_pct
    FROM vw_claims_clean
    GROUP BY YearMonth
)
SELECT
    YearMonth,
    total_claims,
    total_claims - LAG(total_claims) OVER (ORDER BY YearMonth)              AS mom_claim_diff,
    ROUND(100.0 * (total_claims - LAG(total_claims) OVER (ORDER BY YearMonth))
          / NULLIF(LAG(total_claims) OVER (ORDER BY YearMonth), 0), 2)      AS mom_claim_growth_pct,
    paid_claims,
    rejected_claims,
    pending_claims,
    rejection_rate_all_pct,
    rejection_rate_resolved_pct,
    total_claimed_inr,
    total_paid_inr
FROM monthly
ORDER BY YearMonth;

-- Q5. Policy x State Rejection Hotspots (Top 10 segments)
SELECT
    PolicyType,
    State,
    COUNT(*)                                                                AS total_claims,
    SUM(CASE WHEN Status = 'Rejected' THEN 1 ELSE 0 END)                   AS rejected_claims,
    ROUND(100.0 * SUM(CASE WHEN Status = 'Rejected' THEN 1 ELSE 0 END)
          / COUNT(*), 2)                                                    AS rejection_rate_all_pct,
    ROUND(100.0 * SUM(CASE WHEN Status = 'Rejected' THEN 1 ELSE 0 END)
          / NULLIF(SUM(IsResolved), 0), 2)                                  AS rejection_rate_resolved_pct,
    SUM(ClaimedINR)                                                         AS total_claimed_inr
FROM vw_claims_clean
GROUP BY PolicyType, State
ORDER BY rejection_rate_all_pct DESC, total_claims DESC
LIMIT 10;

-- Q6. Pending Claims Backlog Share by Quarter & Year-End Months
SELECT
    Quarter,
    YearMonth,
    COUNT(*)                                                                AS pending_claims,
    SUM(ClaimedINR)                                                         AS pending_exposure_inr,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)                     AS share_of_pending_pct
FROM vw_claims_clean
WHERE Status = 'Pending'
GROUP BY Quarter, YearMonth
ORDER BY YearMonth;

-- Q7. High-Value Claims Outlier Audit (IQR Upper Fence = Q3 + 1.5 * IQR)
WITH ranked AS (
    SELECT
        ClaimedINR,
        NTILE(4) OVER (ORDER BY ClaimedINR) AS quartile
    FROM vw_claims_clean
),
bounds AS (
    SELECT
        MAX(CASE WHEN quartile = 1 THEN ClaimedINR END) AS q1,
        MAX(CASE WHEN quartile = 3 THEN ClaimedINR END) AS q3
    FROM ranked
)
SELECT
    c.ClaimID,
    c.ClaimDate,
    c.State,
    c.PolicyType,
    c.Status,
    c.ClaimedINR,
    c.PaidINR,
    ROUND(b.q3 + 1.5 * (b.q3 - b.q1), 0) AS iqr_upper_fence
FROM vw_claims_clean c
CROSS JOIN bounds b
WHERE c.ClaimedINR > b.q3 + 1.5 * (b.q3 - b.q1)
ORDER BY c.ClaimedINR DESC
LIMIT 15;
