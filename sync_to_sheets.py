"""
MySQL → Google Sheets 동기화 스크립트
회사 IP에서 실행하여 데이터를 Sheets에 캐싱
"""
import pymysql
import pandas as pd
import gspread
from google.oauth2 import service_account
from datetime import datetime, timedelta

# MySQL 설정 (itsub 계정)
DB_CONFIG = {
    'host': '34.64.61.244',
    'port': 3306,
    'user': 'itsub',
    'password': '#!@sdjfk$!123sd42!dD',
    'database': 'officesuite',
    'charset': 'utf8mb4'
}

# Google Sheets 설정
SERVICE_ACCOUNT_KEY = r"C:\Users\고위드\Downloads\gowid-prd-biquery-key.json"
SPREADSHEET_ID = "1XLeXYDZtt6h9_YBw808gZA33VbMKlr3i5TGWf1LR4OE"

# 시트 이름
SHEET_SUMMARY = "Dashboard_Summary"
SHEET_TOP_MODELS = "Dashboard_TopModels"
SHEET_MONTHLY_ORDERS = "Dashboard_MonthlyOrders"
SHEET_ORDER_DETAILS = "Dashboard_OrderDetails"


def get_mysql_connection():
    """MySQL 연결"""
    return pymysql.connect(**DB_CONFIG)


def get_sheets_client():
    """Google Sheets 클라이언트"""
    scopes = [
        'https://www.googleapis.com/auth/spreadsheets',
        'https://www.googleapis.com/auth/drive'
    ]
    credentials = service_account.Credentials.from_service_account_file(
        SERVICE_ACCOUNT_KEY,
        scopes=scopes
    )
    return gspread.authorize(credentials)


def df_to_sheet(spreadsheet, sheet_name: str, df: pd.DataFrame):
    """DataFrame을 시트에 저장 (기존 시트 덮어쓰기)"""
    try:
        worksheet = spreadsheet.worksheet(sheet_name)
        worksheet.clear()
    except gspread.exceptions.WorksheetNotFound:
        worksheet = spreadsheet.add_worksheet(title=sheet_name, rows=1000, cols=20)

    # DataFrame을 리스트로 변환
    if len(df) == 0:
        worksheet.update([df.columns.tolist()])
        return

    # NaN을 빈 문자열로, datetime을 문자열로 변환
    df = df.fillna('')
    for col in df.columns:
        if df[col].dtype == 'datetime64[ns]':
            df[col] = df[col].astype(str)

    data = [df.columns.tolist()] + df.values.tolist()
    worksheet.update(data)
    print(f"  {sheet_name}: {len(df)}행 저장 완료")


def sync_customer_summary(conn, spreadsheet):
    """고객 요약 동기화"""
    print("1. 고객 요약 동기화...")
    query = """
    SELECT
        COUNT(DISTINCT corp_id) as total_customers,
        COUNT(*) as total_contracts,
        SUM(CASE WHEN subscription_status = 'SUBSCRIPTION_IN_PROGRESS' THEN 1 ELSE 0 END) as active_contracts
    FROM it_contract
    WHERE is_deleted = 0
    """
    df = pd.read_sql(query, conn)
    df['updated_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    df_to_sheet(spreadsheet, SHEET_SUMMARY, df)


def sync_top_models(conn, spreadsheet):
    """Top 모델 동기화"""
    print("2. Top 모델 동기화...")
    query = """
    SELECT
        d.product_name as model_name,
        COUNT(*) as total_qty,
        SUM(CAST(c.monthly_rental_fee AS DECIMAL(10,2))) as total_amount
    FROM it_contract c
    JOIN it_device_info d ON c.device_id = d.id
    WHERE c.subscription_status = 'SUBSCRIPTION_IN_PROGRESS'
      AND c.is_deleted = 0
    GROUP BY d.product_name
    ORDER BY total_qty DESC
    LIMIT 10
    """
    df = pd.read_sql(query, conn)
    df_to_sheet(spreadsheet, SHEET_TOP_MODELS, df)


def sync_monthly_orders(conn, spreadsheet):
    """최근 6개월 월별 주문 동기화"""
    print("3. 월별 주문 동기화...")
    query = """
    SELECT
        DATE_FORMAT(c.created_at, '%%Y-%%m') as ym,
        c.corp_id,
        c.corporation_name as corp_name,
        c.business_registration_number as bzno,
        c.created_at,
        c.subscription_status,
        CASE
            WHEN c.subscription_type = 'SUBSCRIPTION_PURCHASE' THEN 'insu'
            ELSE 'return'
        END as contract_type,
        COUNT(*) as order_count
    FROM it_contract c
    WHERE c.created_at >= DATE_SUB(NOW(), INTERVAL 6 MONTH)
      AND c.is_deleted = 0
    GROUP BY ym, c.corp_id, c.corporation_name,
             bzno, c.created_at, c.subscription_status, c.subscription_type
    ORDER BY c.created_at DESC
    """
    df = pd.read_sql(query, conn)
    # 컬럼명 변환
    df = df.rename(columns={'ym': 'year_month', 'bzno': 'business_registration_number'})
    df['contract_type'] = df['contract_type'].replace({'insu': '인수형', 'return': '반납형'})
    df_to_sheet(spreadsheet, SHEET_MONTHLY_ORDERS, df)


def sync_order_details(conn, spreadsheet):
    """최근 6개월 주문 상세 동기화"""
    print("4. 주문 상세 동기화...")
    query = """
    SELECT
        DATE_FORMAT(c.created_at, '%%Y-%%m') as ym,
        c.corp_id,
        c.corporation_name as corp_name,
        d.product_name as model_name,
        1 as quantity,
        CAST(c.monthly_rental_fee AS DECIMAL(10,2)) as unit_price,
        CAST(c.monthly_rental_fee AS DECIMAL(10,2)) as total_amount,
        CASE
            WHEN c.subscription_type = 'SUBSCRIPTION_PURCHASE' THEN 'insu'
            ELSE 'return'
        END as ctype,
        c.created_at as order_date
    FROM it_contract c
    JOIN it_device_info d ON c.device_id = d.id
    WHERE c.created_at >= DATE_SUB(NOW(), INTERVAL 6 MONTH)
      AND c.is_deleted = 0
    ORDER BY c.created_at DESC
    """
    df = pd.read_sql(query, conn)
    df = df.rename(columns={'ym': 'year_month', 'ctype': 'contract_type'})
    df['contract_type'] = df['contract_type'].replace({'insu': '인수형', 'return': '반납형'})
    df_to_sheet(spreadsheet, SHEET_ORDER_DETAILS, df)


def main():
    print("=" * 50)
    print("MySQL → Google Sheets 동기화 시작")
    print(f"시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 50)

    # MySQL 연결
    print("\nMySQL 연결 중...")
    try:
        conn = get_mysql_connection()
        print("  MySQL 연결 성공!")
    except Exception as e:
        print(f"  MySQL 연결 실패: {e}")
        print("  회사 IP에서 실행해주세요.")
        return

    # Google Sheets 연결
    print("\nGoogle Sheets 연결 중...")
    try:
        client = get_sheets_client()
        spreadsheet = client.open_by_key(SPREADSHEET_ID)
        print(f"  시트 연결 성공: {spreadsheet.title}")
    except Exception as e:
        print(f"  Sheets 연결 실패: {e}")
        conn.close()
        return

    # 동기화 실행
    print("\n데이터 동기화 중...")
    try:
        sync_customer_summary(conn, spreadsheet)
        sync_top_models(conn, spreadsheet)
        sync_monthly_orders(conn, spreadsheet)
        sync_order_details(conn, spreadsheet)
    except Exception as e:
        print(f"동기화 오류: {e}")
    finally:
        conn.close()

    print("\n" + "=" * 50)
    print("동기화 완료!")
    print(f"시트 URL: https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}")
    print("=" * 50)


if __name__ == "__main__":
    main()
