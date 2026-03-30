"""
config.py — Centralised configuration & environment loading.
All API keys and settings are read from .env — no hardcoding.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from the project root
_ENV_PATH = Path(__file__).parent / ".env"
load_dotenv(dotenv_path=_ENV_PATH, override=False)


def _require(key: str) -> str:
    """Return env var value; raise clear error if missing."""
    val = os.getenv(key, "").strip()
    if not val:
        raise EnvironmentError(
            f"Missing required environment variable '{key}'. "
            f"Please set it in your .env file (see .env.example)."
        )
    return val


def _optional(key: str, default: str = "") -> str:
    return os.getenv(key, default).strip()


# ── API keys ──────────────────────────────────────────────
GROK_API_KEY: str = _optional("GROK_API_KEY")
GEMINI_API_KEY: str = _optional("GEMINI_API_KEY")
NAVER_CLIENT_ID: str = _optional("NAVER_CLIENT_ID")
NAVER_CLIENT_SECRET: str = _optional("NAVER_CLIENT_SECRET")
YOUTUBE_API_KEY: str = _optional("YOUTUBE_API_KEY")
GITHUB_TOKEN: str = _optional("GITHUB_TOKEN")
GITHUB_USERNAME: str = _optional("GITHUB_USERNAME")

# ── Pipeline settings ─────────────────────────────────────
DATA_DIR = Path(__file__).parent / "data"
DATA_DIR.mkdir(exist_ok=True)

DASHBOARD_DIR = Path(__file__).parent / "dashboard"
DASHBOARD_DIR.mkdir(exist_ok=True)

CSV_PATH = DATA_DIR / "collected.csv"
LOG_PATH = Path(__file__).parent / "pipeline.log"

# Crawler limits
NAVER_DISPLAY = 100         # items per query (페이지네이션 시 1페이지 크기)
YOUTUBE_MAX_RESULTS = 10    # videos per query
YOUTUBE_COMMENTS_PER_VIDEO = 20  # comments per video

# Gemini model
GEMINI_MODEL = "gemini-2.5-flash"

# Spike detection
SPIKE_WINDOW = 3            # rolling window (days)
SPIKE_MULTIPLIER = 2.0      # threshold multiplier above moving avg

# Retry settings
RETRY_ATTEMPTS = 3
RETRY_WAIT_SECONDS = 2
