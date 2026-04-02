"""
test_pipeline.py — End-to-end pipeline test using mock data.
Runs without real API keys to verify all phases integrate correctly.
"""

import json
import sys
from pathlib import Path

# ── Phase 0: imports ──────────────────────────────────────────────────────────
print("[Phase 0] Importing modules...")
from logger import get_logger
import config

log = get_logger("test")

# ── Phase 1 mock ──────────────────────────────────────────────────────────────
print("\n[Phase 1] Query Expansion (mock — no API key required)")
SEED = "초등 AI 교육"

MOCK_QUERIES = [
    SEED,
    "인공지능 교육 초등학생",
    "AI 코딩 교육 어린이",
    "초등학교 소프트웨어 수업",
    "미래 교육 AI 활용",
    "코딩 교육 의무화",
]
print(f"  Expanded queries: {MOCK_QUERIES}")

# ── Phase 2 mock ──────────────────────────────────────────────────────────────
print("\n[Phase 2] Data Collection (mock — writing 10 sample rows)")
import csv
import datetime

CSV_COLUMNS = ["date", "platform", "query", "text"]
MOCK_ROWS = [
    {"date": "2026-03-28", "platform": "naver_news",      "query": "초등 AI 교육",         "text": "교육부, 초등학교 AI 교육 의무화 추진… 2027년부터 전면 도입"},
    {"date": "2026-03-28", "platform": "naver_news",      "query": "초등 AI 교육",         "text": "AI 코딩 수업 확대에 교사들 반발... '준비 없는 정책' 비판"},
    {"date": "2026-03-29", "platform": "youtube_comment", "query": "인공지능 교육 초등학생", "text": "우리 아이도 AI 배우게 해야 하나요? 어떤 프로그램이 좋을까요"},
    {"date": "2026-03-29", "platform": "youtube_comment", "query": "인공지능 교육 초등학생", "text": "너무 어린 나이에 AI 교육은 효과 없을 것 같아요. 기초가 먼저죠"},
    {"date": "2026-03-29", "platform": "naver_news",      "query": "AI 코딩 교육 어린이",  "text": "삼성·LG, 초등 AI 교육 스타트업에 300억 투자… 시장 급성장"},
    {"date": "2026-03-30", "platform": "naver_news",      "query": "초등학교 소프트웨어 수업", "text": "스크래치에서 GPT까지... 진화하는 초등 AI 교육 현장"},
    {"date": "2026-03-30", "platform": "youtube_comment", "query": "미래 교육 AI 활용",    "text": "AI 교육 정말 필요합니다. 미래는 AI 없이 못 살아요 ㅠㅠ"},
    {"date": "2026-03-30", "platform": "youtube_comment", "query": "미래 교육 AI 활용",    "text": "학부모로서 AI 교육 찬성합니다. 경쟁력 키워줘야죠"},
    {"date": "2026-03-30", "platform": "naver_news",      "query": "코딩 교육 의무화",     "text": "코딩 의무화 3년, 성과는? AI시대 맞춤형 커리큘럼 필요 목소리"},
    {"date": "2026-03-30", "platform": "naver_news",      "query": "코딩 교육 의무화",     "text": "전문가 '초등 AI 교육, 사고력 중심으로 전환돼야'"},
]

config.CSV_PATH.parent.mkdir(exist_ok=True)
with open(config.CSV_PATH, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
    writer.writeheader()
    writer.writerows(MOCK_ROWS)

print(f"  Written {len(MOCK_ROWS)} rows to {config.CSV_PATH}")

# Verify CSV
import pandas as pd
df = pd.read_csv(config.CSV_PATH)
print(f"  CSV shape: {df.shape}")
print(f"  Platforms: {df['platform'].value_counts().to_dict()}")

# ── Phase 3 mock ──────────────────────────────────────────────────────────────
print("\n[Phase 3] Clustering & Sentiment (mock result)")
MOCK_CLUSTER = {
    "clusters": [
        {
            "id": 1,
            "label": "정책 및 제도화",
            "positive_ratio": 0.55,
            "negative_ratio": 0.45,
            "keywords": ["의무화", "교육부", "커리큘럼", "도입", "정책"],
            "sample_texts": ["교육부, 초등학교 AI 교육 의무화 추진", "코딩 의무화 3년, 성과는?"],
        },
        {
            "id": 2,
            "label": "학부모·학생 반응",
            "positive_ratio": 0.7,
            "negative_ratio": 0.3,
            "keywords": ["학부모", "아이", "경쟁력", "미래", "찬성"],
            "sample_texts": ["우리 아이도 AI 배우게 해야 하나요?", "AI 교육 정말 필요합니다"],
        },
        {
            "id": 3,
            "label": "교육 현장 및 교사",
            "positive_ratio": 0.35,
            "negative_ratio": 0.65,
            "keywords": ["교사", "준비", "현장", "반발", "사고력"],
            "sample_texts": ["AI 코딩 수업 확대에 교사들 반발", "전문가 '초등 AI 교육, 사고력 중심으로'"],
        },
        {
            "id": 4,
            "label": "산업 및 투자",
            "positive_ratio": 0.8,
            "negative_ratio": 0.2,
            "keywords": ["삼성", "LG", "투자", "스타트업", "시장"],
            "sample_texts": ["삼성·LG, 초등 AI 교육 스타트업에 300억 투자"],
        },
    ],
    "edges": [
        {"source": "AI 교육", "target": "의무화", "weight": 3.0},
        {"source": "AI 교육", "target": "초등학생", "weight": 4.0},
        {"source": "의무화", "target": "교육부", "weight": 2.5},
        {"source": "의무화", "target": "교사", "weight": 2.0},
        {"source": "초등학생", "target": "학부모", "weight": 2.0},
        {"source": "학부모", "target": "찬성", "weight": 1.5},
        {"source": "학부모", "target": "경쟁력", "weight": 1.8},
        {"source": "교사", "target": "반발", "weight": 2.2},
        {"source": "교사", "target": "사고력", "weight": 1.5},
        {"source": "AI 교육", "target": "투자", "weight": 2.0},
        {"source": "투자", "target": "삼성", "weight": 1.5},
        {"source": "투자", "target": "스타트업", "weight": 1.8},
        {"source": "커리큘럼", "target": "사고력", "weight": 1.3},
        {"source": "미래", "target": "AI 교육", "weight": 2.5},
    ],
    "summary": (
        "초등 AI 교육에 대한 사회적 논의가 활발히 진행되고 있으며, "
        "정책 추진에 대한 찬반 의견이 엇갈리는 가운데 산업계의 투자는 증가세를 보이고 있습니다."
    ),
}

cluster_path = config.DATA_DIR / "clustering_result.json"
with open(cluster_path, "w", encoding="utf-8") as f:
    json.dump(MOCK_CLUSTER, f, ensure_ascii=False, indent=2)
print(f"  Clusters: {len(MOCK_CLUSTER['clusters'])}, Edges: {len(MOCK_CLUSTER['edges'])}")
print(f"  Saved to {cluster_path}")

# ── Phase 4 mock ──────────────────────────────────────────────────────────────
print("\n[Phase 4] Spike Detection (mock result)")
MOCK_SPIKE = {
    "timeseries": [
        {"date": "2026-03-28", "count": 2},
        {"date": "2026-03-29", "count": 3},
        {"date": "2026-03-30", "count": 5},
    ],
    "spike_dates": ["2026-03-30"],
    "spike_reports": [
        {
            "date": "2026-03-30",
            "trigger": "교육부 AI 의무화 발표 후속 보도 집중",
            "explanation": (
                "2026년 3월 30일 교육부의 AI 교육 의무화 로드맵 공개로 인해 "
                "언론 보도와 SNS 반응이 동시에 급증하였습니다. "
                "삼성·LG의 AI 교육 투자 발표가 같은 날 겹치며 폭증을 촉발했습니다."
            ),
            "keywords": ["의무화", "교육부 발표", "AI 투자"],
        }
    ],
    "total_collected": 10,
}

spike_path = config.DATA_DIR / "spike_result.json"
with open(spike_path, "w", encoding="utf-8") as f:
    json.dump(MOCK_SPIKE, f, ensure_ascii=False, indent=2)
print(f"  Spike dates: {MOCK_SPIKE['spike_dates']}")
print(f"  Saved to {spike_path}")

# ── Phase 5: Dashboard generation ────────────────────────────────────────────
print("\n[Phase 5] Dashboard Generation")
from phase5_dashboard import generate_dashboard

dashboard_path = generate_dashboard(SEED, MOCK_CLUSTER, MOCK_SPIKE)
size_kb = dashboard_path.stat().st_size / 1024
print(f"  Dashboard generated: {dashboard_path}")
print(f"  File size: {size_kb:.1f} KB")

# Basic content check
html = dashboard_path.read_text(encoding="utf-8")
checks = [
    ("ECharts CDN", "echarts.min.js" in html),
    ("KPI section", "kpi-total" in html),
    ("Time-series chart", "chart-ts" in html),
    ("Knowledge graph", "chart-graph" in html),
    ("Spike reports", "spike-section" in html),
    ("Cluster data embedded", "정책 및 제도화" in html),
    ("Spike data embedded", "교육부 발표" in html),
]
all_pass = True
for name, ok in checks:
    status = "✓" if ok else "✗"
    print(f"  {status} {name}")
    if not ok:
        all_pass = False

print(f"\n{'='*50}")
if all_pass:
    print("  ALL TESTS PASSED ✓")
    print(f"  Local dashboard: file://{dashboard_path.resolve()}")
else:
    print("  SOME TESTS FAILED ✗")
print(f"{'='*50}\n")

sys.exit(0 if all_pass else 1)
