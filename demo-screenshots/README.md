# Demo screenshots

Captured from the local demo UI at `http://127.0.0.1:8787` on 29 Nov 2026, 23:14–23:15 HKT (15:14–15:15 UTC), in **fixture mode**. No `CMC_API_KEY` was set, and no Pro API call was made for this recording. Prices are from the frozen keyless snapshots, not a live feed. The gold banner in each frame says **Fixture snapshot — not live prices**.

- `01-landing-fixture-mode.png` — home screen, fixture banner, market backdrop
- `02-market-brief.png` — “Give me a market brief with BTC and ETH”
- `03-btc-quote-with-collisions.png` — BTC quote plus other tickers that share the symbol
- `04-top-gainers-screener.png` — top 5 gainers from the dedicated `sort=percent_change_24h` fixture snapshot (50 rows), not a re-sort of the top-15 market-cap slice

A short screen recording of the same session is in [`../demo/market-desk-fixture-demo.mp4`](../demo/market-desk-fixture-demo.mp4).
