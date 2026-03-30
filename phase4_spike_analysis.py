"""
phase4_spike_analysis.py
— Reads the CSV, builds a daily time series of collection volume.
— Detects spikes where daily count > moving_avg * SPIKE_MULTIPLIER.
— For each spike day, sends the raw texts to Gemini for root-cause analysis.
— Returns a dict with time-series data and spike annotations.
"""

import json
import re
from datetime import date

import pandas as pd
import numpy as np
from tenacity import retry, stop_after_attempt, wait_fixed, retry_if_exception_type

import config
from logger import get_logger

log = get_logger("phase4")


# ── Time-series builder ───────────────────────────────────────────────────────

def build_timeseries(csv_path=None) -> pd.DataFrame:
    """Return daily counts DataFrame: [date, count]."""
    path = csv_path or config.CSV_PATH
    df = pd.read_csv(path, dtype=str).fillna("")
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"])

    daily = (
        df.groupby(df["date"].dt.date)
        .size()
        .reset_index(name="count")
        .rename(columns={"date": "date"})
    )
    daily = daily.sort_values("date").reset_index(drop=True)
    log.info(f"Time series built: {len(daily)} days, {daily['count'].sum()} total rows")
    return daily


# ── Spike detector ────────────────────────────────────────────────────────────

def detect_spikes(daily: pd.DataFrame) -> list[str]:
    """
    Return list of ISO date strings where count > rolling_mean * SPIKE_MULTIPLIER.
    Requires at least SPIKE_WINDOW+1 data points; otherwise returns empty list.
    """
    if len(daily) <= config.SPIKE_WINDOW:
        log.info("Not enough days for spike detection — skipping.")
        return []

    daily = daily.copy()
    daily["rolling_mean"] = (
        daily["count"]
        .shift(1)
        .rolling(window=config.SPIKE_WINDOW, min_periods=1)
        .mean()
    )
    daily["is_spike"] = daily["count"] > (
        daily["rolling_mean"] * config.SPIKE_MULTIPLIER
    )

    spike_dates = daily.loc[daily["is_spike"], "date"].tolist()
    spike_dates = [str(d) for d in spike_dates]
    log.info(f"Spikes detected on: {spike_dates}")
    return spike_dates


# ── Gemini root-cause analysis ────────────────────────────────────────────────

@retry(
    stop=stop_after_attempt(config.RETRY_ATTEMPTS),
    wait=wait_fixed(config.RETRY_WAIT_SECONDS),
    retry=retry_if_exception_type(Exception),
    reraise=True,
)
def _call_gemini_root_cause(date_str: str, texts: list[str]) -> dict:
    import google.generativeai as genai

    genai.configure(api_key=config.GEMINI_API_KEY)
    model = genai.GenerativeModel(config.GEMINI_MODEL)

    sample = "\n".join(f"- {t}" for t in texts[:30])  # cap at 30 texts
    prompt = (
        f"On {date_str}, social media data collection spiked significantly.\n"
        f"Here are sample texts collected on that day:\n\n{sample}\n\n"
        f"Analyze and identify: What was the decisive event or trigger that caused "
        f"this spike? Provide a concise JSON response (no markdown):\n"
        f'{{"date": "{date_str}", "trigger": "<main cause in Korean>", '
        f'"explanation": "<2-3 sentence explanation in Korean>", '
        f'"keywords": ["<keyword1>", "<keyword2>", "<keyword3>"]}}'
    )

    log.info(f"[Gemini] Root-cause analysis for spike on {date_str}")
    response = model.generate_content(prompt)
    raw = response.text.strip()
    log.debug(f"[Gemini] Root-cause raw: {raw[:300]}")

    cleaned = re.sub(r"```(?:json)?", "", raw).strip().rstrip("`").strip()
    return json.loads(cleaned)


def run_spike_analysis(seed: str) -> dict:
    """
    Main entry point for Phase 4.
    Returns dict with keys: timeseries, spike_dates, spike_reports.
    """
    daily = build_timeseries()
    spike_dates = detect_spikes(daily)

    # Load full CSV for per-day text lookup
    df_all = pd.read_csv(config.CSV_PATH, dtype=str).fillna("")
    df_all["date"] = pd.to_datetime(df_all["date"], errors="coerce").dt.date.astype(str)

    spike_reports = []
    for d in spike_dates:
        day_texts = df_all.loc[df_all["date"] == d, "text"].tolist()
        if not day_texts:
            continue
        try:
            report = _call_gemini_root_cause(d, day_texts)
            spike_reports.append(report)
        except Exception as exc:
            log.error(f"Root-cause analysis failed for {d}: {exc}")
            spike_reports.append({
                "date": d,
                "trigger": "분석 실패",
                "explanation": str(exc),
                "keywords": [],
            })

    # Convert daily DataFrame to serialisable list
    timeseries_data = [
        {"date": str(row["date"]), "count": int(row["count"])}
        for _, row in daily.iterrows()
    ]

    # 출처별 일별 시계열 (대시보드 출처 분리 표시용)
    timeseries_by_source = {}
    for platform in df_all["platform"].unique():
        plat_df = df_all[df_all["platform"] == platform].copy()
        plat_daily = (
            plat_df.groupby("date").size().reset_index(name="count")
        )
        timeseries_by_source[platform] = [
            {"date": str(row["date"]), "count": int(row["count"])}
            for _, row in plat_daily.iterrows()
        ]

    result = {
        "timeseries": timeseries_data,
        "timeseries_by_source": timeseries_by_source,
        "spike_dates": spike_dates,
        "spike_reports": spike_reports,
        "total_collected": int(daily["count"].sum().item()),
    }

    # Save result
    out_path = config.DATA_DIR / "spike_result.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    log.info(f"Spike analysis saved to {out_path}")

    return result


# ── CLI test ──────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys

    seed = sys.argv[1] if len(sys.argv) > 1 else "초등 AI 교육"
    result = run_spike_analysis(seed)
    print(json.dumps(result, ensure_ascii=False, indent=2))
