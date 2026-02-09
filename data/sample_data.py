"""
샘플 데이터 생성 (DB 연결 실패 시 사용)
"""
import pandas as pd
from datetime import datetime, timedelta
import random

def get_sample_customer_summary():
    """샘플 고객사 요약"""
    return pd.DataFrame([{
        'total_customers': 205,
        'total_contracts': 230,
        'active_contracts': 195
    }])

def get_sample_monthly_orders(year_month='2026-01'):
    """샘플 월별 주문 데이터"""
    companies = [
        {'corp_id': 'C001', 'corp_name': '소다크루', 'employees': 18},
        {'corp_id': 'C002', 'corp_name': '김캐디', 'employees': 38},
        {'corp_id': 'C003', 'corp_name': '코나투스', 'employees': 22},
        {'corp_id': 'C004', 'corp_name': '로드맨', 'employees': 21},
        {'corp_id': 'C005', 'corp_name': '네이션에이', 'employees': 21},
        {'corp_id': 'C006', 'corp_name': '로켓툴즈', 'employees': 6},
        {'corp_id': 'C007', 'corp_name': '위버딩', 'employees': 23},
        {'corp_id': 'C008', 'corp_name': '618 크리에이티브', 'employees': 15},
    ]

    orders = []
    for i, company in enumerate(companies):
        orders.append({
            'corp_id': company['corp_id'],
            'corp_name': company['corp_name'],
            'business_registration_number': f'123-456-{i:04d}',
            'created_at': datetime.strptime(f'{year_month}-{random.randint(1, 28):02d}', '%Y-%m-%d'),
            'subscription_status': 'active',
            'contract_type': random.choice(['반납형', '인수형']),
            'employee_count': company['employees']
        })

    return pd.DataFrame(orders)

def get_sample_top_models():
    """샘플 Top 모델 (전체 고객사 통합)"""
    return pd.DataFrame([
        {'model_name': 'MacBook Pro 14" M3', 'total_qty': 85, 'total_amount': 127500000},
        {'model_name': 'LG 27인치 모니터', 'total_qty': 120, 'total_amount': 36000000},
        {'model_name': 'Dell XPS 13', 'total_qty': 62, 'total_amount': 31000000}
    ])

def get_sample_order_details():
    """샘플 주문 상세 (고객사별 여러 모델 주문 가능)"""
    # 고객사별로 1-3개 모델 주문
    details = [
        # C001: 소다크루 - MacBook 위주
        {'corp_id': 'C001', 'model_name': 'MacBook Pro 14" M3', 'quantity': 3, 'unit_price': 1500000, 'contract_type': '반납형'},
        {'corp_id': 'C001', 'model_name': 'LG 27인치 모니터', 'quantity': 5, 'unit_price': 300000, 'contract_type': '반납형'},

        # C002: 김캐디 - 인수형 위주
        {'corp_id': 'C002', 'model_name': 'MacBook Air M2', 'quantity': 5, 'unit_price': 1300000, 'contract_type': '인수형'},
        {'corp_id': 'C002', 'model_name': 'Samsung 24인치 모니터', 'quantity': 5, 'unit_price': 250000, 'contract_type': '인수형'},

        # C003: 코나투스 - MacBook Pro만
        {'corp_id': 'C003', 'model_name': 'MacBook Pro 14" M3', 'quantity': 4, 'unit_price': 1500000, 'contract_type': '반납형'},

        # C004: 로드맨 - MacBook Air
        {'corp_id': 'C004', 'model_name': 'MacBook Air M2', 'quantity': 3, 'unit_price': 1300000, 'contract_type': '반납형'},
        {'corp_id': 'C004', 'model_name': 'LG 27인치 모니터', 'quantity': 3, 'unit_price': 300000, 'contract_type': '반납형'},

        # C005: 네이션에이 - Dell + 모니터
        {'corp_id': 'C005', 'model_name': 'Dell XPS 13', 'quantity': 2, 'unit_price': 500000, 'contract_type': '반납형'},
        {'corp_id': 'C005', 'model_name': 'Samsung 24인치 모니터', 'quantity': 4, 'unit_price': 250000, 'contract_type': '반납형'},

        # C006: 로켓툴즈 - 소량 MacBook
        {'corp_id': 'C006', 'model_name': 'MacBook Air M2', 'quantity': 1, 'unit_price': 1300000, 'contract_type': '반납형'},

        # C007: 위버딩 - 혼합
        {'corp_id': 'C007', 'model_name': 'MacBook Pro 14" M3', 'quantity': 2, 'unit_price': 1500000, 'contract_type': '반납형'},
        {'corp_id': 'C007', 'model_name': 'Dell XPS 13', 'quantity': 1, 'unit_price': 500000, 'contract_type': '인수형'},

        # C008: 618 크리에이티브 - MacBook + 모니터
        {'corp_id': 'C008', 'model_name': 'MacBook Pro 14" M3', 'quantity': 2, 'unit_price': 1500000, 'contract_type': '반납형'},
        {'corp_id': 'C008', 'model_name': 'LG 27인치 모니터', 'quantity': 2, 'unit_price': 300000, 'contract_type': '반납형'},
    ]

    for detail in details:
        detail['total_amount'] = detail['unit_price'] * detail['quantity']

    return pd.DataFrame(details)

def get_sample_company_info():
    """샘플 회사 정보 (BigQuery 대신)"""
    companies_info = [
        {'corp_id': 'C001', 'runway_months': 20, 'debt_ratio': 45.2, 'employee_count': 18,
         'founded_date': '2019-03-15', 'revenue_growth_rate': 35.2},
        {'corp_id': 'C002', 'runway_months': 20, 'debt_ratio': 32.1, 'employee_count': 38,
         'founded_date': '2018-06-01', 'revenue_growth_rate': 18.7},
        {'corp_id': 'C003', 'runway_months': 20, 'debt_ratio': 52.3, 'employee_count': 22,
         'founded_date': '2020-01-20', 'revenue_growth_rate': 42.5},
        {'corp_id': 'C004', 'runway_months': 20, 'debt_ratio': 38.9, 'employee_count': 21,
         'founded_date': '2019-11-10', 'revenue_growth_rate': 28.3},
        {'corp_id': 'C005', 'runway_months': 8, 'debt_ratio': 67.8, 'employee_count': 21,
         'founded_date': '2021-05-01', 'revenue_growth_rate': 55.1},
        {'corp_id': 'C006', 'runway_months': 3, 'debt_ratio': 78.2, 'employee_count': 6,
         'founded_date': '2022-09-15', 'revenue_growth_rate': 120.5},
        {'corp_id': 'C007', 'runway_months': 1, 'debt_ratio': 89.3, 'employee_count': 23,
         'founded_date': '2023-02-01', 'revenue_growth_rate': 200.3},
        {'corp_id': 'C008', 'runway_months': 15, 'debt_ratio': 41.5, 'employee_count': 15,
         'founded_date': '2020-07-20', 'revenue_growth_rate': 31.2},
    ]

    return pd.DataFrame(companies_info)

def get_sample_return_history():
    """샘플 반납 이력"""
    return pd.DataFrame([
        {'corp_id': 'C001', 'last_return_date': '2025-11-20'},
        {'corp_id': 'C003', 'last_return_date': '2025-12-05'},
        {'corp_id': 'C005', 'last_return_date': '2025-10-15'},
    ])
