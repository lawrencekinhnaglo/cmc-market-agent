#!/usr/bin/env python3
"""Capture a redacted Pro API request/response once CMC_API_KEY is set.

The key is read from the environment only. It is never printed or written.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from cmc_market_agent.cmc_client import CmcClient
from cmc_market_agent.config import DataMode, get_api_key, project_root


def main() -> int:
    if not get_api_key():
        print("CMC_API_KEY is not set. Refusing to invent a response.")
        return 1
    client = CmcClient(mode=DataMode.PRO)
    payload = client.quotes_latest(symbol="BTC,ETH", convert="USD", skip_invalid=True)
    meta = payload.pop("_meta", {})
    evidence = {
        "label": "REDACTED real Pro API call — paste-ready for the README evidence section",
        "captured_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
        "request": {
            "method": "GET",
            "url": "https://pro-api.coinmarketcap.com/v3/cryptocurrency/quotes/latest",
            "params": meta.get("params"),
            "headers": {
                "Accept": "application/json",
                "X-CMC_PRO_API_KEY": "[REDACTED]",
            },
        },
        "response_status": payload.get("status"),
        "response_data_excerpt": (payload.get("data") or [])[:2],
    }
    dest = project_root() / "evidence" / "pro-api-placeholder" / "REDACTED_PRO_QUOTES_LATEST.json"
    dest.write_text(json.dumps(evidence, indent=2, default=str) + "\n")
    print(f"Wrote redacted evidence to {dest}")
    print("The API key was not written to this file.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
