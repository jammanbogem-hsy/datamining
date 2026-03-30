"""
main.py — Master pipeline runner.
Usage:
    python main.py                          # 키워드·날짜 모두 대화형 입력
    python main.py "bts"                    # 키워드만 지정, 날짜는 대화형
    python main.py "bts" --start 2026-03-01 --end 2026-03-30
    python main.py "bts" --start 2026-03-01 --end 2026-03-30 --test
    python main.py "bts" --skip-collect     # 기존 CSV 재사용
    python main.py "bts" --skip-deploy      # 로컬 대시보드만 생성
"""

import sys
import argparse
import datetime

from logger import get_logger
import config

log = get_logger("main")


# ── 날짜 유효성 검사 ────────────────────────────────────────────────────────────

def _valid_date(s: str) -> str:
    """argparse type 함수: 'YYYY-MM-DD' 형식 검증."""
    try:
        datetime.date.fromisoformat(s)
        return s
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"날짜 형식이 잘못됐어요. 'YYYY-MM-DD' 형식으로 입력해주세요. (입력값: '{s}')"
        )


def parse_args():
    parser = argparse.ArgumentParser(
        description="소셜 데이터 마이닝 파이프라인",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("seed", nargs="?", default=None,
                        help="핵심 주제어. 생략하면 실행 시 대화형으로 입력")
    parser.add_argument("--start", dest="start_date", type=_valid_date, default=None,
                        metavar="YYYY-MM-DD", help="수집 시작일 (예: 2026-01-01)")
    parser.add_argument("--end", dest="end_date", type=_valid_date, default=None,
                        metavar="YYYY-MM-DD", help="수집 종료일 (예: 2026-03-30)")
    parser.add_argument("--test", action="store_true",
                        help="테스트 모드: 10건만 수집, GitHub 배포 건너뜀")
    parser.add_argument("--skip-collect", action="store_true",
                        help="크롤링 건너뛰고 기존 CSV 사용")
    parser.add_argument("--skip-deploy", action="store_true",
                        help="GitHub Pages 배포 건너뜀 (로컬 대시보드만 생성)")
    return parser.parse_args()


# ── 대화형 입력 헬퍼 ────────────────────────────────────────────────────────────

def _prompt_seed() -> str:
    while True:
        seed = input("\n  분석할 핵심 키워드를 입력하세요: ").strip()
        if seed:
            return seed
        print("  [!] 키워드를 입력해야 합니다.")


def _prompt_dates() -> tuple[str | None, str | None]:
    """
    날짜 범위를 대화형으로 입력받는다.
    Enter를 누르면 제한 없음으로 처리.
    """
    print("\n  수집 날짜 범위를 입력하세요 (Enter 입력 시 제한 없음)")
    print("  형식: YYYY-MM-DD  예) 2026-01-01")

    start_date = None
    while True:
        s = input("  시작일 (Enter = 제한 없음): ").strip()
        if not s:
            break
        try:
            datetime.date.fromisoformat(s)
            start_date = s
            break
        except ValueError:
            print("  [!] 형식이 올바르지 않아요. 예: 2026-01-01")

    end_date = None
    while True:
        e = input("  종료일 (Enter = 제한 없음): ").strip()
        if not e:
            break
        try:
            ed = datetime.date.fromisoformat(e)
            if start_date and ed < datetime.date.fromisoformat(start_date):
                print("  [!] 종료일이 시작일보다 앞설 수 없어요.")
                continue
            end_date = e
            break
        except ValueError:
            print("  [!] 형식이 올바르지 않아요. 예: 2026-03-30")

    return start_date, end_date


# ── 메인 ────────────────────────────────────────────────────────────────────────

def main():
    args = parse_args()

    print("\n" + "=" * 60)
    print("  소셜 데이터 마이닝 파이프라인")
    print("=" * 60)

    # 키워드: 인수 > 대화형 입력
    seed = args.seed or _prompt_seed()

    # 날짜: 인수 > 대화형 입력 (--skip-collect이면 날짜 무관)
    if args.skip_collect:
        start_date, end_date = None, None
    elif args.start_date or args.end_date:
        start_date, end_date = args.start_date, args.end_date
    else:
        start_date, end_date = _prompt_dates()

    is_test = args.test

    # 날짜 범위 요약 출력
    date_range = (
        f"{start_date or '제한없음'} ~ {end_date or '제한없음'}"
        if not args.skip_collect else "기존 CSV 사용"
    )

    log.info("=" * 60)
    log.info(f"Pipeline START  |  seed='{seed}'  |  기간={date_range}  |  test={is_test}")
    log.info("=" * 60)

    print(f"\n  키워드 : {seed}")
    print(f"  수집기간: {date_range}")
    print()

    # ── Phase 1: Query Expansion ──────────────────────────────────────────────
    log.info(">>> PHASE 1: Dynamic Query Expansion")
    from phase1_query_expansion import expand_query
    queries = expand_query(seed)
    log.info(f"Queries: {queries}")

    # ── Phase 2: Data Collection ──────────────────────────────────────────────
    if not args.skip_collect:
        log.info(">>> PHASE 2: Multi-Channel Crawling")
        from phase2_crawler import crawl_all, fetch_datalab_trend
        limit = 10 if is_test else 0
        total_rows = crawl_all(
            queries,
            limit_per_query=limit,
            start_date=start_date,
            end_date=end_date,
            fresh=True,   # 항상 새 CSV — 이전 키워드 데이터 오염 방지
        )

        # DataLab 트렌드 수집 후 config.DATA_DIR에 저장
        try:
            datalab_trend = fetch_datalab_trend(
                keywords=[seed] + queries[1:4],
                start_date=start_date,
                end_date=end_date,
            )
        except Exception as exc:
            log.warning(f"DataLab fetch failed (non-critical): {exc}")
            datalab_trend = []

        import json as _json
        dl_path = config.DATA_DIR / "datalab_trend.json"
        dl_path.write_text(_json.dumps(datalab_trend, ensure_ascii=False), encoding="utf-8")
        log.info(f"DataLab trend saved: {len(datalab_trend)} points")
        log.info(f"Phase 2 complete: {total_rows} rows collected")
    else:
        log.info(">>> PHASE 2: Skipped (using existing CSV)")
        import pandas as pd
        if config.CSV_PATH.exists():
            total_rows = len(pd.read_csv(config.CSV_PATH))
            log.info(f"Existing CSV has {total_rows} rows")
        else:
            log.error("No CSV found. Remove --skip-collect flag.")
            sys.exit(1)

    if total_rows == 0:
        log.error("No data collected. Check API keys / date range and try again.")
        sys.exit(1)

    # ── Phase 3: Clustering & Sentiment ──────────────────────────────────────
    log.info(">>> PHASE 3: Text Clustering & Sentiment Mining")
    from phase3_clustering import run_clustering
    cluster_result = run_clustering(seed)
    log.info(
        f"Phase 3 complete: {len(cluster_result.get('clusters', []))} clusters, "
        f"{len(cluster_result.get('edges', []))} graph edges"
    )

    # ── Phase 4: Spike Analysis ───────────────────────────────────────────────
    log.info(">>> PHASE 4: Traffic Spike Root Cause Analysis")
    from phase4_spike_analysis import run_spike_analysis
    spike_result = run_spike_analysis(seed)
    log.info(
        f"Phase 4 complete: {len(spike_result.get('spike_dates', []))} spikes detected"
    )

    # ── Phase 5: Dashboard & Deploy ───────────────────────────────────────────
    log.info(">>> PHASE 5: Dashboard Generation & GitHub Pages Deployment")

    if is_test or args.skip_deploy:
        from phase5_dashboard import generate_dashboard
        dashboard_path = generate_dashboard(seed, cluster_result, spike_result, date_range)
        url = f"file://{dashboard_path.resolve()}"
        log.info(f"Local dashboard: {url}")
    else:
        from phase5_dashboard import run_phase5
        url = run_phase5(seed, cluster_result, spike_result, date_range)

    log.info("=" * 60)
    log.info(f"Pipeline COMPLETE  |  seed='{seed}'  |  Dashboard: {url}")
    log.info("=" * 60)

    print(f"\n{'='*60}")
    print(f"  Pipeline Complete!")
    print(f"  키워드  : {seed}")
    print(f"  수집기간: {date_range}")
    print(f"  수집건수: {total_rows}건")
    print(f"  군집 수 : {len(cluster_result.get('clusters', []))}개")
    print(f"  폭증감지: {len(spike_result.get('spike_dates', []))}일")
    print(f"\n  Dashboard: {url}")
    print(f"{'='*60}\n")

    return url


if __name__ == "__main__":
    main()
