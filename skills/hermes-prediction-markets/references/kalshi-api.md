# Kalshi public API notes

Base `https://api.elections.kalshi.com/trade-api/v2`, no auth for reads, plain `urllib` in `execute_code` works. Numeric values arrive as fixed-point **strings**; cast with `float()`.

## Endpoints

- `GET /events?status=open&limit=200&with_nested_markets=true`, primary screen. Events nest their `markets[]`. Paginate: append the returned `cursor` as `&cursor=...`, stop when absent (thousands of open events, tens of pages, ~0.2s sleeps).
- `GET /events/{event_ticker}?with_nested_markets=true`, verify one finalist: bid/ask, volumes, `close_time`.
- `GET /events?series_ticker={SERIES}&limit=5&with_nested_markets=true`, when you only know the series from a site URL (`kalshi.com/markets/kxheisman/...` -> series `KXHEISMAN`). Event tickers carry suffixes (`KXHEISMAN-27`); a bare series used as an event path returns 404.
- `GET /markets?status=open&limit=1000&order_by=volume`, flat market list; ordering is unreliable, prefer `/events`.

## Field glossary

- `market.yes_bid_dollars` / `yes_ask_dollars`, best YES bid/ask in dollars = implied probability (0.93 = 93%).
- `market.last_price_dollars`, last trade, can be stale; fallback only when the bid is 0.
- `market.volume_fp`, `volume_24h_fp`, `open_interest_fp`, per-leg volume/interest, strings; sum over an event for total liquidity.
- `market.yes_sub_title` / `market.title`, the outcome text ("Hike 25bps").
- `event.title`, the question; `event.category`, coarse category; `event.markets[]`, only `status == "active"` rows trade.
- Event-level `volume` is **null**, never read it.
- Event tickers beginning `KXMVE` are cross-category parlays (4+ legs, prices 0.0000), exclude from single-outcome screens.

## Screening code (the shape that ran end to end, ~8000 events in ~22s)

```python
import json, urllib.request, urllib.parse, time

def f(x):
    try: return float(x)
    except: return 0.0

events, cursor, pages = [], None, 0
while pages < 60:
    url = "https://api.elections.kalshi.com/trade-api/v2/events?status=open&limit=200&with_nested_markets=true"
    if cursor: url += "&cursor=" + urllib.parse.quote(cursor)
    with urllib.request.urlopen(url, timeout=30) as r:
        d = json.loads(r.read().decode())
    events += d.get("events", [])
    cursor, pages = d.get("cursor"), pages + 1
    if not cursor: break
    time.sleep(0.2)

cands = []
for e in events:
    if (e.get("event_ticker") or "").startswith("KXMVE"): continue
    ms = [m for m in (e.get("markets") or []) if m.get("status") == "active"]
    if len(ms) < 2: continue
    best = max(ms, key=lambda m: f(m.get("yes_bid_dollars")) or f(m.get("last_price_dollars")))
    price = f(best.get("yes_bid_dollars")) or f(best.get("last_price_dollars"))
    evol = sum(f(m.get("volume_fp")) for m in ms)
    if 0.80 <= price <= 0.97 and evol >= 100000:
        cands.append((price, evol, f(best.get("volume_fp")), f(best.get("volume_24h_fp")),
                      f(best.get("open_interest_fp")), e.get("event_ticker"), best.get("ticker"),
                      e.get("title"), (best.get("yes_sub_title") or "")[:70], best.get("close_time")))

cands.sort(key=lambda c: -c[1])   # client-side sort; server ordering is untrustworthy
for c in cands[:20]:
    print(f"{c[0]:.2f} evol=${c[1]:,.0f} leg=${c[2]:,.0f} close={c[9]} | {c[7]} :: {c[8]} | {c[6]}")
```

Website fallback for a quick eyeball: `web_extract` on `https://kalshi.com/browse?order_by=volume&status=open` returns outcome multipliers (`1.06x` => ~94%), useful when you only need a handful of headline markets, but it carries no bid/ask or open interest.
