"""Turn tool results into readable desk copy for the chat UI and CLI."""

from __future__ import annotations

from typing import Any


def format_tool_result(result: dict[str, Any]) -> str:
    if not result.get("ok"):
        return f"I couldn't complete `{result.get('tool') or 'that request'}`: {result.get('error')}"

    tool = result.get("tool")
    if tool == "get_quotes":
        body = _format_quotes(result)
    elif tool == "screen_listings":
        body = _format_listings(result)
    elif tool == "get_asset_profile":
        body = _format_profiles(result)
    elif tool == "get_market_backdrop":
        body = _format_backdrop(result.get("data") or {})
    elif tool == "convert_amount":
        body = _format_conversion(result)
    elif tool == "market_brief":
        body = _format_brief(result)
    else:
        body = "Done."

    disclaimer = result.get("disclaimer")
    if disclaimer:
        body = f"{body}\n\n_{disclaimer}_"
    return body


def _format_quotes(result: dict[str, Any]) -> str:
    data = result.get("data") or {}
    lines = []
    for row in data.get("quotes") or []:
        lines.append(_asset_line(row))
    if data.get("ticker_collisions"):
        lines.append("")
        lines.append("Ticker collisions (CMC symbols are not unique):")
        for group in data["ticker_collisions"]:
            others = ", ".join(
                f"{item.get('name')} (id {item.get('id')}"
                + (f", rank {item.get('cmc_rank')}" if item.get("cmc_rank") is not None else ", unranked")
                + (", inactive" if not item.get("is_active") else "")
                + ")"
                for item in group.get("other_matches") or []
            )
            lines.append(f"- Other {group.get('symbol')} listings: {others}")
    return "\n".join(lines) if lines else "No quotes returned."


def _format_listings(result: dict[str, Any]) -> str:
    data = result.get("data") or {}
    header = f"Screener · sort `{data.get('sort')}` {data.get('sort_dir')}"
    if data.get("tag"):
        header += f" · tag `{data['tag']}`"
    lines = [header, ""]
    for row in data.get("listings") or []:
        lines.append(_asset_line(row, include_rank=True))
    if len(lines) == 2:
        lines.append("No listings matched those filters in this data source.")
    if data.get("sort_note"):
        lines.append("")
        lines.append(data["sort_note"])
    return "\n".join(lines)


def _format_profiles(result: dict[str, Any]) -> str:
    profiles = (result.get("data") or {}).get("profiles") or []
    if not profiles:
        return "No profile was returned. In fixture mode only Bitcoin and Ethereum metadata was captured."
    parts = []
    for profile in profiles:
        website = ", ".join(profile.get("urls", {}).get("website") or []) or "n/a"
        desc = profile.get("description") or ""
        if len(desc) > 600:
            desc = desc[:597].rsplit(" ", 1)[0] + "…"
        tags = ", ".join((profile.get("tags") or [])[:12])
        parts.append(
            f"**{profile.get('name')} ({profile.get('symbol')})** · id {profile.get('id')} · "
            f"{profile.get('category') or 'n/a'}\n"
            f"{desc}\n"
            f"Added: {profile.get('date_added') or 'n/a'} · Website: {website}\n"
            f"Tags: {tags or 'n/a'}"
        )
    return "\n\n".join(parts)


def _format_backdrop(data: dict[str, Any]) -> str:
    global_data = data.get("global") or {}
    fear = data.get("fear_and_greed") or {}
    alt = data.get("altcoin_season") or {}
    return (
        f"**Market backdrop**\n"
        f"Total market cap: {_money(global_data.get('total_market_cap'))} "
        f"({_pct(global_data.get('total_market_cap_yesterday_percentage_change'))} vs yesterday)\n"
        f"24h volume: {_money(global_data.get('total_volume_24h'))} "
        f"({_pct(global_data.get('total_volume_24h_yesterday_percentage_change'))} vs yesterday)\n"
        f"BTC dominance: {_num(global_data.get('btc_dominance'), 2)}% · "
        f"ETH dominance: {_num(global_data.get('eth_dominance'), 2)}%\n"
        f"Active cryptocurrencies: {_int(global_data.get('active_cryptocurrencies'))} · "
        f"Active exchanges: {_int(global_data.get('active_exchanges'))}\n"
        f"Fear & Greed: {fear.get('value')} ({fear.get('value_classification')})\n"
        f"Altcoin Season Index: {alt.get('altcoin_index')} "
        f"(year high {alt.get('yearly_high')} on {alt.get('yearly_high_date')}, "
        f"year low {alt.get('yearly_low')} on {alt.get('yearly_low_date')})"
    )


def _format_conversion(result: dict[str, Any]) -> str:
    data = result.get("data") or {}
    source = data.get("source") or {}
    lines = [
        f"{_num(source.get('amount'), 8)} {source.get('symbol') or ''} ({source.get('name') or 'source'}) converts to:"
    ]
    for item in data.get("conversions") or []:
        lines.append(f"- {_num(item.get('amount'), 8)} {item.get('currency')}")
    if data.get("derived_from_fixture"):
        lines.append("This conversion was derived from the fixture snapshot's USD prices, not a live convert call.")
    if data.get("single_convert_fallback"):
        lines.append(
            "The Pro plan allows only one convert currency per request, so this answer "
            "was composed from one successful single-convert call per target."
        )
    return "\n".join(lines)


def _format_brief(result: dict[str, Any]) -> str:
    parts = [_format_backdrop(result.get("backdrop") or {})]
    featured = result.get("featured") or []
    if featured:
        parts.append("**Featured assets**")
        parts.extend(_asset_line(row) for row in featured)
    tape = result.get("tape") or []
    if tape:
        parts.append("**Top of the tape (by market cap)**")
        parts.extend(_asset_line(row, include_rank=True) for row in tape)
    return "\n".join(parts)


def _asset_line(row: dict[str, Any], include_rank: bool = False) -> str:
    rank = f"#{row.get('cmc_rank')} " if include_rank and row.get("cmc_rank") is not None else ""
    currency = row.get("quote_currency") or "USD"
    return (
        f"- {rank}**{row.get('name')} ({row.get('symbol')})**: "
        f"{_money(row.get('price'), price=True)} {currency} · "
        f"24h {_pct(row.get('percent_change_24h'))} · "
        f"7d {_pct(row.get('percent_change_7d'))} · "
        f"mcap {_money(row.get('market_cap'))} · "
        f"vol 24h {_money(row.get('volume_24h'))}"
    )


def _money(value: Any, price: bool = False) -> str:
    if value is None:
        return "n/a"
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "n/a"
    if price and abs(number) < 1:
        return f"{number:,.6f}".rstrip("0").rstrip(".")
    if price and abs(number) < 100:
        return f"{number:,.4f}".rstrip("0").rstrip(".")
    if abs(number) >= 1_000_000_000_000:
        return f"{number / 1_000_000_000_000:.2f}T"
    if abs(number) >= 1_000_000_000:
        return f"{number / 1_000_000_000:.2f}B"
    if abs(number) >= 1_000_000:
        return f"{number / 1_000_000:.2f}M"
    return f"{number:,.2f}"


def _pct(value: Any) -> str:
    if value is None:
        return "n/a"
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "n/a"
    sign = "+" if number > 0 else ""
    return f"{sign}{number:.2f}%"


def _num(value: Any, digits: int = 2) -> str:
    if value is None:
        return "n/a"
    try:
        return f"{float(value):,.{digits}f}".rstrip("0").rstrip(".")
    except (TypeError, ValueError):
        return "n/a"


def _int(value: Any) -> str:
    if value is None:
        return "n/a"
    try:
        return f"{int(value):,}"
    except (TypeError, ValueError):
        return "n/a"
