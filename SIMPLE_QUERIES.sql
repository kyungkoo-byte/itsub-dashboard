-- ============================================================================
-- ITsub Dashboard BigQuery Queries
-- ============================================================================
-- Dataset: ods_stream_officesuite
-- Table: it_contract, it_order
--
-- IMPORTANT:
-- - it_contract 테이블은 IT 장비 구독 전용 테이블 (별도 필터링 불필요)
-- - contract_type: 계약 기간 (개월 수) - 예: 12 = 12개월, 24 = 24개월
-- - subscription_type:
--   * SUBSCRIPTION_PURCHASE (인수형 - 계약 종료 시 장비 인수)
--   * SUBSCRIPTION_RETURN (반납형 - 계약 종료 시 장비 반납)
-- ============================================================================


-- ----------------------------------------------------------------------------
-- 1. Overall Summary
-- ----------------------------------------------------------------------------
SELECT
  COUNT(DISTINCT corp_id) as total_customers,
  COUNT(*) as total_contracts,
  SUM(CASE WHEN subscription_status = 'active' THEN 1 ELSE 0 END) as active_contracts
FROM `gowid-prd.ods_stream_officesuite.it_contract`;


-- ----------------------------------------------------------------------------
-- 2. Monthly New Orders (Example: 2026-01)
-- ----------------------------------------------------------------------------
SELECT
  c.corp_id,
  c.corporation_name,
  FORMAT_TIMESTAMP('%Y-%m-%d', c.created_at) as order_date,
  CASE
    WHEN c.subscription_type = 'SUBSCRIPTION_PURCHASE' THEN 'Purchase'
    WHEN c.subscription_type = 'SUBSCRIPTION_RETURN' THEN 'Return'
    ELSE 'Unknown'
  END as subscription_type_label,
  c.subscription_status as status
FROM `gowid-prd.ods_stream_officesuite.it_contract` c
WHERE FORMAT_TIMESTAMP('%Y-%m', c.created_at) = '2026-01'
ORDER BY c.created_at DESC;


-- ----------------------------------------------------------------------------
-- 3. Order Details
-- ----------------------------------------------------------------------------
SELECT
  c.corporation_name,
  o.model_name,
  o.quantity,
  o.unit_price,
  (o.quantity * o.unit_price) as total_amount,
  CASE
    WHEN c.subscription_type = 'SUBSCRIPTION_PURCHASE' THEN 'Purchase'
    WHEN c.subscription_type = 'SUBSCRIPTION_RETURN' THEN 'Return'
    ELSE 'Unknown'
  END as subscription_type_label,
  FORMAT_TIMESTAMP('%Y-%m-%d', c.created_at) as order_date
FROM `gowid-prd.ods_stream_officesuite.it_order` o
JOIN `gowid-prd.ods_stream_officesuite.it_contract` c
  ON o.contract_id = c.id
WHERE FORMAT_TIMESTAMP('%Y-%m', c.created_at) = '2026-01'
ORDER BY c.created_at DESC;


-- ----------------------------------------------------------------------------
-- 4. Main Dashboard Query - All Information Integrated
-- Monthly orders + Company financial info + Order details
-- ----------------------------------------------------------------------------
WITH monthly_contracts AS (
  SELECT
    c.corp_id,
    c.corporation_name,
    c.created_at,
    CASE
      WHEN c.subscription_type = 'SUBSCRIPTION_PURCHASE' THEN 'Purchase'
      ELSE 'Return'
    END as contract_type,
    c.subscription_status
  FROM `gowid-prd.ods_stream_officesuite.it_contract` c
  WHERE FORMAT_TIMESTAMP('%Y-%m', c.created_at) = '2026-01'
),
order_summary AS (
  SELECT
    c.corp_id,
    SUM(o.quantity * o.unit_price) as total_order_amount,
    STRING_AGG(
      CONCAT(o.model_name, ' ', CAST(o.quantity AS STRING), ' units'),
      ', '
    ) as order_details
  FROM `gowid-prd.ods_stream_officesuite.it_order` o
  JOIN `gowid-prd.ods_stream_officesuite.it_contract` c
    ON o.contract_id = c.id
  WHERE FORMAT_TIMESTAMP('%Y-%m', c.created_at) = '2026-01'
  GROUP BY c.corp_id
),
top_model_per_customer AS (
  SELECT
    c.corp_id,
    ARRAY_AGG(
      STRUCT(o.model_name, SUM(o.quantity) as qty, SUM(o.quantity * o.unit_price) as amt)
      ORDER BY SUM(o.quantity * o.unit_price) DESC
      LIMIT 1
    )[OFFSET(0)] as top_model
  FROM `gowid-prd.ods_stream_officesuite.it_order` o
  JOIN `gowid-prd.ods_stream_officesuite.it_contract` c
    ON o.contract_id = c.id
  GROUP BY c.corp_id
),
company_info AS (
  SELECT
    corp_id,
    employee_count,
    CASE
      WHEN monthly_expense > 0 THEN ROUND(cash_balance / monthly_expense, 1)
      ELSE NULL
    END as runway_months,
    CASE
      WHEN total_assets > 0 THEN ROUND((total_debt / total_assets) * 100, 1)
      ELSE NULL
    END as debt_ratio,
    FORMAT_TIMESTAMP('%Y-%m-%d', founded_date) as founded_date,
    CASE
      WHEN previous_year_sales > 0 THEN
        ROUND(((sales - previous_year_sales) / previous_year_sales) * 100, 1)
      ELSE NULL
    END as revenue_growth_rate
  FROM `gowid-prd.dw_dimension.corporation`
),
return_info AS (
  SELECT
    corp_id,
    MAX(return_date) as last_return_date
  FROM `gowid-prd.ods_stream_officesuite.it_contract`
  WHERE return_date IS NOT NULL
  GROUP BY corp_id
)
SELECT
  mc.corporation_name,
  FORMAT_TIMESTAMP('%Y-%m-%d', mc.created_at) as order_date,
  mc.contract_type,
  mc.subscription_status,
  COALESCE(os.total_order_amount, 0) as monthly_total_amount,
  tm.top_model.model_name as top_model_name,
  tm.top_model.qty as top_model_quantity,
  os.order_details,
  ci.runway_months,
  ci.debt_ratio,
  ci.employee_count,
  ci.founded_date,
  ci.revenue_growth_rate,
  FORMAT_TIMESTAMP('%Y-%m-%d', ri.last_return_date) as last_return_date
FROM monthly_contracts mc
LEFT JOIN order_summary os ON mc.corp_id = os.corp_id
LEFT JOIN top_model_per_customer tm ON mc.corp_id = tm.corp_id
LEFT JOIN company_info ci ON mc.corp_id = ci.corp_id
LEFT JOIN return_info ri ON mc.corp_id = ri.corp_id
ORDER BY mc.created_at DESC;


-- ============================================================================
-- Usage:
-- 1. Copy the query you need to BigQuery console
-- 2. Change '2026-01' to the desired month
-- 3. Execute
-- ============================================================================
