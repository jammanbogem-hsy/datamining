"""
phase3_clustering.py
— Gemini로 텍스트 군집화 + 감정 분석 (감정어 포함)
"""

import json
import re
from pathlib import Path

import pandas as pd
from tenacity import retry, stop_after_attempt, wait_fixed, retry_if_exception_type

import config
from logger import get_logger

log = get_logger("phase3")

SCHEMA_DESCRIPTION = """
Return ONLY valid JSON (no markdown fences, no comments) matching this schema exactly:
{
  "clusters": [
    {
      "id": <int>,
      "label": "<cluster label in Korean, 10 chars max>",
      "positive_ratio": <float 0-1>,
      "negative_ratio": <float 0-1>,
      "positive_emotion_words": ["<긍정 감정어 or 표현>", ...],
      "negative_emotion_words": ["<부정 감정어 or 표현>", ...],
      "keywords": ["<핵심 키워드>", ...],
      "sample_texts": ["<representative text>", "<another>"]
    }
  ],
  "edges": [
    {"source": "<keyword>", "target": "<keyword>", "weight": <float 1-5>}
  ],
  "story": "<전체 데이터를 비전문가에게 설명하는 2-3문장 한국어 스토리. 어떤 주제들이 화제였고 사람들의 반응은 어땠는지>",
  "summary": "<2문장 요약 in Korean>"
}

Rules:
- positive_emotion_words: 실제 텍스트에서 추출한 긍정 감정 표현 (예: '기대된다', '최고', '감동적')
- negative_emotion_words: 실제 텍스트에서 추출한 부정 감정 표현 (예: '실망', '아쉽다', '걱정')
- Each list: 3-7 words
- edges: 10-20 pairs showing how keywords relate to each other
"""


def _load_texts(csv_path: Path, max_chars: int = 15000) -> tuple[str, dict]:
    """CSV 로드 후 텍스트 blob 반환. 출처별 통계도 함께 반환."""
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV not found: {csv_path}")

    df = pd.read_csv(csv_path, dtype=str).fillna("")
    log.info(f"Loaded {len(df)} rows from {csv_path}")

    # 출처별 통계
    source_stats = df["platform"].value_counts().to_dict()

    texts = df["text"].tolist()
    joined = "\n".join(f"{i+1}. {t}" for i, t in enumerate(texts))
    if len(joined) > max_chars:
        joined = joined[:max_chars] + "\n...(truncated)"
        log.warning(f"Text truncated to {max_chars} chars for Gemini input")
    return joined, source_stats


@retry(
    stop=stop_after_attempt(config.RETRY_ATTEMPTS),
    wait=wait_fixed(config.RETRY_WAIT_SECONDS),
    retry=retry_if_exception_type(Exception),
    reraise=True,
)
def _call_gemini(prompt: str) -> str:
    import google.generativeai as genai

    genai.configure(api_key=config.GEMINI_API_KEY)
    model = genai.GenerativeModel(config.GEMINI_MODEL)
    response = model.generate_content(prompt)
    return response.text.strip()


def _parse_json(raw: str) -> dict:
    cleaned = re.sub(r"```(?:json)?", "", raw).strip().rstrip("`").strip()
    return json.loads(cleaned)


def run_clustering(seed: str) -> dict:
    if not config.GEMINI_API_KEY:
        raise EnvironmentError("GEMINI_API_KEY is not set.")

    texts_blob, source_stats = _load_texts(config.CSV_PATH)

    # 출처 정보를 프롬프트에 포함
    source_info = ", ".join(f"{k}: {v}건" for k, v in source_stats.items())

    prompt = (
        f"You are an expert Korean social media analyst.\n"
        f"Topic: '{seed}'\n"
        f"Data sources: {source_info}\n\n"
        f"Below are collected texts from Korean social media (Naver News, YouTube comments):\n\n"
        f"{texts_blob}\n\n"
        f"Task:\n"
        f"1. Cluster texts into 3-5 major opinion groups\n"
        f"2. For each cluster, extract ACTUAL emotion words/phrases from the texts\n"
        f"3. Extract word relationships for a knowledge graph (10-20 edges)\n"
        f"4. Write a storytelling 'story' field explaining findings to non-experts in Korean\n"
        f"5. Use only Korean for labels, keywords, and emotion words\n\n"
        f"{SCHEMA_DESCRIPTION}"
    )

    log.info("[Gemini] Sending clustering request...")
    raw = _call_gemini(prompt)
    log.debug(f"[Gemini] Raw response (first 500 chars): {raw[:500]}")

    result = _parse_json(raw)

    # 출처 통계를 결과에 포함
    result["source_stats"] = source_stats

    log.info(
        f"[Gemini] Clustering done: {len(result.get('clusters', []))} clusters, "
        f"{len(result.get('edges', []))} edges"
    )

    out_path = config.DATA_DIR / "clustering_result.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    log.info(f"Clustering result saved to {out_path}")

    return result


if __name__ == "__main__":
    import sys
    seed = sys.argv[1] if len(sys.argv) > 1 else "bts"
    result = run_clustering(seed)
    print(json.dumps(result, ensure_ascii=False, indent=2))
