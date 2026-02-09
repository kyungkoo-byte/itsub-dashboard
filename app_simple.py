"""
ITsub 고객 관리 대시보드 (테이블 형태)
"""
import streamlit as st
import pandas as pd
from datetime import datetime, timedelta

# 로컬 모듈 임포트
from config import DB_CONFIG, DASHBOARD_CONFIG, USE_SAMPLE_DATA
from data.db_loader import ITsubDBLoader
from data import sample_data
from utils.formatters import format_money, format_number, format_date

# Streamlit 페이지 설정
st.set_page_config(**DASHBOARD_CONFIG)

# 사이드바
st.sidebar.title("필터")

# 월 선택
current_month = datetime.now().strftime('%Y-%m')
selected_month = st.sidebar.selectbox(
    "조회 월",
    options=[
        (datetime.now() - timedelta(days=30*i)).strftime('%Y-%m')
        for i in range(12)
    ],
    index=0
)

# 샘플 데이터 모드 토글
use_sample = st.sidebar.checkbox("샘플 데이터 사용", value=USE_SAMPLE_DATA)

# 메인 타이틀
st.title("ITsub 고객 관리 대시보드")

# 데이터 로딩
@st.cache_data(ttl=300)
def load_data(use_sample_data=False):
    """데이터 로딩 (5분 캐시)"""
    if use_sample_data:
        st.info("샘플 데이터를 사용 중입니다.")
        return {
            'customer_summary': sample_data.get_sample_customer_summary(),
            'monthly_orders': sample_data.get_sample_monthly_orders(selected_month),
            'top_models': sample_data.get_sample_top_models(),
            'order_details': sample_data.get_sample_order_details(),
            'company_info': sample_data.get_sample_company_info(),
            'return_history': sample_data.get_sample_return_history()
        }
    else:
        # 실제 DB 연결
        loader = ITsubDBLoader(DB_CONFIG)
        if not loader.connect():
            st.error("DB 연결 실패. 샘플 데이터를 사용하려면 사이드바에서 '샘플 데이터 사용'을 체크하세요.")
            st.stop()

        data = {
            'customer_summary': loader.get_customer_summary(),
            'monthly_orders': loader.get_monthly_orders(selected_month),
            'top_models': loader.get_top_models(),
            'order_details': loader.get_order_details(year_month=selected_month),
            'return_history': loader.get_return_history()
        }
        loader.close()
        return data

# 데이터 로드
data = load_data(use_sample)

# ============================================================================
# 섹션 1: 전체 현황 요약
# ============================================================================
st.header("1. 전체 현황 요약")

summary = data['customer_summary'].iloc[0]
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("총 고객사", format_number(summary['total_customers']))
with col2:
    st.metric("총 계약 건수", format_number(summary['total_contracts']))
with col3:
    st.metric("활성 계약", format_number(summary['active_contracts']))
with col4:
    active_rate = (summary['active_contracts'] / summary['total_contracts'] * 100)
    st.metric("활성률", f"{active_rate:.1f}%")

st.divider()

# ============================================================================
# 섹션 2: Top 3 인기 모델 (전체 고객사 통합)
# ============================================================================
st.header("2. Top 3 인기 모델 (전체)")

top_models = data['top_models'].copy()
top_models['순위'] = range(1, len(top_models) + 1)
top_models['총 금액'] = top_models['total_amount'].apply(format_money)
top_models['대수'] = top_models['total_qty'].apply(lambda x: f"{int(x):,}대")

display_top_models = top_models[['순위', 'model_name', '대수', '총 금액']]
display_top_models.columns = ['순위', '모델명', '대수', '총 금액']

st.dataframe(display_top_models, use_container_width=True, hide_index=True)

st.divider()

# ============================================================================
# 섹션 3: 월별 신규 주문 상세
# ============================================================================
st.header(f"3. {selected_month} 신규 주문 상세")

monthly_orders = data['monthly_orders']
order_details = data['order_details']
company_info = data['company_info'] if use_sample else pd.DataFrame()
return_history = data['return_history']

if len(monthly_orders) == 0:
    st.warning(f"{selected_month}에 신규 주문이 없습니다.")
else:
    st.info(f"총 {len(monthly_orders)}개 고객사가 신규 주문")

    # 고객사별 주문 데이터 통합
    result_data = []

    for idx, order in monthly_orders.iterrows():
        corp_id = order['corp_id']
        corp_name = order['corp_name']

        # 주문 상세
        corp_orders = order_details[order_details['corp_id'] == corp_id]

        if len(corp_orders) > 0:
            # 주문 총액
            total_amount = corp_orders['total_amount'].sum()

            # 주문 모델 목록
            models_list = []
            for _, detail in corp_orders.iterrows():
                models_list.append(
                    f"{detail['model_name']} {detail['quantity']}대 ({detail['contract_type']})"
                )
            models_str = "\n".join(models_list)

            # Top 모델
            corp_top = corp_orders.groupby('model_name').agg({
                'quantity': 'sum',
                'total_amount': 'sum'
            }).reset_index().sort_values('total_amount', ascending=False).head(1)

            top_model = ""
            if len(corp_top) > 0:
                top_model = f"{corp_top.iloc[0]['model_name']} ({int(corp_top.iloc[0]['quantity'])}대)"

            # 회사 정보
            runway = ""
            debt_ratio = ""
            employees = ""
            founded = ""
            growth = ""

            if len(company_info) > 0:
                corp_info = company_info[company_info['corp_id'] == corp_id]
                if len(corp_info) > 0:
                    info = corp_info.iloc[0]
                    runway = f"{info['runway_months']}개월"
                    debt_ratio = f"{info['debt_ratio']:.1f}%"
                    employees = f"{info['employee_count']}명"
                    founded = format_date(info['founded_date'])
                    growth = f"{info['revenue_growth_rate']:.1f}%"

            # 반납 이력
            last_return = ""
            corp_return = return_history[return_history['corp_id'] == corp_id]
            if len(corp_return) > 0:
                last_return = format_date(corp_return.iloc[0]['last_return_date'])

            result_data.append({
                '회사명': corp_name,
                '주문일': format_date(order['created_at']),
                '계약타입': order.get('contract_type', ''),
                '이번달 주문 총액': format_money(total_amount),
                'Top 모델': top_model,
                '주문 상세': models_str,
                '런웨이': runway,
                '부채비율': debt_ratio,
                '직원수': employees,
                '설립일': founded,
                '매출성장률': growth,
                '최근 반납일': last_return if last_return else '-'
            })

    # 데이터프레임 생성 및 표시
    if result_data:
        result_df = pd.DataFrame(result_data)
        st.dataframe(result_df, use_container_width=True, hide_index=True, height=600)

st.divider()

# ============================================================================
# 섹션 4: 전체 주문 데이터 (Raw)
# ============================================================================
st.header("4. 전체 주문 데이터")

with st.expander("전체 주문 상세 보기"):
    if len(order_details) > 0:
        raw_data = order_details.copy()
        raw_data['총액'] = raw_data['total_amount'].apply(format_money)
        raw_data['단가'] = raw_data['unit_price'].apply(format_money)
        raw_data['수량'] = raw_data['quantity'].apply(lambda x: f"{int(x)}대")

        display_cols = ['corp_name', 'model_name', '수량', '단가', '총액', 'contract_type']
        col_names = ['회사명', '모델명', '수량', '단가', '총액', '계약타입']

        display_raw = raw_data[display_cols]
        display_raw.columns = col_names

        st.dataframe(display_raw, use_container_width=True, hide_index=True)
    else:
        st.info("주문 데이터가 없습니다.")

# 푸터
st.divider()
st.caption("ITsub Dashboard | Powered by Streamlit")
