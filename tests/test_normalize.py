from cmc_market_agent.normalize import (
    pick_quote,
    quote_map,
    select_canonical,
    status_ok,
    tag_slugs,
)


def test_quote_map_accepts_v3_array_and_v1_object():
    array = [{"symbol": "USD", "price": 10}, {"symbol": "ETH", "price": 0.01}]
    mapping = {"USD": {"price": 10}}
    assert quote_map(array)["USD"]["price"] == 10
    assert quote_map(mapping)["USD"]["price"] == 10
    assert pick_quote({"quote": array}, "USD")["price"] == 10


def test_status_ok_accepts_string_or_int_zero():
    assert status_ok({"status": {"error_code": "0"}})
    assert status_ok({"status": {"error_code": 0}})
    assert not status_ok({"status": {"error_code": 1022}})


def test_tag_slugs_accepts_strings_or_objects():
    assert tag_slugs(["mineable", "pow"]) == ["mineable", "pow"]
    assert tag_slugs([{"slug": "defi", "name": "DeFi"}]) == ["defi"]


def test_canonical_prefers_active_ranked_asset():
    matches = [
        {"id": 99, "symbol": "BTC", "is_active": 1, "cmc_rank": 3000, "quote": [{"symbol": "USD", "price": 0.01}]},
        {"id": 1, "symbol": "BTC", "is_active": 1, "cmc_rank": 1, "quote": [{"symbol": "USD", "price": 50000}]},
        {"id": 5, "symbol": "BTC", "is_active": 0, "cmc_rank": None, "quote": [{"symbol": "USD", "price": None}]},
    ]
    canonical, others = select_canonical(matches)
    assert canonical["id"] == 1
    assert {item["id"] for item in others} == {99, 5}
