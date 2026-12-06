---
name: prediction-markets
description: Use when asked for Kalshi bets. Screen odds from the API.
version: 0.1.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [prediction-markets, kalshi, odds, screening]
---

# Prediction Markets

Pull live odds from Kalshi's public read API and screen for markets where one outcome is a heavy favorite, then report picks with liquidity and payout math. No API key, no browser: plain `urllib` inside `execute_code` is enough. Kalshi is the only venue verified here; other venues (Polymarket, Betfair) are untested.

## When to Use

- User asks which prediction-market bets are likely winners, what the odds are on a market, or to browse/screen Kalshi.
- User names a single market to price: fetch that event directly rather than screening.

Don't use for: placing trades (requires an authenticated order API and is out of scope), or historical backtesting.

## Prerequisites

- Public endpoint `https://api.elections.kalshi.com/trade-api/v2` responds unauthenticated to `/events` and `/markets` reads.
- Endpoint/field detail lives in `references/kalshi-api.md`.

## Procedure

1. **Bulk-screen events.** In `execute_code`, paginate `GET /events?status=open&limit=200&with_nested_markets=true` on the returned `cursor` until it is absent, sleeping ~0.2s between pages. *Done when:* thousands of events accumulated and the cursor is exhausted (a partial sweep silently drops the heavy-volume events that live on later pages).
2. **Drop parlay rows.** Skip events whose ticker starts `KXMVE` (cross-category parlays priced at 0.0000) and keep only markets with `status == "active"`. *Done when:* every remaining event has 2+ tradeable single-outcome markets.
3. **Score each event.** Favorite price = max over its active markets of `float(yes_bid_dollars)`, falling back to `last_price_dollars` when the bid is 0. Event liquidity = sum of `float(volume_fp)` across its markets; keep the favorite leg's own volume too. *Done when:* every event has a favorite price and a summed volume.
4. **Apply the screen.** Keep favorites in **0.80 to 0.97** with event volume **>= $100K**, sorted client-side by volume descending. *Done when:* a non-empty candidate list exists (see Verification if it is empty).
5. **Verify finalists individually.** Re-fetch each pick with `GET /events/{event_ticker}?with_nested_markets=true`, or `GET /events?series_ticker={SERIES}` when you only know the series (the `kalshi.com/markets/<series>/...` path segment is the series, and a bare series as an event path 404s). *Done when:* bid, ask, volume and `close_time` for each reported pick came from a fresh single-event fetch.
6. **Report.** Per pick: bid/ask, leg volume, event volume, 24h volume, open interest, resolution date, ticker, and the dollar payout.

## Pitfalls

- **Event objects have no `volume` field** (it is `null`); sum nested `volume_fp` instead. Reading the event field yields 0 for every event and a screen that reports zero candidates when the data is fine.
- **Every numeric field is a fixed-point string** (`volume_fp`, `volume_24h_fp`, `open_interest_fp`, `yes_bid_dollars`). Cast with `float()`; there is no integer `volume` anywhere.
- **Do not trust server ordering.** `order_by=volume` on `/markets` returned zero-volume rows first. Fetch broadly, then sort yourself.
- **Quote both sides of the book.** A 93c bid with a 95c ask is 2c of slippage that roughly halves the edge; report bid and ask, never bid alone.
- **The website shows payout multipliers, not prices.** `kalshi.com/browse` prints `1.06x`; implied probability is about `1/multiplier`. The API's `yes_bid_dollars` is already probability in dollars.
- **Prefer `yes_bid` over `last_price`** for the favorite: the last trade can be hours stale, the bid is live.
- **Leg volume is not event liquidity.** Report both; a 93c leg on a $500 event is not a place to put size.
- **Price band is the screen, not a guarantee.** Below 0.80 it is not "good odds of picking a winner"; above 0.97 the payout is noise relative to a full-stake loss.

## Reporting Format

- One numbered **bold heading line per pick, blank line, then that pick's paragraphs** (the user's standing format for multi-item replies).
- Always state the payout in dollars: at price P, risk $P to win $1 (profit `1-P`), and give the resolution date, since a 93c pick that closes in 2028 locks capital far longer than one closing next week.
- Prices move: present them as the live book you just fetched, and point at the ticker so the user can open the market.

## Verification

- The screen returns at least one candidate. Zero candidates means a filter is wrong (event `volume` not summed, floats not cast, price band inverted), not that the exchange has no favorites: re-check step 3 before concluding the market is empty.
- Every reported number re-fetched from its own event endpoint in step 5 and matching what you printed.
- At least one short-horizon pick (resolution within days) among any five long ones, so the user sees the odds-versus-lock-up trade-off.
