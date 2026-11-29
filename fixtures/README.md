# Fixture snapshots

These JSON files are **frozen responses**, not live market data.

They were captured on 29 Nov 2026 from the [CoinMarketCap Keyless Public API](https://pro-api.coinmarketcap.com/public-api) while the project was being built, before a Pro API key existed. Capture timestamps (UTC) are in `manifest.json` and in each file's `status.timestamp`.

The demo chat and tests use this pack automatically when `CMC_API_KEY` is unset, or when `CMC_DATA_MODE=fixtures`. The UI and every tool result label this clearly.

`/v2/tools/price-conversion` was **not** captured: the keyless call hit error `1022` (anonymous access limit). Fixture conversions are computed from USD prices in this snapshot and labeled as derived.

Do not treat these prices as current. Replace them in daily use by setting `CMC_API_KEY` and leaving fixture mode off.

The listings fixture is two snapshots:

- `v3_cryptocurrency_listings_latest.json` — 15 assets captured with `sort=market_cap` (29 Nov 2026, 22:30 HKT / 14:30 UTC). Used for market-cap tape and for sorts that have no dedicated snapshot.
- `v3_cryptocurrency_listings_latest_percent_change_24h.json` — 50 assets captured with `sort=percent_change_24h&sort_dir=desc` (29 Nov 2026, 23:06 HKT / 15:06 UTC). Used when the screener asks for 24h gainers/losers, so fixture “top gainers” are not a re-sort of the top-15 market-cap slice.

An earlier keyless `sort=percent_change_24h` call returned HTTP 500; that failed body is kept in `evidence/keyless-real-calls/gainers.json`. The later call succeeded and is the 50-row snapshot above.

Even the dedicated gainers snapshot is only the first 50 rows the endpoint returned, with no volume or market-cap floor. Illiquid and zero-market-cap names can appear. It is not the entire CMC universe, and it is not live.
