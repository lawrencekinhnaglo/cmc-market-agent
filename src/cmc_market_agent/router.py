"""Deterministic intent router so the demo chat works without an LLM key."""

from __future__ import annotations

import re
from typing import Any

# Words that look like tickers but are not.
_STOP = {
    "USD", "USDT", "USDC", "THE", "AND", "FOR", "TOP", "GET", "SHOW", "WHAT", "WHATS",
    "HOW", "WHY", "WHO", "ARE", "IS", "IT", "TO", "IN", "ON", "OF", "OR", "MY", "ME",
    "A", "AN", "VS", "CAP", "MCAP", "ALL", "NEW", "NOW", "TODAY", "LATEST", "PRICE",
    "PRICES", "QUOTE", "QUOTES", "MARKET", "MARKETS", "DATA", "BRIEF", "DESK", "HELP",
    "GAINERS", "LOSERS", "VOLUME", "CHANGE", "PERCENT", "OVERVIEW", "CONTEXT", "FEAR",
    "GREED", "ALTCOIN", "SEASON", "SCREEN", "SCREENER", "LIST", "LISTINGS", "TELL",
    "ABOUT", "CONVERT", "CONVERSION", "AMOUNT", "FROM", "INTO", "WITH", "THIS", "THAT",
}

_KNOWN = {
    "BTC": "BTC", "BITCOIN": "BTC",
    "ETH": "ETH", "ETHEREUM": "ETH", "ETHER": "ETH",
    "SOL": "SOL", "SOLANA": "SOL",
    "XRP": "XRP",
    "BNB": "BNB",
    "DOGE": "DOGE", "DOGECOIN": "DOGE",
    "ADA": "ADA", "CARDANO": "ADA",
    "TRX": "TRX", "TRON": "TRX",
    "LINK": "LINK", "CHAINLINK": "LINK",
    "XMR": "XMR", "MONERO": "XMR",
    "ZEC": "ZEC", "ZCASH": "ZEC",
    "HYPE": "HYPE", "HYPERLIQUID": "HYPE",
    "LEO": "LEO",
    "USDT": "USDT", "TETHER": "USDT",
    "USDC": "USDC",
}

_TAG_WORDS = {
    "defi": "defi",
    "de-fi": "defi",
    "layer-1": "layer-1",
    "layer 1": "layer-1",
    "layer1": "layer-1",
    "meme": "meme",
    "memes": "meme",
    "pow": "pow",
    "proof of work": "pow",
    "pos": "pos",
    "ai": "ai-big-data",
    "store of value": "store-of-value",
}


def route(message: str) -> list[dict[str, Any]]:
    text = (message or "").strip()
    if not text:
        return []
    lower = text.lower()

    amount = _extract_amount_conversion(text)
    if amount:
        return [amount]

    if _wants_brief(lower) and not _wants_profile(lower):
        symbols = _extract_symbols(text)
        args: dict[str, Any] = {}
        if symbols:
            args["symbols"] = ",".join(symbols)
        return [{"name": "market_brief", "arguments": args}]

    if _wants_backdrop(lower) and not _extract_symbols(text):
        return [{"name": "get_market_backdrop", "arguments": {}}]

    screen = _screen_intent(lower, text)
    if screen:
        return [screen]

    if _wants_profile(lower):
        symbols = _extract_symbols(text)
        if symbols:
            return [{"name": "get_asset_profile", "arguments": {"symbol": symbols[0]}}]
        slug = _extract_slug(text)
        if slug:
            return [{"name": "get_asset_profile", "arguments": {"slug": slug}}]

    symbols = _extract_symbols(text)
    if symbols:
        return [{"name": "get_quotes", "arguments": {"symbols": ",".join(symbols)}}]

    if _wants_backdrop(lower):
        return [{"name": "get_market_backdrop", "arguments": {}}]

    # Default: a short desk brief, which is more useful than a dead end.
    return [{"name": "market_brief", "arguments": {}}]


def _wants_brief(lower: str) -> bool:
    return any(word in lower for word in (
        "brief", "overview", "what's going on", "whats going on", "what is going on",
        "how is the market", "how's the market", "hows the market", "market today",
        "desk brief", "summarize the market", "market summary",
    ))


def _wants_backdrop(lower: str) -> bool:
    return any(word in lower for word in (
        "fear and greed", "fear & greed", "fear greed",
        "altcoin season", "alt season",
        "dominance", "global market", "market cap of crypto",
        "backdrop", "sentiment", "market context", "market-wide",
    ))


def _wants_profile(lower: str) -> bool:
    return any(word in lower for word in (
        "tell me about", "what is ", "what's ", "whats ", "who is ",
        "profile", "description of", "website for", "about ",
    )) and not any(word in lower for word in ("what is the price", "what's the price", "whats the price"))


def _screen_intent(lower: str, text: str) -> dict[str, Any] | None:
    tag = next((slug for word, slug in _TAG_WORDS.items() if re.search(rf"\b{re.escape(word)}\b", lower)), None)
    limit = 10
    limit_match = re.search(r"\btop\s+(\d{1,2})\b", lower)
    if limit_match:
        limit = max(1, min(int(limit_match.group(1)), 50))

    sort = None
    sort_dir = "desc"
    if any(word in lower for word in ("gainer", "gainers", "best performer", "pumped", "up the most")):
        sort, sort_dir = "percent_change_24h", "desc"
    elif any(word in lower for word in ("loser", "losers", "down the most", "dumped", "worst")):
        sort, sort_dir = "percent_change_24h", "asc"
    elif any(word in lower for word in ("by volume", "highest volume", "most traded", "volume leaders")):
        sort = "volume_24h"
    elif any(word in lower for word in ("newest", "recently added", "newly added")):
        sort = "date_added"
    elif any(word in lower for word in ("screener", "listings", "top coins", "by market cap", "largest coins", "rankings")):
        sort = "market_cap"
    elif tag:
        sort = "market_cap"

    if not sort:
        return None
    args: dict[str, Any] = {"sort": sort, "sort_dir": sort_dir, "limit": limit}
    if tag:
        args["tag"] = tag
    # "Top gainers/losers" in chat defaults to a modest 24h volume floor so the
    # demo is not dominated by illiquid +billions-% names. The unfiltered
    # listings sort remains available when the user asks for it, or via the
    # screen_listings tool without volume_24h_min.
    wants_unfiltered = any(
        phrase in lower
        for phrase in (
            "unfiltered",
            "no volume filter",
            "without a volume filter",
            "including illiquid",
            "any volume",
            "zero volume",
        )
    )
    if sort == "percent_change_24h" and not wants_unfiltered:
        args["volume_24h_min"] = 100_000
    return {"name": "screen_listings", "arguments": args}


def _extract_amount_conversion(text: str) -> dict[str, Any] | None:
    lower = text.lower()
    if "convert" not in lower and " worth of " not in lower and " into " not in lower:
        # still allow "how much is 2 btc in usd"
        if not re.search(r"\bhow much (is|are)\b", lower):
            return None
    target_pat = r"([A-Za-z]{2,10}(?:\s*(?:,|and|&)\s*[A-Za-z]{2,10})*)"
    match = re.search(
        rf"(\d+(?:\.\d+)?)\s*([A-Za-z]{{2,10}})\s+(?:to|into|in)\s+{target_pat}",
        text,
        re.I,
    )
    if not match:
        match = re.search(
            rf"(?:convert|how much (?:is|are))\s+(\d+(?:\.\d+)?)\s*([A-Za-z]{{2,10}})(?:\s+(?:to|into|in)\s+{target_pat})?",
            text,
            re.I,
        )
    if not match:
        return None
    amount = float(match.group(1))
    source = _KNOWN.get(match.group(2).upper(), match.group(2).upper())
    raw_target = match.group(3) if match.lastindex and match.group(3) else "USD"
    parts = re.split(r"\s*(?:,|and|&)\s*", raw_target, flags=re.I)
    target = ",".join(_KNOWN.get(part.strip().upper(), part.strip().upper()) for part in parts if part.strip())
    return {"name": "convert_amount", "arguments": {"amount": amount, "symbol": source, "convert": target}}


def _extract_symbols(text: str) -> list[str]:
    found: list[str] = []

    def add(symbol: str) -> None:
        symbol = symbol.upper()
        symbol = _KNOWN.get(symbol, symbol)
        if symbol not in found:
            found.append(symbol)

    for match in re.finditer(r"\$([A-Za-z]{2,10})", text):
        add(match.group(1))
    for word, symbol in _KNOWN.items():
        if re.search(rf"\b{re.escape(word)}\b", text, re.I):
            add(symbol)
    for match in re.finditer(r"\b([A-Z]{2,6})\b", text):
        token = match.group(1)
        if token not in _STOP:
            add(token)
    return found


def _extract_slug(text: str) -> str | None:
    match = re.search(r"\babout\s+([a-z0-9-]{3,30})\b", text.lower())
    if match:
        return match.group(1)
    return None
