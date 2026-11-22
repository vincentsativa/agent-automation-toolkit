---
name: ml-model-release-tracking
description: Track and analyze upcoming ML model releases via Hugging Face Hub API and community activity patterns. Covers querying HF API for recent uploads, distinguishing official releases from community merges/quants, and identifying release signals.
tags: [mlops, research, huggingface, model-tracking, release-monitoring]
---

# ML Model Release Tracking

Track upcoming open-source LLM releases by monitoring Hugging Face Hub uploads, quantization activity, and community distillation patterns.

## Core Workflow

### 1. Query Official Org Repos & Primary Sources
- **Official Repos**: `curl -s "https://huggingface.co/api/models?author=org-name&sort=lastModified&direction=-1&limit=20"`
- **Primary Sources**: For 'anticipated' or rumored releases, prioritize verification of founder/official claims on X.com and company blogs. Aggregated news feeds (TensorFeed, etc.) are secondary and often lag behind primary announcements.
- **No Narrative**: Do not narrate the research plan. Execute tool calls immediately without describing the intent.

### 2. Filter Community vs Official
- **Official**: `author=org-name` (e.g., `deepseek-ai`, `nvidia`, `Qwen`, `Z.ai`)
- **Community quants/merges**: Random user orgs, high upload velocity, names like `*-GGUF`, `*-NVFP4`, `*-Abliterated`
- **Distillation/merge experiments**: Single group pushing 20+ merges in hours (e.g., `dementor-research`)

### 3. Release Signals
| Signal | Meaning |
|--------|---------|
| Official org uploads base + quant variants within days | Release imminent/active |
| Community GGUF/MLX/NVFP4 floods | Base model exists, quant ecosystem forming |
| Single group mass-merging base A into base B | Community distillation, not official |
| ASR/specialized models under same name | Different model family (e.g., Nemotron 3.5 = ASR) |

### 4. Release Cadence Patterns
- **NVIDIA**: Nemotron major ~annual (3 Ultra Jun 2024), quants follow fast
- **DeepSeek**: V3→V4 ~6-8 months, Flash/Pro variants simultaneous
- **Qwen**: Major ~6 months (Qwen3 Apr 2024), community fills gaps
- **Z.ai/GLM**: Major ~6 months, heavy quant push post-release
- **Moonshot/Kimi**: Iterative (K2→K2.6→K2.7), code variants mid-cycle

## Pitfalls

1. **Community merges ≠ official releases**, `Nemotron-3.6` on HF = community DPO merges, not NVIDIA
2. **Same name, different architecture**, Nemotron 3.5 = ASR model, not LLM successor
3. **Quant velocity ≠ base model velocity**, Heavy quantization can precede official quant repos by weeks
4. **Search API returns community first**, Always filter by `author=` for official
5. **Answer only what was asked**, When the user asks "what models are coming next," deliver the model list and nothing else. Do NOT add cron job status, session notes, or any other unrelated information. The user's exact instruction: "I want the fucking answer to the question I asked, and keep your mouth fucking shut about everything I didn't ask." Extra information, even if you think it's helpful context, is a violation.

## Reference Files

- `references/hf-api-patterns.md`, Common curl patterns and query parameters
- `references/org-release-patterns.md`, Documented release cadences per major org
- `references/answer-only-what-was-asked.md`, Session proof of the "extra information" violation and the correct response pattern
