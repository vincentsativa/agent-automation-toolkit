# Store Saturation Probe

How to measure whether an Apify Store niche is open, without a browser.

## The problem it solves

The store UI search is a JS shell. `https://apify.com/store?search=<term>` returns the same byte count for every term, so a batch of searches appears to work while saving the same page repeatedly. The tell is identical file sizes across different queries.

## The endpoint

    https://api.apify.com/v2/store?search=<term>&limit=100&offset=<n>

- No auth required.
- Returns JSON with `data.items[]`, each having `title`, `name`, `username`, `description`.
- `limit` is capped at 100. Page with `offset` until a page comes back short.
- `data.total` is capped at the limit, so it is not a result count. Count the items yourself.

`scrapling extract get` saves the JSON to a `.txt` file, and `json.load` reads it back with no conversion problem.

## Why raw counts lie

Search is fuzzy. A phrase like "ai visibility" returns web scrapers and Instagram tools because of loose token matching, so `count=100` on the first page means nothing. Filter each page for the phrase (case-insensitive) across `title + description` before counting.

A term with few real matches returns a short page early, and that short page is itself the signal: a query that only yields 40 results total has at most 40 Actors in that space.

## Interpreting the result

- 0 phrase hits over 300 scanned: open field.
- 1 to 4: thin, with named incumbents to differentiate against.
- 5 or more: occupied, regardless of how small each Actor looks.

Always re-probe before quoting a count. The store changes weekly, and a count from an older session is a stale claim, not evidence.

## Related checks that changed the answer

- Single-word technical terms (`mcp`, `edgar`, `vin`) mostly match wrappers and integrations, so treat a huge raw count as noise and read the top titles by hand.
- Adjacent products can occupy a niche without matching its phrase: a chatbot security auditor does not make an MCP server audit crowded, but a firewalls-only MCP product still belongs in the report as a neighbor.
