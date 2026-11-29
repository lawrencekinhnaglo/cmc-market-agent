"""MCP server exposing Market Desk tools over stdio."""

from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from .tools import MarketDesk

desk = MarketDesk()
mcp = FastMCP(
    "cmc-market-desk",
    instructions=(
        "Market Desk is a CoinMarketCap market-data agent. Use the tools to fetch "
        "live or fixture CMC quotes, listings, asset profiles, conversions, and a "
        "market backdrop (global metrics, Fear & Greed, Altcoin Season). "
        "Do not invent prices. If a tool result has a fixture disclaimer, tell the user."
    ),
)


@mcp.tool()
def get_quotes(
    symbols: str | None = None,
    slugs: str | None = None,
    ids: str | None = None,
    convert: str = "USD",
    include_all_matches: bool = False,
) -> dict[str, Any]:
    """Latest CMC quotes for named assets via GET /v3/cryptocurrency/quotes/latest."""
    return desk.get_quotes(
        symbols=symbols,
        slugs=slugs,
        ids=ids,
        convert=convert,
        include_all_matches=include_all_matches,
    )


@mcp.tool()
def screen_listings(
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
) -> dict[str, Any]:
    """Screener over latest listings via GET /v3/cryptocurrency/listings/latest."""
    return desk.screen_listings(
        sort=sort,
        sort_dir=sort_dir,
        limit=limit,
        start=start,
        convert=convert,
        tag=tag,
        price_min=price_min,
        price_max=price_max,
        market_cap_min=market_cap_min,
        market_cap_max=market_cap_max,
        volume_24h_min=volume_24h_min,
        percent_change_24h_min=percent_change_24h_min,
        percent_change_24h_max=percent_change_24h_max,
    )


@mcp.tool()
def get_asset_profile(
    symbol: str | None = None,
    slug: str | None = None,
    id: str | None = None,
) -> dict[str, Any]:
    """Asset metadata via GET /v2/cryptocurrency/info."""
    return desk.get_asset_profile(symbol=symbol, slug=slug, id=id)


@mcp.tool()
def get_market_backdrop(convert: str = "USD") -> dict[str, Any]:
    """Global metrics, Fear & Greed, and Altcoin Season Index."""
    return desk.get_market_backdrop(convert=convert)


@mcp.tool()
def convert_amount(
    amount: float,
    symbol: str | None = None,
    id: str | None = None,
    convert: str = "USD",
) -> dict[str, Any]:
    """FX-style conversion via GET /v2/tools/price-conversion."""
    return desk.convert_amount(amount=amount, symbol=symbol, id=id, convert=convert)


@mcp.tool()
def market_brief(
    symbols: str | None = None,
    convert: str = "USD",
    movers: int = 8,
) -> dict[str, Any]:
    """Desk briefing: backdrop plus top listings and optional featured quotes."""
    return desk.market_brief(symbols=symbols, convert=convert, movers=movers)


def run() -> None:
    mcp.run(transport="stdio")
