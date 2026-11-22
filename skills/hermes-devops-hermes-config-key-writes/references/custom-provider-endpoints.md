# Adding a Backup / Custom OpenAI-Compatible Provider to Hermes

Concrete recipe for adding a secondary provider (e.g. NVIDIA NIM, any OpenAI-compatible
endpoint) so its models appear in the /model selector restricted to a chosen subset.

## Config shape (`custom_providers:` in config.yaml)

```yaml
custom_providers:
  - name: nvidia
    base_url: https://integrate.api.nvidia.com/v1
    key_env: NVIDIA_API_KEY
    api_mode: chat_completions
    discover_models: false
    models:
      - <model-id-1>
      - <model-id-2>
```

Put the key in `~/.hermes/.env` as `NVIDIA_API_KEY=...`, never inline in config.yaml
(key_env keeps secrets out of config).

## The allowlist mechanism (read these before trusting defaults)

- `hermes_cli/model_switch.py:: _models_config_is_allowlist`: a `models:` value shaped
  as a YAML LIST is an intentional allowlist; a DICT is per-model metadata, not a pin.
- `discover_models: false` (`model_switch_providers.py:: _discover_flag`) makes the
  picker use the configured `models:` list verbatim and skip the live `/v1/models` probe.
  Without it, a keyed endpoint always live-probes and the full vendor catalog replaces
  the pinned subset.
- Runtime resolution needs no extra wiring: `resolve_runtime_provider` rung 3
  (`_named_custom_rung` -> `_resolve_named_custom_runtime`) matches the entry by name
  alias and builds a `custom` + `chat_completions` runtime, pulling the key through
  `key_env` via the profile secret scope.

## Adding one model to an endpoint that already exists

Resolve the name the user speaks to the exact catalog ID before touching config: a
user-facing name is rarely the served ID (a name like "Nemotron 3.5 Super VL" is served
as `nvidia/nemotron-3.5-super-vl-120b-a12b`). List the live catalog with the account key
and match on the family, then pin that exact string:

```bash
KEY=$(grep -m1 '^NVIDIA_API_KEY=' "$LOCALAPPDATA/hermes/.env" | cut -d= -f2- | tr -d '\r"')
curl -s https://integrate.api.nvidia.com/v1/models -H "Authorization: Bearer $KEY" \
  | python -c "import json,sys; [print(m['id']) for m in json.load(sys.stdin)['data'] if 'nemotron' in m['id'].lower()]"
```

Then append the ID to the `models:` list of the entry (list form keeps it inside the
allowlist) and prove it with the 1-token call below. Write the list through the
sanctioned writer: read parsed `custom_providers`, append in Python, write the whole
`custom_providers` key back, and check the raw file for exactly one `custom_providers:`
line and one line holding the new ID.

Note the endpoint returns a `model` field in the response that can differ from the
requested ID (`private/<id>`); judge success on the HTTP status, not on that echo.

## Verifying a model is free / entitled when the catalog does not say

Many aggregator-style catalogs (NVIDIA integrate API) return only `{id, created,
owned_by}` per row with no pricing or tier flag. The free/allowed subset must be
pinned by explicit ID list, then proven per model with a 1-token chat completion
call before writing it into config; drop any ID that 402s/403s.

```bash
curl -s https://integrate.api.nvidia.com/v1/chat/completions \
  -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" \
  -d '{"model": "<id>", "messages": [{"role": "user", "content": "hi"}], "max_tokens": 5}'
```

## Pitfalls

- Pin by `discover_models: false` + list-shaped `models:`; do not rely on the endpoint
  to filter. A keyed endpoint always live-probes otherwise and the selector shows every
  model the vendor serves, not the subset the account is entitled to.
- Model IDs carry provider prefixes (`meta/llama-...`, `nvidia/...`); keep them exact.
- After writing, verify resolution with the runtime, not just the YAML parse. The
  practical entry point is `hermes_cli.runtime_provider.resolve_runtime_provider` with
  keyword args (`resolve_runtime_provider(requested="<name>", target_model="<id>")`),
  which returns a dict carrying `provider`, `base_url`, `api_mode`, `model`, `api_key`.
  `runtime_provider_custom._resolve_named_custom_runtime` is keyword-only
  (`requested_provider=...`) and rejects a positional name with a TypeError, so reach for
  it only when you need the lower rung.
- Selector surfaces: gateway `/model` (gateway/slash_commands_model.py) and the
  dashboard/TUI both flow through `hermes_cli.config.get_compatible_custom_providers(cfg)`,
  so one entry serves every picker surface. Call it with the loaded config and print the
  allowlist length for the entry you changed; that is the picker's own view.
