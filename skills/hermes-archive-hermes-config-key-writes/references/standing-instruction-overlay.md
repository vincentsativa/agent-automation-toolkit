# Standing Instruction Overlay (`agent.system_prompt`)

How to install a permanent, always-applied behavioral rule into Hermes that survives
`hermes update`, applies to every gateway session, and outranks skill-level and
memory-level guidance.

## Why this layer

- **Memory** is injected as context the model may deprioritize, and it has a hard
  character budget.
- **A skill** only loads when relevant or explicitly loaded.
- **`agent.system_prompt`** is the user-owned manual overlay, injected at API-call time
  on every turn, on every surface (CLI, TUI, desktop, and every gateway platform).

Use it for standing rules that must apply to EVERY session regardless of task, or for
reshaping agent behavior that a generic guidance block is actively pushing the wrong way.

## Precedence (highest first)

1. `HERMES_EPHEMERAL_SYSTEM_PROMPT` env var
2. `display.personality` when it names a known personality
3. `agent.system_prompt`

If overlay text is not taking effect, check 1 and 2 first. The env var wins silently.

## Where it is read

- Resolution owner: `hermes_cli/personality.py` → `resolve_ephemeral_system_prompt`
- Gateway: `gateway/run_config_loaders.py` → `_load_ephemeral_system_prompt()` →
  `resolve_ephemeral_system_prompt_from_config(_load_gateway_config())`, resolved per
  turn from `gateway/run_turn_runner.py` (`_combined_ephemeral_prompt` →
  `_build_fresh_agent(ephemeral_system_prompt=...)`)
- CLI: `cli.py` (overlay/prefill resolution)

Because the gateway resolves it per turn from the current profile config, a write
applies to the next message. A long-lived gateway suspected of holding stale config is
settled by one restart (on Windows, restart from a shell, not from Telegram).

## Why a generic guidance block can fight a standing rule

Hermes injects model-family guidance blocks (tool-use enforcement, execution guidance)
that push persistence, "keep working until the task is complete," and "never end a turn
with a promise of future action." Those are correct for real tasks and wrong for plain
questions, and no skill or memory entry outranks a system-level block. The
`agent.system_prompt` overlay is the sanctioned lever for reshaping that behavior
without disabling the blocks wholesale.

## Verification

Resolve through the gateway code path (see the parent SKILL.md procedure), then confirm
`grep -c '^  system_prompt:' config.yaml` returns 1 and the resolved string contains no
stray quote characters.
