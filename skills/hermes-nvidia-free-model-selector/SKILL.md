---
name: nvidia-free-model-selector
version: 1
author: hermes-agent
license: private
metadata:
  hermes:
    tags:
      - nvidia
      - nim
      - free-endpoint
      - model-selector
      - config.yaml
    related_skills: []
description: Use when adding NVIDIA free models to the Hermes selector.
---

# NVIDIA Free Endpoint Model Selector

Class-level workflow for keeping the Hermes `nvidia-free` provider's model list current with the newest models added to NVIDIA build.nvidia.com's free tier.

## When to Use

User asks for newest NVIDIA free-endpoint models, wants to add one to the selector, or reports a model missing from the selector.

## Procedure

### 1. Discover newest models on build.nvidia.com

The model list page (`build.nvidia.com/models`) shows only relative ages (`1w`, `3w`, `1mo`) and **no calendar dates**, so never trust the list view for dates. Fetch each candidate model's detail page at `build.nvidia.com/qc69jvmznzxy/<slug>.md` via `web_extract` and read its YAML frontmatter:

- `updated:`, ISO timestamp of last page edit.
- `Release Date: Build.NVIDIA.com:`, the actual add date.

Preferred search to surface candidates: `site:build.nvidia.com "Free Endpoint" model newest`, then filter by recency.

### 2. Confirm free-endpoint status

Build.NVIDIA.com lists 40+ models but only some carry the "Free Endpoint" badge. Cross-check against the last verified probe (Oct 2026) of working free chat endpoint IDs at `https://integrate.api.nvidia.com/v1`. If a model is newer than the last probe, its free status is unconfirmed, state that explicitly, do not assert it.

### 3. Add to the Hermes selector

Edit `C:/Users/<user>/AppData/Local/hermes/config.yaml`. Locate the `custom_providers` block named `nvidia-free`:

```yaml
custom_providers:
  - name: nvidia-free
    base_url: https://integrate.api.nvidia.com/v1
    key_env: NVIDIA_API_KEY
    api_mode: chat_completions
    discover_models: false
    models:
      - deepseek-ai/deepseek-v4.1-flash
      ...
```

Append the new model ID as a `- ` list item under `models:`, keeping alphabetical-by-provider grouping where sensible (e.g. `mistralai/...` near `mistralai/mistral-nemotron`).

### 4. Verify the edit

Re-read the edited lines of `config.yaml` to confirm the item landed at the right indentation under `models:`. Run YAML lint if available (`python -c "import yaml; yaml.safe_load(open(...))"`) to confirm the file still parses.

## User preferences (always on)

- Concise, direct answers. No preamble, no warnings, no risk notes, no "one thing worth knowing."
- No em dashes in any output.
- Do not critique the user's writing or prompts, execute as-is.
- Verify before asserting: every date or claim about a model must trace to the Build.NVIDIA.com model page frontmatter, not a relative-age tag.
- If free-endpoint status cannot be confirmed, say so explicitly rather than asserting.

## Pitfalls

- List-view relative ages (`1w`/`3w`) are not dates and can mislead about what is newest, always go to the detail page for the `Release Date` field.
- `discover_models: false` means the model list is static manual editing, not auto-discovery, new models require a config edit plus a Hermes restart/reload to appear in the selector.
- The browser tool is unavailable on this Windows host (CDP port refused), use `web_extract`, not `browser_exec`, for build.nvidia.com.
- Do not claim a model is on the free tier unless it appears in a verified probe list; mark unconfirmed additions as such.

## References

None yet, add under `references/` when a topic needs reusable depth.
