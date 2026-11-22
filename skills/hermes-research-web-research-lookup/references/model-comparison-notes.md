# Model comparison & AI industry context notes

Condensed, reusable context for questions comparing AI models or labs. Re-verify numbers with a fresh search before quoting; this is orientation, not a data source.

## How to read a model launch (2026 pattern)

1. Vendor headline benchmarks are run on the vendor's own harness. Independent harnesses (ARC Prize, Artificial Analysis) frequently score 20-40 points lower on the headline test. Always find the independent number before summarizing capability claims.
2. Check whether the vendor's own AGI/capability-defining benchmark (e.g. GDPval for OpenAI) appears in the launch materials. Its absence is a story in itself.
3. Staged access is standard: limited orgs / vetted partners first, paid tiers days later, free tier last or never. Enterprise admin enablement is often off by default.
4. Safety classifications drive product friction: a top-tier safety designation (e.g. OpenAI's Preparedness Framework Critical) means permanent runtime monitoring overhead, task pauses/stops, and refusals on benign topics. Quantify the overhead (e.g. a % compute tax) when discussing cost.
5. Per-token price is not per-task price. Terse models at high list prices can beat verbose cheap models on cost per successful task. Artificial Analysis publishes both token price and cost-per-task; use cost-per-task for comparisons.

## US frontier labs vs Chinese open-weights labs (structural trade)

- US hosted labs: liability armor as runtime product (monitoring classifiers, pauses, refusal filters, compute tax). Real alignment also exists baked into weights; the two are separable and vendors bundle them.
- Chinese labs (DeepSeek, Qwen, GLM, Kimi, MiniMax): mostly open weights (MIT / Apache 2.0 / custom licenses with revenue thresholds), minimal runtime friction, price far below US frontier APIs. Their 'safety' is baked-in censorship on China-sensitive topics (Tiananmen, Taiwan, leadership), verified by independent 2026 analysis, plus suppressed incident reporting. No incidents is partly no instrumentation and no centralized attack surface: open weights run on the downloader's machine, so agent-escape-style failures have nothing to escape from and nobody watching.
- Capability: Chinese open models match or approach US frontier on math, code, agentic tool use, and multilingual work; US lead is thin and often does not survive the price difference.
- Data residency is the counterweight for regulated buyers: China-hosted APIs fall under Chinese data law; self-hosting open weights is the mitigation.

## Benchmark shorthand (as of Sept 2026, re-verify)

- Artificial Analysis Intelligence Index: composite third-party score, tracks 200+ models, publishes cost per task. Use it as the neutral first stop for 'is X actually better than Y'.
- ARC-AGI-3: novel-reasoning benchmark; ARC Prize publishes independent harness scores that can differ wildly from vendor claims.
- OSWorld 2.0 / ScreenSpot-Pro: computer-use / GUI operation. The differentiator domain for frontier models in 2026.
- Terminal-Bench, DeepSWE, Coding Agent Index: agentic coding; cost per successful task is the number that matters.
