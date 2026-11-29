"""Runtime configuration. The Pro API key is read only from CMC_API_KEY."""

from __future__ import annotations

import os
from enum import Enum
from pathlib import Path

PRO_API_BASE = "https://pro-api.coinmarketcap.com"
KEYLESS_API_BASE = "https://pro-api.coinmarketcap.com/public-api"
USER_AGENT = "cmc-market-desk/0.1 (CMC API Hackathon Round 2)"

# Header name required by the Pro API. We never log this header's value.
API_KEY_HEADER = "X-CMC_PRO_API_KEY"
API_KEY_ENV = "CMC_API_KEY"


class DataMode(str, Enum):
    PRO = "pro"
    KEYLESS = "keyless"
    FIXTURES = "fixtures"


def project_root() -> Path:
    """Return the repo root whether the package is installed or run from source."""
    here = Path(__file__).resolve()
    for candidate in (here.parents[2], here.parents[1], Path.cwd()):
        if (candidate / "fixtures" / "manifest.json").is_file():
            return candidate
    return Path.cwd()


def fixtures_dir() -> Path:
    return project_root() / "fixtures"


def web_dir() -> Path:
    return project_root() / "web"


def get_api_key() -> str | None:
    key = os.environ.get(API_KEY_ENV, "").strip()
    return key or None


def resolve_data_mode() -> DataMode:
    if os.environ.get("CMC_USE_FIXTURES", "").strip().lower() in {"1", "true", "yes", "on"}:
        return DataMode.FIXTURES
    explicit = os.environ.get("CMC_DATA_MODE", "").strip().lower()
    if explicit in {item.value for item in DataMode}:
        if explicit == DataMode.PRO.value and not get_api_key():
            raise RuntimeError(
                "CMC_DATA_MODE=pro requires CMC_API_KEY to be set. "
                "Leave the mode unset to fall back to fixtures, or set CMC_DATA_MODE=fixtures."
            )
        return DataMode(explicit)
    return DataMode.PRO if get_api_key() else DataMode.FIXTURES


def llm_settings() -> dict:
    return {
        "api_key": os.environ.get("OPENAI_API_KEY", "").strip() or None,
        "base_url": os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
        "model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
    }
