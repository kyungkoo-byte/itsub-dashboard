"""
IT 장비 핵심 인사이트 대시보드
- Hot Lead 소구 전략 수립을 위한 핵심 지표
- 수익성, 타겟, 트렌드 분석
"""
import streamlit as st
import pandas as pd
from datetime import datetime, timedelta

# 페이지 설정
st.set_page_config(
    page_title="IT장비 인사이트",
    page_icon="📊",
    layout="wide"
)

st.title("📊 IT장비 핵심 인사이트 대시보드")
st.caption("Hot Lead 소구 전략 수립을 위한 데이터 기반 분석")

# =============================================================================
# 사이드바: 필터
# =============================================================================
st.sidebar.title("필터")

# 기간 선택
period = st.sidebar.selectbox(
    "분석 기간",
    ["최근 1개월", "최근 3개월", "최근 6개월", "최근 12개월"],
    index=1
)

# 기업 규모 필터
size_filter = st.sidebar.multiselect(
    "기업 규모",
    ["5인 미만", "5-20인", "21-50인", "51-100인", "101인 이상"],
    default=["5-20인", "21-50인"]
)

st.sidebar.divider()
st.sidebar.info("💡 데이터 소스: BigQuery ods_stream_officesuite")

# =============================================================================
# 탭 구성
# =============================================================================
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📈 핵심 KPI",
    "💰 수익성 분석",
    "🎯 타겟 분석",
    "📊 트렌드",
    "⚠️ 리스크"
])

# =============================================================================
# Tab 1: 핵심 KPI
# =============================================================================
with tab1:
    st.header("핵심 KPI")

    # KPI 카드
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            label="월간 신규 계약",
            value="47건",
            delta="+12% vs 전월"
        )

    with col2:
        st.metric(
            label="월간 MRR",
            value="₩58.2M",
            delta="+8.5% vs 전월"
        )

    with col3:
        st.metric(
            label="활성 계약",
            value="312건",
            delta="+15건"
        )

    with col4:
        st.metric(
            label="평균 LTV",
            value="₩343K",
            delta="+5%"
        )

    st.divider()

    # 계약 유형 분포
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
        **💡 인사이트**
        - 반납형이 주류 (70%+)
        - 무상 비율 관리 필요 (23.5%)
        - 인수형 확대 기회 (GP 마진 더 높음)
        """)

# =============================================================================
# Tab 2: 수익성 분석
# =============================================================================
with tab2:
    st.header("수익성 분석")

    # 브랜드별 수익성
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

    # GP 계산 구조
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

# =============================================================================
# Tab 3: 타겟 분석
# =============================================================================
with tab3:
    st.header("타겟 분석")

    # Tier 현황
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
            '🔥 즉시 아웃리치',
            '⭐ TCO 절감 강조',
            '✅ 유연한 계약',
            '⚠️ 영업 비권장'
        ]
    })

    st.dataframe(tier_data, use_container_width=True, hide_index=True)

    st.divider()

    # 기존 고객 프로파일
    st.subheader("기존 고객 프로파일")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("5-50인 비율", "74.8%", "스윗스팟")

    with col2:
        st.metric("적자 기업 비율", "74.2%", "핵심 타겟")

    with col3:
        st.metric("5-50인 + 적자", "57.2%", "집중 세그먼트")

    st.divider()

    # 가치제안 검증 현황
    st.subheader("가치제안 검증 현황")

    value_prop_data = pd.DataFrame({
        '가치제안': [
            '현금 보존 → 마케팅 투자',
            '리스크 인수 차별화',
            '세일즈앤리스백',
            '수리비 무상',
            '당일 대체 장비',
            '운영 편의성'
        ],
        '상태': ['❌ 약함', '❌ 기각', '❌ 소규모 무효', '❓ 미검증', '❓ 미검증', '❓ 미검증'],
        '사유': [
            '금액 작고 렌탈 프리미엄으로 상쇄',
            '페이시도 적자 82% 보유',
            '5-50인은 장비 수량 적어 임팩트 없음',
            '정량화 필요',
            '정량화 필요',
            '고객 인터뷰 필요'
        ]
    })

    st.dataframe(value_prop_data, use_container_width=True, hide_index=True)

# =============================================================================
# Tab 4: 트렌드
# =============================================================================
with tab4:
    st.header("트렌드 분석")

    # 월별 계약 추이
    st.subheader("월별 계약 추이")

    trend_data = pd.DataFrame({
        '월': ['2025-09', '2025-10', '2025-11', '2025-12', '2026-01', '2026-02'],
        '신규 계약': [32, 38, 41, 45, 47, 52],
        '해지': [8, 12, 9, 11, 10, 8],
        '순증': [24, 26, 32, 34, 37, 44]
    })

    st.line_chart(trend_data.set_index('월')[['신규 계약', '해지', '순증']])

    st.divider()

    # 브랜드별 점유율 변화
    st.subheader("브랜드별 점유율")

    brand_share = pd.DataFrame({
        '브랜드': ['Apple', 'LG', '삼성', 'MSI', '기타'],
        '점유율': [33.8, 39.4, 14.0, 12.3, 0.5]
    })

    st.bar_chart(brand_share.set_index('브랜드'))

    st.markdown("""
    **💡 인사이트**
    - LG가 점유율 1위 (39.4%) - 단, 기본형 GP 낮음 주의
    - Apple 안정적 2위 (33.8%) - GP 마진 최고
    - 삼성/MSI 성장 중
    """)

# =============================================================================
# Tab 5: 리스크
# =============================================================================
with tab5:
    st.header("리스크 모니터링")

    # 연체 현황
    st.subheader("연체 현황")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("연체 계약", "12건", delta="-3건", delta_color="inverse")

    with col2:
        st.metric("연체 금액", "₩8.2M", delta="-₩1.5M", delta_color="inverse")

    with col3:
        st.metric("연체율", "3.8%", delta="-0.5%", delta_color="inverse")

    st.divider()

    # 반납 예정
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

    # 해지 위험
    st.subheader("해지 위험 고객")

    churn_risk = pd.DataFrame({
        '회사명': ['위험회사A', '위험회사B'],
        '위험 신호': ['2개월 연속 연체', '연락 두절'],
        '계약 금액': ['₩2.5M/월', '₩1.8M/월'],
        '권장 조치': ['긴급 연락', '방문 상담']
    })

    st.dataframe(churn_risk, use_container_width=True, hide_index=True)

# =============================================================================
# Footer
# =============================================================================
st.divider()
st.caption(f"마지막 업데이트: {datetime.now().strftime('%Y-%m-%d %H:%M')} | ITsub Insights Dashboard")
