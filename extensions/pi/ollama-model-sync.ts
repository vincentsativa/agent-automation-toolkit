/**
 * ollama-model-sync, keeps pi's model metadata honest about what Ollama serves.
 *
 * Why: pi falls back to `contextWindow: 128000` when a model omits the field, and
 * decides vision routing from each model's `input` array. Both can silently drift
 * from the server (real example: deepseek-v4.1-flash:cloud is 1048576 and sees
 * images, but was configured as unset + text-only). A stale context window makes
 * pi compact at ~12% of the real window; a stale `input` sends images to a model
 * that rejects them.
 *
 * What: on session start it runs `scripts/sync-ollama-models.py --write --prune`,
 * i.e. the same single-source-of-truth logic used from the shell:
 *   - contextWindow <- model_info.*.context_length from GET /api/show
 *   - input         <- "vision" in capabilities
 *   - retired models (HTTP 410 with an explicit retirement) are removed
 * Then it refreshes the in-memory registry so the current session benefits
 * immediately, and reports anything it repaired.
 *
 * It also warns when a local (non-cloud) model is configured to a larger window
 * than the Ollama server actually serves (OLLAMA_CONTEXT_LENGTH), which truncates
 * requests silently rather than erroring.
 *
 * Config:
 *   PI_MODEL_SYNC          off | warn | fix   (default: fix)
 *                          warn = report drift, never write
 *   PI_MODEL_SYNC_SCRIPT   path to sync-ollama-models.py
 *   PI_MODEL_SYNC_PYTHON   python binary (default: python on Windows, else python3)
 *   PI_MODEL_SYNC_DEBUG=1  surface failures (unreachable server, missing python)
 *
 * Command:
 *   /modelsync             run the check now and show the result
 *
 * Runs only on session "startup"/"reload" (the moments after a config or model
 * change), never on new/resume/fork, and never blocks the session, a slow or
 * dead Ollama is simply reported, not waited on.
 */

import type { ExtensionAPI, ExtensionContext } from "@earendil-works/pi-coding-agent";
import { execFile } from "node:child_process";
import { homedir } from "node:os";
import { join } from "node:path";
import { statSync, writeFileSync } from "node:fs";

const SCRIPT =
  process.env.PI_MODEL_SYNC_SCRIPT || join(homedir(), ".pi", "agent", "scripts", "sync-ollama-models.py");
const PYTHON =
  process.env.PI_MODEL_SYNC_PYTHON || (process.platform === "win32" ? "python" : "python3");

/** Dedupe double-fires (e.g. reload+startup back to back). True restarts still check. */
const THROTTLE_MS = 60_000;

type Mode = "off" | "warn" | "fix";

interface RunResult {
  ok: boolean;
  stdout: string;
  stderr: string;
  error?: string;
}

function run(args: string[], timeoutMs: number): Promise<RunResult> {
  return new Promise((resolve) => {
    execFile(PYTHON, [SCRIPT, ...args], { timeout: timeoutMs, maxBuffer: 2 * 1024 * 1024 }, (error, stdout, stderr) => {
      resolve({
        ok: !error,
        stdout: stdout?.toString() ?? "",
        stderr: stderr?.toString() ?? "",
        error: error ? `${error.message}` : undefined,
      });
    });
  });
}

function mode(): Mode {
  const raw = (process.env.PI_MODEL_SYNC || "fix").trim().toLowerCase();
  if (raw === "off" || raw === "0" || raw === "false") return "off";
  if (raw === "warn" || raw === "dry") return "warn";
  return "fix";
}

function debug(...parts: unknown[]): void {
  if (process.env.PI_MODEL_SYNC_DEBUG === "1") {
    console.error("[ollama-model-sync]", ...parts);
  }
}

function throttled(stampPath: string): boolean {
  try {
    const age = Date.now() - statSync(stampPath).mtimeMs;
    return age < THROTTLE_MS;
  } catch {
    return false;
  }
}

function touch(stampPath: string): void {
  try {
    // Must create the file: utimesSync alone fails with ENOENT on first run,
    // which would leave the throttle permanently disarmed.
    writeFileSync(stampPath, new Date().toISOString());
  } catch {
    /* best effort */
  }
}

/** Local models are truncated by the server's OLLAMA_CONTEXT_LENGTH; cloud ones are not. */
function truncationNote(m: { id: string; contextWindow: number }): string | null {
  const serverCtx = Number(process.env.OLLAMA_CONTEXT_LENGTH || 0);
  if (!serverCtx || Number.isNaN(serverCtx)) return null;
  // ":cloud" / "-cloud" tags are served remotely and ignore the local window.
  if (m.id.includes("cloud")) return null;
  if (m.contextWindow <= serverCtx) return null;
  return `${m.id}: configured ${m.contextWindow} but the server serves ${serverCtx}, requests beyond that are silently truncated`;
}

function ollamaTruncationNotes(ctx: ExtensionContext): string[] {
  return ctx.modelRegistry
    .getAll()
    .filter((m) => m.provider === "ollama")
    .map(truncationNote)
    .filter((n): n is string => n !== null);
}

export default function (pi: ExtensionAPI) {
  let running = false;
  /** One truncation warning per model per session, however often it is selected. */
  const truncationWarned = new Set<string>();

  /**
   * Warn about silent truncation for the model actually in use. Reporting every
   * installed local model on startup would nag about models the user never selects
   * (that fuller list is what the /modelsync command is for).
   */
  function warnIfTruncated(ctx: ExtensionContext, model: { id: string; contextWindow: number } | undefined): void {
    if (!model) return;
    const note = truncationNote(model);
    if (!note || truncationWarned.has(model.id)) return;
    truncationWarned.add(model.id);
    ctx.ui.notify(
      [
        "Model sync: this model can be silently truncated.",
        note,
        `Fix: raise OLLAMA_CONTEXT_LENGTH (costs VRAM) or lower this model's contextWindow.`,
      ].join("\n"),
      "warning",
    );
  }

  async function check(ctx: ExtensionContext, opts: { announce: boolean; reason: string }): Promise<void> {
    if (running) return;
    const m = mode();
    if (m === "off") {
      if (opts.announce) ctx.ui.notify("Model sync: disabled (PI_MODEL_SYNC=off)", "info");
      return;
    }
    running = true;
    try {
      // Dry run first: it is the same comparison and tells us whether a write is
      // even needed, so a clean config never touches the file or its backups.
      const dry = await run([], 45_000);
      if (!dry.ok && !dry.stdout) {
        debug("dry run failed:", dry.error, dry.stderr.slice(0, 400));
        if (opts.announce) {
          ctx.ui.notify(
            `Model sync: could not reach Ollama (${(dry.error || dry.stderr).split("\n")[0]}). Models left as-is.`,
            "warning",
          );
        }
        return;
      }

      const changes = dry.stdout.split("\n").filter((l) => l.startsWith("CHANGE ")).length;
      const retired = dry.stdout.split("\n").filter((l) => l.startsWith("RETIRED ")).length;

      let applied = false;
      if (changes || retired) {
        if (m === "warn") {
          ctx.ui.notify(
            [
              `Model sync: ${changes} model(s) out of date, ${retired} retired, not written (PI_MODEL_SYNC=warn).`,
              ...dry.stdout.split("\n").filter((l) => /^(CHANGE|RETIRED|PRUNE|SKIP)/.test(l)),
              "Run: python ~/.pi/agent/scripts/sync-ollama-models.py --write --prune",
            ].join("\n"),
            "warning",
          );
        } else {
          const write = await run(["--write", "--prune"], 60_000);
          applied = write.stdout.includes("wrote ");
          if (!applied) {
            debug("write failed:", write.error, write.stderr.slice(0, 400));
            ctx.ui.notify(
              `Model sync: found ${changes} drift / ${retired} retired but could not write models.json. ${(
                write.error || write.stderr
              )
                .split("\n")[0]
                .slice(0, 200)}`,
              "warning",
            );
          } else {
            // Make the running session use the corrected numbers right away.
            try {
              await ctx.modelRegistry.refresh();
            } catch (e) {
              debug("registry refresh failed:", e);
            }
            ctx.ui.notify(
              [
                `Model sync: repaired ${changes} model(s)${retired ? `, pruned ${retired} retired` : ""}.`,
                ...write.stdout.split("\n").filter((l) => /^(CHANGE|PRUNE)/.test(l)),
                ...(retired ? ["Config backup written next to models.json."] : []),
              ].join("\n"),
              "info",
            );
          }
        }
      } else if (opts.announce) {
        ctx.ui.notify("Model sync: models.json matches Ollama. Nothing to do.", "info");
      }

      // Explicit /modelsync lists every affected local model; the automatic path
      // only speaks up for the model actually in use.
      if (opts.announce) {
        const affected = ollamaTruncationNotes(ctx);
        if (affected.length) {
          ctx.ui.notify(
            [
              `Model sync: ${affected.length} local model(s) can be silently truncated (OLLAMA_CONTEXT_LENGTH=${process.env.OLLAMA_CONTEXT_LENGTH}):`,
              ...affected,
              "Fix: raise OLLAMA_CONTEXT_LENGTH (costs VRAM) or lower that model's contextWindow.",
            ].join("\n"),
            "warning",
          );
        }
      } else {
        warnIfTruncated(ctx, ctx.model);
      }
    } catch (err) {
      debug("unexpected failure:", err);
    } finally {
      running = false;
      // The throttle only guards automatic startup checks. A manual /modelsync
      // must not suppress the next startup check by refreshing the stamp.
      if (opts.reason !== "manual") {
        touch(join(homedir(), ".pi", "agent", ".model-sync-stamp"));
      }
    }
  }

  pi.on("session_start", async (event, ctx) => {
    // Only the moments that follow a config/model change. New/resume/fork reuse
    // an unchanged models.json, so there is nothing to re-derive.
    if (event.reason !== "startup" && event.reason !== "reload") return;
    if (throttled(join(homedir(), ".pi", "agent", ".model-sync-stamp"))) return;
    // Fire and forget: never make session startup wait on Ollama.
    void check(ctx, { announce: false, reason: event.reason });
  });

  pi.registerCommand("modelsync", {
    description: "Check models.json against Ollama now (contextWindow, vision, retired models)",
    handler: async (_args, ctx) => {
      await check(ctx, { announce: true, reason: "manual" });
    },
  });

  // Silent truncation only bites when the affected model is actually selected.
  pi.on("model_select", async (_event, ctx) => {
    if (ctx.model?.provider === "ollama") warnIfTruncated(ctx, ctx.model);
  });
}
