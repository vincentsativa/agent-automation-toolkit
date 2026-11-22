---
name: pi-telegram-bridge-windows
description: Use when updating pi or restarting its Telegram bridge.
version: 1.0.0
author: Hermes (for Vinny)
license: MIT
metadata:
  hermes:
    tags: [pi, telegram, windows, wsl, bridge, update]
    related_skills: [autonomous-coding-agents, hermes-gateway-troubleshooting]
---

# Pi Coding Agent on Windows and Its Telegram Bridge

## When to Use

Load this when Vinny says to update pi, asks to restart "the pi Telegram bridge", asks why pi's Telegram bot went quiet, or anything else about pi on this machine. It tells you which pi is which, how to update the real one, and how to restart its bridge with proof that it is polling.

Vinny's real pi coding agent lives on the Windows side and has its own Telegram bot, completely separate from the Hermes gateway this agent runs inside. Updating pi and restarting its bridge means touching the Windows install, never the WSL one.

## Know which pi you are looking at

| Path | What it is |
|---|---|
| `C:\Users\<user>\AppData\Roaming\npm\node_modules\@earendil-works\pi-coding-agent` | The real pi. This is what Vinny uses and what the Telegram bridge spawns. |
| `~/.hermes/node/lib/node_modules/@mariozechner/pi-coding-agent` (`pi` on WSL PATH) | Orphaned WSL copy. No Telegram attached, unused. Do not update it thinking it is his, and do not report it as the fix. |

Other agents on the machine, all different things: the Hermes gateway (`hermes-gateway.service`, WSL, this agent's own Telegram bot), openclaw (Windows node, port 18789), and an interactive pi TUI Vinny may have open.

npm renamed the package. `@mariozechner/pi-coding-agent` is dead; install `@earendil-works/pi-coding-agent`. The bridge hardcodes the new scope path, so an update of the old name would leave the bridge on the old code.

## Step 1: update pi on Windows

From WSL:

```bash
/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe -NoProfile -Command "& 'C:\Program Files\nodejs\npm.cmd' install -g @earendil-works/pi-coding-agent@latest"
```

Verify on-disk and executable versions, both must match the registry's `latest`:

```bash
node -e "console.log(require('.../<user>/AppData/Roaming/npm/node_modules/@earendil-works/pi-coding-agent/package.json').version)"
/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe -NoProfile -Command "& 'C:\Program Files\nodejs\node.exe' 'C:\Users\<user>\AppData\Roaming\npm\node_modules\@earendil-works\pi-coding-agent\dist\bundle\cli.js' --version"
```

`npm warn install-scripts ... blocked` for `@google/genai` and `protobufjs` is normal and harmless here. If koffi or another native module complains, test that it loads before blaming the update.

## Step 2: restart the bridge

Run `scripts/restart-bridge.ps1` from a fresh temp dir on the Windows filesystem, because Windows node cannot read `/tmp`:

```bash
SCRATCH=$(mktemp -d .../<user>/AppData/Local/Temp/hermes-pirestart-XXXXXX)
cp ~/.hermes/skills/autonomous-ai-agents/pi-telegram-bridge-windows/scripts/restart-bridge.ps1 "$SCRATCH/"
/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$(wslpath -w "$SCRATCH/restart-bridge.ps1")"
rm -rf "$SCRATCH"
```

The script does exactly this, in this order, and the order matters:

1. Kill the supervisor (`node ... telegram-bridge.cjs`) first. Kill the pi rpc child second, otherwise the supervisor respawns it.
2. Delete `C:\Users\<user>\.pi\agent\tmp\telegram-bridge.lock`. `taskkill /F` skips the supervisor's exit handler, so the stale pid stays behind and the new supervisor refuses to start.
3. Relaunch with `wscript.exe "C:\Users\<user>\.pi\agent\bin\start-telegram-bridge-hidden.vbs"` (GUI subsystem, no console flash). Do not run `start-telegram-bridge.cjs` directly from a WSL shell; the VBS is the launcher the scheduled task uses.
4. Wait 45 seconds. A cold start needs about 15 for pi rpc plus 5 before `/telegram-connect`.

Never kill node processes matching `pi-coding-agent` without the `--mode rpc` filter. Vinny may have an interactive pi TUI open, and killing it destroys a live session.

## Step 3: prove it is polling

Three things, all required:

```bash
# 1. new supervisor and new rpc child, both spawned after the restart
/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name='node.exe'\" | Where-Object { $_.CommandLine -like '*telegram-bridge.cjs*' -or $_.CommandLine -like '*--mode rpc*' } | Select-Object ProcessId,ParentProcessId | Format-List"

# 2. state.json: transport pid equals the new rpc pid, pollingActive true, phase long-poll

# 3. bridge log: healthy line naming the new pid
tail -6 .../<user>/.pi/agent/tmp/telegram-bridge.log
```

The log must show `supervisor start pid=<new>`, `prompt response ok=true`, and `healthy: owner pid=<new rpc pid> telegram sockets=2 phase=long-poll`. `telegram sockets=2` is the only outside proof the long-poller is actually attached to Telegram; the state file alone can claim polling while nothing is attached.

Lock file (`tmp/telegram-bridge.lock`) should contain the new supervisor pid. `state.json` transport pid must differ from the pre-restart pid.

## Pitfalls

- **Do not use `hermes gateway restart` for this.** That restarts the Hermes gateway, which is this agent's own Telegram bot, and the terminal tool refuses it from inside the gateway anyway. Pi's bridge is the Windows supervisor above.
- **The keep-alive is a Windows scheduled task that runs the VBS every five minutes.** It will revive the bridge on its own within five minutes, so a stale lock or a half-kill shows up as silent non-restart, not as an error. Restart explicitly and verify by pid.
- **Do not delete `C:\Users\<user>\.pi\agent\tmp\pi-telegram\state.json`.** It carries the Telegram session continuity and bus secrets. Only the `.lock` file is disposable.
- **Restarting kills the in-flight pi reply.** That is expected: the old pi rpc process dies mid-turn.
- The bridge log rotates at 2 MB into `telegram-bridge.log.1`.
- Config lives in `C:\Users\<user>\.pi\agent\telegram.json` (bot token, allowed user id) and `settings.json` (packages, including `npm:@llblab/pi-telegram`).
