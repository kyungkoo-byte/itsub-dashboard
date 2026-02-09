"""
ITsub 대시보드 설정 파일
"""

# MySQL DB 연결 정보
DB_CONFIG = {
    'host': '34.64.61.244',
    'port': 3306,
    'user': 'admin',
    'password': 'officesuite1!',
    'database': 'officesuite',
    'charset': 'utf8mb4'
}

# BigQuery 프로젝트 정보
BIGQUERY_PROJECT = 'gowid-prd'
BIGQUERY_DATASET = 'dw_dimension'

# 대시보드 설정
DASHBOARD_CONFIG = {
    'page_title': 'ITsub 고객 관리 대시보드',
    'page_icon': '📊',
    'layout': 'wide'
}

# 샘플 데이터 사용 여부 (DB 연결 실패 시 자동으로 True)
USE_SAMPLE_DATA = False
