---
name: telegram-notifications
description: How Vinny's Telegram notification sounds are supposed to work, thinking and tool activity fully visible but silent, exactly one sound per turn when the answer lands. Use when he says "no notification", "I didn't get a notification", "why is it pinging", "notifications", "silence the thinking", "only notify me when you're done", or after any pi-telegram update, reinstall or bridge restart.
---

# Telegram Notifications

The contract, in his words: **"I should get a notification when you are DONE doing a task. I want to see the thinking and what you are doing but I don't want to hear it. I only want to hear the ending output."**

Never ask him to restate this. Read this file instead.

## The target state

| Message in the chat | Visible | Sound |
| --- | --- | --- |
| Thinking / reasoning frame | yes | no |
| Tool rows | yes | no |
| Ending answer | yes | **yes, exactly one** |

One turn = one sound, and that sound is the finish.

## Where it lives

- Bridge send path: `C:\Users\<user>\.pi\agent\npm\node_modules\@llblab\pi-telegram\dist\lib\`
  - `activity-verbosity.js`, thinking frame send + tool row send. These are the two sends that must carry `disable_notification: true`.
  - `delivery.js`, `sendChunk` (~line 2720) builds the assistant message body. It must stay free of `disable_notification`; that is what makes the answer audible.
  - `editChunk` / `editView`, Telegram never notifies on an edit. Anything delivered as an edit is silent by definition.
- Patch script: `C:\Users\<user>\.pi\agent\scripts\silent-telegram-activity-patch.mjs` (idempotent; writes `activity-verbosity.js.pi-silent-orig` on first run, honours `--dry-run` and `--path`).
- Verifier: `C:\Users\<user>\.pi\agent\scripts\silent-telegram-activity-test.mjs` (prints one line per send with its `disable_notification` value, then PASS/FAIL).
- Config: `C:\Users\<user>\.pi\agent\telegram.json` → `assistant.activity` (`thinking` keeps activity visible; `quiet` removes it entirely, which he does not want).
- Logs: `C:\Users\<user>\.pi\agent\tmp\telegram-bridge.log` (supervisor, respawns), `tmp/pi-telegram/logs.jsonl` (bridge events), `tmp/pi-telegram/state.json` (live transport pid, chat, journal).

## Restore it (after every update, reinstall or "notifications broke")

1. Check whether the patch survived:
   `node C:\Users\<user>\.pi\agent\scripts\silent-telegram-activity-test.mjs`
2. If any line reports `FAIL`, apply it:
   `node C:\Users\<user>\.pi\agent\scripts\silent-telegram-activity-patch.mjs`
3. Re-run the verifier and require `PASS every activity send is silent` and `RESULT: PASS`.
4. Confirm the answer stays audible:
   `grep -n "disable_notification" .../dist/lib/delivery.js` must return nothing.
5. The patch is only loaded by a newly spawned pi process. If the chat was served by a process started before the patch, the bridge must be bounced (see below) or the change does nothing.

## Why it keeps breaking, check these in order

1. **pi-telegram update overwrote `activity-verbosity.js`.** Every `npm i`/upgrade rewrites `dist/lib`, so the two `disable_notification: true` lines vanish and every activity row pings again. The only durable record of the fix is the patch script; nothing else re-applies it. Verify with the test script, not with memory.
2. **Stale process.** `tmp/pi-telegram/state.json` → `profiles.default.transport.pid` and its start time. If that process is older than the patch, the old send path is still live. Bounce the bridge.
3. **Answer delivered as an edit.** Telegram does not push on edits. If the ending text lands inside an already-sent message, there is no sound no matter what the flags say. Check `delivery.js` for an `editChunk` path reaching the final answer; the answer must go out through `sendChunk`.
4. **Desktop client holding the chat.** `tasklist | grep -i telegram` / `Get-Process Telegram` with `StartTime`. A logged-in Telegram Desktop on this PC reads incoming messages on arrival, so the phone gets no push at all. Closing that client (`taskkill /PID <pid>`) restores phone push. Report the pid and start time; do not kill his client without his word.

## Bouncing the bridge

`C:\Users\<user>\.pi\agent\bin\start-telegram-bridge.cjs` is the supervisor. It respawns a dead `pi rpc` child within ~5s and re-sends `/telegram-connect` until polling is up. Killing the current `pi rpc` pid ends the turn that is in flight, so it is an approval item, never a silent action: state the pid, say the turn dies with it, wait for "go".

## Reporting rules for this topic

- He has had to explain the contract repeatedly; do not restate it back to him and do not re-ask what "notification" means.
- Report the verifier output, not a claim. `PASS`/`FAIL` plus the patched line numbers.
- Say what is proven (send flags, patch presence) and what is not (whether his client pushed).
