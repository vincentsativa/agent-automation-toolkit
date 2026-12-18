---
name: agent-model-selectors
description: >
  Where every model/provider selector lives across Vinny's agents, and how to change one
  without breaking a config. Covers the Telegram `/model` picker in WSL Hermes, Windows
  Hermes, the fifi Hermes profile and InstaBox Hermes, the separate `custom_providers` rows
  (nvidia-free, ollama-com, nvidia-nim), the NVIDIA NIM model-id format, `discover_models`,
  the comment-preserving edit, the backup, and the read-back that proves the list landed.
  Use when Vinny says "add <model> to my selector", "add this to NVIDIA NIM", "my telegram
  selector", "all agents should have only these models", "change the models list", "add a
  provider", or names a model he wants selectable in an agent.
---

# Agent model selectors

One rule above everything here: the picker's list comes from a config file, so the job is
never done until the parsed provider block has been read back from that exact file and its
model count matches what he named.

## The four Hermes homes, and the exact key in each

| Agent | Config file | Provider key that is the NVIDIA NIM row |
| --- | --- | --- |
| **WSL Hermes** (Frank) | `~/.hermes/config.yaml` inside `wsl -u vincent` | `providers.nvidia-nim` (carries its own `base_url` + `api_key` inline) |
| **Windows Hermes** (Karma) | `C:\Users\<user>\AppData\Local\hermes\config.yaml` | `providers.nvidia` (built-in row, no `base_url`, credential from `NVIDIA_API_KEY`) |
| **fifi profile** (same Windows box) | `C:\Users\<user>\AppData\Local\hermes\profiles\fifi\config.yaml` | `providers.nvidia` |
| **InstaBox Hermes** | `/data/home/.hermes/config.yaml` on `freemachine` | `providers.nvidia-nim` (`discover_models: false`, key from env) |

Two different keys mean the same thing. Do not assume `nvidia-nim` exists on Windows or
`nvidia` exists in WSL. Grep first:

```bash
grep -n -iE "^providers:|^custom_providers:|nvidia|nim" <config.yaml> | grep -v api_key
```

The `nvidia` built-in provider resolves to `https://integrate.api.nvidia.com/v1`
(`agent/agent_init.py` matches `integrate.api.nvidia.com`), so both keys are the NVIDIA NIM
selection in the picker.

## The second list nobody means: `custom_providers`

Windows Hermes and fifi both also carry a `custom_providers` entry named `nvidia-free`, with
its own 19-model list pointing at the same NIM endpoint. That is a separate picker row
labelled `nvidia-free`. "The NVIDIA NIM selection" means the `providers.*` row above. If the
word he used is `nvidia-free`, edit that entry's `models` instead. Never edit both because
they look alike.

Other real rows in the same files: `providers.ollama-com` (WSL, with `api_key` inline),
`providers.nvidia` (Windows, fifi). `model.provider` / `model.default` at the top of each
file is the *active* route, not the list.

## `discover_models` decides whether "only these models" is true

- `discover_models: false` pins the row to the declared `models:` list.
- Absent or `true`, the picker probes `/v1/models` and widens the row (NIM returns a few
  hundred ids, embeddings and safety classifiers included).

So "only these models" is a two-line change: the list, plus `discover_models: false` in the
same block. It goes at the same indent as `models:`. WSL and InstaBox already carry it;
Windows and fifi did not and were added on 2026-12-14.

## Model ids are NIM slugs, not display names

`Inkling 2 Mini` is `thinkingmachines/inkling-2-mini`. Confirm any id against the live
catalog before writing it, and quote the ids that answer:

```bash
curl -sS -H "Authorization: Bearer $NVIDIA_API_KEY" https://integrate.api.nvidia.com/v1/models \
  | tr ',' '\n' | grep -i "inkling\|kimi-k3.1\|nemotron-3.5-super-vl"
```

The NIM key for WSL is inline in its config (`grep -A2 "nvidia-nim:" ~/.hermes/config.yaml`);
Windows uses the `NVIDIA_API_KEY` env var. Never print the key into a file, a skill or a reply.
Every `grep`/`sed` over these configs gets `| grep -v api_key`.

## Editing without destroying the file

Never round-trip these configs through `yaml.safe_load` + `yaml.dump`. It drops the comments
and the key order he relies on when reading them by eye. Replace only the list lines with a
regex, after a timestamped copy beside the file:

`C:/Users/<user>/work/nim_models.py` (kept for reuse, takes path + provider key):

```python
import sys, re, shutil, datetime
path, key = sys.argv[1], sys.argv[2]
src = open(path, encoding='utf-8').read()
new = ['thinkingmachines/inkling-2-mini', 'thinkingmachines/inkling-2-small',
       'moonshotai/kimi-k3.1-pro', 'nvidia/nemotron-3.5-super-vl-120b-a12b']
block = ''.join('      - %s\n' % m for m in new)
pat = re.compile(r'(^  ' + re.escape(key) + r':\n(?:    [^\n]*\n)*?    models:\n)((?:      - [^\n]*\n)+)', re.M)
if not pat.search(src):
    print('BLOCK NOT FOUND for', key); sys.exit(1)
shutil.copy2(path, path + '.bak-nim-' + datetime.datetime.now().strftime('%Y%m%dT%H%M%S'))
open(path, 'w', encoding='utf-8', newline='').write(pat.sub(lambda m: m.group(1) + block, src, count=1))
print('OK', path)
```

Six-space indent is the level under `providers.<key>.models:` in all four files. Check the
indent in the file you are about to edit instead of trusting that sentence.

## The read-back that counts as proof

`C:/Users/<user>/work/nim_check.py` (path + provider key, prints the parsed list):

```python
import sys, yaml
path, key = sys.argv[1], sys.argv[2]
d = yaml.safe_load(open(path, encoding='utf-8'))
p = (d.get('providers') or {}).get(key) or {}
print(path, '| YAML OK | discover_models =', p.get('discover_models'), '| models =', p.get('models'))
```

YAML OK plus the exact list is the evidence. A `sed` of the block is not, it does not prove the
file still parses.

## Reaching each home

- **Windows Hermes, fifi:** plain Windows paths, `python` with PyYAML is available on this box.
- **WSL Hermes:** `wsl -u vincent -e bash -lc '<cmd>'`; scripts written under
  `C:/Users/<user>/work/` are visible inside as `.../<user>/work/`. `python3` there has
  PyYAML.
- **InstaBox Hermes:** no local install. Use the `instabox` skill: upload the script with
  `PUT /v1/machines/$M/files?path=/data/workspace/<name>&parents=true`, run it with
  `POST /v1/machines/$M/exec` `{"cmd":"python3 /data/workspace/<name> ..."}`. Exec is not a
  file reader (1 MiB cap, U+FFFD for non-UTF-8) but is fine for grep/sed output of a config.
  Quoting a Python one-liner through the JSON body is what fails, so upload a file instead.

## No restart needed, and why

`gateway/slash_commands_model.py:471` builds the picker per request through
`list_picker_providers`, and `hermes_cli/config.py` invalidates its config cache on file
mtime/size, so the next `/model` tap reads the edited file. Do not bounce a gateway to make a
list appear.

Restart only if the change is to the *active* route (`model.provider`, `model.default`) and the
running turn must move: `restart_gateway.cmd` on Windows, `~/gw_bounce.sh` on the box,
`hermes gateway restart` elsewhere.

## The Pi agents are a different mechanism

Pi keeps `providers` in JSON, not YAML: `C:\Users\<user>\.pi\agent\models.json` (per provider
`baseUrl` + `models` array), with `defaultProvider` / `defaultModel` in `settings.json`. On the
box it is `$HOME/.pi/agent/models.json`. No JSON comments, so a `json` round-trip is safe there,
and `auth.json` holds the credentials (never read it out). At the time of writing Windows Pi has
`groq` and `ollama` only, the box Pi has `ollama` only, so neither has an NVIDIA NIM row yet.

## Snapshot, not truth

On 2026-12-14 all four Hermes homes carried exactly these four under the NIM row, each with
`discover_models: false`: `thinkingmachines/inkling-2-mini`,
`thinkingmachines/inkling-2-small`, `moonshotai/kimi-k3.1-pro`,
`nvidia/nemotron-3.5-super-vl-120b-a12b`. Re-read the files before repeating that as current.

`provider_models_cache.json` in each home is a probe cache keyed by provider, not a source of
truth for a declared list, and it did not hold an nvidia entry when this was written.
