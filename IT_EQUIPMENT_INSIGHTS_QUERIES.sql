-- ============================================================================
-- IT 장비 핵심 인사이트 대시보드 쿼리
-- ============================================================================
-- 용도: it_equipment_insights.py 대시보드 데이터 조회
-- 작성일: 2026-02-08
-- ============================================================================


-- ============================================================================
-- 1. 핵심 KPI
-- ============================================================================

-- 1.1 월간 신규 계약 수 (MoM 비교)
WITH current_month AS (
  SELECT COUNT(*) as cnt
  FROM `gowid-prd.ods_stream_officesuite.it_contract`
  WHERE EXTRACT(YEAR FROM created_at) = 2026
    AND EXTRACT(MONTH FROM created_at) = 2
    AND is_deleted = 0
),
prev_month AS (
  SELECT COUNT(*) as cnt
  FROM `gowid-prd.ods_stream_officesuite.it_contract`
  WHERE EXTRACT(YEAR FROM created_at) = 2026
    AND EXTRACT(MONTH FROM created_at) = 1
    AND is_deleted = 0
)
SELECT
  c.cnt AS current_month_contracts,
  p.cnt AS prev_month_contracts,
  ROUND((c.cnt - p.cnt) * 100.0 / NULLIF(p.cnt, 0), 1) AS mom_growth_pct
FROM current_month c, prev_month p;


-- 1.2 월간 MRR (Monthly Recurring Revenue)
SELECT
  FORMAT_DATE('%Y-%m', created_at) AS month,
  SUM(CAST(monthly_rental_fee AS FLOAT64)) AS mrr,
  COUNT(*) AS contract_count
FROM `gowid-prd.ods_stream_officesuite.it_contract`
WHERE subscription_status = 'SUBSCRIPTION_IN_PROGRESS'
  AND is_deleted = 0
  AND created_at >= DATE_SUB(CURRENT_DATE(), INTERVAL 6 MONTH)
GROUP BY 1
ORDER BY 1 DESC;


-- 1.3 계약 유형 분포 (반납형/인수형/무상)
SELECT
  CASE
    WHEN subscription_type = 'SUBSCRIPTION_RETURN' THEN '반납형'
    WHEN subscription_type = 'SUBSCRIPTION_PURCHASE' THEN '인수형'
    WHEN subscription_type = 'FREE' OR CAST(monthly_rental_fee AS FLOAT64) = 0 THEN '무상(FREE)'
    ELSE '기타'
  END AS contract_type,
  COUNT(*) AS count,
  ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 1) AS pct
FROM `gowid-prd.ods_stream_officesuite.it_contract`
WHERE is_deleted = 0
  AND created_at >= DATE_SUB(CURRENT_DATE(), INTERVAL 3 MONTH)
GROUP BY 1
ORDER BY count DESC;


-- ============================================================================
-- 2. 수익성 분석
-- ============================================================================

-- 2.1 브랜드별 출고량 및 평균 구독료
SELECT
  d.manufacturer AS brand,
  COUNT(*) AS shipment_count,
  ROUND(AVG(CAST(c.monthly_rental_fee AS FLOAT64)), 0) AS avg_monthly_fee,
  SUM(CAST(c.monthly_rental_fee AS FLOAT64)) AS total_mrr
FROM `gowid-prd.ods_stream_officesuite.it_contract` c
LEFT JOIN `gowid-prd.ods_stream_officesuite.it_device_info` d
  ON c.device_id = d.id
WHERE c.is_deleted = 0
  AND c.created_at >= DATE_SUB(CURRENT_DATE(), INTERVAL 3 MONTH)
  AND d.manufacturer IS NOT NULL
GROUP BY 1
ORDER BY shipment_count DESC
LIMIT 10;


-- 2.2 브랜드 + 모델별 상세 (GP 계산용)
SELECT
  d.manufacturer AS brand,
  d.model_number,
  d.product_name,
  c.contract_type AS duration_months,
  c.subscription_type,
  COUNT(*) AS count,
  ROUND(AVG(CAST(c.monthly_rental_fee AS FLOAT64)), 0) AS avg_fee
FROM `gowid-prd.ods_stream_officesuite.it_contract` c
LEFT JOIN `gowid-prd.ods_stream_officesuite.it_device_info` d
  ON c.device_id = d.id
WHERE c.is_deleted = 0
  AND c.created_at >= DATE_SUB(CURRENT_DATE(), INTERVAL 3 MONTH)
  AND d.manufacturer IN ('APPLE', 'LG')
GROUP BY 1, 2, 3, 4, 5
ORDER BY count DESC
LIMIT 20;


-- ============================================================================
-- 3. 타겟 분석 (기업 규모별)
-- ============================================================================

-- 3.1 기업 규모별 계약 분포
WITH contract_corp AS (
  SELECT DISTINCT corp_id
  FROM `gowid-prd.ods_stream_officesuite.it_contract`
  WHERE is_deleted = 0
    AND subscription_status = 'SUBSCRIPTION_IN_PROGRESS'
)
SELECT
  CASE
    WHEN co.headcount < 5 THEN '5인 미만'
    WHEN co.headcount BETWEEN 5 AND 20 THEN '5-20인'
    WHEN co.headcount BETWEEN 21 AND 50 THEN '21-50인'
    WHEN co.headcount BETWEEN 51 AND 100 THEN '51-100인'
    ELSE '101인 이상'
  END AS size_group,
  COUNT(*) AS corp_count,
  ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 1) AS pct
FROM contract_corp cc
JOIN `gowid-prd.dw_dimension.corporation` co
  ON cc.corp_id = co.corp_id
GROUP BY 1
ORDER BY corp_count DESC;


-- 3.2 재무 상태별 분포 (적자/흑자)
WITH contract_corp AS (
  SELECT DISTINCT corp_id
  FROM `gowid-prd.ods_stream_officesuite.it_contract`
  WHERE is_deleted = 0
    AND subscription_status = 'SUBSCRIPTION_IN_PROGRESS'
)
SELECT
  CASE
    WHEN co.operating_income < 0 THEN '적자'
    ELSE '흑자'
  END AS financial_status,
  COUNT(*) AS corp_count,
  ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 1) AS pct
FROM contract_corp cc
JOIN `gowid-prd.dw_dimension.corporation` co
  ON cc.corp_id = co.corp_id
WHERE co.operating_income IS NOT NULL
GROUP BY 1;


-- 3.3 Hot Lead 세그먼트 (5-50인 + 적자)
WITH contract_corp AS (
  SELECT DISTINCT corp_id
  FROM `gowid-prd.ods_stream_officesuite.it_contract`
  WHERE is_deleted = 0
    AND subscription_status = 'SUBSCRIPTION_IN_PROGRESS'
)
SELECT
  CASE
    WHEN co.headcount BETWEEN 5 AND 50 AND co.operating_income < 0 THEN 'Hot Lead (5-50인+적자)'
    WHEN co.headcount BETWEEN 5 AND 50 AND co.operating_income >= 0 THEN 'Warm Lead (5-50인+흑자)'
    ELSE 'Other'
  END AS segment,
  COUNT(*) AS corp_count,
  ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 1) AS pct
FROM contract_corp cc
JOIN `gowid-prd.dw_dimension.corporation` co
  ON cc.corp_id = co.corp_id
WHERE co.headcount IS NOT NULL
GROUP BY 1
ORDER BY corp_count DESC;


-- ============================================================================
-- 4. 트렌드 분석
-- ============================================================================

-- 4.1 월별 신규/해지/순증 추이
WITH monthly_new AS (
  SELECT
    FORMAT_DATE('%Y-%m', created_at) AS month,
    COUNT(*) AS new_contracts
  FROM `gowid-prd.ods_stream_officesuite.it_contract`
  WHERE is_deleted = 0
  GROUP BY 1
),
monthly_churn AS (
  SELECT
    FORMAT_DATE('%Y-%m', updated_at) AS month,
    COUNT(*) AS churned_contracts
  FROM `gowid-prd.ods_stream_officesuite.it_contract`
  WHERE subscription_status IN ('SUBSCRIPTION_TERMINATED', 'SUBSCRIPTION_CANCELLED')
    AND is_deleted = 0
  GROUP BY 1
)
SELECT
  n.month,
  n.new_contracts,
  COALESCE(c.churned_contracts, 0) AS churned_contracts,
  n.new_contracts - COALESCE(c.churned_contracts, 0) AS net_growth
FROM monthly_new n
LEFT JOIN monthly_churn c ON n.month = c.month
WHERE n.month >= FORMAT_DATE('%Y-%m', DATE_SUB(CURRENT_DATE(), INTERVAL 6 MONTH))
ORDER BY n.month;


-- 4.2 브랜드별 월간 점유율 변화
SELECT
  FORMAT_DATE('%Y-%m', c.created_at) AS month,
  d.manufacturer AS brand,
  COUNT(*) AS count,
  ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(PARTITION BY FORMAT_DATE('%Y-%m', c.created_at)), 1) AS share_pct
FROM `gowid-prd.ods_stream_officesuite.it_contract` c
LEFT JOIN `gowid-prd.ods_stream_officesuite.it_device_info` d
  ON c.device_id = d.id
WHERE c.is_deleted = 0
  AND c.created_at >= DATE_SUB(CURRENT_DATE(), INTERVAL 6 MONTH)
  AND d.manufacturer IN ('APPLE', 'LG', 'SAMSUNG', 'MSI')
GROUP BY 1, 2
ORDER BY 1 DESC, count DESC;


-- ============================================================================
-- 5. 리스크 모니터링
-- ============================================================================

-- 5.1 연체 현황 (subscription_status 기반)
SELECT
  subscription_status,
  COUNT(*) AS count,
  SUM(CAST(monthly_rental_fee AS FLOAT64)) AS total_fee
FROM `gowid-prd.ods_stream_officesuite.it_contract`
WHERE is_deleted = 0
GROUP BY 1
ORDER BY count DESC;


-- 5.2 30일 내 반납 예정 (contract_type 기준 만료 예상)
SELECT
  c.corporation_name,
  d.product_name,
  d.manufacturer,
  c.contract_type AS duration_months,
  c.created_at,
  DATE_ADD(DATE(c.created_at), INTERVAL CAST(c.contract_type AS INT64) MONTH) AS expected_end_date,
  CAST(c.monthly_rental_fee AS FLOAT64) AS monthly_fee
FROM `gowid-prd.ods_stream_officesuite.it_contract` c
LEFT JOIN `gowid-prd.ods_stream_officesuite.it_device_info` d
  ON c.device_id = d.id
WHERE c.subscription_type = 'SUBSCRIPTION_RETURN'
  AND c.subscription_status = 'SUBSCRIPTION_IN_PROGRESS'
  AND c.is_deleted = 0
  AND DATE_ADD(DATE(c.created_at), INTERVAL CAST(c.contract_type AS INT64) MONTH)
      BETWEEN CURRENT_DATE() AND DATE_ADD(CURRENT_DATE(), INTERVAL 30 DAY)
ORDER BY expected_end_date;


-- ============================================================================
-- 6. Hot Lead 소구 전략용 추가 분석
-- ============================================================================

-- 6.1 기업 규모별 IT 장비 보유량 (세일즈앤리스백 임팩트 분석)
WITH corp_device_count AS (
  SELECT
    corp_id,
    COUNT(*) AS device_count,
    SUM(CAST(monthly_rental_fee AS FLOAT64)) AS total_mrr
  FROM `gowid-prd.ods_stream_officesuite.it_contract`
  WHERE is_deleted = 0
    AND subscription_status = 'SUBSCRIPTION_IN_PROGRESS'
  GROUP BY 1
)
SELECT
  CASE
    WHEN co.headcount < 5 THEN '5인 미만'
    WHEN co.headcount BETWEEN 5 AND 20 THEN '5-20인'
    WHEN co.headcount BETWEEN 21 AND 50 THEN '21-50인'
    WHEN co.headcount BETWEEN 51 AND 100 THEN '51-100인'
    ELSE '101인 이상'
  END AS size_group,
  COUNT(DISTINCT cdc.corp_id) AS corp_count,
  ROUND(AVG(cdc.device_count), 1) AS avg_devices,
  ROUND(AVG(cdc.total_mrr), 0) AS avg_mrr,
  -- 세일즈앤리스백 예상 임팩트 (장비당 100만원 가정)
  ROUND(AVG(cdc.device_count) * 1000000, 0) AS est_leaseback_value
FROM corp_device_count cdc
JOIN `gowid-prd.dw_dimension.corporation` co
  ON cdc.corp_id = co.corp_id
GROUP BY 1
ORDER BY avg_devices DESC;


-- 6.2 IT 장비 구매 이력 있는 잠재 타겟 (세금계산서 기반)
SELECT
  co.corp_id,
  co.corp_name,
  co.headcount,
  co.operating_income,
  ti.representative_item,
  ti.total_amount,
  ti.issue_date
FROM `gowid-prd.dw_fact.tax_invoice` ti
JOIN `gowid-prd.dw_dimension.corporation` co
  ON ti.corp_id = co.corp_id
WHERE ti.transaction_type = '매입'
  AND ti.issue_date >= DATE_SUB(CURRENT_DATE(), INTERVAL 12 MONTH)
  AND (
    ti.representative_item LIKE '%맥북%'
    OR ti.representative_item LIKE '%MacBook%'
    OR ti.representative_item LIKE '%노트북%'
    OR ti.representative_item LIKE '%그램%'
    OR ti.representative_item LIKE '%아이폰%'
    OR ti.representative_item LIKE '%iPhone%'
  )
  AND co.headcount BETWEEN 5 AND 50
  -- 기존 IT구독 고객 제외
  AND co.corp_id NOT IN (
    SELECT DISTINCT corp_id
    FROM `gowid-prd.ods_stream_officesuite.it_contract`
    WHERE is_deleted = 0
  )
ORDER BY ti.total_amount DESC
LIMIT 100;


-- ============================================================================
-- Usage:
-- 1. 위 쿼리를 BigQuery 콘솔에서 실행
-- 2. 결과를 대시보드에 연동 (pandas df로 변환)
-- 3. 날짜 조건은 필요에 따라 수정
-- ============================================================================
