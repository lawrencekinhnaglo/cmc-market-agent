# Fixture snapshots

These JSON files are **frozen responses**, not live market data.

They were captured on 29 Nov 2026 from the [CoinMarketCap Keyless Public API](https://pro-api.coinmarketcap.com/public-api) while the project was being built, before a Pro API key existed. Capture timestamps (UTC) are in `manifest.json` and in each file's `status.timestamp`.

The demo chat and tests use this pack automatically when `CMC_API_KEY` is unset, or when `CMC_DATA_MODE=fixtures`. The UI and every tool result label this clearly.

`/v2/tools/price-conversion` was **not** captured: the keyless call hit error `1022` (anonymous access limit). Fixture conversions are computed from USD prices in this snapshot and labeled as derived.

Do not treat these prices as current. Replace them in daily use by setting `CMC_API_KEY` and leaving fixture mode off.
