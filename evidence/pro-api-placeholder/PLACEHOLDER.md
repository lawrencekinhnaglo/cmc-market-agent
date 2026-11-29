# PLACEHOLDER — redacted real Pro API call

A Pro API key was not available when this project was built, so this folder does not contain a live authenticated response. **Do not fabricate one.**

Once `CMC_API_KEY` is set (and is a real CoinMarketCap Pro key), run this from the repo root:

```bash
CMC_DATA_MODE=pro python scripts/capture_pro_evidence.py
```

That script writes one redacted JSON file per endpoint the agent uses (quotes, listings with `sort=percent_change_24h`, info, global metrics, Fear & Greed, Altcoin Season, and price-conversion). Each file has:

- method, URL, and query params
- the header name `X-CMC_PRO_API_KEY` with the value `[REDACTED]`
- the real `status` object and a short excerpt of `data`, or a redacted error record if that call failed

A Pro key was still not present when this placeholder was written, so those files are not in the repo until a real capture runs. Never commit the raw key.

Expected request shape (values will come from the live call):

```
GET https://pro-api.coinmarketcap.com/v3/cryptocurrency/quotes/latest?symbol=BTC,ETH&convert=USD&skip_invalid=true
Accept: application/json
X-CMC_PRO_API_KEY: [REDACTED]
```

Expected response envelope (from the official docs and from keyless calls, which share the same shape):

```json
{
  "status": {
    "timestamp": "ISO-8601",
    "error_code": "0",
    "error_message": "",
    "elapsed": 0,
    "credit_count": 1
  },
  "data": [
    {
      "id": 1,
      "name": "Bitcoin",
      "symbol": "BTC",
      "quote": [{ "id": 2781, "symbol": "USD", "price": "LIVE_PRICE_HERE" }]
    }
  ]
}
```
