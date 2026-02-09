-- ============================================================================
-- ods_stream_officesuite Dataset Exploration Queries
-- ============================================================================
-- Purpose: Explore tables and schema in ods_stream_officesuite dataset
-- Execute these queries in BigQuery console to understand the dataset structure
-- ============================================================================


-- ----------------------------------------------------------------------------
-- 1. List all tables in ods_stream_officesuite
-- ----------------------------------------------------------------------------
SELECT
  table_name,
  table_type,
  TIMESTAMP_MILLIS(creation_time) as created_at,
  row_count,
  ROUND(size_bytes / 1024 / 1024, 2) as size_mb
FROM `gowid-prd.ods_stream_officesuite.INFORMATION_SCHEMA.TABLES`
ORDER BY table_name;


-- ----------------------------------------------------------------------------
-- 2. Filter IT-related tables
-- ----------------------------------------------------------------------------
SELECT
  table_name,
  table_type,
  row_count,
  ROUND(size_bytes / 1024 / 1024, 2) as size_mb
FROM `gowid-prd.ods_stream_officesuite.INFORMATION_SCHEMA.TABLES`
WHERE LOWER(table_name) LIKE '%it_%'
   OR LOWER(table_name) LIKE '%contract%'
   OR LOWER(table_name) LIKE '%order%'
   OR LOWER(table_name) LIKE '%subscription%'
ORDER BY table_name;


-- ----------------------------------------------------------------------------
-- 3. it_contract table schema
-- ----------------------------------------------------------------------------
SELECT
  ordinal_position,
  column_name,
  data_type,
  is_nullable,
  description
FROM `gowid-prd.ods_stream_officesuite.INFORMATION_SCHEMA.COLUMNS`
WHERE table_name = 'it_contract'
ORDER BY ordinal_position;


-- ----------------------------------------------------------------------------
-- 4. it_order table schema
-- ----------------------------------------------------------------------------
SELECT
  ordinal_position,
  column_name,
  data_type,
  is_nullable,
  description
FROM `gowid-prd.ods_stream_officesuite.INFORMATION_SCHEMA.COLUMNS`
WHERE table_name = 'it_order'
ORDER BY ordinal_position;


-- ----------------------------------------------------------------------------
-- 5. it_contract sample data (contract_type = 12)
-- ----------------------------------------------------------------------------
SELECT *
FROM `gowid-prd.ods_stream_officesuite.it_contract`
WHERE contract_type = 12
LIMIT 5;


-- ----------------------------------------------------------------------------
-- 6. contract_type value distribution
-- ----------------------------------------------------------------------------
SELECT
  contract_type,
  COUNT(*) as count,
  ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) as percentage
FROM `gowid-prd.ods_stream_officesuite.it_contract`
GROUP BY contract_type
ORDER BY contract_type;


-- ----------------------------------------------------------------------------
-- 7. subscription_type value distribution
-- ----------------------------------------------------------------------------
SELECT
  subscription_type,
  COUNT(*) as count
FROM `gowid-prd.ods_stream_officesuite.it_contract`
WHERE contract_type = 12
GROUP BY subscription_type
ORDER BY count DESC;


-- ----------------------------------------------------------------------------
-- 8. subscription_status value distribution
-- ----------------------------------------------------------------------------
SELECT
  subscription_status,
  COUNT(*) as count
FROM `gowid-prd.ods_stream_officesuite.it_contract`
WHERE contract_type = 12
GROUP BY subscription_status
ORDER BY count DESC;


-- ----------------------------------------------------------------------------
-- 9. Recent contracts (last 30 days)
-- ----------------------------------------------------------------------------
SELECT
  corp_id,
  corporation_name,
  contract_type,
  subscription_type,
  subscription_status,
  created_at
FROM `gowid-prd.ods_stream_officesuite.it_contract`
WHERE contract_type = 12
  AND created_at >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 30 DAY)
ORDER BY created_at DESC
LIMIT 100;


-- ----------------------------------------------------------------------------
-- 10. Check if it_order table exists and has data
-- ----------------------------------------------------------------------------
SELECT
  COUNT(*) as total_orders,
  COUNT(DISTINCT contract_id) as unique_contracts,
  MIN(created_at) as earliest_order,
  MAX(created_at) as latest_order
FROM `gowid-prd.ods_stream_officesuite.it_order`
WHERE contract_id IN (
  SELECT id
  FROM `gowid-prd.ods_stream_officesuite.it_contract`
  WHERE contract_type = 12
);


-- ============================================================================
-- Instructions:
-- 1. Execute queries 1-4 to understand table structure
-- 2. Execute queries 5-8 to understand data patterns
-- 3. Execute queries 9-10 to verify recent data availability
-- 4. Save results to update dataset documentation
-- ============================================================================
