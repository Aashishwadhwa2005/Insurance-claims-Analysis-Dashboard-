-- =============================================================================
-- 01_schema_and_load.sql
-- Insurance Claims Analysis Dashboard
-- Dialect: Standard SQL (SQLite compatible; PostgreSQL / SQL Server notes inline)
-- Source:  Claims.csv (2,000 synthetic insurance claims, Jan–Dec 2025)
-- =============================================================================

-- Raw staging table mirrors CSV columns as TEXT so malformed records never
-- abort an ETL load before validation checks run.
DROP TABLE IF EXISTS stg_claims;
CREATE TABLE stg_claims (
    ClaimID     TEXT,
    ClaimDate   TEXT,
    YearMonth   TEXT,
    State       TEXT,
    PolicyType  TEXT,
    Status      TEXT,
    ClaimedINR  TEXT,
    PaidINR     TEXT
);

-- Typed production fact table with strict constraints.
DROP TABLE IF EXISTS fact_claims;
CREATE TABLE fact_claims (
    ClaimID     TEXT PRIMARY KEY,
    ClaimDate   TEXT NOT NULL,                          -- ISO YYYY-MM-DD (DATE in PG/SQL Server)
    YearMonth   TEXT NOT NULL,                          -- ISO YYYY-MM
    State       TEXT NOT NULL,
    PolicyType  TEXT NOT NULL,
    Status      TEXT NOT NULL CHECK (Status IN ('Paid', 'Rejected', 'Pending')),
    ClaimedINR  INTEGER NOT NULL CHECK (ClaimedINR > 0),
    PaidINR     INTEGER NOT NULL CHECK (PaidINR >= 0 AND PaidINR <= ClaimedINR)
);

-- Recommended star-schema indexes for dashboard slicing/filtering
CREATE INDEX IF NOT EXISTS idx_claims_yearmonth   ON fact_claims (YearMonth);
CREATE INDEX IF NOT EXISTS idx_claims_policytype  ON fact_claims (PolicyType);
CREATE INDEX IF NOT EXISTS idx_claims_state       ON fact_claims (State);
CREATE INDEX IF NOT EXISTS idx_claims_status      ON fact_claims (Status);

-- -----------------------------------------------------------------------------
-- Bulk Load Notes:
--   SQLite CLI:
--     .mode csv
--     .import --skip 1 Claims.csv stg_claims
--
--   PostgreSQL:
--     \copy stg_claims FROM 'Claims.csv' WITH (FORMAT csv, HEADER true);
--
--   SQL Server:
--     BULK INSERT stg_claims FROM 'Claims.csv'
--     WITH (FIRSTROW = 2, FIELDTERMINATOR = ',', ROWTERMINATOR = '\n');
-- -----------------------------------------------------------------------------
