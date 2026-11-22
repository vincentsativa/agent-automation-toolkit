---
name: market-data-retrieval
description: Retrieve real-time financial and commodity market data (oil, gold, crypto, equities, futures) using browser-based scraping as primary method with API fallbacks.
trigger: user asks for current price of oil, gold, bitcoin, stock, or any commodity/financial instrument
---

# Market Data Retrieval

## Core Principle
**Browser scraping Yahoo Finance is the most reliable method** for real-time commodity and equity prices. Public APIs are consistently rate-limited, require auth, or return stale data.

## Execution Order

### 1. Primary: Yahoo Finance via Browser
```
browser_navigate → https://finance.yahoo.com/quote/<SYMBOL>
```
For historical trends or multi-day changes, navigate to `https://finance.yahoo.com/quote/<SYMBOL>/history` to retrieve the price table.
Key symbols:
- WTI Crude Oil: `CL=F` (front-month NYMEX futures)
- Brent Crude: `BZ=F`
- Gold: `GC=F`
- Bitcoin: `BTC-USD`
- S&P 500: `^GSPC`
- Nasdaq: `^IXIC`

Extract from page snapshot:
- Current price (large number near symbol)
- Change amount and percentage
- Open, day's range, bid/ask, volume
- Timestamp (note: "As of X:XX PM EDT" = US Eastern time)

### 2. Fallback: Google Finance
```
browser_navigate → https://www.google.com/finance/quote/<SYMBOL>:<EXCHANGE>
```
Example: `CL:NMX` for WTI on NYMEX

### 2.5 Reliable exact numbers: query1 chart API via browser_console
When you need exact index levels (not just the page display), the terminal/curl path is often blocked but the browser tool reaches Yahoo's JSON API directly:
1. `browser_navigate` → `https://query1.finance.yahoo.com/v8/finance/chart/^N225?interval=1d&range=1mo` (encode `^` as `%5E`; `^N225` Nikkei, `^GSPC` S&P, `JPY=X` for USD/JPY)
2. `browser_console` expression: `document.body.innerText.slice(0,1500)` → raw JSON with `regularMarketPrice`, `chartPreviousClose`, `regularMarketDayHigh/Low`, `fiftyTwoWeekHigh/Low`.
Returns machine-clean numbers, more reliable than parsing the quote-page snapshot. Works when the in-app terminal is closed (execute_code's shell helper errors on the Windows/wsl env, so don't rely on it for fetches here).
See `references/macro-event-to-aicost-framework.md` for the macro-event -> AI-cost causal analysis (proven July 2026 Japan session). For "what are people saying / why are people claiming" questions, pair this with a fresh Google News RSS search (research-source-standards pitfall), never infer the live discourse from prior context in the same chat.

### 3. API Attempts (usually fail, try last)
- Yahoo Finance API: `https://query1.finance.yahoo.com/v7/finance/quote?symbols=CL=F` (rate limited)
- Alpha Vantage, Polygon, Finnhub, Twelve Data, all require API keys
- EIA API for official US government data (weekly, not real-time)

## Date/Timezone Handling
- **Yahoo Finance shows US Eastern time** (EDT/EST) explicitly: "As of 9:48 PM EDT"
- **Google News RSS returns UTC**, convert to user's timezone or clarify: "00:11 GMT = 8:11 PM EDT (previous day)"
- When user says "today," they mean their local date. UTC midnight = previous evening US time.

## User Preference (Critical)
- **Direct answer with live data first**, no preamble about "trying APIs"
- If browser works, report the numbers immediately
- Only mention API failures if browser also fails
- No apologies for tool limitations, just get the data

## Common Pitfalls
| Pitfall | Fix |
|---------|-----|
| Reporting UTC as "today" | Convert or clarify: "00:11 GMT Jun 17 = 8:11 PM EDT Jun 16" |
| Leading with API calls | Start with browser_navigate to Yahoo Finance |
| Saying "I don't have real-time data" | Use browser, you do have real-time access |
| Not specifying contract month | Always note: "July 2026 contract (CL=F)" |

## Verification
Cross-check with second source (Google Finance or Yahoo Finance different page) if price seems anomalous.

---