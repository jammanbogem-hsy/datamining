"""
phase1_query_expansion.py
— Given a seed topic, use Grok API (xAI / OpenAI-compatible) to expand
  it into 5 trending related search queries.
— Falls back to Gemini if Grok key is unavailable.
"""

import json
import re

from tenacity import retry, stop_after_attempt, wait_fixed, retry_if_exception_type

import config
from logger import get_logger

log = get_logger("phase1")

# ── Grok client (OpenAI-compatible endpoint) ──────────────────────────────────
def _grok_expand(seed: str) -> list[str]:
    from openai import OpenAI

    client = OpenAI(
        api_key=config.GROK_API_KEY,
        base_url="https://api.x.ai/v1",
    )

    prompt = (
        f"You are a Korean social-media trend analyst.\n"
        f"Given the seed topic '{seed}', return EXACTLY 5 related Korean search queries "
        f"that are currently trending. Output ONLY a JSON array of 5 strings, nothing else.\n"
        f"Example: [\"query1\", \"query2\", \"query3\", \"query4\", \"query5\"]"
    )

    log.info(f"[Grok] Expanding seed: '{seed}'")
    response = client.chat.completions.create(
        model="grok-3-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
    )

    raw = response.choices[0].message.content.strip()
    log.debug(f"[Grok] Raw response: {raw}")
    return _parse_json_list(raw)


# ── Gemini fallback ───────────────────────────────────────────────────────────
def _gemini_expand(seed: str) -> list[str]:
    import google.generativeai as genai

    genai.configure(api_key=config.GEMINI_API_KEY)
    model = genai.GenerativeModel(config.GEMINI_MODEL)

    prompt = (
        f"You are a Korean social-media trend analyst.\n"
        f"Given the seed topic '{seed}', return EXACTLY 5 related Korean search queries "
        f"that are currently trending. Output ONLY a JSON array of 5 strings, nothing else.\n"
        f"Example: [\"query1\", \"query2\", \"query3\", \"query4\", \"query5\"]"
    )

    log.info(f"[Gemini-fallback] Expanding seed: '{seed}'")
    response = model.generate_content(prompt)
    raw = response.text.strip()
    log.debug(f"[Gemini-fallback] Raw response: {raw}")
    return _parse_json_list(raw)


# ── Helpers ───────────────────────────────────────────────────────────────────
def _parse_json_list(raw: str) -> list[str]:
    """Extract a JSON array from raw text (handles markdown code fences)."""
    # strip ```json ... ``` fences if present
    raw = re.sub(r"```(?:json)?", "", raw).strip().rstrip("`").strip()
    data = json.loads(raw)
    if not isinstance(data, list):
        raise ValueError(f"Expected a JSON list, got: {type(data)}")
    return [str(q).strip() for q in data[:5]]


@retry(
    stop=stop_after_attempt(config.RETRY_ATTEMPTS),
    wait=wait_fixed(config.RETRY_WAIT_SECONDS),
    retry=retry_if_exception_type(Exception),
    reraise=True,
)
def expand_query(seed: str) -> list[str]:
    """
    Public entry point.
    Returns a list of 5 expanded queries for the given seed topic.
    Tries Grok first; falls back to Gemini if Grok key is missing.
    Always prepends the seed itself so we never lose the original.
    """
    queries: list[str] = []

    if config.GROK_API_KEY:
        try:
            queries = _grok_expand(seed)
        except Exception as exc:
            log.warning(f"[Grok] Failed ({exc}), falling back to Gemini.")

    if not queries and config.GEMINI_API_KEY:
        queries = _gemini_expand(seed)

    if not queries:
        log.error("Both Grok and Gemini expansion failed. Using seed only.")
        queries = [seed]

    # Always include the original seed
    all_queries = [seed] + [q for q in queries if q != seed]
    log.info(f"Expanded queries ({len(all_queries)}): {all_queries}")
    return all_queries


# ── CLI test ──────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys

    seed = sys.argv[1] if len(sys.argv) > 1 else "초등 AI 교육"
    result = expand_query(seed)
    print("\n=== Expanded Queries ===")
    for i, q in enumerate(result, 1):
        print(f"  {i}. {q}")
