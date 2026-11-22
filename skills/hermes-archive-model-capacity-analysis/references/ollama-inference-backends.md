# Ollama Inference Backends & Version-Specific Optimizations

Ollama runs models through three distinct inference backends. Version updates and performance optimizations are **backend-specific**, never assume a speedup announced for one applies to another.

## 1. MLX Backend (Apple Silicon, local)

- **Framework:** Apple MLX
- **Hardware:** M-series Macs only
- **Quantization:** nvfp4 (native), fp16, int4
- **Key optimization (0.31):** Multi-token prediction (MTP) / speculative decoding for Gemma 4. Custom batch verification kernel contributed to MLX. 50.2 -> 95.0 tok/s on M5 Max (90% faster on Aider polyglot).
- **Scope:** Local-only. Does NOT apply to cloud inference.

## 2. GGUF / llama.cpp Backend (local, cross-platform)

- **Framework:** llama.cpp
- **Hardware:** NVIDIA, AMD, Intel, Apple Silicon (via GGUF)
- **Quantization:** Q2-Q8, Q4_K_M, IQ, etc.
- **Key optimization (0.30):** Faster throughput on NVIDIA hardware via llama.cpp improvements. Vulkan support for wider GPU compatibility.
- **Scope:** Local-only. Augments MLX on Apple Silicon for models not available in MLX format.

## 3. Cloud Backend (Ollama Pro / Max)

- **Infrastructure:** Ollama's own NVIDIA GPU servers
- **Hardware:** Blackwell, Vera Rubin (NVFP4 accelerated data formats)
- **Weights:** Native weights as released by model provider (not quantized)
- **Billing:** GPU-time based, not token-count based. Usage measured by actual GPU utilization.
- **Version dependency:** Cloud servers run a version of Ollama server-side. If Ollama deploys a new version to their cloud infra, cloud models can benefit from server-side optimizations. But optimizations announced for local backends (MLX MTP, llama.cpp kernels) do NOT automatically apply to cloud, they must be separately implemented for the NVIDIA stack.
- **Current status (June 2026):** No announced MTP / speculative decoding for cloud Gemma 4. The MTP speedup is MLX-specific.

## Key Pitfall

When a user asks "does this speedup apply to Ollama Pro?", the answer depends on which backend the cloud runs. Do not assume. Check:
1. Is the optimization backend-specific (MLX kernel, CUDA kernel, etc.)?
2. Has Ollama announced deploying it to cloud servers?
3. Does the cloud model use the same architecture that enables the optimization (e.g., Gemma 4's built-in draft model for MTP)?

If the blog post or announcement only benchmarks on Apple Silicon / MLX, the optimization is local-only unless stated otherwise.
