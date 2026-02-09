"""
데이터 포맷팅 유틸리티
"""
from datetime import datetime

def format_money(amount):
    """금액을 읽기 쉽게 포맷 (원 단위)"""
    if amount is None:
        return "0원"
    if amount >= 100000000:
        return f"{amount / 100000000:.1f}억원"
    elif amount >= 10000:
        return f"{int(amount / 10000):,}만원"
    else:
        return f"{int(amount):,}원"

def format_number(num):
    """숫자를 읽기 쉽게 포맷"""
    if num is None:
        return "0"
    return f"{int(num):,}"

def format_percentage(value):
    """백분율 포맷"""
    if value is None:
        return "0%"
    return f"{value:.1f}%"

def format_date(date_value):
    """날짜 포맷"""
    if date_value is None:
        return "-"
    if isinstance(date_value, str):
        try:
            date_value = datetime.strptime(date_value, '%Y-%m-%d')
        except:
            return date_value
    return date_value.strftime('%Y-%m-%d')

def format_year_month(date_value):
    """년-월 포맷"""
    if date_value is None:
        return "-"
    if isinstance(date_value, str):
        try:
            date_value = datetime.strptime(date_value, '%Y-%m-%d')
        except:
            return date_value
    return date_value.strftime('%Y-%m')

def calculate_years_from_date(founded_date):
    """설립일로부터 업력 계산"""
    if founded_date is None:
        return None
    if isinstance(founded_date, str):
        try:
            founded_date = datetime.strptime(founded_date, '%Y-%m-%d')
        except:
            return None
    years = (datetime.now() - founded_date).days / 365.25
    return round(years, 1)
