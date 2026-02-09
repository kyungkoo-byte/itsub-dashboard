"""
Google Sheets 데이터 로더
- 외부에서도 접근 가능한 대시보드용
- BigQuery 데이터를 Sheets에 캐싱해서 사용
"""
import gspread
from google.oauth2 import service_account
import pandas as pd
from typing import Optional
import os
import json

# Google Sheets 설정
SPREADSHEET_ID = "1XLeXYDZtt6h9_YBw808gZA33VbMKlr3i5TGWf1LR4OE"

def get_credentials():
    """서비스 계정 인증 (로컬 파일 또는 Streamlit secrets)"""
    # Streamlit Cloud 환경 (secrets 사용)
    try:
        import streamlit as st
        if hasattr(st, 'secrets') and 'gcp_service_account' in st.secrets:
            return service_account.Credentials.from_service_account_info(
                dict(st.secrets['gcp_service_account']),
                scopes=[
                    'https://www.googleapis.com/auth/spreadsheets',
                    'https://www.googleapis.com/auth/drive'
                ]
            )
    except:
        pass

    # 로컬 환경 (파일 사용)
    key_path = r"C:\Users\고위드\Downloads\gowid-prd-biquery-key.json"
    if os.path.exists(key_path):
        return service_account.Credentials.from_service_account_file(
            key_path,
            scopes=[
                'https://www.googleapis.com/auth/spreadsheets',
                'https://www.googleapis.com/auth/drive'
            ]
        )

    raise Exception("서비스 계정 인증 정보를 찾을 수 없습니다.")

# 시트 이름
SHEET_CUSTOMER_SUMMARY = "Dashboard_Summary"
SHEET_TOP_MODELS = "Dashboard_TopModels"
SHEET_MONTHLY_ORDERS = "Dashboard_MonthlyOrders"
SHEET_ORDER_DETAILS = "Dashboard_OrderDetails"


class ITsubSheetsLoader:
    def __init__(self):
        self.client = None
        self.spreadsheet = None

    def connect(self):
        """Google Sheets 연결"""
        try:
            credentials = get_credentials()
            self.client = gspread.authorize(credentials)
            self.spreadsheet = self.client.open_by_key(SPREADSHEET_ID)
            return True
        except Exception as e:
            print(f"Google Sheets 연결 실패: {e}")
            return False

    def _get_sheet_as_df(self, sheet_name: str) -> pd.DataFrame:
        """시트 데이터를 DataFrame으로 반환"""
        try:
            worksheet = self.spreadsheet.worksheet(sheet_name)
            data = worksheet.get_all_records()
            return pd.DataFrame(data)
        except gspread.exceptions.WorksheetNotFound:
            print(f"시트 '{sheet_name}'를 찾을 수 없습니다. 동기화가 필요합니다.")
            return pd.DataFrame()
        except Exception as e:
            print(f"시트 읽기 실패: {e}")
            return pd.DataFrame()

    def get_customer_summary(self) -> pd.DataFrame:
        """고객 요약 정보"""
        return self._get_sheet_as_df(SHEET_CUSTOMER_SUMMARY)

    def get_top_models(self) -> pd.DataFrame:
        """Top 모델"""
        return self._get_sheet_as_df(SHEET_TOP_MODELS)

    def get_monthly_orders(self, year_month: str) -> pd.DataFrame:
        """월별 주문 (필터링)"""
        df = self._get_sheet_as_df(SHEET_MONTHLY_ORDERS)
        if len(df) > 0 and 'year_month' in df.columns:
            return df[df['year_month'] == year_month]
        return df

    def get_order_details(self, year_month: Optional[str] = None) -> pd.DataFrame:
        """주문 상세"""
        df = self._get_sheet_as_df(SHEET_ORDER_DETAILS)
        if len(df) > 0 and year_month and 'year_month' in df.columns:
            return df[df['year_month'] == year_month]
        return df

    def get_return_history(self) -> pd.DataFrame:
        """반납 이력 (빈 DataFrame)"""
        return pd.DataFrame(columns=['corp_id', 'last_return_date'])
