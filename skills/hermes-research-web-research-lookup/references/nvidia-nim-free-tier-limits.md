# NVIDIA NIM Free Tier Rate Limits

## Where to find it in your account
1. Sign in at https://build.nvidia.com
2. Go to Settings → API Keys: https://build.nvidia.com/settings/api-keys
3. Account navigation shows your personal rate limit. The UI wording is "Up to 40 rpm".

## What NVIDIA actually publishes
- NVIDIA does not publish a stable universal per-model RPM/TPM/RPD table for the free tier.
- Official NIM FAQ says limits vary by model, use-case and current platform traffic.
- The limit is enforced per nvapi- key, account-wide, shared across all models called on that key.

## Community-observed baseline
- Widely cited ~40 Requests Per Minute per key as of mid-2026.
- Forum moderators in April-May 2026 acknowledged "the 40 rpm rate limit" for free tier and stated no official increases are granted on the free tier.
- Some sources from April 2026 quote ~30 req/min per API key as observed.

## Use this when answering rate-limit questions
- Accept the user's account UI value as ground truth for their account.
- If asked for official docs, state that NVIDIA does not publish a fixed number; the source of truth is the build.nvidia.com account UI.
- Do not present ~40 RPM as a guaranteed SLA. Use "Up to 40 rpm" phrasing and note variance by model/traffic.
