"""CLI: serve the demo UI, run the MCP server, or call a tool."""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any

from .chat import handle_chat
from .formatters import format_tool_result
from .tools import TOOL_SPECS, MarketDesk


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cmc-market-agent",
        description="CMC Market Desk — MCP server and demo chat for the CoinMarketCap API Hackathon.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    serve = sub.add_parser("serve", help="Run the local demo chat UI")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8787)

    sub.add_parser("mcp", help="Run the MCP server on stdio")

    call = sub.add_parser("call", help="Invoke a tool and print JSON")
    call.add_argument("tool", choices=[spec["name"] for spec in TOOL_SPECS])
    call.add_argument("--arg", action="append", default=[], metavar="KEY=VALUE", help="Tool argument (repeatable)")
    call.add_argument("--pretty", action="store_true", help="Also print a human-readable summary")

    chat = sub.add_parser("chat", help="Ask one question via the intent router (or LLM if configured)")
    chat.add_argument("message")

    sub.add_parser("status", help="Show data mode and configured tools")

    args = parser.parse_args(argv)
    if args.command == "serve":
        return _serve(args.host, args.port)
    if args.command == "mcp":
        from .mcp_server import run

        run()
        return 0
    if args.command == "status":
        print(json.dumps(MarketDesk().status(), indent=2))
        return 0
    if args.command == "chat":
        result = handle_chat(args.message)
        print(result["reply"])
        return 0

    arguments = _parse_args(args.arg)
    result = MarketDesk().call(args.tool, arguments)
    print(json.dumps(result, indent=2, default=str))
    if args.pretty:
        print("\n" + format_tool_result(result))
    return 0 if result.get("ok") else 1


def _serve(host: str, port: int) -> int:
    import uvicorn

    from .webapp import app

    uvicorn.run(app, host=host, port=port, log_level="info")
    return 0


def _parse_args(pairs: list[str]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for item in pairs:
        if "=" not in item:
            raise SystemExit(f"Expected KEY=VALUE, got {item!r}")
        key, value = item.split("=", 1)
        out[key] = _coerce(value)
    return out


def _coerce(value: str) -> Any:
    lowered = value.lower()
    if lowered in {"true", "false"}:
        return lowered == "true"
    try:
        if "." in value:
            return float(value)
        return int(value)
    except ValueError:
        return value


if __name__ == "__main__":
    # Keep the process from inheriting a stray key in argv debug paths.
    sys.exit(main())
