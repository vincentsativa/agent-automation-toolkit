import type { ExtensionAPI } from "@mariozechner/pi-coding-agent";
import { Type } from "@sinclair/typebox";

/**
 * Context Manager Extension
 * 
 * Automatically monitors context usage and triggers compaction before hitting limits.
 * Prevents "input length exceeded" errors by proactive context management.
 */

interface ContextManagerState {
  lastCompactAt: number;
  compactCount: number;
  warningThreshold: number;
  criticalThreshold: number;
  minTurnsToKeep: number;
}

const DEFAULT_STATE: ContextManagerState = {
  lastCompactAt: 0,
  compactCount: 0,
  warningThreshold: 0.75,  // 75% - show warning
  criticalThreshold: 0.85, // 85% - auto-compact
  minTurnsToKeep: 5,       // Keep at least 5 recent turns
};

export default function (pi: ExtensionAPI) {
  let state: ContextManagerState = { ...DEFAULT_STATE };

  // Restore state from session on reload
  pi.on("session_start", async (_event, ctx) => {
    for (const entry of ctx.sessionManager.getEntries()) {
      if (entry.type === "custom" && entry.customType === "context-manager-state") {
        state = { ...DEFAULT_STATE, ...entry.data };
      }
    }
    ctx.ui.setStatus("context-manager", `Context: OK | Compactions: ${state.compactCount}`);
  });

  // Monitor context usage after each turn
  pi.on("turn_end", async (_event, ctx) => {
    if (!ctx.hasUI) return;

    const usage = ctx.getContextUsage();
    if (!usage) return;

    const rawPercent = usage.percent;
    const percentKnown = typeof rawPercent === "number" && Number.isFinite(rawPercent);
    const usageRatio = percentKnown ? (rawPercent as number) / 100 : 0;

    // Update status bar
    let status = percentKnown ? `Context: ${Math.round(rawPercent as number)}%` : "Context: --% (unknown)";
    if (usageRatio > state.criticalThreshold) {
      status += " ⚠️ CRITICAL";
    } else if (usageRatio > state.warningThreshold) {
      status += " ⚠️ HIGH";
    }
    status += ` | Compactions: ${state.compactCount}`;
    ctx.ui.setStatus("context-manager", status);

    // Auto-compact if approaching limit
    if (usageRatio > state.criticalThreshold) {
      const entries = ctx.sessionManager.getBranch();
      const turnsCount = entries.filter(e => e.type === "turn").length;
      
      // Only compact if we have enough turns to preserve
      if (turnsCount > state.minTurnsToKeep) {
        // Check if we recently compacted to avoid loops
        const timeSinceLastCompact = Date.now() - state.lastCompactAt;
        if (timeSinceLastCompact < 60000) { // 1 minute cooldown
          return;
        }

        ctx.ui.notify(`Context at ${Math.round(usageRatio * 100)}% - Auto-compacting...`, "warning");
        
        ctx.compact({
          customInstructions: `Keep the last ${state.minTurnsToKeep} turns in full detail. Summarize older conversation, preserving:
- File paths and code changes made
- Key decisions and their rationale  
- Active tasks and their status
- Important configuration values
- Error messages and their solutions
Remove verbose intermediate steps and redundant information.`,
          onComplete: () => {
            try {
              state.compactCount++;
              state.lastCompactAt = Date.now();
              pi.appendEntry("context-manager-state", state);
              if (ctx.ui) ctx.ui.notify("Context compacted successfully!", "success");
            } catch (err) {
              // Silently ignore state save errors
            }
          },
          onError: (error) => {
            if (ctx.ui) ctx.ui.notify(`Compaction failed: ${error.message}`, "error");
          },
        });
      } else {
        ctx.ui.notify(`Context at ${Math.round(usageRatio * 100)}% - Not enough history to compact safely`, "warning");
      }
    }
  });

  // Register a manual compact command
  pi.registerCommand("context-compact", {
    description: "Manually compact conversation context to reduce token usage",
    handler: async (args, ctx) => {
      const usage = ctx.getContextUsage();
      if (!usage) {
        ctx.ui.notify("Context usage unavailable", "info");
        return;
      }

      const customInstructions = args && args.trim().length > 0 
        ? args 
        : `Summarize the conversation, keeping:
- Recent work and current task status
- Important file paths, URLs, and configuration
- Key decisions and code changes
- Error messages and solutions
Remove verbose intermediate steps and redundant information.`;

      ctx.ui.notify("Compacting conversation...", "info");
      
      ctx.compact({
        customInstructions,
        onComplete: () => {
          try {
            state.compactCount++;
            state.lastCompactAt = Date.now();
            pi.appendEntry("context-manager-state", state);
            if (ctx.ui) ctx.ui.notify("Compaction completed!", "success");
          } catch (err) {
            // Silently ignore state save errors
          }
        },
        onError: (error) => {
          if (ctx.ui) ctx.ui.notify(`Compaction failed: ${error.message}`, "error");
        },
      });
    },
  });

  // Register a context status tool
  pi.registerTool({
    name: "context_status",
    label: "Context Status",
    description: "Check current context usage and get recommendations",
    parameters: Type.Object({}),
    async execute(_toolCallId, _params, _signal, _onUpdate, ctx) {
      const usage = ctx.getContextUsage();
      
      if (!usage) {
        return {
          content: [{ type: "text", text: "Context usage information unavailable" }],
          details: {},
        };
      }

      const rawPercent = usage.percent;
      const usagePercent = typeof rawPercent === "number" && Number.isFinite(rawPercent)
        ? Math.round(rawPercent)
        : null;
      const tokensKnown = typeof usage.tokens === "number" && Number.isFinite(usage.tokens);
      const tokensRemaining = tokensKnown ? usage.contextWindow - (usage.tokens as number) : null;
      const fmt = (value: number | null) => (value === null ? "unknown" : value.toLocaleString());

      let recommendation = "";
      if (usagePercent === null) {
        recommendation = "Context usage is not measurable right now (no token estimate yet). No action needed.";
      } else if (usagePercent > 85) {
        recommendation = "⚠️ **CRITICAL**: Compact immediately using `/context-compact` or wait for auto-compaction.";
      } else if (usagePercent > 75) {
        recommendation = "⚠️ **HIGH**: Consider running `/context-compact` soon to avoid interruptions.";
      } else if (usagePercent > 50) {
        recommendation = "✅ **MODERATE**: Context usage is healthy. No action needed.";
      } else {
        recommendation = "✅ **LOW**: Plenty of context space available.";
      }

      return {
        content: [{ 
          type: "text", 
          text: `## Context Usage\n\n` +
                `**Tokens Used:** ${fmt(tokensKnown ? (usage.tokens as number) : null)} / ${fmt(usage.contextWindow)}\n` +
                `**Usage:** ${usagePercent === null ? "unknown" : `${usagePercent}%`}\n` +
                `**Remaining:** ${tokensRemaining === null ? "unknown" : `${tokensRemaining.toLocaleString()} tokens`}\n\n` +
                `${recommendation}\n\n` +
                `**Compactions this session:** ${state.compactCount}\n` +
                `**Last compact:** ${state.lastCompactAt ? new Date(state.lastCompactAt).toLocaleString() : "Never"}`
        }],
        details: { tokens: usage.tokens, limit: usage.contextWindow, percent: usagePercent },
      };
    },
  });

  // Register settings command
  pi.registerCommand("context-settings", {
    description: "Configure context manager thresholds",
    handler: async (args, ctx) => {
      const parts = args?.trim().split(/\s+/) || [];
      const command = parts[0]?.toLowerCase();

      if (!command) {
        ctx.ui.notify(
          `Current Settings:\n` +
          `- Warning threshold: ${Math.round(state.warningThreshold * 100)}%\n` +
          `- Auto-compact threshold: ${Math.round(state.criticalThreshold * 100)}%\n` +
          `- Minimum turns to keep: ${state.minTurnsToKeep}\n\n` +
          `Usage: /context-settings <warning|critical|min-turns> <value>`,
          "info"
        );
        return;
      }

      const value = parseInt(parts[1]);
      if (isNaN(value)) {
        ctx.ui.notify("Invalid value. Please provide a number.", "error");
        return;
      }

      switch (command) {
        case "warning":
          if (value < 10 || value > 90) {
            ctx.ui.notify("Warning threshold must be between 10 and 90", "error");
            return;
          }
          state.warningThreshold = value / 100;
          break;
        case "critical":
          if (value < 20 || value > 95) {
            ctx.ui.notify("Critical threshold must be between 20 and 95", "error");
            return;
          }
          state.criticalThreshold = value / 100;
          break;
        case "min-turns":
          if (value < 1 || value > 20) {
            ctx.ui.notify("Min turns must be between 1 and 20", "error");
            return;
          }
          state.minTurnsToKeep = value;
          break;
        default:
          ctx.ui.notify("Unknown setting. Use: warning, critical, or min-turns", "error");
          return;
      }

      try {
        pi.appendEntry("context-manager-state", state);
        ctx.ui.notify(`Updated ${command} to ${value}`, "success");
      } catch (err) {
        ctx.ui.notify(`Failed to save settings: ${err instanceof Error ? err.message : String(err)}`, "error");
      }
    },
  });
}
