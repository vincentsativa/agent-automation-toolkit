# Benchmark sources and transcription

## Vendor blog URL patterns

- Kimi / Moonshot: `kimi.com/en/blog/<slug>` (index: `kimi.ai/blog`) - the index lists every release with its date, which is the fastest way to confirm a launch date without trusting news coverage.
- Where the lab posts an X announcement, treat it as the rollout signal, not the spec source: X posts truncate the blog link and drop pricing.

## Transcribing an image results table

`web_extract` on a blog returns the table as `[IMAGE: alt]` with the alt text describing the columns. That description is not the data.

1. Copy the image URL from the extracted markdown (vendor CDNs serve these without auth).
2. Call `vision_analyze` with a question in this shape:
   > Extract the full benchmark table: every benchmark name, and every model's score (list the columns). List all numbers exactly as shown. Also transcribe any footnotes about evaluation settings.
3. Require the footnotes. They hold the conditions that make a number reportable:
   - reasoning effort used (max vs default) - a max-effort score is not comparable to a default-effort score from another lab
   - harness (Claude Code vs mini-SWE vs vendor-internal) - harness choice moves agentic coding scores by tens of points
   - rows marked internal - these are the lab's own tests, not independent benchmarks
   - scores copied from a competitor's blog - possibly a weaker harness, caveat travels with the number
4. Cross-check the row count the lab claims against the rows transcribed. A post that says "33 rows" and a table with 33 rows is consistent; a mismatch means the image was cropped.

## Same-tier vs frontier columns

Comparison columns in a launch table are chosen by the lab. Classify them yourself before writing: same-tier flash models of comparable size, versus frontier models an order of magnitude more expensive. A win over a same-tier column is expected; a loss to a frontier column is not a story. Report both, labelled.
