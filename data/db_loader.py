"""
MySQL DB 데이터 로더
"""
import pymysql
import pandas as pd
from typing import Optional, List
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

class ITsubDBLoader:
    def __init__(self, db_config):
        self.db_config = db_config
        self.connection = None

    def connect(self):
        """DB 연결"""
        try:
            self.connection = pymysql.connect(**self.db_config)
            return True
        except Exception as e:
            print(f"DB 연결 실패: {e}")
            return False

    def close(self):
        """DB 연결 종료"""
        if self.connection:
            self.connection.close()

    def get_customer_summary(self) -> pd.DataFrame:
        """전체 고객사 요약 정보"""
        query = """
        SELECT
            COUNT(DISTINCT corp_id) as total_customers,
            COUNT(*) as total_contracts,
            SUM(CASE WHEN subscription_status = 'active' THEN 1 ELSE 0 END) as active_contracts
        FROM it_contract
        """
        return pd.read_sql(query, self.connection)

    def get_monthly_orders(self, year_month: str) -> pd.DataFrame:
        """월별 신규 주문 조회

        Args:
            year_month: 'YYYY-MM' 형식

        subscription_type 매핑:
        - SUBSCRIPTION_PURCHASE -> 인수형
        - 기타 -> 반납형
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
        FROM it_contract c
        LEFT JOIN it_order o ON c.id = o.contract_id
        WHERE DATE_FORMAT(c.created_at, '%Y-%m') = '{year_month}'
        GROUP BY c.id, c.corp_id, c.corporation_name, c.business_registration_number,
                 c.created_at, c.subscription_status, c.subscription_type
        ORDER BY c.created_at DESC
        """
        return pd.read_sql(query, self.connection)

    def get_top_models(self, limit: int = 3) -> pd.DataFrame:
        """Top N 인기 모델 조회 (it_order 테이블 사용)

        it_contract와 it_order를 조인하여 전체 모델별 주문 통계 조회
        """
        query = f"""
        SELECT
            o.model_name,
            SUM(o.quantity) as total_qty,
            SUM(o.quantity * o.unit_price) as total_amount
        FROM it_order o
        JOIN it_contract c ON o.contract_id = c.id
        WHERE c.subscription_status = 'active'
        GROUP BY o.model_name
        ORDER BY total_amount DESC
        LIMIT {limit}
        """
        return pd.read_sql(query, self.connection)

    def get_order_details(self, year_month: Optional[str] = None, corp_id: Optional[str] = None) -> pd.DataFrame:
        """주문 상세 정보 조회

        Args:
            year_month: 'YYYY-MM' 형식 (옵션)
            corp_id: 특정 고객사 ID (옵션)
        """
        where_clauses = []

        if year_month:
            where_clauses.append(f"DATE_FORMAT(c.created_at, '%Y-%m') = '{year_month}'")

        if corp_id:
            where_clauses.append(f"c.corp_id = '{corp_id}'")

        where_sql = "WHERE " + " AND ".join(where_clauses) if where_clauses else ""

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
        FROM it_order o
        JOIN it_contract c ON o.contract_id = c.id
        {where_sql}
        ORDER BY c.created_at DESC, o.model_name
        """
        return pd.read_sql(query, self.connection)

    def get_customer_order_history(self, corp_id: str) -> pd.DataFrame:
        """특정 고객사의 주문 이력"""
        query = f"""
        SELECT
            c.corp_id,
            c.corporation_name,
            c.created_at,
            c.subscription_status,
            CASE
                WHEN c.subscription_type = 'SUBSCRIPTION_PURCHASE' THEN '인수형'
                ELSE '반납형'
            END as contract_type
        FROM it_contract c
        WHERE c.corp_id = '{corp_id}'
        ORDER BY c.created_at
        """
        return pd.read_sql(query, self.connection)

    def get_return_history(self, corp_id: Optional[str] = None) -> pd.DataFrame:
        """반납 이력 조회

        Note: 반납 테이블 구조 확인 필요
        """
        # TODO: 실제 테이블 구조 확인 후 수정
        if corp_id:
            query = f"""
            SELECT
                corp_id,
                MAX(created_at) as last_return_date
            FROM it_contract
            WHERE corp_id = '{corp_id}'
            GROUP BY corp_id
            """
        else:
            query = """
            SELECT
                corp_id,
                MAX(created_at) as last_return_date
            FROM it_contract
            GROUP BY corp_id
            """
        return pd.read_sql(query, self.connection)

    def get_all_tables(self) -> List[str]:
        """모든 테이블 목록 조회"""
        cursor = self.connection.cursor()
        cursor.execute("SHOW TABLES")
        tables = [table[0] for table in cursor.fetchall()]
        cursor.close()
        return tables

    def get_table_schema(self, table_name: str) -> pd.DataFrame:
        """테이블 스키마 조회"""
        query = f"DESCRIBE {table_name}"
        return pd.read_sql(query, self.connection)
