"""Agent tools that wrap CoinMarketCap endpoints into useful market-desk actions."""

from __future__ import annotations

from typing import Any, Callable

from .cmc_client import CmcApiError, CmcClient
from .config import DataMode
from .normalize import (
    as_asset_list,
    other_ticker_summary,
    pick_quote,
    quote_map,
    select_canonical,
    summarize_asset,
    tag_slugs,
)

ENDPOINTS = {
    "get_quotes": ["GET /v3/cryptocurrency/quotes/latest"],
    "screen_listings": ["GET /v3/cryptocurrency/listings/latest"],
    "get_asset_profile": ["GET /v2/cryptocurrency/info"],
    "get_market_backdrop": [
        "GET /v1/global-metrics/quotes/latest",
        "GET /v3/fear-and-greed/latest",
        "GET /v1/altcoin-season-index/latest",
    ],
    "convert_amount": ["GET /v2/tools/price-conversion"],
    "market_brief": [
        "GET /v1/global-metrics/quotes/latest",
        "GET /v3/fear-and-greed/latest",
        "GET /v1/altcoin-season-index/latest",
        "GET /v3/cryptocurrency/listings/latest",
        "GET /v3/cryptocurrency/quotes/latest",
    ],
}

TOOL_SPECS: list[dict[str, Any]] = [
    {
        "name": "get_quotes",
        "description": (
            "Latest market quotes for specific cryptocurrencies (price, volume, "
            "percent changes, market cap). Prefer this over a full screener when "
            "the user names one or more assets. Uses GET /v3/cryptocurrency/quotes/latest. "
            "Tickers are not unique; the tool returns the canonical asset and notes other matches."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "symbols": {"type": "string", "description": "Comma-separated tickers, e.g. BTC,ETH,SOL"},
                "slugs": {"type": "string", "description": "Comma-separated CMC slugs, e.g. bitcoin,ethereum"},
                "ids": {"type": "string", "description": "Comma-separated CoinMarketCap IDs, e.g. 1,1027"},
                "convert": {"type": "string", "description": "Quote currency, default USD"},
                "include_all_matches": {
                    "type": "boolean",
                    "description": "If true, return every asset that shares a requested ticker, including inactive ones.",
                },
            },
        },
    },
    {
        "name": "screen_listings",
        "description": (
            "Screener over the latest CMC listings: rank, sort, and filter the market. "
            "Use for top gainers/losers, volume leaders, tagged sectors (defi, layer-1), "
            "or price/market-cap ranges. Live Pro/keyless mode sends sort/sort_dir/limit "
            "to GET /v3/cryptocurrency/listings/latest so percent_change_24h is a server-side "
            "ranking, not a local re-sort of a top-market-cap slice. Unfiltered 24h gainers "
            "can include illiquid or zero market-cap names; pass volume_24h_min or "
            "market_cap_min to tighten. Fixture mode uses a snapshot captured with the "
            "requested sort when one exists."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "sort": {
                    "type": "string",
                    "description": (
                        "One of market_cap, price, volume_24h, percent_change_1h, "
                        "percent_change_24h, percent_change_7d, date_added, name, symbol, "
                        "circulating_supply, num_market_pairs."
                    ),
                },
                "sort_dir": {"type": "string", "description": "asc or desc (default desc)"},
                "limit": {"type": "integer", "description": "How many rows to return (default 10, max 50)"},
                "start": {"type": "integer", "description": "1-based pagination start (default 1)"},
                "convert": {"type": "string", "description": "Quote currency, default USD"},
                "tag": {"type": "string", "description": "CMC tag slug such as defi, layer-1, meme, pow"},
                "price_min": {"type": "number"},
                "price_max": {"type": "number"},
                "market_cap_min": {"type": "number"},
                "market_cap_max": {"type": "number"},
                "volume_24h_min": {"type": "number"},
                "percent_change_24h_min": {"type": "number"},
                "percent_change_24h_max": {"type": "number"},
            },
        },
    },
    {
        "name": "get_asset_profile",
        "description": (
            "Static metadata for an asset: description, category, tags, website and "
            "social links, launch date. Uses GET /v2/cryptocurrency/info. "
            "Combine with get_quotes for a full picture."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "symbol": {"type": "string"},
                "slug": {"type": "string"},
                "id": {"type": "string"},
            },
        },
    },
    {
        "name": "get_market_backdrop",
        "description": (
            "Market-wide context: global market cap, volume, BTC/ETH dominance, "
            "Fear and Greed, and the Altcoin Season Index. Uses "
            "GET /v1/global-metrics/quotes/latest, GET /v3/fear-and-greed/latest, "
            "and GET /v1/altcoin-season-index/latest."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "convert": {"type": "string", "description": "Quote currency, default USD"},
            },
        },
    },
    {
        "name": "convert_amount",
        "description": (
            "Convert an amount of one currency into one or more others using latest "
            "CMC rates. Uses GET /v2/tools/price-conversion."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "amount": {"type": "number"},
                "symbol": {"type": "string", "description": "Source ticker, e.g. BTC"},
                "id": {"type": "string", "description": "Source CoinMarketCap ID, preferred when known"},
                "convert": {"type": "string", "description": "Comma-separated target currencies, default USD"},
            },
            "required": ["amount"],
        },
    },
    {
        "name": "market_brief",
        "description": (
            "Desk-style briefing: market backdrop plus top listings and optional "
            "quotes for named assets. Use when the user wants an overview or 'what's going on'."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "symbols": {"type": "string", "description": "Optional tickers to feature alongside the tape"},
                "convert": {"type": "string"},
                "movers": {"type": "integer", "description": "How many top-cap assets to include (default 8)"},
            },
        },
    },
]


def tool_openai_schemas() -> list[dict[str, Any]]:
    return [
        {"type": "function", "function": {"name": spec["name"], "description": spec["description"], "parameters": spec["parameters"]}}
        for spec in TOOL_SPECS
    ]


class MarketDesk:
    def __init__(self, client: CmcClient | None = None):
        self.client = client or CmcClient()

    def status(self) -> dict[str, Any]:
        return {
            **self.client.describe(),
            "endpoints_used": sorted({ep for group in ENDPOINTS.values() for ep in group}),
            "tools": [spec["name"] for spec in TOOL_SPECS],
        }

    def call(self, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        handlers: dict[str, Callable[..., dict[str, Any]]] = {
            "get_quotes": self.get_quotes,
            "screen_listings": self.screen_listings,
            "get_asset_profile": self.get_asset_profile,
            "get_market_backdrop": self.get_market_backdrop,
            "convert_amount": self.convert_amount,
            "market_brief": self.market_brief,
        }
        if name not in handlers:
            return {"ok": False, "error": f"Unknown tool: {name}"}
        try:
            return handlers[name](**_filter_kwargs(arguments or {}))
        except TypeError as exc:
            return {"ok": False, "tool": name, "error": f"Bad arguments: {exc}"}
        except CmcApiError as exc:
            return {"ok": False, "tool": name, "error": str(exc), "error_code": exc.error_code}

    def get_quotes(
        self,
        symbols: str | None = None,
        slugs: str | None = None,
        ids: str | None = None,
        convert: str = "USD",
        include_all_matches: bool = False,
        **_: Any,
    ) -> dict[str, Any]:
        if not any([symbols, slugs, ids]):
            return {"ok": False, "tool": "get_quotes", "error": "Provide symbols, slugs, or ids."}
        payload = self.client.quotes_latest(
            symbol=symbols, slug=slugs, id=ids, convert=convert, skip_invalid=True
        )
        assets = as_asset_list(payload.get("data"))
        groups: dict[str, list[dict[str, Any]]] = {}
        for asset in assets:
            key = str(asset.get("symbol") or asset.get("id"))
            groups.setdefault(key, []).append(asset)

        quotes = []
        collisions = []
        for key, matches in groups.items():
            canonical, others = select_canonical(matches, convert)
            if canonical:
                row = summarize_asset(canonical, convert)
                row["other_tickers_sharing_symbol"] = len(others)
                quotes.append(row)
            if others:
                collisions.append(
                    {
                        "symbol": key,
                        "canonical_id": canonical.get("id") if canonical else None,
                        "other_matches": [other_ticker_summary(item, convert) for item in others],
                    }
                )
        if include_all_matches:
            quotes = [summarize_asset(item, convert) for item in assets]
        return _ok(
            "get_quotes",
            payload,
            {
                "convert": convert,
                "quotes": quotes,
                "ticker_collisions": collisions if not include_all_matches else [],
                "note": (
                    "CMC tickers are not unique. Canonical rows prefer an active asset with a price "
                    "and the best (lowest) cmc_rank. Other matches are listed under ticker_collisions."
                    if collisions
                    else None
                ),
            },
        )

    def screen_listings(
        self,
        sort: str = "market_cap",
        sort_dir: str = "desc",
        limit: int = 10,
        start: int = 1,
        convert: str = "USD",
        tag: str | None = None,
        price_min: float | None = None,
        price_max: float | None = None,
        market_cap_min: float | None = None,
        market_cap_max: float | None = None,
        volume_24h_min: float | None = None,
        percent_change_24h_min: float | None = None,
        percent_change_24h_max: float | None = None,
        **_: Any,
    ) -> dict[str, Any]:
        limit = max(1, min(int(limit), 50))
        start = max(1, int(start))
        range_filters = {
            "price_min": price_min,
            "price_max": price_max,
            "market_cap_min": market_cap_min,
            "market_cap_max": market_cap_max,
            "volume_24h_min": volume_24h_min,
            "percent_change_24h_min": percent_change_24h_min,
            "percent_change_24h_max": percent_change_24h_max,
        }
        # CMC applies min/max filters to the start/limit *page*, not the full
        # market. To return `limit` rows that actually meet a floor, fetch a
        # wider sorted window and slice after the filter.
        has_range_filter = any(value not in (None, "") for value in range_filters.values())
        fetch_limit = min(500, max(limit, 200)) if has_range_filter else limit
        payload = self.client.listings_latest(
            sort=sort,
            sort_dir=sort_dir,
            limit=fetch_limit,
            start=start,
            convert=convert,
            tag=tag,
            **range_filters,
        )
        rows = [summarize_asset(item, convert) for item in as_asset_list(payload.get("data"))]
        if has_range_filter and len(rows) > limit:
            rows = rows[:limit]
        meta = payload.get("_meta") or {}
        sort_scope = meta.get("sort_scope")
        if not sort_scope and self.client.mode is not DataMode.FIXTURES:
            note = (
                "Ranked by GET /v3/cryptocurrency/listings/latest with the requested "
                "sort (not a local re-sort of a short top-market-cap slice)."
            )
            if has_range_filter:
                note += (
                    f" Min/max filters were applied to a {fetch_limit}-row sorted window "
                    f"(CMC filters the requested page, not the entire market), then the "
                    f"first {limit} matching rows were kept."
                )
            else:
                note += (
                    " Unfiltered percent_change_24h results can include illiquid or zero "
                    "market-cap assets; pass volume_24h_min or market_cap_min to tighten."
                )
            sort_scope = {
                "mode": "endpoint",
                "requested_sort": sort,
                "matched_snapshot": True,
                "fetch_limit": fetch_limit,
                "note": note,
            }
        data = {
            "sort": sort,
            "sort_dir": sort_dir,
            "tag": tag,
            "listings": rows,
            "returned": len(rows),
            "sort_scope": sort_scope,
            "sort_note": (sort_scope or {}).get("note"),
        }
        return _ok("screen_listings", payload, data)

    def get_asset_profile(
        self,
        symbol: str | None = None,
        slug: str | None = None,
        id: str | None = None,
        **_: Any,
    ) -> dict[str, Any]:
        if not any([symbol, slug, id]):
            return {"ok": False, "tool": "get_asset_profile", "error": "Provide symbol, slug, or id."}
        payload = self.client.cryptocurrency_info(symbol=symbol, slug=slug, id=id)
        profiles = []
        for asset in as_asset_list(payload.get("data")):
            urls = asset.get("urls") if isinstance(asset.get("urls"), dict) else {}
            profiles.append(
                {
                    "id": asset.get("id"),
                    "name": asset.get("name"),
                    "symbol": asset.get("symbol"),
                    "slug": asset.get("slug"),
                    "category": asset.get("category"),
                    "description": asset.get("description"),
                    "date_added": asset.get("date_added"),
                    "date_launched": asset.get("date_launched"),
                    "logo": asset.get("logo"),
                    "tags": tag_slugs(asset.get("tags")),
                    "urls": {
                        "website": urls.get("website") or [],
                        "twitter": urls.get("twitter") or [],
                        "explorer": urls.get("explorer") or [],
                        "source_code": urls.get("source_code") or [],
                        "technical_doc": urls.get("technical_doc") or [],
                        "reddit": urls.get("reddit") or [],
                    },
                    "subreddit": asset.get("subreddit"),
                    "twitter_username": asset.get("twitter_username"),
                    "notice": asset.get("notice") or None,
                }
            )
        return _ok("get_asset_profile", payload, {"profiles": profiles})

    def get_market_backdrop(self, convert: str = "USD", **_: Any) -> dict[str, Any]:
        global_payload = self.client.global_metrics(convert=convert)
        fear_payload = self.client.fear_and_greed()
        alt_payload = self.client.altcoin_season()
        global_data = global_payload.get("data") or {}
        quote = quote_map(global_data.get("quote")).get(convert.upper()) or {}
        fear = fear_payload.get("data") or {}
        alt = alt_payload.get("data") or {}
        result = _ok(
            "get_market_backdrop",
            global_payload,
            {
                "convert": convert,
                "global": {
                    "total_market_cap": quote.get("total_market_cap"),
                    "total_volume_24h": quote.get("total_volume_24h"),
                    "total_market_cap_yesterday_percentage_change": quote.get(
                        "total_market_cap_yesterday_percentage_change"
                    ),
                    "total_volume_24h_yesterday_percentage_change": quote.get(
                        "total_volume_24h_yesterday_percentage_change"
                    ),
                    "altcoin_market_cap": quote.get("altcoin_market_cap"),
                    "defi_market_cap": quote.get("defi_market_cap") or global_data.get("defi_market_cap"),
                    "stablecoin_market_cap": quote.get("stablecoin_market_cap")
                    or global_data.get("stablecoin_market_cap"),
                    "btc_dominance": global_data.get("btc_dominance"),
                    "eth_dominance": global_data.get("eth_dominance"),
                    "btc_dominance_24h_percentage_change": global_data.get("btc_dominance_24h_percentage_change"),
                    "eth_dominance_24h_percentage_change": global_data.get("eth_dominance_24h_percentage_change"),
                    "active_cryptocurrencies": global_data.get("active_cryptocurrencies"),
                    "total_cryptocurrencies": global_data.get("total_cryptocurrencies"),
                    "active_exchanges": global_data.get("active_exchanges"),
                    "last_updated": global_data.get("last_updated") or quote.get("last_updated"),
                },
                "fear_and_greed": {
                    "value": fear.get("value"),
                    "value_classification": fear.get("value_classification"),
                    "update_time": fear.get("update_time"),
                },
                "altcoin_season": {
                    "altcoin_index": alt.get("altcoin_index"),
                    "altcoin_marketcap": alt.get("altcoin_marketcap"),
                    "snapshot_time": alt.get("snapshot_time"),
                    "yearly_high": alt.get("yearly_high"),
                    "yearly_high_date": alt.get("yearly_high_date"),
                    "yearly_low": alt.get("yearly_low"),
                    "yearly_low_date": alt.get("yearly_low_date"),
                },
            },
        )
        result["endpoints"] = list(ENDPOINTS["get_market_backdrop"])
        result["source"] = _merge_source([global_payload, fear_payload, alt_payload])
        return result

    def convert_amount(
        self,
        amount: float,
        symbol: str | None = None,
        id: str | None = None,
        convert: str = "USD",
        **_: Any,
    ) -> dict[str, Any]:
        if not symbol and not id:
            return {"ok": False, "tool": "convert_amount", "error": "Provide a source symbol or id."}
        payload = self.client.price_conversion(amount=float(amount), symbol=symbol, id=id, convert=convert)
        data = payload.get("data") or {}
        # v2 may return a list when looked up by symbol.
        if isinstance(data, list):
            data = data[0] if data else {}
        quotes = quote_map(data.get("quote"))
        conversions = [
            {"currency": currency, "amount": item.get("price"), "last_updated": item.get("last_updated")}
            for currency, item in quotes.items()
        ]
        result = _ok(
            "convert_amount",
            payload,
            {
                "source": {
                    "id": data.get("id"),
                    "symbol": data.get("symbol"),
                    "name": data.get("name"),
                    "amount": data.get("amount", amount),
                    "last_updated": data.get("last_updated"),
                },
                "conversions": conversions,
                "derived_from_fixture": bool(payload.get("_derived_from_fixture")),
                "single_convert_fallback": bool(payload.get("_single_convert_fallback")),
            },
        )
        notice = (payload.get("status") or {}).get("notice")
        if payload.get("_derived_from_fixture") or payload.get("_single_convert_fallback"):
            result["disclaimer"] = notice or result.get("disclaimer")
        return result

    def market_brief(
        self,
        symbols: str | None = None,
        convert: str = "USD",
        movers: int = 8,
        **_: Any,
    ) -> dict[str, Any]:
        backdrop = self.get_market_backdrop(convert=convert)
        tape = self.screen_listings(sort="market_cap", sort_dir="desc", limit=int(movers or 8), convert=convert)
        featured = None
        if symbols:
            featured = self.get_quotes(symbols=symbols, convert=convert)
        payloads = [backdrop, tape] + ([featured] if featured else [])
        result = {
            "ok": all(item.get("ok") for item in payloads if item),
            "tool": "market_brief",
            "endpoints": list(ENDPOINTS["market_brief"] if symbols else ENDPOINTS["market_brief"][:-1]),
            "data_mode": self.client.mode.value,
            "disclaimer": backdrop.get("disclaimer") or tape.get("disclaimer"),
            "source": _merge_source(payloads),
            "backdrop": backdrop.get("data") if backdrop.get("ok") else {"error": backdrop.get("error")},
            "tape": tape.get("data", {}).get("listings") if tape.get("ok") else [],
            "featured": featured.get("data", {}).get("quotes") if featured and featured.get("ok") else None,
            "ticker_collisions": (featured or {}).get("data", {}).get("ticker_collisions") if featured else None,
        }
        return result


def _ok(tool: str, payload: dict[str, Any], data: dict[str, Any]) -> dict[str, Any]:
    meta = payload.get("_meta") or {}
    return {
        "ok": True,
        "tool": tool,
        "endpoints": list(ENDPOINTS[tool]),
        "data_mode": meta.get("data_mode"),
        "disclaimer": meta.get("disclaimer"),
        "source": {
            "path": meta.get("path"),
            "params": meta.get("params"),
            "captured_at_utc": meta.get("captured_at_utc"),
            "fixture": meta.get("fixture", False),
            "derived": meta.get("derived", False),
            "status": {
                "timestamp": (payload.get("status") or {}).get("timestamp"),
                "error_code": (payload.get("status") or {}).get("error_code"),
                "credit_count": (payload.get("status") or {}).get("credit_count"),
                "elapsed": (payload.get("status") or {}).get("elapsed"),
            },
        },
        "data": data,
    }


def _merge_source(payloads: list[dict[str, Any] | None]) -> list[dict[str, Any]]:
    sources = []
    for item in payloads:
        if not item:
            continue
        source = item.get("source")
        if isinstance(source, list):
            sources.extend(source)
        elif isinstance(source, dict):
            sources.append(source)
    return sources


def _filter_kwargs(arguments: dict[str, Any]) -> dict[str, Any]:
    # Be tolerant of LLM-generated keys.
    aliases = {
        "symbol": "symbols",
        "ticker": "symbols",
        "tickers": "symbols",
        "slug": "slugs",
        "cmc_id": "ids",
        "ids": "ids",
        "from": "symbol",
        "to": "convert",
        "currency": "convert",
    }
    out = dict(arguments)
    for old, new in aliases.items():
        if old in out and new not in out:
            out[new] = out[old]
    return out
