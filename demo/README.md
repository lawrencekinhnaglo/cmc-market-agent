# Demo recordings

Two short screen recordings of the local Market Desk chat UI at `http://127.0.0.1:8787/?demo=1`. They are labeled by data mode and must not be mixed up.

## Live Pro — `market-desk-live-pro-demo.mp4`

- **Mode: live authenticated CoinMarketCap Pro API.** The gold-green banner reads **Live Pro API**.
- Recorded 29 Nov 2026, 23:30 HKT (15:30 UTC), length about 38 seconds
- Walkthrough: market brief with BTC and ETH, a BTC quote with ticker collisions, and today’s top 5 gainers
- The chat preset “Show today’s top 5 gainers” sends `sort=percent_change_24h` with `volume_24h_min=100000`. Because CMC applies min/max filters to the requested page, not the whole market, the agent fetches a 200-row sorted window and keeps the first 5 matches. Unfiltered sort remains available (ask for “unfiltered” or call the tool without that floor).
- Matching screenshots: `../demo-screenshots/01-landing-live-pro.png`, `02-market-brief-live-pro.png`, `03-btc-quote-with-collisions-live-pro.png`, `04-top-gainers-screener-live-pro.png`

## Fixture snapshot — `market-desk-fixture-demo.mp4`

- **Mode: fixture snapshot — not live Pro data.** Recorded earlier on 29 Nov 2026, 23:14–23:15 HKT, about 36 seconds, before a key was available. The banner reads **Fixture snapshot — not live prices.** Do not treat those prices as current.
- Matching screenshots keep the `-fixture-mode` / original names listed in `../demo-screenshots/README.md`.

`?demo=1` only auto-plays the walkthrough. The normal UI at `/` does not auto-play.
