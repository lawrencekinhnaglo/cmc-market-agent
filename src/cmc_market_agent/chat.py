"""Shared chat orchestration used by the demo UI and the CLI."""

from __future__ import annotations

from typing import Any

from .formatters import format_tool_result
from .llm import chat_with_llm, llm_available
from .router import route
from .tools import MarketDesk


def handle_chat(
    message: str,
    *,
    desk: MarketDesk | None = None,
    history: list[dict[str, str]] | None = None,
    prefer_llm: bool = True,
) -> dict[str, Any]:
    desk = desk or MarketDesk()
    if prefer_llm and llm_available():
        try:
            return {**chat_with_llm(desk, message, history), "data_mode": desk.client.mode.value}
        except Exception as exc:  # noqa: BLE001 — fall back to the local router
            routed = _routed_chat(desk, message)
            routed["llm_error"] = str(exc)
            routed["router"] = "intent-router-after-llm-error"
            return routed
    return _routed_chat(desk, message)


def _routed_chat(desk: MarketDesk, message: str) -> dict[str, Any]:
    planned = route(message)
    tool_runs = []
    replies = []
    for call in planned:
        result = desk.call(call["name"], call.get("arguments") or {})
        tool_runs.append({"name": call["name"], "arguments": call.get("arguments") or {}, "result": result})
        replies.append(format_tool_result(result))
    reply = "\n\n".join(replies) if replies else "Ask me for a quote, a screener, a conversion, or a market brief."
    return {
        "reply": reply,
        "tool_runs": tool_runs,
        "router": "intent-router",
        "data_mode": desk.client.mode.value,
    }
