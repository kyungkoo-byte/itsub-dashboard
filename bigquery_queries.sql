-- ============================================================================
-- ITsub 고객 관리 대시보드용 BigQuery 쿼리
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. 전체 현황 요약
-- ----------------------------------------------------------------------------
-- 총 고객사, 총 계약, 활성 계약 수
SELECT
  COUNT(DISTINCT corp_id) as total_customers,
  COUNT(*) as total_contracts,
  SUM(CASE WHEN subscription_status = 'active' THEN 1 ELSE 0 END) as active_contracts
FROM `gowid-prd.your_dataset.it_contract`;


-- ----------------------------------------------------------------------------
-- 2. Top 3 인기 모델 (전체 고객사 통합)
-- ----------------------------------------------------------------------------
SELECT
  o.model_name,
  SUM(o.quantity) as total_qty,
  SUM(o.quantity * o.unit_price) as total_amount
FROM `gowid-prd.your_dataset.it_order` o
JOIN `gowid-prd.your_dataset.it_contract` c
  ON o.contract_id = c.id
WHERE c.subscription_status = 'active'
GROUP BY o.model_name
ORDER BY total_amount DESC
LIMIT 3;


-- ----------------------------------------------------------------------------
-- 3. 월별 신규 주문 현황 (특정 월 - 예: 2026-01)
-- ----------------------------------------------------------------------------
SELECT
  c.corp_id,
  c.corporation_name as corp_name,
  c.business_registration_number,
  c.created_at,
  c.subscription_status,
  CASE
    WHEN c.subscription_type = 'SUBSCRIPTION_PURCHASE' THEN '인수형'
    ELSE '반납형'
  END as contract_type,
  COUNT(DISTINCT o.id) as order_count
FROM `gowid-prd.your_dataset.it_contract` c
LEFT JOIN `gowid-prd.your_dataset.it_order` o
  ON c.id = o.contract_id
WHERE FORMAT_TIMESTAMP('%Y-%m', c.created_at) = '2026-01'
GROUP BY c.id, c.corp_id, c.corporation_name, c.business_registration_number,
         c.created_at, c.subscription_status, c.subscription_type
ORDER BY c.created_at DESC;


-- ----------------------------------------------------------------------------
-- 4. 주문 상세 정보 (특정 월)
-- ----------------------------------------------------------------------------
SELECT
  c.corp_id,
  c.corporation_name as corp_name,
  o.model_name,
  o.quantity,
  o.unit_price,
  (o.quantity * o.unit_price) as total_amount,
  CASE
    WHEN c.subscription_type = 'SUBSCRIPTION_PURCHASE' THEN '인수형'
    ELSE '반납형'
  END as contract_type,
  c.created_at as order_date
FROM `gowid-prd.your_dataset.it_order` o
JOIN `gowid-prd.your_dataset.it_contract` c
  ON o.contract_id = c.id
WHERE FORMAT_TIMESTAMP('%Y-%m', c.created_at) = '2026-01'
ORDER BY c.created_at DESC, o.model_name;


-- ----------------------------------------------------------------------------
-- 5. 고객사별 Top 3 구매 모델 (전체 기간)
-- ----------------------------------------------------------------------------
WITH customer_orders AS (
  SELECT
    c.corp_id,
    c.corporation_name,
    o.model_name,
    SUM(o.quantity) as total_quantity,
    SUM(o.quantity * o.unit_price) as total_amount
  FROM `gowid-prd.your_dataset.it_order` o
  JOIN `gowid-prd.your_dataset.it_contract` c
    ON o.contract_id = c.id
  GROUP BY c.corp_id, c.corporation_name, o.model_name
),
ranked_models AS (
  SELECT
    corp_id,
    corporation_name,
    model_name,
    total_quantity,
    total_amount,
    ROW_NUMBER() OVER (PARTITION BY corp_id ORDER BY total_amount DESC) as rank
  FROM customer_orders
)
SELECT *
FROM ranked_models
WHERE rank <= 3
ORDER BY corp_id, rank;


-- ----------------------------------------------------------------------------
-- 6. 회사 재무/인력 정보 (BigQuery dw_dimension.corporation)
-- ----------------------------------------------------------------------------
SELECT
  corp_id,
  corp_name,
  employee_count,
  sales,
  operating_income_ratio,
  -- 런웨이 계산 (현금 / 월평균 지출)
  CASE
    WHEN monthly_expense > 0 THEN ROUND(cash_balance / monthly_expense, 1)
    ELSE NULL
  END as runway_months,
  -- 부채비율 계산
  CASE
    WHEN total_assets > 0 THEN ROUND((total_debt / total_assets) * 100, 1)
    ELSE NULL
  END as debt_ratio,
  founded_date,
  -- 매출 성장률 (전년 대비)
  CASE
    WHEN previous_year_sales > 0 THEN
      ROUND(((sales - previous_year_sales) / previous_year_sales) * 100, 1)
    ELSE NULL
  END as revenue_growth_rate
FROM `gowid-prd.dw_dimension.corporation`
WHERE corp_id IN (
  SELECT DISTINCT corp_id
  FROM `gowid-prd.your_dataset.it_contract`
);


-- ----------------------------------------------------------------------------
-- 7. 반납 이력 (최근 반납일)
-- ----------------------------------------------------------------------------
-- 방법 1: 별도 반납 테이블이 있는 경우
SELECT
  corp_id,
  MAX(return_date) as last_return_date
FROM `gowid-prd.your_dataset.it_return_history`
GROUP BY corp_id;

-- 방법 2: it_contract에 반납일이 있는 경우
SELECT
  corp_id,
  MAX(return_date) as last_return_date
FROM `gowid-prd.your_dataset.it_contract`
WHERE return_date IS NOT NULL
GROUP BY corp_id;


-- ----------------------------------------------------------------------------
-- 8. 통합 쿼리: 월별 신규 주문 + 회사 정보 + 주문 상세 (대시보드용)
-- ----------------------------------------------------------------------------
WITH monthly_contracts AS (
  SELECT
    c.corp_id,
    c.corporation_name as corp_name,
    c.created_at,
    c.subscription_status,
    CASE
      WHEN c.subscription_type = 'SUBSCRIPTION_PURCHASE' THEN '인수형'
      ELSE '반납형'
    END as contract_type
  FROM `gowid-prd.your_dataset.it_contract` c
  WHERE FORMAT_TIMESTAMP('%Y-%m', c.created_at) = '2026-01'
),
order_summary AS (
  SELECT
    c.corp_id,
    SUM(o.quantity * o.unit_price) as total_order_amount,
    STRING_AGG(
      CONCAT(o.model_name, ' ', CAST(o.quantity AS STRING), '대'),
      ', '
    ) as order_details
  FROM `gowid-prd.your_dataset.it_order` o
  JOIN `gowid-prd.your_dataset.it_contract` c
    ON o.contract_id = c.id
  WHERE FORMAT_TIMESTAMP('%Y-%m', c.created_at) = '2026-01'
  GROUP BY c.corp_id
),
top_models AS (
  SELECT
    c.corp_id,
    ARRAY_AGG(
      STRUCT(o.model_name, SUM(o.quantity) as qty)
      ORDER BY SUM(o.quantity * o.unit_price) DESC
      LIMIT 1
    )[OFFSET(0)] as top_model
  FROM `gowid-prd.your_dataset.it_order` o
  JOIN `gowid-prd.your_dataset.it_contract` c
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
    founded_date,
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
  FROM `gowid-prd.your_dataset.it_return_history`
  GROUP BY corp_id
)
SELECT
  mc.corp_name as 회사명,
  FORMAT_TIMESTAMP('%Y-%m-%d', mc.created_at) as 주문일,
  mc.contract_type as 계약타입,
  os.total_order_amount as 이번달_주문_총액,
  CONCAT(tm.top_model.model_name, ' (', CAST(tm.top_model.qty AS STRING), '대)') as Top_모델,
  os.order_details as 주문_상세,
  CONCAT(CAST(ci.runway_months AS STRING), '개월') as 런웨이,
  CONCAT(CAST(ci.debt_ratio AS STRING), '%') as 부채비율,
  CONCAT(CAST(ci.employee_count AS STRING), '명') as 직원수,
  FORMAT_TIMESTAMP('%Y-%m-%d', ci.founded_date) as 설립일,
  CONCAT(CAST(ci.revenue_growth_rate AS STRING), '%') as 매출성장률,
  COALESCE(FORMAT_TIMESTAMP('%Y-%m-%d', ri.last_return_date), '-') as 최근_반납일
FROM monthly_contracts mc
LEFT JOIN order_summary os ON mc.corp_id = os.corp_id
LEFT JOIN top_models tm ON mc.corp_id = tm.corp_id
LEFT JOIN company_info ci ON mc.corp_id = ci.corp_id
LEFT JOIN return_info ri ON mc.corp_id = ri.corp_id
ORDER BY mc.created_at DESC;


-- ----------------------------------------------------------------------------
-- 9. 전체 주문 데이터 (Raw)
-- ----------------------------------------------------------------------------
SELECT
  c.corporation_name as 회사명,
  o.model_name as 모델명,
  o.quantity as 수량,
  o.unit_price as 단가,
  (o.quantity * o.unit_price) as 총액,
  CASE
    WHEN c.subscription_type = 'SUBSCRIPTION_PURCHASE' THEN '인수형'
    ELSE '반납형'
  END as 계약타입,
  FORMAT_TIMESTAMP('%Y-%m-%d', c.created_at) as 주문일
FROM `gowid-prd.your_dataset.it_order` o
JOIN `gowid-prd.your_dataset.it_contract` c
  ON o.contract_id = c.id
WHERE FORMAT_TIMESTAMP('%Y-%m', c.created_at) = '2026-01'
ORDER BY c.created_at DESC, o.model_name;


-- ============================================================================
-- 사용 방법:
-- 1. 'your_dataset'을 실제 데이터셋 이름으로 변경
-- 2. 테이블명 확인 (it_contract, it_order 등)
-- 3. 컬럼명 확인 (실제 스키마에 맞게 수정)
-- 4. 날짜 필터 '2026-01'을 원하는 월로 변경
-- ============================================================================
