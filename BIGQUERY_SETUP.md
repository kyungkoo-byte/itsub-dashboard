# BigQuery로 ITsub 대시보드 데이터 조회

MySQL DB 연결이 안 되는 경우 BigQuery를 사용하여 데이터를 조회할 수 있습니다.

---

## 📋 준비 사항

### 1. Google Cloud 인증 설정

#### 방법 1: gcloud CLI 사용 (권장)

```bash
# Google Cloud SDK 설치 후
gcloud auth application-default login
```

#### 방법 2: 서비스 계정 키 파일 사용

1. Google Cloud Console에서 서비스 계정 키 생성
2. JSON 키 파일 다운로드
3. 환경변수 설정:

```bash
# Windows
set GOOGLE_APPLICATION_CREDENTIALS=C:\path\to\your\service-account-key.json

# Linux/Mac
export GOOGLE_APPLICATION_CREDENTIALS=/path/to/your/service-account-key.json
```

### 2. BigQuery API 활성화

Google Cloud Console에서 BigQuery API 활성화 확인

### 3. 테이블 정보 확인

BigQuery에서 다음 정보 확인:
- 프로젝트 ID: `gowid-prd`
- 데이터셋 이름: `your_dataset` (실제 이름으로 변경 필요)
- 테이블:
  - `it_contract` (계약 정보)
  - `it_order` (주문 상세)
  - `dw_dimension.corporation` (회사 정보)

---

## 🚀 사용 방법

### 1. BigQuery 쿼리 직접 실행

[bigquery_queries.sql](bigquery_queries.sql) 파일의 쿼리를 BigQuery 콘솔에 복사하여 실행

**주의**: 쿼리 실행 전 다음을 수정하세요:
- `your_dataset` → 실제 데이터셋 이름
- `'2026-01'` → 조회하려는 월

### 2. Python 스크립트로 데이터 조회

```bash
cd C:\Users\고위드\BizEvalProject
python scripts/test_bigquery_itsub.py
```

**주의**: 스크립트 내 `dataset='your_dataset'`을 실제 이름으로 변경

### 3. 대시보드에서 BigQuery 사용

`itsub_dashboard/config.py` 수정:

```python
# BigQuery 사용
USE_BIGQUERY = True
BIGQUERY_PROJECT = 'gowid-prd'
BIGQUERY_DATASET = 'your_dataset'  # 실제 이름으로 변경

# MySQL 사용 안 함
USE_SAMPLE_DATA = False
```

---

## 📊 주요 쿼리 설명

### 1. 전체 현황 요약

```sql
SELECT
  COUNT(DISTINCT corp_id) as total_customers,
  COUNT(*) as total_contracts,
  SUM(CASE WHEN subscription_status = 'active' THEN 1 ELSE 0 END) as active_contracts
FROM `gowid-prd.your_dataset.it_contract`;
```

### 2. Top 3 인기 모델

```sql
SELECT
  o.model_name,
  SUM(o.quantity) as total_qty,
  SUM(o.quantity * o.unit_price) as total_amount
FROM `gowid-prd.your_dataset.it_order` o
JOIN `gowid-prd.your_dataset.it_contract` c ON o.contract_id = c.id
WHERE c.subscription_status = 'active'
GROUP BY o.model_name
ORDER BY total_amount DESC
LIMIT 3;
```

### 3. 월별 신규 주문 (통합 쿼리)

8번 통합 쿼리 사용 - 한 번의 쿼리로 모든 정보 조회

---

## 🔍 데이터 검증

### 테이블 존재 확인

```sql
-- 테이블 목록 조회
SELECT table_name
FROM `gowid-prd.your_dataset.INFORMATION_SCHEMA.TABLES`
WHERE table_name IN ('it_contract', 'it_order');
```

### 컬럼명 확인

```sql
-- it_contract 컬럼 확인
SELECT column_name, data_type
FROM `gowid-prd.your_dataset.INFORMATION_SCHEMA.COLUMNS`
WHERE table_name = 'it_contract';

-- it_order 컬럼 확인
SELECT column_name, data_type
FROM `gowid-prd.your_dataset.INFORMATION_SCHEMA.COLUMNS`
WHERE table_name = 'it_order';
```

### 데이터 샘플 조회

```sql
-- it_contract 샘플 (최근 10건)
SELECT *
FROM `gowid-prd.your_dataset.it_contract`
ORDER BY created_at DESC
LIMIT 10;

-- it_order 샘플 (최근 10건)
SELECT *
FROM `gowid-prd.your_dataset.it_order`
LIMIT 10;
```

---

## ⚠️ 주의 사항

### 1. 비용 관리

BigQuery는 스캔한 데이터 양에 따라 비용 발생:
- 쿼리 실행 전 예상 비용 확인
- `LIMIT` 사용하여 결과 제한
- 필요한 컬럼만 SELECT

### 2. 컬럼명 매핑

실제 테이블의 컬럼명이 다를 수 있음:

| 쿼리의 컬럼명 | 실제 컬럼명 (예시) |
|---------------|-------------------|
| `corp_id` | `corporation_id` |
| `corporation_name` | `corp_name` |
| `subscription_type` | `contract_type` |
| `model_name` | `product_name` |

→ 실제 스키마 확인 후 쿼리 수정 필요

### 3. 날짜 형식

BigQuery의 날짜 함수:
- `FORMAT_TIMESTAMP('%Y-%m', timestamp_column)`
- `DATE(timestamp_column)`
- `EXTRACT(MONTH FROM date_column)`

---

## 📝 다음 단계

1. **데이터셋 이름 확인**:
   ```sql
   SELECT schema_name
   FROM `gowid-prd.INFORMATION_SCHEMA.SCHEMATA`;
   ```

2. **테이블 구조 확인**:
   - IT 계약/주문 관련 테이블 찾기
   - 컬럼명 매핑

3. **쿼리 수정**:
   - `bigquery_queries.sql`의 `your_dataset` 변경
   - 컬럼명 매핑

4. **테스트 실행**:
   ```bash
   python scripts/test_bigquery_itsub.py
   ```

5. **대시보드 연동**:
   - `config.py`에서 BigQuery 설정
   - 대시보드 실행 확인

---

## 🆘 문제 해결

### "Permission denied" 오류

→ BigQuery 접근 권한 확인:
```bash
gcloud projects get-iam-policy gowid-prd
```

### "Table not found" 오류

→ 테이블 경로 확인:
```sql
SELECT *
FROM `gowid-prd.INFORMATION_SCHEMA.TABLES`
WHERE table_type = 'BASE TABLE';
```

### "Column not found" 오류

→ 컬럼명 확인 후 쿼리 수정

---

**작성일**: 2026-01-31
