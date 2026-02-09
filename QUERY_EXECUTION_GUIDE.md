# ITsub 대시보드 BigQuery 쿼리 실행 가이드

> BigQuery 콘솔에서 직접 실행하여 IT 장비 구독 고객 데이터를 조회하는 방법

---

## 📋 준비 사항

1. **BigQuery 콘솔 접속**
   - https://console.cloud.google.com/bigquery
   - 프로젝트: `gowid-prd` 선택

2. **데이터 소스 확인**
   - `ods_mysql_officesuite`: MySQL officesuite DB를 BigQuery로 복제한 데이터셋
   - `dw_dimension.corporation`: 회사 재무/인력 정보

---

## 🚀 단계별 실행 순서

### Step 1: 테이블 구조 파악

**목적**: 실제 테이블명과 컬럼명을 확인합니다.

#### 1-1. 데이터셋의 테이블 목록 조회

```sql
-- ods_mysql_officesuite 데이터셋의 모든 테이블 조회
SELECT table_name
FROM `gowid-prd.ods_mysql_officesuite.INFORMATION_SCHEMA.TABLES`
ORDER BY table_name;
```

**찾아야 할 테이블**:
- IT 계약 정보 테이블 (예상: `it_contract`)
- IT 주문 정보 테이블 (예상: `it_order`)

#### 1-2. IT 관련 테이블 검색

```sql
-- ods_mysql_officesuite 데이터셋에서 IT 계약/주문 관련 테이블 검색
SELECT
  table_name,
  table_type,
  TIMESTAMP_MILLIS(creation_time) as created_at
FROM `gowid-prd.ods_mysql_officesuite.INFORMATION_SCHEMA.TABLES`
WHERE LOWER(table_name) LIKE '%contract%'
   OR LOWER(table_name) LIKE '%order%'
   OR LOWER(table_name) LIKE '%subscription%'
ORDER BY table_name;
```

#### 1-3. 테이블 컬럼 구조 확인

**it_contract 테이블 컬럼 확인**:

```sql
SELECT
  column_name,
  data_type,
  is_nullable
FROM `gowid-prd.ods_mysql_officesuite.INFORMATION_SCHEMA.COLUMNS`
WHERE table_name = 'it_contract'  -- 실제 테이블명으로 변경
ORDER BY ordinal_position;
```

**it_order 테이블 컬럼 확인**:

```sql
SELECT
  column_name,
  data_type,
  is_nullable
FROM `gowid-prd.ods_mysql_officesuite.INFORMATION_SCHEMA.COLUMNS`
WHERE table_name = 'it_order'  -- 실제 테이블명으로 변경
ORDER BY ordinal_position;
```

**확인해야 할 컬럼**:
- `corp_id`: 회사 ID
- `corporation_name`: 회사명
- `subscription_type`: 계약 타입 (SUBSCRIPTION_PURCHASE = 인수형)
- `created_at`: 주문일
- `model_name`: 모델명
- `quantity`: 수량
- `unit_price`: 단가
- `return_date`: 반납일 (있는 경우)

---

### Step 2: 샘플 데이터 확인

#### 2-1. it_contract 샘플 데이터

```sql
SELECT *
FROM `gowid-prd.ods_mysql_officesuite.it_contract`
ORDER BY created_at DESC
LIMIT 10;
```

#### 2-2. it_order 샘플 데이터

```sql
SELECT *
FROM `gowid-prd.ods_mysql_officesuite.it_order`
LIMIT 10;
```

---

### Step 3: 대시보드 데이터 조회

#### 메인 쿼리 (쿼리 9): 모든 정보 통합

이 쿼리 하나로 대시보드에 필요한 모든 데이터를 조회할 수 있습니다.

**포함 데이터**:
- 월별 신규 주문 현황
- 고객사별 주문 총액 및 상세
- 고객사별 Top 모델
- 회사 재무 정보 (런웨이, 부채비율, 직원수, 설립일, 매출성장률)
- 반납 이력

```sql
WITH monthly_contracts AS (
  -- 월별 계약 기본 정보
  SELECT
    c.corp_id,
    c.corporation_name as 회사명,
    c.created_at,
    CASE
      WHEN c.subscription_type = 'SUBSCRIPTION_PURCHASE' THEN '인수형'
      ELSE '반납형'
    END as 계약타입
  FROM `gowid-prd.ods_mysql_officesuite.it_contract` c
  WHERE FORMAT_TIMESTAMP('%Y-%m', c.created_at) = '2026-01'  -- 원하는 월로 변경
),
order_summary AS (
  -- 고객사별 주문 총액 및 상세
  SELECT
    c.corp_id,
    SUM(o.quantity * o.unit_price) as 주문총액,
    STRING_AGG(
      CONCAT(o.model_name, ' ', CAST(o.quantity AS STRING), '대'),
      ', '
    ) as 주문상세
  FROM `gowid-prd.ods_mysql_officesuite.it_order` o
  JOIN `gowid-prd.ods_mysql_officesuite.it_contract` c
    ON o.contract_id = c.id
  WHERE FORMAT_TIMESTAMP('%Y-%m', c.created_at) = '2026-01'
  GROUP BY c.corp_id
),
top_model_per_customer AS (
  -- 고객사별 Top 1 모델
  SELECT
    c.corp_id,
    ARRAY_AGG(
      STRUCT(o.model_name, SUM(o.quantity) as qty, SUM(o.quantity * o.unit_price) as amt)
      ORDER BY SUM(o.quantity * o.unit_price) DESC
      LIMIT 1
    )[OFFSET(0)] as top_model
  FROM `gowid-prd.ods_mysql_officesuite.it_order` o
  JOIN `gowid-prd.ods_mysql_officesuite.it_contract` c
    ON o.contract_id = c.id
  GROUP BY c.corp_id
),
company_info AS (
  -- 회사 재무/인력 정보
  SELECT
    corp_id,
    employee_count as 직원수,
    CASE
      WHEN monthly_expense > 0 THEN ROUND(cash_balance / monthly_expense, 1)
      ELSE NULL
    END as 런웨이_개월,
    CASE
      WHEN total_assets > 0 THEN ROUND((total_debt / total_assets) * 100, 1)
      ELSE NULL
    END as 부채비율,
    FORMAT_TIMESTAMP('%Y-%m-%d', founded_date) as 설립일,
    CASE
      WHEN previous_year_sales > 0 THEN
        ROUND(((sales - previous_year_sales) / previous_year_sales) * 100, 1)
      ELSE NULL
    END as 매출성장률
  FROM `gowid-prd.dw_dimension.corporation`
),
return_info AS (
  -- 반납 이력 (return_date 컬럼이 없으면 이 부분 제거)
  SELECT
    corp_id,
    MAX(return_date) as 최근_반납일
  FROM `gowid-prd.ods_mysql_officesuite.it_contract`
  WHERE return_date IS NOT NULL
  GROUP BY corp_id
)
SELECT
  mc.회사명,
  FORMAT_TIMESTAMP('%Y-%m-%d', mc.created_at) as 주문일,
  mc.계약타입,
  COALESCE(os.주문총액, 0) as 이번달_주문총액,
  tm.top_model.model_name as Top_모델,
  tm.top_model.qty as Top_모델_수량,
  os.주문상세,
  ci.런웨이_개월,
  ci.부채비율,
  ci.직원수,
  ci.설립일,
  ci.매출성장률,
  FORMAT_TIMESTAMP('%Y-%m-%d', ri.최근_반납일) as 최근_반납일
FROM monthly_contracts mc
LEFT JOIN order_summary os ON mc.corp_id = os.corp_id
LEFT JOIN top_model_per_customer tm ON mc.corp_id = tm.corp_id
LEFT JOIN company_info ci ON mc.corp_id = ci.corp_id
LEFT JOIN return_info ri ON mc.corp_id = ri.corp_id
ORDER BY mc.created_at DESC;
```

---

## ⚙️ 쿼리 커스터마이징

### 1. 조회 월 변경

```sql
WHERE FORMAT_TIMESTAMP('%Y-%m', c.created_at) = '2026-01'
```

→ '2026-01'을 원하는 월(예: '2025-12')로 변경

### 2. 테이블명 변경

Step 1에서 확인한 실제 테이블명으로 변경:
- `it_contract` → 실제 테이블명
- `it_order` → 실제 테이블명

### 3. 컬럼명 변경

Step 1-3에서 확인한 실제 컬럼명으로 변경:
- `corp_id` → 실제 컬럼명
- `corporation_name` → 실제 컬럼명
- `subscription_type` → 실제 컬럼명
- `model_name` → 실제 컬럼명
- `quantity` → 실제 컬럼명
- `unit_price` → 실제 컬럼명

### 4. return_date 컬럼이 없는 경우

`return_info` CTE 전체를 제거하고, 메인 SELECT에서 `ri.최근_반납일` 관련 부분 삭제

---

## 📊 결과 해석

### 출력 컬럼 설명

| 컬럼명 | 설명 |
|--------|------|
| 회사명 | 고객사 회사명 |
| 주문일 | 계약/주문 생성일 |
| 계약타입 | 인수형(SUBSCRIPTION_PURCHASE) / 반납형 |
| 이번달_주문총액 | 해당 월 주문 총 금액 |
| Top_모델 | 고객사가 가장 많이 주문한 모델명 |
| Top_모델_수량 | Top 모델 주문 수량 |
| 주문상세 | 전체 주문 목록 (모델명 + 수량) |
| 런웨이_개월 | 현금/월지출 = 남은 개월 수 |
| 부채비율 | (총부채/총자산) * 100 |
| 직원수 | 회사 직원 수 |
| 설립일 | 회사 설립일 |
| 매출성장률 | 전년 대비 매출 성장률(%) |
| 최근_반납일 | 가장 최근 장비 반납일 |

---

## 🔍 추가 유용한 쿼리

### 전체 현황 요약

```sql
SELECT
  COUNT(DISTINCT corp_id) as 총_고객사,
  COUNT(*) as 총_계약건수,
  SUM(CASE WHEN subscription_status = 'active' THEN 1 ELSE 0 END) as 활성_계약
FROM `gowid-prd.ods_mysql_officesuite.it_contract`;
```

### Top 3 인기 모델 (전체)

```sql
SELECT
  o.model_name as 모델명,
  SUM(o.quantity) as 총_대수,
  SUM(o.quantity * o.unit_price) as 총_금액
FROM `gowid-prd.ods_mysql_officesuite.it_order` o
JOIN `gowid-prd.ods_mysql_officesuite.it_contract` c
  ON o.contract_id = c.id
WHERE c.subscription_status = 'active'
GROUP BY o.model_name
ORDER BY 총_금액 DESC
LIMIT 3;
```

---

## ⚠️ 주의 사항

1. **비용 관리**
   - BigQuery는 스캔한 데이터 양에 따라 비용 발생
   - 쿼리 실행 전 예상 비용 확인
   - 가능한 한 WHERE 절로 데이터 범위 제한

2. **테이블명 확인 필수**
   - 반드시 Step 1을 먼저 실행하여 실제 테이블명 확인
   - 가정된 테이블명(`it_contract`, `it_order`)이 실제와 다를 수 있음

3. **컬럼명 확인 필수**
   - 실제 컬럼명이 가정과 다를 수 있음
   - Step 1-3으로 컬럼명 확인 후 쿼리 수정

4. **NULL 처리**
   - `COALESCE()` 사용하여 NULL 값 처리
   - 회사 정보가 없는 경우 LEFT JOIN으로 처리

---

## 📝 다음 단계

1. **Step 1 실행**: 테이블명과 컬럼명 확인
2. **쿼리 수정**: 실제 테이블명/컬럼명으로 변경
3. **Step 3 실행**: 메인 쿼리로 데이터 조회
4. **결과 저장**: 필요시 CSV 다운로드 또는 새 테이블로 저장
5. **대시보드 구축**: 조회된 데이터로 Looker Studio 등 시각화 도구 연동

---

**작성일**: 2026-01-31
**파일 위치**: `itsub_dashboard/SIMPLE_QUERIES.sql`
