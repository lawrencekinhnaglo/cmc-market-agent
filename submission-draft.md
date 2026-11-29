# DoraHacks Submit Build — DRAFT ONLY

This is a local draft. It has not been submitted on DoraHacks.

## Project name

Market Desk

## Track

AI Agents and Automation

## Public GitHub URL

Placeholder (repo is not public yet; do not treat this as a live URL):

`https://github.com/lawrencekinhnaglo/cmc-market-agent`

Official participant: Lawrence Macquarie. The intended GitHub account is `lawrencekinhnaglo`. The repo name `cmc-market-agent` matches this project’s directory and package name.

## One-paragraph description

Market Desk is a CoinMarketCap market-data agent that puts quotes, a listings screener, and market-wide context in front of an LLM. The same tools run as an MCP server and as a local demo chat, so a person can ask “what is SOL doing, and what is the tape around it?” without opening several CMC pages. Named-asset quotes disambiguate reused tickers, the screener sends `sort` to `GET /v3/cryptocurrency/listings/latest` (so 24h gainers are not a local re-sort of a short top-market-cap slice), and a market brief composes global metrics, Fear & Greed, the Altcoin Season Index, and the top of the tape. Live use goes through the authenticated Pro API via `CMC_API_KEY`. Without a key, the demo runs on a clearly labeled fixture snapshot captured from CMC’s Keyless Public API on 29 Nov 2026. Redacted Pro evidence and a live-Pro demo recording are included; fixture artifacts are labeled separately.

## CMC API endpoints actually used

All of the following are used by the agent (tool names in parentheses):

- `GET /v3/cryptocurrency/quotes/latest` — `get_quotes`, `market_brief`
- `GET /v3/cryptocurrency/listings/latest` — `screen_listings`, `market_brief`
- `GET /v2/cryptocurrency/info` — `get_asset_profile`
- `GET /v1/global-metrics/quotes/latest` — `get_market_backdrop`, `market_brief`
- `GET /v3/fear-and-greed/latest` — `get_market_backdrop`, `market_brief`
- `GET /v1/altcoin-season-index/latest` — `get_market_backdrop`, `market_brief`
- `GET /v2/tools/price-conversion` — `convert_amount`

These were first verified against the Keyless Public API (same JSON envelope as Pro) on 29 Nov 2026, then called again with an authenticated Pro key the same evening. Redacted Pro evidence (header value `[REDACTED]`, no raw key) is in `evidence/pro-api-placeholder/`:

- `REDACTED_PRO_QUOTES_LATEST.json` — success, `error_code` 0, 1 credit, 29 Nov 2026, 23:21 HKT
- `REDACTED_PRO_LISTINGS_LATEST.json` — success, `sort=percent_change_24h`, `limit=5`, `error_code` 0, 1 credit; excerpt recaptured at 23:25 HKT so all 5 rows are kept
- `REDACTED_PRO_INFO.json` — success, `id=1,1027`, 1 credit
- `REDACTED_PRO_GLOBAL_METRICS.json` — success, 1 credit
- `REDACTED_PRO_FEAR_AND_GREED.json` — success, 1 credit, `value` 9
- `REDACTED_PRO_ALTCOIN_SEASON.json` — success, 1 credit
- `REDACTED_PRO_PRICE_CONVERSION_USD.json` — success for `amount=1&symbol=BTC&convert=USD`, `error_code` 0, 1 credit, 23:25 HKT
- `REDACTED_PRO_PRICE_CONVERSION.json` — **failure** for `convert=USD,ETH`: HTTP 400, `error_code` 400, `credit_count` 0, “Your plan is limited to 1 convert options.” This is a Basic-plan limit on multiple convert currencies in one request, not a null `id`. Single-currency converts succeeded on the same plan. The agent retries one call per target when that 400 is returned. The plan was not upgraded.

## What the API made possible

- One vendor covers a desk-style question: a price, a ranked tape, and the market backdrop (dominance, Fear & Greed, Altcoin Season) without stitching several data sources.
- The Keyless Public API uses the same JSON envelope as the keyed Pro API, so fixture, keyless, and Pro modes can share parsers.
- v3 listings filters (`sort`, `tag`, price and market-cap ranges) are enough to build a small screener on the endpoint itself. Live Pro/keyless mode sends `sort=percent_change_24h` to `listings/latest` rather than re-ranking a short market-cap slice.

## Where the API got in the way (honest, actually hit)

1. **Anonymous rate limit (error 1022).** After a short burst of keyless probes on 29 Nov 2026, `GET /v2/tools/price-conversion` and `GET /v3/index/cmc100-latest` returned HTTP 429, `error_code` 1022: “You've reached the limit for anonymous access.” That is why convert has no captured live keyless body. Fixture conversions are derived from snapshot USD prices and labeled as derived, not as a live convert response. `cmc100-latest` is not used by the agent.
2. **Ticker reuse.** `quotes/latest?symbol=BTC,ETH` returned 20 assets that share those tickers, including inactive and low-ranked names. The tool picks a canonical asset and surfaces collisions instead of treating a symbol as unique.
3. **Mixed response shapes.** v3 cryptocurrency quotes/listings return `quote` as an array; v1 global metrics still returns `quote` as a currency-keyed object. Tags arrived as strings on listings and as objects on quotes. `error_code` is sometimes `"0"` and sometimes `0`. The client normalizes all of these.
4. **Listings sort reliability on keyless.** A keyless `sort=percent_change_24h` call returned HTTP 500 (`INTERNAL_SERVER_ERROR`) at 14:27:43 UTC, just after the 429s. A later retry at 15:06:17 UTC with `limit=50` returned HTTP 200. That successful 50-row body is the fixture universe for 24h-change sorts. Unfiltered 24h gainers include illiquid and zero-market-cap names; `volume_24h_min` or `market_cap_min` can tighten the list. The snapshot is still only the first 50 rows, not the entire CMC universe, and it is not live.
5. **Official SDK env var name.** SDK examples use `CMC_PRO_API_KEY`. The hackathon brief requires `CMC_API_KEY`, so this project uses a small `httpx` client and reads only `CMC_API_KEY`.
6. **Basic-plan convert limit.** Authenticated `price-conversion` with `convert=USD,ETH` returned HTTP 400, “Your plan is limited to 1 convert options.” Single-currency `convert=USD` (and a probe of `convert=ETH`) succeeded. The 400 record is kept. The client falls back to one single-convert call per target; the plan was not upgraded.
7. **Listings min/max filters are page-scoped.** `sort=percent_change_24h&limit=5&volume_24h_min=100000` returned one asset, because CMC applies the floor to that page, not the full market. The screener fetches a 200-row window when a range filter is set, then keeps the requested number of matches.

## Demo notes

- Local UI: `python -m cmc_market_agent serve --host 127.0.0.1 --port 8787`
- **Live Pro recording:** `demo/market-desk-live-pro-demo.mp4` (about 38 seconds, 29 Nov 2026, 23:30 HKT). The banner reads “Live Pro API,” not fixture. Screenshots: `demo-screenshots/01-landing-live-pro.png`, `02-market-brief-live-pro.png`, `03-btc-quote-with-collisions-live-pro.png`, `04-top-gainers-screener-live-pro.png`
- **Fixture recording (not live):** `demo/market-desk-fixture-demo.mp4` (about 36 seconds, 29 Nov 2026, 23:14–23:15 HKT), with fixture-labeled screenshots in the same folder. Do not treat those prices as current.
- The walkthrough covers a market brief with BTC and ETH, a BTC quote with ticker collisions, and top 5 gainers. The chat preset “Show today’s top 5 gainers” adds `volume_24h_min=100000`. CMC applies min/max filters to the requested page, not the whole market, so the agent fetches a 200-row sorted window and keeps the first 5 matches. The unfiltered `sort=percent_change_24h` sort remains available (ask for “unfiltered” or call the tool without that floor).
- There is no deployed public host. A local run plus these recordings is the demo

## Not included in this draft (do not invent)

- DoraHacks builder-profile fields (organization, community, intro, auto-generated display name)
- Metrics that were not measured (latency, credit use on a paid plan, user counts, accuracy scores)
- A public GitHub push or remote (not created)
- An X / `#BuildwithCMC` post (not posted)
- A submitted DoraHacks build (this file is a draft only)
