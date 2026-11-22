---
name: model-capacity-analysis
description: Framework for analyzing LLM parameter counts, active vs total weights, and their impact on compute costs (e.g., Ollama Pro billing) and factual stability.
---

# Model Capacity & Stability Analysis

This skill governs the analysis of Large Language Model architectures, specifically focusing on the distinction between total parameters and active parameters in Mixture-of-Experts (MoE) systems.

## Core Concepts
- **Total Parameters:** The sum of all weights in the model. Primarily affects disk space and VRAM requirements for loading.
- **Active Parameters:** The subset of weights used to process a single token. This is the primary driver of compute cost (TFLOPs) and billing in token-based cloud environments (e.g., Ollama Pro).
- **Routing Stability:** The efficiency and accuracy of the MoE router. Higher active parameter counts (per token) generally lead to higher stability and lower factual hallucination rates.

## Calculation Workflow
When evaluating an MoE model (e.g., DeepSeek, GLM, Kimi), do not rely on superficial totals. Calculate active weights as follows:
1. **Dense Layers:** Sum all parameters in non-MoE layers (Embeddings, LM Head, initial dense layers).
2. **Attention Block:** Calculate parameters for the attention mechanism (Heads $\times$ Head\_Dim $\times$ Hidden\_Size). Note if it uses MLA (Multi-head Latent Attention) or specific compression.
3. **MoE Layers:** (Number of MoE Layers) $\times$ (Experts per Token $\times$ Expert\_Intermediate\_Size $\times$ Hidden\_Size $\times$ 3 for GLU/SwiGLU).
4. **Shared Experts:** Add the weights of always-active shared experts.

## Pitfalls & Lessons
- **The "Tiny Active" Trap:** Models with very low active parameters relative to total size (e.g., < 20B active in a 100B+ model) are prone to "routing collapse" and factual instability.
- **Intermediate Size Matters:** A model with fewer experts but a larger `moe_intermediate_size` can have a higher active count and better reasoning than a model with many tiny experts.
- **Depth Over Width:** Deeper models (more layers) often maintain higher active counts and better coherence, even if the layer width is smaller.

## Inference Backend Awareness

Ollama runs models through three distinct backends (MLX, GGUF/llama.cpp, Cloud). Version-specific optimizations are **backend-specific**, never assume a speedup announced for one backend applies to another.

**Key pitfall:** When a user asks "does this speedup apply to Ollama Pro?", check whether the optimization is backend-specific. The MTP speculative decoding in Ollama 0.31 is an MLX kernel for Apple Silicon only. Cloud inference on NVIDIA GPUs does not automatically inherit local backend optimizations.

See `references/ollama-inference-backends.md` for the full breakdown of each backend, its hardware, quantization formats, and version-specific optimizations.

## Decision Table: Billing vs. Performance

| Active Param Range | Stability Profile | Billing Impact | Use Case |
| :--- | :--- | :--- | :--- |
| **< 20B** | High variance, "Flash" decay, factual instability | Lowest | High-volume, low-stakes summaries |
| **20B - 40B** | Balanced, moderate stability | Medium | General purpose, writing, basic coding |
| **50B+** | High stability, "Dense-like" feel, lower hallucination | Highest | Complex logic, critical facts, professional coding |
