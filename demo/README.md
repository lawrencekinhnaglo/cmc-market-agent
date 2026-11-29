# Demo recording

`market-desk-fixture-demo.mp4` is a short screen recording of the local Market Desk chat UI.

- **Mode: fixture snapshot — not live Pro data.** `CMC_API_KEY` was not set when this was recorded. Do not treat the prices as current.
- URL shown in the browser: `http://127.0.0.1:8787/?demo=1`
- Recorded 29 Nov 2026, 23:14–23:15 HKT (15:14–15:15 UTC), length about 36 seconds
- The session walks through a market brief (BTC and ETH), a BTC quote with ticker collisions, and today’s top 5 gainers
- The gold banner stays visible: **Fixture snapshot — not live prices**
- 24h gainers in this recording come from the frozen 50-row `sort=percent_change_24h` snapshot, not from a live Pro call

`?demo=1` only auto-plays those three prompts after a short hold on the landing screen. The normal UI at `/` does not auto-play.

A live Pro recording should replace this file after `CMC_API_KEY` is set and a redacted Pro evidence capture has succeeded. That has not happened yet.
