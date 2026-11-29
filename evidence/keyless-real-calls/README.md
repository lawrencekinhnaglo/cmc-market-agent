# Real Keyless Public API calls (no API key)

These files are honest captures made on 29 Nov 2026, 22:27–22:30 HKT (14:27–14:30 UTC) from this machine, **without** an `X-CMC_PRO_API_KEY` header.

Base URL: `https://pro-api.coinmarketcap.com/public-api`

| File | Request | HTTP | Notes |
| --- | --- | --- | --- |
| `listings.json` | `GET /v3/cryptocurrency/listings/latest?limit=2&convert=USD` | 200 | Early shape check |
| `listings15.json` | `GET /v3/cryptocurrency/listings/latest?limit=15&convert=USD&sort=market_cap` | 200 | Used as the listings fixture |
| `quotes.json` | `GET /v3/cryptocurrency/quotes/latest?symbol=BTC,ETH&convert=USD&skip_invalid=true` | 200 | Returned 20 assets sharing those tickers |
| `global.json` | `GET /v1/global-metrics/quotes/latest?convert=USD` | 200 | |
| `fear.json` | `GET /v3/fear-and-greed/latest` | 200 | |
| `altcoin.json` | `GET /v1/altcoin-season-index/latest` | 200 | |
| `info.json` | `GET /v2/cryptocurrency/info?id=1,1027` | 200 | |
| `convert.json` | `GET /v2/tools/price-conversion?amount=1&symbol=BTC&convert=USD,ETH` | 429 | error_code 1022, anonymous limit |
| `cmc100.json` | `GET /v3/index/cmc100-latest` | 429 | error_code 1022 (endpoint not used by the agent) |
| `gainers.json` | `GET /v3/cryptocurrency/listings/latest?limit=5&sort=percent_change_24h&sort_dir=desc&convert=USD` | 500 | `INTERNAL_SERVER_ERROR`, after the 429s, at 14:27:43 UTC |
| `gainers50.json` | `GET /v3/cryptocurrency/listings/latest?limit=50&sort=percent_change_24h&sort_dir=desc&convert=USD` | 200 | Later retry at 23:06 HKT / 15:06:17 UTC. Used as the fixture universe for 24h-change sorts. Unfiltered; includes illiquid names. |

Matching `*.headers` files are the raw HTTP response headers from those calls. No API key was sent or received.
