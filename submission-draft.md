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

Market Desk is a CoinMarketCap market-data agent that puts quotes, a listings screener, and market-wide context in front of an LLM. The same tools run as an MCP server and as a local demo chat, so a person can ask “what is SOL doing, and what is the tape around it?” without opening several CMC pages. Named-asset quotes disambiguate reused tickers, the screener sends `sort` to `GET /v3/cryptocurrency/listings/latest` (so 24h gainers are not a local re-sort of a short top-market-cap slice), and a market brief composes global metrics, Fear & Greed, the Altcoin Season Index, and the top of the tape. Live use is meant to go through the authenticated Pro API via `CMC_API_KEY`. Until a key is present, the demo runs on a clearly labeled fixture snapshot captured from CMC’s Keyless Public API on 29 Nov 2026.

## CMC API endpoints actually used

All of the following are used by the agent (tool names in parentheses):

- `GET /v3/cryptocurrency/quotes/latest` — `get_quotes`, `market_brief`
- `GET /v3/cryptocurrency/listings/latest` — `screen_listings`, `market_brief`
- `GET /v2/cryptocurrency/info` — `get_asset_profile`
- `GET /v1/global-metrics/quotes/latest` — `get_market_backdrop`, `market_brief`
- `GET /v3/fear-and-greed/latest` — `get_market_backdrop`, `market_brief`
- `GET /v1/altcoin-season-index/latest` — `get_market_backdrop`, `market_brief`
- `GET /v2/tools/price-conversion` — `convert_amount`

These were verified against the Keyless Public API (same JSON envelope as Pro) on 29 Nov 2026. An authenticated Pro capture has **not** been made yet, because `CMC_API_KEY` was not available in the project `.env` when this draft was written. Do not invent one.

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
6. **No authenticated Pro evidence yet.** A Pro API key was not in the local `.env` when this draft was written, so there is no redacted Pro request/response to attach. The capture script is `scripts/capture_pro_evidence.py`. This draft will need an update after a real Pro call succeeds.

## Demo notes

- Local UI: `python -m cmc_market_agent serve --host 127.0.0.1 --port 8787`
- Recorded demo (fixture mode, not live Pro): `demo/market-desk-fixture-demo.mp4` (about 36 seconds, 29 Nov 2026, 23:14–23:15 HKT). The browser shows `http://127.0.0.1:8787/?demo=1` and a gold banner reading “Fixture snapshot — not live prices.”
- Screenshots from the same session: `demo-screenshots/01-landing-fixture-mode.png`, `02-market-brief.png`, `03-btc-quote-with-collisions.png`, `04-top-gainers-screener.png`
- The recording walks through a market brief with BTC and ETH, a BTC quote with ticker collisions, and top 5 gainers from the 50-row `percent_change_24h` fixture snapshot
- There is no deployed public host. A local run plus this recording is the demo
- A live Pro demo should be recorded after a key is available; that has not been done

## Not included in this draft (do not invent)

- DoraHacks builder-profile fields (organization, community, intro, auto-generated display name)
- Metrics that were not measured (latency, credit use on a paid plan, user counts, accuracy scores)
- A public GitHub push or remote (not created)
- An X / `#BuildwithCMC` post (not posted)
- A submitted DoraHacks build (this file is a draft only)
