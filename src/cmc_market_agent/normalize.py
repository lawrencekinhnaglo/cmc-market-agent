"""Normalize CMC response quirks (v3 quote arrays vs v1 currency maps, mixed tags, etc.)."""

from __future__ import annotations

from typing import Any


def status_ok(payload: dict[str, Any] | None) -> bool:
    if not payload or "status" not in payload:
        return False
    code = payload["status"].get("error_code")
    return str(code) == "0"


def status_message(payload: dict[str, Any] | None) -> str:
    if not payload or "status" not in payload:
        return "Unknown CMC API error"
    status = payload["status"]
    msg = status.get("error_message") or ""
    code = status.get("error_code")
    return f"CMC error_code={code}: {msg}".strip() if msg else f"CMC error_code={code}"


def quote_map(quote: Any) -> dict[str, dict[str, Any]]:
    """Return {currency_symbol: quote_object} from a v3 list or a v1/v2 map."""
    if not quote:
        return {}
    if isinstance(quote, list):
        out: dict[str, dict[str, Any]] = {}
        for item in quote:
            if not isinstance(item, dict):
                continue
            symbol = item.get("symbol")
            if symbol:
                out[str(symbol).upper()] = item
        return out
    if isinstance(quote, dict):
        if "price" in quote or "amount" in quote:
            symbol = str(quote.get("symbol") or "USD").upper()
            return {symbol: quote}
        return {str(key).upper(): value for key, value in quote.items() if isinstance(value, dict)}
    return {}


def pick_quote(asset: dict[str, Any], convert: str = "USD") -> dict[str, Any] | None:
    quotes = quote_map(asset.get("quote"))
    if not quotes:
        return None
    wanted = convert.upper()
    if wanted in quotes:
        return quotes[wanted]
    return next(iter(quotes.values()), None)


def tag_slugs(tags: Any) -> list[str]:
    if not tags:
        return []
    slugs: list[str] = []
    for tag in tags:
        if isinstance(tag, str):
            slugs.append(tag)
        elif isinstance(tag, dict):
            slugs.append(str(tag.get("slug") or tag.get("name") or "").strip())
    return [item for item in slugs if item]


def is_active(asset: dict[str, Any]) -> bool:
    value = asset.get("is_active", 1)
    return value not in {0, "0", False}


def has_price(asset: dict[str, Any], convert: str = "USD") -> bool:
    quote = pick_quote(asset, convert)
    return bool(quote and quote.get("price") is not None)


def rank_tuple(asset: dict[str, Any], convert: str = "USD") -> tuple:
    rank = asset.get("cmc_rank")
    rank_score = rank if isinstance(rank, int) else 10**9
    return (
        0 if is_active(asset) else 1,
        0 if has_price(asset, convert) else 1,
        rank_score,
        int(asset.get("id") or 0),
    )


def select_canonical(matches: list[dict[str, Any]], convert: str = "USD") -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    if not matches:
        return None, []
    ordered = sorted(matches, key=lambda item: rank_tuple(item, convert))
    return ordered[0], ordered[1:]


def as_asset_list(data: Any) -> list[dict[str, Any]]:
    if data is None:
        return []
    if isinstance(data, list):
        return [item for item in data if isinstance(item, dict)]
    if isinstance(data, dict):
        return [item for item in data.values() if isinstance(item, dict)]
    return []


def summarize_asset(asset: dict[str, Any], convert: str = "USD") -> dict[str, Any]:
    quote = pick_quote(asset, convert) or {}
    currency = str(quote.get("symbol") or convert).upper()
    return {
        "id": asset.get("id"),
        "name": asset.get("name"),
        "symbol": asset.get("symbol"),
        "slug": asset.get("slug"),
        "cmc_rank": asset.get("cmc_rank"),
        "is_active": is_active(asset),
        "circulating_supply": asset.get("circulating_supply"),
        "total_supply": asset.get("total_supply"),
        "max_supply": asset.get("max_supply"),
        "num_market_pairs": asset.get("num_market_pairs"),
        "date_added": asset.get("date_added"),
        "last_updated": asset.get("last_updated") or quote.get("last_updated"),
        "tags": tag_slugs(asset.get("tags")),
        "quote_currency": currency,
        "price": quote.get("price"),
        "volume_24h": quote.get("volume_24h"),
        "percent_change_1h": quote.get("percent_change_1h"),
        "percent_change_24h": quote.get("percent_change_24h"),
        "percent_change_7d": quote.get("percent_change_7d"),
        "percent_change_30d": quote.get("percent_change_30d"),
        "market_cap": quote.get("market_cap"),
        "market_cap_dominance": quote.get("market_cap_dominance"),
        "fully_diluted_market_cap": quote.get("fully_diluted_market_cap"),
    }


def other_ticker_summary(asset: dict[str, Any], convert: str = "USD") -> dict[str, Any]:
    quote = pick_quote(asset, convert) or {}
    return {
        "id": asset.get("id"),
        "name": asset.get("name"),
        "symbol": asset.get("symbol"),
        "slug": asset.get("slug"),
        "cmc_rank": asset.get("cmc_rank"),
        "is_active": is_active(asset),
        "price": quote.get("price"),
    }
