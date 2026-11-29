#!/usr/bin/env python3
"""Capture redacted Pro API request/response once CMC_API_KEY is set.

The key is read from the environment (or a gitignored .env) only.
It is never printed, logged, or written. Any accidental occurrence of the
key in a response body is replaced with [REDACTED] before the file is saved.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from cmc_market_agent.cmc_client import CmcApiError, CmcClient
from cmc_market_agent.config import DataMode, get_api_key, load_local_env, project_root

PRO_BASE = "https://pro-api.coinmarketcap.com"


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _redact(obj: Any, secret: str) -> Any:
    """Drop any occurrence of the secret from a JSON-serializable object."""
    text = json.dumps(obj, default=str)
    if secret and secret in text:
        text = text.replace(secret, "[REDACTED]")
    return json.loads(text)


def _write(name: str, evidence: dict[str, Any], secret: str) -> Path:
    dest = project_root() / "evidence" / "pro-api-placeholder" / name
    dest.write_text(json.dumps(_redact(evidence, secret), indent=2, default=str) + "\n")
    # Confirm the file does not contain the secret without printing it.
    saved = dest.read_text()
    if secret and secret in saved:
        dest.unlink(missing_ok=True)
        raise RuntimeError(f"Refusing to leave an unredacted secret in {dest.name}")
    print(f"Wrote redacted evidence to {dest}")
    return dest


def _base_evidence(path: str, params: dict[str, Any] | None, payload: dict[str, Any] | None, error: str | None = None) -> dict[str, Any]:
    meta = (payload or {}).pop("_meta", {}) if payload else {}
    status = (payload or {}).get("status") if payload else None
    data = (payload or {}).get("data") if payload else None
    excerpt: Any = None
    if isinstance(data, list):
        # Listings evidence should show the requested rows (limit=5), not a 2-row slice.
        cap = 5 if path.endswith("/listings/latest") else 2
        excerpt = data[:cap]
    elif isinstance(data, dict):
        # Keep a short excerpt: first two keys for map-shaped payloads.
        keys = list(data.keys())[:2]
        excerpt = {key: data[key] for key in keys}
    return {
        "label": "REDACTED real Pro API call — paste-ready for the README evidence section",
        "captured_at_utc": _utc_now(),
        "request": {
            "method": "GET",
            "url": f"{PRO_BASE}{path}",
            "params": params if params is not None else meta.get("params"),
            "headers": {
                "Accept": "application/json",
                "X-CMC_PRO_API_KEY": "[REDACTED]",
            },
        },
        "ok": error is None,
        "error": error,
        "response_status": status,
        "response_data_excerpt": excerpt,
    }


def main() -> int:
    load_local_env()
    secret = get_api_key()
    if not secret:
        print("CMC_API_KEY is not set. Refusing to invent a response.")
        return 1

    client = CmcClient(mode=DataMode.PRO)
    calls: list[tuple[str, str, dict[str, Any], Callable[[], dict[str, Any]]]] = [
        (
            "REDACTED_PRO_QUOTES_LATEST.json",
            "/v3/cryptocurrency/quotes/latest",
            {"symbol": "BTC,ETH", "convert": "USD", "skip_invalid": "true"},
            lambda: client.quotes_latest(symbol="BTC,ETH", convert="USD", skip_invalid=True),
        ),
        (
            "REDACTED_PRO_LISTINGS_LATEST.json",
            "/v3/cryptocurrency/listings/latest",
            {"sort": "percent_change_24h", "sort_dir": "desc", "limit": 5, "convert": "USD"},
            lambda: client.listings_latest(
                sort="percent_change_24h", sort_dir="desc", limit=5, convert="USD"
            ),
        ),
        (
            "REDACTED_PRO_INFO.json",
            "/v2/cryptocurrency/info",
            {"id": "1,1027"},
            lambda: client.cryptocurrency_info(id="1,1027"),
        ),
        (
            "REDACTED_PRO_GLOBAL_METRICS.json",
            "/v1/global-metrics/quotes/latest",
            {"convert": "USD"},
            lambda: client.global_metrics(convert="USD"),
        ),
        (
            "REDACTED_PRO_FEAR_AND_GREED.json",
            "/v3/fear-and-greed/latest",
            {},
            lambda: client.fear_and_greed(),
        ),
        (
            "REDACTED_PRO_ALTCOIN_SEASON.json",
            "/v1/altcoin-season-index/latest",
            {},
            lambda: client.altcoin_season(),
        ),
        (
            "REDACTED_PRO_PRICE_CONVERSION.json",
            "/v2/tools/price-conversion",
            {"amount": 1, "symbol": "BTC", "convert": "USD,ETH"},
            lambda: client.price_conversion(amount=1, symbol="BTC", convert="USD,ETH"),
        ),
    ]

    had_error = False
    quotes_ok = False
    for name, path, params, invoker in calls:
        try:
            payload = invoker()
            status = (payload.get("status") or {}).get("error_code")
            httpish = str(status) == "0"
            evidence = _base_evidence(path, params, payload)
            _write(name, evidence, secret)
            if path == "/v3/cryptocurrency/quotes/latest":
                quotes_ok = httpish and evidence.get("ok") is True
        except CmcApiError as exc:
            had_error = True
            evidence = _base_evidence(
                path,
                params,
                None,
                error=(
                    f"CmcApiError status_code={exc.status_code} error_code={exc.error_code}: {exc}"
                ),
            )
            # The exception message is constructed by the client and must not contain the key;
            # still redact before write.
            _write(name, evidence, secret)
            print(f"Call to {path} failed; wrote a redacted error record.", file=sys.stderr)
            if path == "/v3/cryptocurrency/quotes/latest":
                quotes_ok = False

    print("The API key was not written to these files.")
    if not quotes_ok:
        print("The primary quotes/latest Pro call did not succeed.", file=sys.stderr)
        return 1
    return 1 if had_error else 0


if __name__ == "__main__":
    raise SystemExit(main())
