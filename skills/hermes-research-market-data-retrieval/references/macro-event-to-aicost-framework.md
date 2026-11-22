# Macro Event to AI-Cost Analysis Framework
Condensed from the July 7, 2026 Japan-market session (Nikkei -2.1% day, yen at 40-yr low).

## The question pattern
User sees a market move (e.g. Nikkei -2%, yen at 40-yr low) and asks: "will this raise AI cost, and why are people saying it will?"
Two distinct jobs:
1. Describe the market event with live data.
2. Trace causality: does the event actually move AI input costs, or is the "people say it will" claim built on a different / stale narrative?

## Live-data retrieval that worked
- Index level: `browser_navigate` to query1 chart API (see SKILL.md §2.5), then `browser_console` `document.body.innerText`.
- USD/JPY: Yahoo Finance `JPY=X` quote page.
- What people are CITING today: Google News RSS (browser or curl), `news.google.com/rss/search?q=...`. Sort by `pubDate`. Quote actual dated headlines, do not infer from memory or from articles shown earlier in the chat.

## Weak-currency → AI-cost causal chain (Japan, July 2026)
Japan's role in the AI supply chain: Tokyo Electron (equipment), Advantest (test), Shin-Etsu / SUMCO (wafers), JSR (photoresist), Kioxia (NAND). Weak yen affects these via:
- Input-cost inflation in JPY (energy, imported materials) → potential equipment price hikes / capacity risk. SLOW (quarters to show in quotes).
- Direct FX channel is currently a TAILWIND: Japanese equipment and Japan-based datacenter capex are CHEAPER in USD terms; Japan courts this with cheap baseload power + subsidies.

Cost-raising pathways all require an UNFIRED trigger:
- Tokyo / BOJ intervention to defend the yen → Japan (largest foreign holder of US Treasuries) sells USTs → US yields up → hyperscaler cost of capital up. (The "Japan's yen could become America's bond-market problem" channel, most direct.)
- Carry-trade unwind if the yen reverses → global risk-off hits tech / AI hardest.
- BOJ rate hike to defend the yen → financing for datacenter builds more expensive.

## Verdict framework to deliver
- State the mechanism is real but CONTINGENT, not a current price change.
- Separate "symptom / risk flag today" from "actual cost increase."
- Note that Nvidia's costs flow through TSMC (Taiwan), not Japan, a Japan-only event is a weak lever on API prices (OpenAI / Anthropic / Google set prices on GPU supply + capacity).
- Durable levers on AI cost are memory (HBM) pricing and where datacenters get built, both move slowly.
- Net: a weak yen is, right now, still net disinflationary for foreign AI capex in Japan. It flips to a cost headwind only if Tokyo defends the currency or the BOJ hikes. Watch that trigger, not the index dip.

## Pitfall (session-proven)
Do NOT answer "why are people saying X" with a cached earlier narrative. Search TODAY's discourse first (see research-source-standards pitfall). The user will call it out.
