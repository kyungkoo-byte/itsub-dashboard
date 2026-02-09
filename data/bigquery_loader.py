"""
BigQuery 데이터 로더 (MySQL 대신 BigQuery 사용)
"""
from google.cloud import bigquery
from google.oauth2 import service_account
import pandas as pd
from typing import Optional
import os

# 서비스 계정 키 파일 경로
SERVICE_ACCOUNT_KEY = r"C:\Users\고위드\Downloads\gowid-prd-biquery-key.json"

class ITsubBigQueryLoader:
    def __init__(self, project_id='gowid-prd', dataset='ods_stream_officesuite'):
        """
        BigQuery 클라이언트 초기화

        Args:
            project_id: GCP 프로젝트 ID
            dataset: 데이터셋 이름 (기본: ods_stream_officesuite)
        """
        self.project_id = project_id
        self.dataset = dataset
        self.client = None

    def connect(self):
        """BigQuery 클라이언트 연결 (서비스 계정 키 사용)"""
        try:
            credentials = service_account.Credentials.from_service_account_file(
                SERVICE_ACCOUNT_KEY
            )
            self.client = bigquery.Client(
                project=self.project_id,
                credentials=credentials
            )
            # 연결 테스트
            query = "SELECT 1"
            self.client.query(query).result()
            return True
        except Exception as e:
            print(f"BigQuery 연결 실패: {e}")
            return False

    def _run_query(self, query: str) -> pd.DataFrame:
        """쿼리 실행"""
        if not self.client:
            raise Exception("BigQuery 클라이언트가 연결되지 않았습니다.")

        query_job = self.client.query(query)
        return query_job.to_dataframe()

    def get_customer_summary(self) -> pd.DataFrame:
        """전체 고객사 요약 정보"""
        query = f"""
        SELECT
          COUNT(DISTINCT corp_id) as total_customers,
          COUNT(*) as total_contracts,
          SUM(CASE WHEN subscription_status = 'SUBSCRIPTION_IN_PROGRESS' THEN 1 ELSE 0 END) as active_contracts
        FROM `{self.project_id}.{self.dataset}.it_contract`
        WHERE is_deleted = 0
        """
        return self._run_query(query)

    def get_top_models(self, limit: int = 3) -> pd.DataFrame:
        """Top N 인기 모델"""
        query = f"""
        SELECT
          o.model_name,
          SUM(o.quantity) as total_qty,
          SUM(o.quantity * o.unit_price) as total_amount
        FROM `{self.project_id}.{self.dataset}.it_order` o
        JOIN `{self.project_id}.{self.dataset}.it_contract` c
          ON o.contract_id = c.id
        WHERE c.subscription_status = 'SUBSCRIPTION_IN_PROGRESS'
          AND c.is_deleted = 0
        GROUP BY o.model_name
        ORDER BY total_amount DESC
        LIMIT {limit}
        """
        return self._run_query(query)

    def get_monthly_orders(self, year_month: str) -> pd.DataFrame:
        """월별 신규 주문 조회

        Args:
            year_month: 'YYYY-MM' 형식
        """
        query = f"""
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
        FROM `{self.project_id}.{self.dataset}.it_contract` c
        LEFT JOIN `{self.project_id}.{self.dataset}.it_order` o
          ON c.id = o.contract_id
        WHERE FORMAT_DATETIME('%Y-%m', c.created_at) = '{year_month}'
          AND c.is_deleted = 0
        GROUP BY c.id, c.corp_id, c.corporation_name, c.business_registration_number,
                 c.created_at, c.subscription_status, c.subscription_type
        ORDER BY c.created_at DESC
        """
        return self._run_query(query)

    def get_order_details(self, year_month: Optional[str] = None, corp_id: Optional[str] = None) -> pd.DataFrame:
        """주문 상세 정보"""
        where_clauses = ["c.is_deleted = 0"]

        if year_month:
            where_clauses.append(f"FORMAT_DATETIME('%Y-%m', c.created_at) = '{year_month}'")

        if corp_id:
            where_clauses.append(f"c.corp_id = {corp_id}")

        where_sql = "WHERE " + " AND ".join(where_clauses)

        query = f"""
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
        FROM `{self.project_id}.{self.dataset}.it_order` o
        JOIN `{self.project_id}.{self.dataset}.it_contract` c
          ON o.contract_id = c.id
        {where_sql}
        ORDER BY c.created_at DESC, o.model_name
        """
        return self._run_query(query)

    def get_company_info(self, corp_ids: list = None) -> pd.DataFrame:
        """회사 재무/인력 정보 (dw_dimension.corporation)"""
        where_clause = ""
        if corp_ids:
            corp_ids_str = "', '".join(corp_ids)
            where_clause = f"WHERE corp_id IN ('{corp_ids_str}')"

        query = f"""
        SELECT
          corp_id,
          corp_name,
          employee_count,
          sales,
          operating_income_ratio,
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
        FROM `{self.project_id}.dw_dimension.corporation`
        {where_clause}
        """
        return self._run_query(query)

    def get_return_history(self, corp_id: Optional[str] = None) -> pd.DataFrame:
        """반납 이력 (빈 DataFrame 반환 - 반납 테이블 없음)"""
        # 반납 테이블이 없으므로 빈 DataFrame 반환
        return pd.DataFrame(columns=['corp_id', 'last_return_date'])

    def get_integrated_dashboard_data(self, year_month: str) -> pd.DataFrame:
        """대시보드용 통합 데이터 (한 번의 쿼리로)"""
        query = f"""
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
          FROM `{self.project_id}.{self.dataset}.it_contract` c
          WHERE FORMAT_TIMESTAMP('%Y-%m', c.created_at) = '{year_month}'
        ),
        order_summary AS (
          SELECT
            c.corp_id,
            SUM(o.quantity * o.unit_price) as total_order_amount,
            STRING_AGG(
              CONCAT(o.model_name, ' ', CAST(o.quantity AS STRING), '대'),
              ', '
            ) as order_details
          FROM `{self.project_id}.{self.dataset}.it_order` o
          JOIN `{self.project_id}.{self.dataset}.it_contract` c
            ON o.contract_id = c.id
          WHERE FORMAT_TIMESTAMP('%Y-%m', c.created_at) = '{year_month}'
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
          FROM `{self.project_id}.{self.dataset}.it_order` o
          JOIN `{self.project_id}.{self.dataset}.it_contract` c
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
          FROM `{self.project_id}.dw_dimension.corporation`
        )
        SELECT
          mc.corp_name,
          mc.created_at,
          mc.contract_type,
          os.total_order_amount,
          tm.top_model.model_name as top_model_name,
          tm.top_model.qty as top_model_qty,
          os.order_details,
          ci.runway_months,
          ci.debt_ratio,
          ci.employee_count,
          ci.founded_date,
          ci.revenue_growth_rate
        FROM monthly_contracts mc
        LEFT JOIN order_summary os ON mc.corp_id = os.corp_id
        LEFT JOIN top_models tm ON mc.corp_id = tm.corp_id
        LEFT JOIN company_info ci ON mc.corp_id = ci.corp_id
        ORDER BY mc.created_at DESC
        """
        return self._run_query(query)
