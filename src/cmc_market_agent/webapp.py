"""Local demo chat UI so judges can see the agent work."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .chat import handle_chat
from .config import web_dir
from .tools import TOOL_SPECS, MarketDesk

desk = MarketDesk()
app = FastAPI(title="CMC Market Desk", version="0.1.0")


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    history: list[dict[str, str]] = Field(default_factory=list)


class ToolRequest(BaseModel):
    arguments: dict[str, Any] = Field(default_factory=dict)


@app.get("/")
def index() -> FileResponse:
    page = web_dir() / "index.html"
    if not page.is_file():
        raise HTTPException(500, "web/index.html is missing")
    return FileResponse(page)


@app.get("/api/status")
def status() -> dict[str, Any]:
    return {
        "project": "CMC Market Desk",
        "track": "AI Agents and Automation",
        "hackathon": "Build with CMC: API Hackathon, Round 2",
        **desk.status(),
    }


@app.get("/api/tools")
def tools() -> dict[str, Any]:
    return {"tools": TOOL_SPECS}


@app.post("/api/chat")
def chat(request: ChatRequest) -> dict[str, Any]:
    return handle_chat(request.message, desk=desk, history=request.history)


@app.post("/api/tools/{name}")
def invoke(name: str, request: ToolRequest) -> dict[str, Any]:
    result = desk.call(name, request.arguments)
    if result.get("error") == f"Unknown tool: {name}":
        raise HTTPException(404, result["error"])
    return result


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
