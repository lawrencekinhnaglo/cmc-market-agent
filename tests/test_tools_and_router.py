import os

from cmc_market_agent.config import DataMode, resolve_data_mode
from cmc_market_agent.formatters import format_tool_result
from cmc_market_agent.router import route
from cmc_market_agent.tools import MarketDesk


def test_default_mode_is_fixtures_without_key(monkeypatch):
    monkeypatch.delenv("CMC_API_KEY", raising=False)
    monkeypatch.delenv("CMC_DATA_MODE", raising=False)
    monkeypatch.delenv("CMC_USE_FIXTURES", raising=False)
    assert resolve_data_mode() is DataMode.FIXTURES


def test_pro_mode_when_key_present(monkeypatch):
    monkeypatch.setenv("CMC_API_KEY", "not-a-real-key")
    monkeypatch.delenv("CMC_DATA_MODE", raising=False)
    monkeypatch.delenv("CMC_USE_FIXTURES", raising=False)
    assert resolve_data_mode() is DataMode.PRO


def test_quotes_disambiguate_btc_and_include_disclaimer():
    desk = MarketDesk()
    result = desk.get_quotes(symbols="BTC")
    assert result["ok"]
    assert result["disclaimer"]
    assert "not live" in result["disclaimer"].lower() or "FIXTURE" in result["disclaimer"]
    quotes = result["data"]["quotes"]
    assert quotes[0]["symbol"] == "BTC"
    assert quotes[0]["id"] == 1
    assert result["data"]["ticker_collisions"]
    text = format_tool_result(result)
    assert "Bitcoin" in text
    assert "not-a-real-key" not in text


def test_listings_screener_sorts_fixture_snapshot():
    desk = MarketDesk()
    gainers = desk.screen_listings(sort="percent_change_24h", sort_dir="desc", limit=5)
    assert gainers["ok"]
    rows = gainers["data"]["listings"]
    assert 1 <= len(rows) <= 5
    changes = [row["percent_change_24h"] for row in rows]
    assert changes == sorted(changes, reverse=True)
    scope = gainers["data"]["sort_scope"]
    assert scope["mode"] == "fixture_snapshot"
    assert scope["snapshot_sort"] == "percent_change_24h"
    assert scope["matched_snapshot"] is True
    assert scope["snapshot_size"] == 50
    # Must not be a re-sort of the 15-asset market-cap slice.
    text = format_tool_result(gainers)
    assert "market-cap slice" not in (scope.get("note") or "").lower() or "percent_change_24h" in (scope.get("note") or "")
    assert "FIXTURE" in text or "frozen snapshot" in text.lower()
    # The first row must be the true max 24h change inside the dedicated 50-row snapshot,
    # and that winner is not in the 15-row market-cap fixture.
    from pathlib import Path
    import json
    from cmc_market_agent.config import fixtures_dir
    from cmc_market_agent.normalize import as_asset_list, pick_quote

    def max_change(filename: str):
        payload = json.loads((fixtures_dir() / filename).read_text())
        best = None
        for asset in as_asset_list(payload.get("data")):
            quote = pick_quote(asset, "USD") or {}
            change = quote.get("percent_change_24h")
            if change is None:
                continue
            if best is None or float(change) > best[0]:
                best = (float(change), asset.get("id"), asset.get("symbol"))
        return best

    gainers_best = max_change("v3_cryptocurrency_listings_latest_percent_change_24h.json")
    mcap_best = max_change("v3_cryptocurrency_listings_latest.json")
    assert gainers_best is not None and mcap_best is not None
    assert rows[0]["id"] == gainers_best[1]
    assert rows[0]["symbol"] == gainers_best[2]
    assert gainers_best[1] != mcap_best[1]


def test_listings_tag_filter_layer_1():
    desk = MarketDesk()
    result = desk.screen_listings(tag="layer-1", limit=15)
    assert result["ok"]
    assert result["data"]["listings"]
    for row in result["data"]["listings"]:
        assert "layer-1" in row["tags"]


def test_market_backdrop_and_brief():
    desk = MarketDesk()
    backdrop = desk.get_market_backdrop()
    assert backdrop["ok"]
    assert backdrop["data"]["fear_and_greed"]["value"] is not None
    assert backdrop["data"]["altcoin_season"]["altcoin_index"] is not None
    assert backdrop["data"]["global"]["btc_dominance"] is not None
    brief = desk.market_brief(symbols="BTC,SOL")
    assert brief["ok"]
    assert brief["featured"]
    assert brief["tape"]


def test_profile_and_conversion():
    desk = MarketDesk()
    profile = desk.get_asset_profile(symbol="BTC")
    assert profile["ok"]
    assert profile["data"]["profiles"][0]["id"] == 1
    conversion = desk.convert_amount(amount=2, symbol="BTC", convert="USD,ETH")
    assert conversion["ok"]
    assert conversion["data"]["derived_from_fixture"] is True
    currencies = {item["currency"]: item["amount"] for item in conversion["data"]["conversions"]}
    assert currencies["USD"] > 1
    assert currencies["ETH"] > 0


def test_router_intents():
    assert route("What's the price of SOL and XRP?")[0]["name"] == "get_quotes"
    assert route("Show today's top 5 gainers")[0]["arguments"]["sort"] == "percent_change_24h"
    gainers = route("Show today's top 5 gainers")[0]
    assert "tag" not in gainers["arguments"]
    assert gainers["arguments"]["volume_24h_min"] == 100_000
    unfiltered = route("Show today's unfiltered top 5 gainers")[0]
    assert unfiltered["arguments"]["sort"] == "percent_change_24h"
    assert "volume_24h_min" not in unfiltered["arguments"]
    assert route("defi coins")[0]["arguments"]["tag"] == "defi"
    assert route("What's the Fear and Greed backdrop?")[0]["name"] == "get_market_backdrop"
    assert route("Tell me about Bitcoin")[0]["name"] == "get_asset_profile"
    convert = route("Convert 0.5 BTC to USD")[0]
    assert convert["name"] == "convert_amount"
    assert convert["arguments"]["amount"] == 0.5
    convert_and = route("Convert 0.5 BTC to USD and ETH")[0]
    assert convert_and["arguments"]["convert"] == "USD,ETH"
    assert route("Give me a market brief")[0]["name"] == "market_brief"


def test_results_never_include_env_key(monkeypatch):
    monkeypatch.setenv("CMC_API_KEY", "SUPER_SECRET_TEST_KEY_VALUE")
    monkeypatch.setenv("CMC_DATA_MODE", "fixtures")
    desk = MarketDesk()
    result = desk.market_brief(symbols="ETH")
    dumped = str(result)
    assert "SUPER_SECRET_TEST_KEY_VALUE" not in dumped
    assert os.environ["CMC_API_KEY"] == "SUPER_SECRET_TEST_KEY_VALUE"

def test_listings_non_gainers_sort_documents_market_cap_snapshot_limit():
    desk = MarketDesk()
    result = desk.screen_listings(sort="volume_24h", sort_dir="desc", limit=5)
    assert result["ok"]
    scope = result["data"]["sort_scope"]
    assert scope["mode"] == "fixture_snapshot"
    assert scope["snapshot_sort"] == "market_cap"
    assert scope["matched_snapshot"] is False
    assert scope["snapshot_size"] == 15
    assert "not a global CMC ranking" in (scope.get("note") or "")



def test_multi_convert_falls_back_when_plan_allows_only_one(monkeypatch):
    from cmc_market_agent.cmc_client import CmcApiError, CmcClient, DataMode

    client = CmcClient(mode=DataMode.FIXTURES)
    seen: list[str] = []

    def fake_request(path, params):
        convert = str(params.get("convert") or "")
        seen.append(convert)
        if "," in convert:
            raise CmcApiError(
                "CMC error_code=400: Your plan is limited to 1 convert options",
                status_code=400,
                error_code=400,
            )
        return {
            "status": {"error_code": 0, "credit_count": 1},
            "data": {
                "id": 1,
                "symbol": "BTC",
                "name": "Bitcoin",
                "amount": 1,
                "quote": {convert: {"price": 100 if convert == "USD" else 2, "last_updated": "t"}},
            },
            "_meta": {"data_mode": "pro", "path": path, "params": params},
        }

    monkeypatch.setattr(client, "request", fake_request)
    payload = client.price_conversion(amount=1, symbol="BTC", convert="USD,ETH")
    assert payload["_single_convert_fallback"] is True
    assert payload["data"]["quote"]["USD"]["price"] == 100
    assert payload["data"]["quote"]["ETH"]["price"] == 2
    assert seen[0] == "USD,ETH"
    assert "USD" in seen and "ETH" in seen


def test_gainers_volume_floor_uses_snapshot_then_slices():
    desk = MarketDesk()
    result = desk.screen_listings(
        sort="percent_change_24h", sort_dir="desc", limit=5, volume_24h_min=100_000
    )
    assert result["ok"]
    rows = result["data"]["listings"]
    assert 1 <= len(rows) <= 5
    for row in rows:
        assert row["volume_24h"] is not None and float(row["volume_24h"]) >= 100_000
    changes = [row["percent_change_24h"] for row in rows]
    assert changes == sorted(changes, reverse=True)
