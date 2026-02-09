"""
ITsub 고객 관리 대시보드 (테이블 형태)
"""
import streamlit as st
import pandas as pd
from datetime import datetime, timedelta

# 로컬 모듈 임포트
from config import DASHBOARD_CONFIG, USE_SAMPLE_DATA
from data.sheets_loader import ITsubSheetsLoader
from data import sample_data
from utils.formatters import format_money, format_number, format_date

# Streamlit 페이지 설정
st.set_page_config(**DASHBOARD_CONFIG)

# =============================================================================
# 사이드바: 네비게이션 + 필터
# =============================================================================
st.sidebar.title("ITsub Dashboard")

# 페이지 선택 (네비게이션)
page = st.sidebar.radio(
    "메뉴",
    ["고객 관리", "IT장비 인사이트"],
    index=0
)

st.sidebar.divider()

# 공통 필터: 월 선택
st.sidebar.subheader("필터")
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

# =============================================================================
# 데이터 로딩 함수
# =============================================================================
@st.cache_data(ttl=300)
def load_data(use_sample_data=False, month=None):
    """데이터 로딩 (5분 캐시) - Google Sheets에서 읽기"""
    if use_sample_data:
        return {
            'customer_summary': sample_data.get_sample_customer_summary(),
            'monthly_orders': sample_data.get_sample_monthly_orders(month),
            'top_models': sample_data.get_sample_top_models(),
            'order_details': sample_data.get_sample_order_details(),
            'company_info': sample_data.get_sample_company_info(),
            'return_history': sample_data.get_sample_return_history()
        }
    else:
        # Google Sheets에서 읽기
        loader = ITsubSheetsLoader()
        if not loader.connect():
            st.error("Google Sheets 연결 실패. 샘플 데이터를 사용하려면 사이드바에서 '샘플 데이터 사용'을 체크하세요.")
            st.stop()

        data = {
            'customer_summary': loader.get_customer_summary(),
            'monthly_orders': loader.get_monthly_orders(month),
            'top_models': loader.get_top_models(),
            'order_details': loader.get_order_details(year_month=month),
            'return_history': loader.get_return_history()
        }
        return data


# =============================================================================
# 페이지 1: 고객 관리
# =============================================================================
def page_customer_management():
    st.title("ITsub 고객 관리 대시보드")

    # 데이터 로드
    data = load_data(use_sample, selected_month)

    # 섹션 1: 전체 현황 요약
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

    # 섹션 2: Top 3 인기 모델
    st.header("2. Top 3 인기 모델 (전체)")

    top_models = data['top_models'].copy()
    top_models['순위'] = range(1, len(top_models) + 1)
    top_models['총 금액'] = top_models['total_amount'].apply(format_money)
    top_models['대수'] = top_models['total_qty'].apply(lambda x: f"{int(x):,}대")

    display_top_models = top_models[['순위', 'model_name', '대수', '총 금액']]
    display_top_models.columns = ['순위', '모델명', '대수', '총 금액']

    st.dataframe(display_top_models, use_container_width=True, hide_index=True)

    st.divider()

    # 섹션 3: 월별 신규 주문 상세
    st.header(f"3. {selected_month} 신규 주문 상세")

    monthly_orders = data['monthly_orders']
    order_details = data['order_details']
    company_info = data.get('company_info', pd.DataFrame())
    return_history = data['return_history']

    if len(monthly_orders) == 0:
        st.warning(f"{selected_month}에 신규 주문이 없습니다.")
    else:
        st.info(f"총 {len(monthly_orders)}개 고객사가 신규 주문")

        result_data = []

        for idx, order in monthly_orders.iterrows():
            corp_id = order['corp_id']
            corp_name = order['corp_name']

            corp_orders = order_details[order_details['corp_id'] == corp_id]

            if len(corp_orders) > 0:
                total_amount = corp_orders['total_amount'].sum()

                models_list = []
                for _, detail in corp_orders.iterrows():
                    models_list.append(
                        f"{detail['model_name']} {detail['quantity']}대 ({detail['contract_type']})"
                    )
                models_str = "\n".join(models_list)

                corp_top = corp_orders.groupby('model_name').agg({
                    'quantity': 'sum',
                    'total_amount': 'sum'
                }).reset_index().sort_values('total_amount', ascending=False).head(1)

                top_model = ""
                if len(corp_top) > 0:
                    top_model = f"{corp_top.iloc[0]['model_name']} ({int(corp_top.iloc[0]['quantity'])}대)"

                runway, debt_ratio, employees, founded, growth = "", "", "", "", ""

                if len(company_info) > 0:
                    corp_info = company_info[company_info['corp_id'] == corp_id]
                    if len(corp_info) > 0:
                        info = corp_info.iloc[0]
                        runway = f"{info['runway_months']}개월"
                        debt_ratio = f"{info['debt_ratio']:.1f}%"
                        employees = f"{info['employee_count']}명"
                        founded = format_date(info['founded_date'])
                        growth = f"{info['revenue_growth_rate']:.1f}%"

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

        if result_data:
            result_df = pd.DataFrame(result_data)
            st.dataframe(result_df, use_container_width=True, hide_index=True, height=600)

    st.divider()

    # 섹션 4: 전체 주문 데이터 (Raw)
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


# =============================================================================
# 페이지 2: IT장비 인사이트
# =============================================================================
def page_it_insights():
    st.title("IT장비 핵심 인사이트 대시보드")
    st.caption("Hot Lead 소구 전략 수립을 위한 데이터 기반 분석")

    # 탭 구성
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "핵심 KPI",
        "수익성 분석",
        "타겟 분석",
        "트렌드",
        "리스크"
    ])

    # Tab 1: 핵심 KPI
    with tab1:
        st.header("핵심 KPI")

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric(label="월간 신규 계약", value="47건", delta="+12% vs 전월")
        with col2:
            st.metric(label="월간 MRR", value="₩58.2M", delta="+8.5% vs 전월")
        with col3:
            st.metric(label="활성 계약", value="312건", delta="+15건")
        with col4:
            st.metric(label="평균 LTV", value="₩343K", delta="+5%")

        st.divider()

        st.subheader("계약 유형 분포")
        col1, col2 = st.columns(2)

        with col1:
            st.markdown("""
            | 유형 | 비율 | 특징 |
            |------|------|------|
            | **반납형** | 70.3% | 24개월, 폰고쉐어 35% |
            | **무상(FREE)** | 23.5% | 프로모션/제휴 |
            | **인수형** | 6.2% | 12개월, 폰고쉐어 20% |
            """)

        with col2:
            st.markdown("""
            **인사이트**
            - 반납형이 주류 (70%+)
            - 무상 비율 관리 필요 (23.5%)
            - 인수형 확대 기회 (GP 마진 더 높음)
            """)

    # Tab 2: 수익성 분석
    with tab2:
        st.header("수익성 분석")

        st.subheader("브랜드별 GP 마진")

        brand_data = pd.DataFrame({
            '브랜드': ['Apple', 'LG 프로', 'LG 기본', '삼성', 'MSI'],
            '출고량': [440, 95, 404, 180, 159],
            '평균 GP 마진': ['14.5%', '17.6%', '6.7%', '12.3%', '10.8%'],
            '평균 LTV': ['₩343K', '₩180K', '₩95K', '₩156K', '₩128K'],
            '주의사항': [
                '72.5% 이전 세대 재순환',
                '수익성 우수',
                '⚠️ GP 낮음, 개선 필요',
                '안정적',
                '게이밍 니즈'
            ]
        })

        st.dataframe(brand_data, use_container_width=True, hide_index=True)

        st.divider()

        st.subheader("GP 계산 구조")

        col1, col2 = st.columns(2)

        with col1:
            st.markdown("""
            **반납형 (24개월)**
            ```
            구독료: 100,000원
            - 감가상각비: -50,000원
            - 카드수수료: -2,860원 (2.86%)
            = 정산마진: 47,140원
            - 폰고쉐어: -16,499원 (35%)
            - 충당금: -1,500원 (1.5%)
            - 자본비용: -8,000원
            = 월 GP: 21,141원
            = LTV: 507,384원
            ```
            """)

        with col2:
            st.markdown("""
            **인수형 (12개월)**
            ```
            구독료: 150,000원
            - 감가상각비: -125,000원
            - 카드수수료: -4,290원 (2.86%)
            = 정산마진: 20,710원
            - 폰고쉐어: -4,142원 (20%)
            - 충당금: -1,050원 (0.7%)
            - 자본비용: -5,000원
            = 월 GP: 10,518원
            = LTV: 126,216원
            ```
            """)

    # Tab 3: 타겟 분석
    with tab3:
        st.header("타겟 분석")

        st.subheader("Tier별 현황")

        tier_data = pd.DataFrame({
            'Tier': ['Tier 1 (Hot)', 'Tier 2 (Warm)', 'Tier 3 (Potential)', 'Tier 4 (Review)'],
            '기준': [
                '5-50인 + 적자 + IT렌탈 이력',
                '5-50인 + 흑자',
                '영업이익률 -100%~0%',
                '영업이익률 < -100%'
            ],
            '타겟 수': [423, 436, 294, 515],
            '예상 전환율': ['80%+', '60-70%', '40-50%', '20-30%'],
            '영업 전략': [
                '즉시 아웃리치',
                'TCO 절감 강조',
                '유연한 계약',
                '영업 비권장'
            ]
        })

        st.dataframe(tier_data, use_container_width=True, hide_index=True)

        st.divider()

        st.subheader("기존 고객 프로파일")

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric("5-50인 비율", "74.8%", "스윗스팟")
        with col2:
            st.metric("적자 기업 비율", "74.2%", "핵심 타겟")
        with col3:
            st.metric("5-50인 + 적자", "57.2%", "집중 세그먼트")

    # Tab 4: 트렌드
    with tab4:
        st.header("트렌드 분석")

        st.subheader("월별 계약 추이")

        trend_data = pd.DataFrame({
            '월': ['2025-09', '2025-10', '2025-11', '2025-12', '2026-01', '2026-02'],
            '신규 계약': [32, 38, 41, 45, 47, 52],
            '해지': [8, 12, 9, 11, 10, 8],
            '순증': [24, 26, 32, 34, 37, 44]
        })

        st.line_chart(trend_data.set_index('월')[['신규 계약', '해지', '순증']])

        st.divider()

        st.subheader("브랜드별 점유율")

        brand_share = pd.DataFrame({
            '브랜드': ['Apple', 'LG', '삼성', 'MSI', '기타'],
            '점유율': [33.8, 39.4, 14.0, 12.3, 0.5]
        })

        st.bar_chart(brand_share.set_index('브랜드'))

        st.markdown("""
        **인사이트**
        - LG가 점유율 1위 (39.4%) - 단, 기본형 GP 낮음 주의
        - Apple 안정적 2위 (33.8%) - GP 마진 최고
        - 삼성/MSI 성장 중
        """)

    # Tab 5: 리스크
    with tab5:
        st.header("리스크 모니터링")

        st.subheader("연체 현황")

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric("연체 계약", "12건", delta="-3건", delta_color="inverse")
        with col2:
            st.metric("연체 금액", "₩8.2M", delta="-₩1.5M", delta_color="inverse")
        with col3:
            st.metric("연체율", "3.8%", delta="-0.5%", delta_color="inverse")

        st.divider()

        st.subheader("30일 내 반납 예정")

        return_data = pd.DataFrame({
            '회사명': ['ABC Corp', 'XYZ Inc', '테스트 주식회사'],
            '장비': ['MacBook Pro 14"', '그램 16"', 'Galaxy Book'],
            '수량': [5, 3, 2],
            '반납일': ['2026-02-15', '2026-02-22', '2026-03-01'],
            '재계약 가능성': ['높음', '보통', '낮음']
        })

        st.dataframe(return_data, use_container_width=True, hide_index=True)

        st.divider()

        st.subheader("해지 위험 고객")

        churn_risk = pd.DataFrame({
            '회사명': ['위험회사A', '위험회사B'],
            '위험 신호': ['2개월 연속 연체', '연락 두절'],
            '계약 금액': ['₩2.5M/월', '₩1.8M/월'],
            '권장 조치': ['긴급 연락', '방문 상담']
        })

        st.dataframe(churn_risk, use_container_width=True, hide_index=True)


# =============================================================================
# 메인: 페이지 라우팅
# =============================================================================
if page == "고객 관리":
    page_customer_management()
elif page == "IT장비 인사이트":
    page_it_insights()

# 푸터
st.divider()
st.caption(f"ITsub Dashboard | {datetime.now().strftime('%Y-%m-%d %H:%M')}")
