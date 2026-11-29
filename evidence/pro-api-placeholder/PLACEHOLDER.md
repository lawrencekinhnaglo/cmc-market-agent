# PLACEHOLDER — redacted real Pro API call

A Pro API key was not available when this project was built, so this folder does not contain a live authenticated response. **Do not fabricate one.**

Once `CMC_API_KEY` is set (and is a real CoinMarketCap Pro key), run this from the repo root:

```bash
CMC_DATA_MODE=pro python scripts/capture_pro_evidence.py
```

That script writes `REDACTED_PRO_QUOTES_LATEST.json` with:

- method, URL, and query params for `GET /v3/cryptocurrency/quotes/latest`
- the header name `X-CMC_PRO_API_KEY` with the value `[REDACTED]`
- the real `status` object and a short excerpt of `data`

Paste that file, or a screenshot of the same call from your HTTP client, into the submission. Never commit the raw key.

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
