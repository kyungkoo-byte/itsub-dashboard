"""
ITsub 고객 관리 대시보드
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta

# 로컬 모듈 임포트
from config import DB_CONFIG, DASHBOARD_CONFIG, USE_SAMPLE_DATA
from data.db_loader import ITsubDBLoader
from data import sample_data
from utils.formatters import (
    format_money, format_number, format_percentage,
    format_date, calculate_years_from_date
)

# Streamlit 페이지 설정
st.set_page_config(**DASHBOARD_CONFIG)

# 사이드바
st.sidebar.title("📊 필터")

# 월 선택
current_month = datetime.now().strftime('%Y-%m')
selected_month = st.sidebar.selectbox(
    "조회 월",
    options=[
        (datetime.now() - timedelta(days=30*i)).strftime('%Y-%m')
        for i in range(6)
    ],
    index=0
)

# 계약 타입 필터
contract_type_filter = st.sidebar.radio(
    "계약 타입",
    options=['전체', '반납형', '인수형']
)

# 샘플 데이터 모드 토글
use_sample = st.sidebar.checkbox("샘플 데이터 사용", value=USE_SAMPLE_DATA)

# 메인 타이틀
st.title("📊 ITsub 고객 관리 대시보드")

# 데이터 로딩
@st.cache_data(ttl=300)
def load_data(use_sample_data=False):
    """데이터 로딩 (5분 캐시)"""
    if use_sample_data:
        st.info("🔧 샘플 데이터를 사용 중입니다.")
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
            st.error("❌ DB 연결 실패. 샘플 데이터를 사용하려면 사이드바에서 '샘플 데이터 사용'을 체크하세요.")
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
# 섹션 1: 전체 고객사 현황
# ============================================================================
st.header("1️⃣ 전체 고객사 현황")

# 요약 카드
col1, col2, col3, col4 = st.columns(4)

summary = data['customer_summary'].iloc[0]

with col1:
    st.metric("총 고객사", format_number(summary['total_customers']))

with col2:
    st.metric("총 계약 건수", format_number(summary['total_contracts']))

with col3:
    st.metric("활성 계약", format_number(summary['active_contracts']))

with col4:
    active_rate = (summary['active_contracts'] / summary['total_contracts'] * 100)
    st.metric("활성률", format_percentage(active_rate))

st.divider()

# 전체 Top 3 모델 (모든 고객사 통합)
st.subheader("📈 전체 Top 3 인기 모델 (모든 고객사 통합)")
top_models = data['top_models']

col1, col2, col3 = st.columns(3)

with col1:
    if len(top_models) > 0:
        st.metric(
            f"🥇 {top_models.iloc[0]['model_name']}",
            f"{format_number(top_models.iloc[0]['total_qty'])}대",
            f"{format_money(top_models.iloc[0].get('total_amount', 0))}"
        )

with col2:
    if len(top_models) > 1:
        st.metric(
            f"🥈 {top_models.iloc[1]['model_name']}",
            f"{format_number(top_models.iloc[1]['total_qty'])}대",
            f"{format_money(top_models.iloc[1].get('total_amount', 0))}"
        )

with col3:
    if len(top_models) > 2:
        st.metric(
            f"🥉 {top_models.iloc[2]['model_name']}",
            f"{format_number(top_models.iloc[2]['total_qty'])}대",
            f"{format_money(top_models.iloc[2].get('total_amount', 0))}"
        )

st.divider()

# ============================================================================
# 섹션 2: 월별 신규 주문 현황 (핵심)
# ============================================================================
st.header(f"2️⃣ {selected_month} 신규 주문 현황")

monthly_orders = data['monthly_orders']

if len(monthly_orders) == 0:
    st.warning(f"⚠️ {selected_month}에 신규 주문이 없습니다.")
else:
    st.info(f"📦 총 {len(monthly_orders)}개 고객사가 신규 주문했습니다.")

    # 주문 상세 (샘플 데이터 사용 시)
    if use_sample:
        order_details = data['order_details']
        company_info = data['company_info']
        return_history = data['return_history']

        # 고객사별 확장 가능 섹션
        for idx, order in monthly_orders.iterrows():
            corp_id = order['corp_id']
            corp_name = order['corp_name']

            with st.expander(f"▶ {corp_name} ({order['employee_count']}명)"):
                # 주문 내용
                corp_orders = order_details[order_details['corp_id'] == corp_id]

                if len(corp_orders) > 0:
                    st.markdown("### 📦 이번 달 주문 내용")

                    total_order_amount = 0
                    for _, detail in corp_orders.iterrows():
                        contract_type_kr = "인수형" if detail['contract_type'] == '인수형' else "반납형"
                        st.markdown(
                            f"- **{detail['model_name']}** {detail['quantity']}대 "
                            f"({contract_type_kr}) - {format_money(detail['total_amount'])}"
                        )
                        total_order_amount += detail['total_amount']

                    st.markdown(f"**📊 이번 달 총 주문 금액: {format_money(total_order_amount)}**")
                    st.divider()

                    # 해당 고객사의 Top 3 모델 (전체 기간)
                    st.markdown("### 🏆 이 고객사 Top 3 구매 모델 (전체 기간)")
                    corp_top_models = order_details[order_details['corp_id'] == corp_id].copy()
                    if len(corp_top_models) > 0:
                        # 모델별 합산
                        corp_top_summary = corp_top_models.groupby('model_name').agg({
                            'quantity': 'sum',
                            'total_amount': 'sum'
                        }).reset_index().sort_values('total_amount', ascending=False).head(3)

                        for rank, (_, model_row) in enumerate(corp_top_summary.iterrows(), 1):
                            medal = "🥇" if rank == 1 else "🥈" if rank == 2 else "🥉"
                            st.markdown(
                                f"{medal} **{model_row['model_name']}** - "
                                f"{int(model_row['quantity'])}대, {format_money(model_row['total_amount'])}"
                            )

                    st.divider()

                # 회사 정보
                corp_info = company_info[company_info['corp_id'] == corp_id]

                if len(corp_info) > 0:
                    info = corp_info.iloc[0]
                    st.markdown("### 🏢 회사 정보")

                    info_col1, info_col2 = st.columns(2)

                    with info_col1:
                        st.markdown(f"- **런웨이**: {info['runway_months']}개월")
                        st.markdown(f"- **부채비율**: {format_percentage(info['debt_ratio'])}")
                        st.markdown(f"- **직원수**: {info['employee_count']}명")

                    with info_col2:
                        years = calculate_years_from_date(info['founded_date'])
                        st.markdown(f"- **설립일**: {format_date(info['founded_date'])} (업력 {years}년)")
                        st.markdown(f"- **매출 성장률**: {format_percentage(info['revenue_growth_rate'])} (YoY)")

                # 반납 이력
                corp_return = return_history[return_history['corp_id'] == corp_id]

                if len(corp_return) > 0:
                    last_return = corp_return.iloc[0]['last_return_date']
                    st.markdown(f"### 📅 마지막 반납일: {format_date(last_return)}")
                else:
                    st.markdown("### 📅 마지막 반납일: - (반납 이력 없음)")

    else:
        # 실제 DB 데이터 사용 시
        st.dataframe(
            monthly_orders[['corp_name', 'created_at', 'contract_type', 'subscription_status']],
            use_container_width=True
        )

st.divider()

# ============================================================================
# 섹션 3: 점유율 분석 (옵션)
# ============================================================================
st.header("3️⃣ 점유율 분석 (개발 예정)")

st.info("🚧 고객사별 IT 장비 점유율 분석 기능을 개발 중입니다.")

st.markdown("""
**예정 기능**:
- 직원수 대비 우리 회사 제공 장비 비율
- 추정 확장 가능 대수
- 점유율 순위
""")

st.divider()

# ============================================================================
# 섹션 4: 구매 패턴 분석 (옵션)
# ============================================================================
st.header("4️⃣ 구매 패턴 분석 (개발 예정)")

st.info("🚧 고객사별 구매 주기 및 패턴 분석 기능을 개발 중입니다.")

st.markdown("""
**예정 기능**:
- 고객사별 구매 이력 타임라인
- 평균 구매 주기 계산
- 다음 예상 구매 시점 예측
""")

# 푸터
st.divider()
st.caption("© 2026 ITsub Dashboard | Powered by Streamlit")
