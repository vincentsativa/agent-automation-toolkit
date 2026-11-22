# Yahoo Finance Extraction Reference

## Successful Extraction (June 16, 2026)

**URL**: https://finance.yahoo.com/quote/CL=F

**Snapshot elements to target**:

| Data Point | Snapshot Location |
|------------|-------------------|
| Current price | `StaticText "75.64"` near heading "Crude Oil Jul 26 (CL=F)" |
| Change | `StaticText "+0.37"` and `StaticText "(+0.49%)"` |
| Timestamp | `StaticText "As of 9:48:14 PM EDT. Market Open."` |
| Open | `StaticText "75.72"` after "Open" label |
| Day's Range | `StaticText "75.42 - 76.06"` after "Day's Range" label |
| Bid/Ask | `StaticText "75.62"` / `StaticText "75.63"` after "Bid"/"Ask" labels |
| Volume | `StaticText "6.1k"` after "Volume" label |
| Contract | Heading shows "Crude Oil Jul 26 (CL=F)" |

## Extraction Pattern

From browser_navigate snapshot, look for:
1. Heading with symbol: `"Crude Oil Jul 26 (CL=F)"`
2. Large price number adjacent to heading
3. Change/percent pair
4. "As of [TIME] [TZ]" timestamp line
5. Key-value list: Open, Day's Range, Bid, Ask, Last Price, Volume

## Contract Month Note
The symbol `CL=F` always points to the **front-month contract**. The heading explicitly shows the month: "Crude Oil Jul 26" = July 2026 contract. Always report the contract month.

## Timezone
Yahoo Finance displays **US Eastern Time** (EDT/EST) explicitly in the timestamp. No conversion needed, report as shown.