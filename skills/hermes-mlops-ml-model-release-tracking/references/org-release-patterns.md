# Major Org Release Patterns (as of July 2026)

## NVIDIA (Nemotron)
| Model | Release | Notes |
|-------|---------|-------|
| Nemotron 3 Ultra (550B-A55B) | Jun 2024 | Flagship MoE; active quant ecosystem (RedHatAI, meshllm) |
| Nemotron 3.5 | Mid 2026 | ASR models (speech), not LLM |
| Nemotron-Nano-30B-A3B | 2025 | Small MoE; base for community DPO mixes |
| **Nemotron 4** | **Not announced** | Community "3.6/4" = Nemotron-Nano + Qwen DPO mixes |

**Cadence**: ~12-18 months for flagship; quant drops monthly

## DeepSeek
| Model | Release | Notes |
|-------|---------|-------|
| DeepSeek-V4-Flash / V4-Pro | Jul 2026 | Official `deepseek-ai` org uploads Jul 4, 2026 |
| DeepSeek-V4-Base / Flash-Base | Apr 2026 | Base models |
| DeepSeek-V3.2-Speciale | Dec 2025 | Specialized variant |
| DeepSeek-R1 | Jan 2025 | Reasoning model |
| **R2 (reasoning) / V5** | **Not announced** | Delayed: CEO held it back over quality; Huawei Ascend training run failed, pivoted back to Nvidia for training. $7.4B external raise (first ever) buys compute; expect V4.x tuning-cycle releases + open vision weights as the interim relevance play. |

**Cadence**: ~6-8 months for V-series; active Flash/Pro split. **Flash is the market-share model**: Flash gets the fastest tuning-cycle updates and jumps largest between generations (V3 Flash → V4 Flash was a real capability jump, not a patch), so mid-generation V4.5-style bumps land there first. Experimental/API-only preview variants (e.g., Vision) ship as proper open-weights releases weeks later. Watch the official API change log + HF org as the only authoritative signals; deprecation notices for legacy aliases (deepseek-chat/reasoner) are housekeeping renames, NOT a new-release date.

## Qwen (Alibaba)
| Model | Release | Notes |
|-------|---------|-------|
| Qwen3.5 | Mid 2026 | Base for many community DPO runs (dementor-research) |
| Qwen3.6 | Jul 2026 | Active community distillation target |
| Qwen3 | Early 2026 | Major release |

**Cadence**: ~4-6 months; heavy community distillation ecosystem

## Z.ai (GLM)
| Model | Release | Notes |
|-------|---------|-------|
| GLM-5.3 (full) | Aug 14 2026 launch, NO weights at launch | Text-only, 1M ctx, ~753B base (same as 5.2), gains from post-training. Weights promised ~2 weeks after launch (≈Aug 28) pending "safety hardening" |
| GLM-5.3-Flash | Aug 26 2026 | 320B-A18B MoE, MIT weights on HF same day. = the mystery "Ox Alpha" model on OpenRouter/OpenCode. First native multimodal in GLM-5. Trained on domestic Chinese chips (no NVIDIA). |
| GLM-5.2 | Jul 2026 | Active quant/abliteration ecosystem (NVFP4, FP8, GGUF) |
| GLM-5.x | 2025-2026 | Rapid iteration |

**Cadence**: ~3-4 months; aggressive quantization community. **Fastest point-release iterator in the open-weight field**: after a flagship + Flash pair ships, expect 5.x.x refreshes on both within weeks, not months.

**GLM-5.3-specific caveat**: Flash ≠ full. Search results and community GGUF repos ("GLM-5.3" quants) conflate the two. Only Flash had official open weights as of the reveal; a community `GLM-5.3-MXFP4...-GGUF` is a re-quant of unpublished BF16 weights, not an official release. When checking "did GLM-5.3 weights drop," verify `zai-org/GLM-5.3` exists on HF, don't trust search snippets or community repos.

**Weights-delay pattern**: Z.ai broke its day-one-open-weights streak with GLM-5.3 (first frontier release in Aug 2026 launched API-free and weight-free, access only via paid Coding Plan for ~2 weeks). When a model launches without weights, note the promised date and check the official org repo on that date.

## Meta / Open-Weight Landscape Shift
| Model | Release | Notes |
|-------|---------|-------|
| Muse Spark | Apr 2026 | First fully closed Meta frontier model (Meta Superintelligence Labs); no weights, app-only distribution |
| Llama line | Legacy | Existing models remain downloadable; future open releases uncertain, no timeline committed |

**Landscape rule**: Meta's pivot removed the last prominent Western open-weight champion at the frontier. Open-weight leadership is now Chinese labs (DeepSeek, Qwen, Z.AI, Tencent, MiniMax) on 2-6 week iteration cycles; Western open cadence is limited to Google Gemma and Mistral mid-tier. Any "next big open release" prediction should default to a Chinese lab unless verified otherwise. Labs flipping their top-tier model closed (Meta Muse Spark, Alibaba Qwen3.7 Max) is a real pattern, open vs closed strategy can flip per-tier within the same lab.

## Kimi / Moonshot
| Model | Release | Notes |
|-------|---------|-------|
| Kimi-K2.7 | Jul 2026 | Code-focused; active GGUF/MLX quant |
| Kimi-K2.6 | Jun 2026 | Base for distillation |

**Cadence**: ~1-2 months for point releases

## MiniMax
| Model | Release | Notes |
|-------|---------|-------|
| MiniMax-M3 | Jun 2026 | 428B-A23B, native multimodal, 1M ctx (MiniMax Sparse Attention) |
| MiniMax M2.7 / M2.5 | Early 2026 | M-series point releases |
| H3 (video), Music-3.0 | Jul 2026 | Non-LLM releases kept shipping while the flagship is in training |
| **M3 Pro / "M4" (2.7T)** | **Rumored Q3 2026, unconfirmed** | Reuters/The Information report a 2.7T open-weight model; MiniMax declined to comment |

**Cadence**: ~2-3 months for M-series point releases. **Quiet-gap signal**: shipping non-LLM models (music, video, speech) while the LLM line goes silent = flagship training run in endgame, not stagnation. Large capital raises (IPO, placement) explicitly for AI infrastructure precede flagship launches. Verify next-model claims against the official release notes page, not aggregator sites.

## Release Signals to Watch
1. **Official org upload** (`author=ORG`) → authoritative
2. **Quant ecosystem activation** (RedHatAI, unsloth, avlp12, etc.) → model is "real"
3. **Community DPO explosion** (dementor-research, etc.) → base model exists and is capable
4. **No official upload + only community mixes** → vaporware or mislabeled