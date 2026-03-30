"""
phase2_crawler.py
— Naver News API: 페이지네이션으로 날짜 범위 전체에서 균등 수집
— Naver DataLab API: 검색어 트렌드 지수 (진짜 관심도)
— YouTube Data API: publishedAfter/Before + 댓글 증량
"""

import csv
import datetime
import re
import time
from pathlib import Path
from typing import Optional

import requests
from tenacity import retry, stop_after_attempt, wait_fixed, retry_if_exception_type

import config
from logger import get_logger

log = get_logger("phase2")

CSV_COLUMNS = ["date", "platform", "query", "text"]

# Naver API 최대 페이지네이션 (start 파라미터 최대 1000)
NAVER_MAX_START = 901   # 100 items * 9 pages + 1 = up to 1000 items
NAVER_PAGE_SIZE = 100


# ── CSV helpers ───────────────────────────────────────────────────────────────

def _ensure_csv(path: Path) -> None:
    if not path.exists():
        with open(path, "w", newline="", encoding="utf-8") as f:
            csv.DictWriter(f, fieldnames=CSV_COLUMNS).writeheader()
        log.info(f"Created new CSV at {path}")


def _append_rows(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    with open(path, "a", newline="", encoding="utf-8") as f:
        csv.DictWriter(f, fieldnames=CSV_COLUMNS).writerows(rows)
    log.info(f"Appended {len(rows)} rows to {path}")


def _parse_date(date_str: Optional[str]) -> Optional[datetime.date]:
    if not date_str:
        return None
    return datetime.date.fromisoformat(date_str)


def _naver_pubdate_to_date(pub_date_str: str) -> Optional[datetime.date]:
    """Naver RFC 822 pubDate → date 객체."""
    try:
        import email.utils
        parsed = email.utils.parsedate(pub_date_str)
        if parsed:
            return datetime.date(parsed[0], parsed[1], parsed[2])
    except Exception:
        pass
    return None


def _rfc3339(d: datetime.date) -> str:
    return f"{d.isoformat()}T00:00:00Z"


def _rfc3339_end(d: datetime.date) -> str:
    return f"{d.isoformat()}T23:59:59Z"


# ── Naver News API (페이지네이션) ─────────────────────────────────────────────

@retry(
    stop=stop_after_attempt(config.RETRY_ATTEMPTS),
    wait=wait_fixed(config.RETRY_WAIT_SECONDS),
    retry=retry_if_exception_type(requests.RequestException),
    reraise=True,
)
def _fetch_naver_page(query: str, start: int) -> list[dict]:
    """Naver API 단일 페이지 호출. 원시 item 리스트 반환."""
    url = "https://openapi.naver.com/v1/search/news.json"
    headers = {
        "X-Naver-Client-Id": config.NAVER_CLIENT_ID,
        "X-Naver-Client-Secret": config.NAVER_CLIENT_SECRET,
    }
    params = {
        "query": query,
        "display": NAVER_PAGE_SIZE,
        "start": start,
        "sort": "date",
    }
    resp = requests.get(url, headers=headers, params=params, timeout=10)
    resp.raise_for_status()
    return resp.json().get("items", [])


def _fetch_naver_news(
    query: str,
    start_date: Optional[datetime.date] = None,
    end_date: Optional[datetime.date] = None,
) -> list[dict]:
    """
    날짜 범위 내 Naver 뉴스를 페이지네이션으로 수집.
    날짜 범위 없으면 첫 페이지만 수집.
    """
    if not config.NAVER_CLIENT_ID or not config.NAVER_CLIENT_SECRET:
        log.warning("Naver API keys missing — skipping Naver News.")
        return []

    log.info(f"[Naver] Fetching news for '{query}'" +
             (f" ({start_date} ~ {end_date})" if start_date or end_date else ""))

    rows: list[dict] = []
    has_date_filter = bool(start_date or end_date)

    # 날짜 필터 없으면 단순 1페이지
    start_range = range(1, NAVER_MAX_START + 1, NAVER_PAGE_SIZE) if has_date_filter else range(1, 2)

    for start in start_range:
        try:
            items = _fetch_naver_page(query, start)
        except Exception as exc:
            log.warning(f"[Naver] Page start={start} failed: {exc}")
            break

        if not items:
            break

        page_has_valid = False
        oldest_on_page = None

        for item in items:
            pub_date = _naver_pubdate_to_date(item.get("pubDate", ""))

            # 종료일보다 최신인 항목은 건너뜀
            if end_date and pub_date and pub_date > end_date:
                continue
            # 시작일보다 오래된 항목: 이 페이지 이후는 더 오래됨 → 중단
            if start_date and pub_date and pub_date < start_date:
                oldest_on_page = pub_date
                continue

            page_has_valid = True
            record_date = pub_date.isoformat() if pub_date else datetime.date.today().isoformat()
            text = re.sub(r"<[^>]+>", "",
                          f"{item.get('title','')} {item.get('description','')}").strip()
            if text:
                rows.append({
                    "date": record_date,
                    "platform": "naver_news",
                    "query": query,
                    "text": text,
                })

        # 페이지 내 모든 항목이 시작일 이전이면 조기 종료
        if has_date_filter and not page_has_valid and oldest_on_page is not None:
            log.debug(f"[Naver] All items on page start={start} older than {start_date}, stopping.")
            break

        time.sleep(0.2)  # API rate limit 준수

    log.info(f"[Naver] Got {len(rows)} items for '{query}'")
    return rows


# ── YouTube Data API ──────────────────────────────────────────────────────────

@retry(
    stop=stop_after_attempt(config.RETRY_ATTEMPTS),
    wait=wait_fixed(config.RETRY_WAIT_SECONDS),
    retry=retry_if_exception_type(requests.RequestException),
    reraise=True,
)
def _search_youtube_videos(
    query: str,
    start_date: Optional[datetime.date] = None,
    end_date: Optional[datetime.date] = None,
) -> list[str]:
    if not config.YOUTUBE_API_KEY:
        log.warning("YouTube API key missing — skipping YouTube.")
        return []

    params = {
        "part": "snippet",
        "q": query,
        "maxResults": config.YOUTUBE_MAX_RESULTS,
        "type": "video",
        "regionCode": "KR",
        "relevanceLanguage": "ko",
        "key": config.YOUTUBE_API_KEY,
    }
    if start_date:
        params["publishedAfter"] = _rfc3339(start_date)
    if end_date:
        params["publishedBefore"] = _rfc3339_end(end_date)

    log.info(f"[YouTube] Searching videos for '{query}'" +
             (f" ({start_date} ~ {end_date})" if start_date or end_date else ""))
    resp = requests.get(
        "https://www.googleapis.com/youtube/v3/search",
        params=params, timeout=10,
    )
    resp.raise_for_status()

    video_ids = [
        item["id"]["videoId"]
        for item in resp.json().get("items", [])
        if item.get("id", {}).get("kind") == "youtube#video"
    ]
    log.debug(f"[YouTube] Found video IDs: {video_ids}")
    return video_ids


@retry(
    stop=stop_after_attempt(config.RETRY_ATTEMPTS),
    wait=wait_fixed(config.RETRY_WAIT_SECONDS),
    retry=retry_if_exception_type(requests.RequestException),
    reraise=True,
)
def _fetch_youtube_comments(video_id: str, query: str) -> list[dict]:
    params = {
        "part": "snippet",
        "videoId": video_id,
        "maxResults": config.YOUTUBE_COMMENTS_PER_VIDEO,
        "order": "relevance",
        "key": config.YOUTUBE_API_KEY,
    }
    resp = requests.get(
        "https://www.googleapis.com/youtube/v3/commentThreads",
        params=params, timeout=10,
    )
    if resp.status_code == 403:
        log.warning(f"[YouTube] Comments disabled for video {video_id}")
        return []
    resp.raise_for_status()

    rows = []
    for item in resp.json().get("items", []):
        snippet = item["snippet"]["topLevelComment"]["snippet"]
        text = snippet.get("textDisplay", "").strip()
        published_at = snippet.get("publishedAt", "")[:10] or datetime.date.today().isoformat()
        if text:
            rows.append({
                "date": published_at,
                "platform": "youtube_comment",
                "query": query,
                "text": text,
            })
    return rows


def crawl_youtube(
    query: str,
    start_date: Optional[datetime.date] = None,
    end_date: Optional[datetime.date] = None,
) -> list[dict]:
    video_ids = _search_youtube_videos(query, start_date, end_date)
    rows = []
    for vid in video_ids:
        try:
            rows.extend(_fetch_youtube_comments(vid, query))
            time.sleep(0.3)
        except Exception as exc:
            log.error(f"[YouTube] Error fetching comments for {vid}: {exc}")
    log.info(f"[YouTube] Got {len(rows)} comments for '{query}'")
    return rows


# ── Naver DataLab (검색어 트렌드) ─────────────────────────────────────────────

@retry(
    stop=stop_after_attempt(config.RETRY_ATTEMPTS),
    wait=wait_fixed(config.RETRY_WAIT_SECONDS),
    retry=retry_if_exception_type(requests.RequestException),
    reraise=True,
)
def fetch_datalab_trend(
    keywords: list[str],
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> list[dict]:
    """
    네이버 데이터랩 검색어 트렌드 API.
    반환: [{"period": "YYYY-MM-DD", "ratio": float}, ...]
    ratio는 0~100 (검색량 상대지수).
    """
    if not config.NAVER_CLIENT_ID or not config.NAVER_CLIENT_SECRET:
        log.warning("Naver keys missing — skipping DataLab.")
        return []

    # 날짜 기본값 설정
    today = datetime.date.today()
    sd = start_date or (today - datetime.timedelta(days=89)).isoformat()
    ed = end_date or today.isoformat()

    # DataLab은 최대 5개 키워드 그룹, 각 그룹 최대 5개 키워드
    keyword_groups = [{"groupName": kw, "keywords": [kw]} for kw in keywords[:5]]

    payload = {
        "startDate": sd,
        "endDate": ed,
        "timeUnit": "date",
        "keywordGroups": keyword_groups,
    }
    headers = {
        "X-Naver-Client-Id": config.NAVER_CLIENT_ID,
        "X-Naver-Client-Secret": config.NAVER_CLIENT_SECRET,
        "Content-Type": "application/json",
    }

    log.info(f"[DataLab] Fetching trend for keywords: {keywords[:5]}")
    resp = requests.post(
        "https://openapi.naver.com/v1/datalab/search",
        json=payload,
        headers=headers,
        timeout=10,
    )
    if resp.status_code == 400:
        log.warning(f"[DataLab] Bad request — possibly unsupported keyword: {resp.text}")
        return []
    resp.raise_for_status()

    results = resp.json().get("results", [])
    if not results:
        return []

    # 여러 키워드 그룹의 ratio 평균으로 합산
    period_map: dict[str, list[float]] = {}
    for group in results:
        for point in group.get("data", []):
            p = point["period"]
            period_map.setdefault(p, []).append(float(point["ratio"]))

    trend = [
        {"period": p, "ratio": round(sum(ratios) / len(ratios), 2)}
        for p, ratios in sorted(period_map.items())
    ]
    log.info(f"[DataLab] Got {len(trend)} trend data points")
    return trend


# ── Public entry point ────────────────────────────────────────────────────────

def crawl_all(
    queries: list[str],
    limit_per_query: int = 0,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    fresh: bool = True,
) -> int:
    """
    fresh=True (기본값): CSV를 새로 생성 (이전 데이터 완전 삭제).
    fresh=False: 기존 CSV에 이어서 누적.
    """
    sd = _parse_date(start_date)
    ed = _parse_date(end_date)

    # CSV 초기화 (오염 방지)
    if fresh:
        if config.CSV_PATH.exists():
            config.CSV_PATH.unlink()
            log.info(f"[CSV] Removed old CSV for fresh crawl: {config.CSV_PATH}")
    _ensure_csv(config.CSV_PATH)
    total = 0

    for query in queries:
        rows: list[dict] = []

        try:
            rows.extend(_fetch_naver_news(query, sd, ed))
        except Exception as exc:
            log.error(f"[Naver] Failed for '{query}': {exc}")

        try:
            rows.extend(crawl_youtube(query, sd, ed))
        except Exception as exc:
            log.error(f"[YouTube] Failed for '{query}': {exc}")

        if limit_per_query:
            rows = rows[:limit_per_query]

        _append_rows(config.CSV_PATH, rows)
        total += len(rows)
        time.sleep(0.5)

    log.info(f"Crawl complete. Total rows collected: {total}")
    return total
