# 🔍 소셜 데이터 마이닝 파이프라인

> Grok API(동적 쿼리 확장) + Gemini API(텍스트 분석) + 네이버/YouTube 크롤러로 구동되는
> **자동화 소셜 데이터 마이닝 → 인터랙티브 대시보드 → GitHub Pages 자동 배포** 워크플로우

---

## 📺 결과물 예시

| 키워드 | 대시보드 링크 |
|--------|--------------|
| BTS | https://jammanbogem-hsy.github.io/bts-v2 |
| 두쫀쿠 | https://jammanbogem-hsy.github.io/dujjonku |
| 달리기 러닝 (v2) | https://jammanbogem-hsy.github.io/running-v2 |
| 러닝 자세 | https://jammanbogem-hsy.github.io/running-posture |

---

## 🏗️ 아키텍처

```
사용자 입력 (키워드 + 날짜)
        │
        ▼
┌─────────────────────────────────┐
│  Phase 1: Dynamic Query Expansion│  ← Grok API (grok-3-mini)
│  "bts" → 6개 연관 검색어 확장   │
└─────────────┬───────────────────┘
              │
              ▼
┌─────────────────────────────────┐
│  Phase 2: Multi-Channel Crawler │
│  • 네이버 뉴스 API (페이지네이션)│
│  • 네이버 데이터랩 (검색 트렌드) │
│  • YouTube 댓글 API             │
│  → CSV 누적 저장 (날짜별 실제기준)│
└─────────────┬───────────────────┘
              │
              ▼
┌─────────────────────────────────┐
│  Phase 3: Clustering & Sentiment│  ← Gemini API (gemini-2.5-flash)
│  • 3~5개 의견 군집화            │
│  • 긍/부정 감정 비율 + 감정어   │
│  • 지식그래프 엣지 추출         │
└─────────────┬───────────────────┘
              │
              ▼
┌─────────────────────────────────┐
│  Phase 4: Spike Root Cause      │  ← Gemini API
│  • 이동평균 이탈 폭증 자동 탐지  │
│  • 폭증 원인 자연어 분석         │
│  • 극단적 아웃라이어 분류        │
└─────────────┬───────────────────┘
              │
              ▼
┌─────────────────────────────────┐
│  Phase 5: Dashboard + Deploy    │
│  • ECharts 인터랙티브 시각화    │
│  • 워드클라우드 / 지식그래프    │
│  • GitHub Pages 자동 배포       │
└─────────────────────────────────┘
```

---

## ✨ 대시보드 주요 기능

| 섹션 | 기능 |
|------|------|
| **시계열 그래프** | 날짜별 실제 발행 기준 언급량 + 이동평균 + 네이버 검색 관심도(데이터랩) |
| **출처 구성 바** | 네이버 뉴스 / YouTube 댓글 비율 시각화 |
| **군집별 감정 분석** | 긍/부정 비율 바 차트 + 실제 감정어 칩 (클릭 시 원본 텍스트 모달) |
| **워드클라우드** | 토글 버튼으로 바 차트 ↔ 워드클라우드 전환 |
| **의견 군집 분포** | 파이 차트 클릭 시 해당 군집 관련 대화 목록 모달 |
| **지식 그래프** | 노드 클릭 시 연결 키워드 하이라이트 + 실제 수집 텍스트 + 감정어 표시 |
| **폭증 원인 분석** | 극단적 폭증(빨간) / 일반 폭증(주황) 구분 + 종합 인사이트 카드 |

---

## 🚀 빠른 시작

### 1. 클론 및 환경 세팅

```bash
git clone https://github.com/jammanbogem-hsy/datamining.git
cd datamining

python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. API 키 설정

```bash
cp .env.example .env
```

`.env` 파일에 아래 키를 입력하세요:

| 변수명 | 발급처 | 용도 |
|--------|--------|------|
| `GROK_API_KEY` | [console.x.ai](https://console.x.ai) | 쿼리 확장 |
| `GEMINI_API_KEY` | [aistudio.google.com](https://aistudio.google.com) | 텍스트 분석 |
| `NAVER_CLIENT_ID` / `NAVER_CLIENT_SECRET` | [developers.naver.com](https://developers.naver.com) | 뉴스 + 데이터랩 |
| `YOUTUBE_API_KEY` | [console.cloud.google.com](https://console.cloud.google.com) | YouTube 댓글 |
| `GITHUB_TOKEN` | [github.com/settings/tokens](https://github.com/settings/tokens) | 대시보드 배포 |
| `GITHUB_USERNAME` | — | GitHub 사용자명 |

> **네이버 API 신청 시**: 검색 API + 데이터랩 API 두 가지 모두 신청 필요

### 3. 실행

```bash
# 기본 실행 (키워드·날짜 대화형 입력)
python main.py

# 키워드 + 날짜 직접 지정
python main.py "BTS" --start 2025-01-01 --end 2026-03-30

# 테스트 모드 (10건만 수집, 배포 없음)
python main.py "BTS" --test

# 기존 데이터로 대시보드만 재생성
python main.py "BTS" --skip-collect --skip-deploy
```

---

## 📁 파일 구조

```
datamining/
├── main.py                    # 파이프라인 오케스트레이터 (진입점)
├── config.py                  # 환경변수 중앙 관리
├── logger.py                  # 로깅 설정 (pipeline.log + 콘솔)
├── phase1_query_expansion.py  # Grok API 쿼리 확장
├── phase2_crawler.py          # 네이버 뉴스 + 데이터랩 + YouTube 크롤러
├── phase3_clustering.py       # Gemini 군집화 + 감정 분석
├── phase4_spike_analysis.py   # 시계열 폭증 탐지 + 원인 분석
├── phase5_dashboard.py        # 대시보드 생성 + GitHub Pages 배포
├── requirements.txt           # 의존성 패키지
├── .env.example               # API 키 템플릿
└── .gitignore
```

---

## ⚙️ 주요 설정값 (config.py)

| 설정 | 기본값 | 설명 |
|------|--------|------|
| `NAVER_DISPLAY` | 100 | Naver 1페이지당 수집 건수 |
| `YOUTUBE_MAX_RESULTS` | 10 | 쿼리당 YouTube 비디오 수 |
| `YOUTUBE_COMMENTS_PER_VIDEO` | 20 | 비디오당 댓글 수 |
| `GEMINI_MODEL` | gemini-2.5-flash | Gemini 모델 |
| `SPIKE_WINDOW` | 3 | 이동평균 윈도우 (일) |
| `SPIKE_MULTIPLIER` | 2.0 | 폭증 기준 배수 |

---

## 📊 출력 파일

```
data/
├── collected.csv          # 수집된 원본 데이터 [date, platform, query, text]
├── clustering_result.json # 군집화 + 감정 분석 결과
├── spike_result.json      # 시계열 + 폭증 분석 결과
└── datalab_trend.json     # 네이버 데이터랩 검색 트렌드

dashboard/
└── index.html             # 생성된 대시보드 (GitHub Pages 배포용)

pipeline.log               # 실행 로그
```

---

## 🛠️ 기술 스택

- **Python 3.11+** — 파이프라인 전체
- **Grok API** (xAI) — 동적 쿼리 확장
- **Gemini 2.5 Flash** — 텍스트 군집화, 감정 분석, 폭증 원인 분석
- **Naver Search API** — 뉴스 수집 (페이지네이션)
- **Naver DataLab API** — 검색어 트렌드 지수
- **YouTube Data API v3** — 영상 검색 + 댓글 수집
- **ECharts 5** — 시계열, 바 차트, 파이 차트, 네트워크 그래프
- **WordCloud2.js** — 워드클라우드
- **GitHub Pages** — 정적 대시보드 호스팅

---

## 📝 라이선스

MIT License
