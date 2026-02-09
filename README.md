# ITsub 고객 관리 대시보드

IT 장비 렌탈/구매 고객사의 계약 현황 및 신규 주문을 모니터링하는 Streamlit 대시보드입니다.

## 📊 주요 기능

### 1단계 (구현 완료)
- [x] 전체 고객사 현황 요약
- [x] Top 3 인기 모델
- [x] 월별 신규 주문 고객사 리스트
- [x] 고객사별 주문 상세 (샘플 데이터)
- [x] 회사 정보 (런웨이, 부채비율, 직원수, 매출 성장률)
- [x] 반납 이력

### 2단계 (개발 예정)
- [ ] 실제 DB 연동 (테이블 스키마 확인 후)
- [ ] BigQuery 회사 정보 연동
- [ ] 점유율 분석
- [ ] 구매 패턴 분석

## 🚀 빠른 시작

### 1. 라이브러리 설치

```bash
cd itsub_dashboard
pip install streamlit pandas pymysql plotly google-cloud-bigquery
```

### 2. 샘플 데이터로 실행

```bash
streamlit run app.py
```

브라우저가 자동으로 열리고 대시보드가 표시됩니다.

사이드바에서 **"샘플 데이터 사용"** 체크박스를 활성화하세요.

### 3. 실제 DB 연결 (네트워크 연결 필요)

`config.py`에서 DB 연결 정보를 확인하고, 사이드바에서 **"샘플 데이터 사용"**을 해제하세요.

## 📁 파일 구조

```
itsub_dashboard/
├── app.py                    # Streamlit 메인 앱
├── config.py                 # DB 연결 설정
├── data/
│   ├── db_loader.py          # MySQL 데이터 로더
│   └── sample_data.py        # 샘플 데이터 생성
├── utils/
│   └── formatters.py         # 금액/날짜 포맷팅
└── README.md                 # 이 파일
```

## ⚙️ 설정

### DB 연결 정보 (config.py)

```python
DB_CONFIG = {
    'host': '34.64.61.244',
    'port': 3306,
    'user': 'admin',
    'password': 'officesuite1!',
    'database': 'officesuite',
    'charset': 'utf8mb4'
}
```

### 샘플 데이터 모드

`config.py`에서 `USE_SAMPLE_DATA = True`로 설정하거나,
대시보드 사이드바에서 체크박스로 토글할 수 있습니다.

## 📝 다음 단계

### 필수 확인 사항 ⚠️

DB 연결이 가능해지면 다음 사항을 확인하세요:

1. **it_contract 테이블**:
   - [ ] 반납형/인수형 구분 컬럼명 확인
   - [ ] 계약 상태 컬럼명 확인
   - [ ] 금액 컬럼명 확인

2. **주문 상세 테이블**:
   - [ ] 테이블명 확인 (it_order? it_contract_item?)
   - [ ] 모델명, 수량, 금액 컬럼명 확인
   - [ ] 옵션 저장 방식 확인

3. **반납 이력**:
   - [ ] 반납 테이블명 확인 (it_return_history?)
   - [ ] 반납일 컬럼명 확인

### 개발 우선순위

1. **Phase 1**: DB 테이블 스키마 확인 및 `db_loader.py` 수정
2. **Phase 2**: BigQuery 연동 추가
3. **Phase 3**: 점유율 분석 기능 구현
4. **Phase 4**: 구매 패턴 분석 기능 구현
5. **Phase 5**: Streamlit Cloud 배포

## 🐛 문제 해결

### DB 연결 실패

- VPN 연결 확인
- IP 화이트리스트 등록 확인
- 샘플 데이터 모드로 전환

### 한글 깨짐

- 코드에서 UTF-8 인코딩 설정됨
- 터미널/환경 설정 확인

## 📞 문의

고위드 개발팀

---

**마지막 업데이트**: 2026-01-31
