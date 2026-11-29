"""Optional OpenAI-compatible tool-calling loop for the demo chat."""

from __future__ import annotations

import json
from typing import Any

import httpx

from .config import llm_settings
from .formatters import format_tool_result
from .tools import MarketDesk, tool_openai_schemas

SYSTEM_PROMPT = """You are Market Desk, a careful crypto market-data agent.
You answer using CoinMarketCap data returned by your tools. You do not invent prices.
If a tool result includes a fixture disclaimer, repeat clearly that the figures are from a frozen snapshot, not live prices.
When tickers collide, mention the canonical asset and that other listings share the ticker.
Be concise, specific, and useful to a person checking the market. This is not financial advice.
Name the CMC endpoints you used when it helps the user trust the answer.
"""


def llm_available() -> bool:
    return bool(llm_settings()["api_key"])


def chat_with_llm(desk: MarketDesk, user_message: str, history: list[dict[str, str]] | None = None) -> dict[str, Any]:
    settings = llm_settings()
    if not settings["api_key"]:
        raise RuntimeError("OPENAI_API_KEY is not set")

    messages: list[dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}]
    for item in history or []:
        role = item.get("role")
        content = item.get("content")
        if role in {"user", "assistant"} and content:
            messages.append({"role": role, "content": content})
    messages.append({"role": "user", "content": user_message})

    tool_runs: list[dict[str, Any]] = []
    model = settings["model"]
    url = f"{settings['base_url']}/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings['api_key']}",
        "Content-Type": "application/json",
    }

    for _ in range(4):
        body = {
            "model": model,
            "messages": messages,
            "tools": tool_openai_schemas(),
            "tool_choice": "auto",
            "temperature": 0.2,
        }
        with httpx.Client(timeout=60.0) as client:
            response = client.post(url, headers=headers, json=body)
        if response.status_code >= 400:
            raise RuntimeError(f"LLM HTTP {response.status_code}: {response.text[:300]}")
        message = response.json()["choices"][0]["message"]
        tool_calls = message.get("tool_calls") or []
        if not tool_calls:
            return {
                "reply": message.get("content") or "",
                "tool_runs": tool_runs,
                "router": "llm",
                "model": model,
            }
        messages.append(message)
        for call in tool_calls:
            name = call["function"]["name"]
            try:
                arguments = json.loads(call["function"].get("arguments") or "{}")
            except json.JSONDecodeError:
                arguments = {}
            result = desk.call(name, arguments)
            tool_runs.append({"name": name, "arguments": arguments, "result": result})
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.get("id"),
                    "content": json.dumps(result, default=str)[:12000],
                }
            )

    fallback = "\n\n".join(format_tool_result(item["result"]) for item in tool_runs) or "No reply."
    return {"reply": fallback, "tool_runs": tool_runs, "router": "llm-fallback", "model": model}
