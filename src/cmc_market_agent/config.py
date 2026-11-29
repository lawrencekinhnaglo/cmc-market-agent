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


_DOTENV_MTIME: float | None = None


def load_local_env() -> None:
    """Load a gitignored repo-root .env into os.environ.

    Existing environment variables always win. Values are never logged or returned.
    A later write to .env is picked up on the next call; an unchanged file is not
    reapplied, so an explicit unset in the process environment sticks.
    """
    global _DOTENV_MTIME
    path = project_root() / ".env"
    if not path.is_file():
        return
    try:
        mtime = path.stat().st_mtime
    except OSError:
        return
    if _DOTENV_MTIME is not None and mtime <= _DOTENV_MTIME:
        return
    try:
        raw_lines = path.read_text().splitlines()
    except OSError:
        return
    for line in raw_lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("export "):
            stripped = stripped[7:].strip()
        if "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        key = key.strip()
        if not key or not key.replace("_", "").isalnum() or key[0].isdigit():
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
            value = value[1:-1]
        if key not in os.environ:
            os.environ[key] = value
    _DOTENV_MTIME = mtime


def get_api_key() -> str | None:
    # Do not load a developer .env while tests are running; tests control the env themselves.
    if not os.environ.get("PYTEST_CURRENT_TEST"):
        load_local_env()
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
