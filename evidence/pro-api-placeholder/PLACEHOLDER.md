# Redacted Pro API evidence

This folder originally held a placeholder because no Pro key was available at first build. It now contains **real authenticated Pro captures** from 29 Nov 2026, 23:21–23:25 HKT. The header `X-CMC_PRO_API_KEY` is stored only as `[REDACTED]`. The raw key is not in these files and must not be committed.

See the README “Evidence of a real API call” section for the request list, timestamps, and the price-conversion 400 (Basic plan limited to 1 convert option) plus the successful single-currency convert.

To recapture after a key is set (never prints the key):

```bash
CMC_DATA_MODE=pro python scripts/capture_pro_evidence.py
```
