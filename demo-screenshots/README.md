# Demo screenshots

Screenshots of the local demo UI at `http://127.0.0.1:8787`. Fixture and live-Pro sets are labeled separately.

## Live Pro (29 Nov 2026, 23:30 HKT)

The green banner says **Live Pro API**. These are from the same session as `../demo/market-desk-live-pro-demo.mp4`.

- `01-landing-live-pro.png` — home screen, live Pro banner, live market backdrop
- `02-market-brief-live-pro.png` — “Give me a market brief with BTC and ETH”
- `03-btc-quote-with-collisions-live-pro.png` — BTC quote plus other tickers that share the symbol
- `04-top-gainers-screener-live-pro.png` — top 5 gainers with the chat preset’s `volume_24h_min=100000`, from a 200-row sorted window

## Fixture snapshot (29 Nov 2026, 23:14–23:15 HKT) — not live

The gold banner says **Fixture snapshot — not live prices.** Prices are from the frozen keyless snapshots.

- `01-landing-fixture-mode.png` — home screen, fixture banner, market backdrop
- `02-market-brief.png` — “Give me a market brief with BTC and ETH”
- `03-btc-quote-with-collisions.png` — BTC quote plus ticker collisions
- `04-top-gainers-screener.png` — top 5 gainers from the dedicated `sort=percent_change_24h` fixture snapshot
