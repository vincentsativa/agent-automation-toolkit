/**
 * vision-proxy, lets non-vision models "see" images.
 *
 * When the active model has no image input (`input: ["text"]`), this extension
 * routes image blocks through a vision model (default: ollama/deepseek-v4.1-flash:1214-cloud),
 * then substitutes a detailed text description back into the LLM context. The
 * conversation stays on the model you selected, only the seeing is delegated.
 *
 * Covered paths:
 *  - `context` hook: any image block already in the LLM context (user pastes/drops,
 *    images replayed from session history, tool results).
 *  - `tool_result` hook: tools returning image content blocks directly, and the
 *    built-in `read` tool on image files (built-in read strips images entirely for
 *    non-vision models, so the context hook alone would never see them).
 *
 * Descriptions are cached per (image content, vision model) so each unique image
 * is described exactly once per session, no matter how many LLM calls follow.
 *
 * Config:
 *  - PI_VISION_MODEL env var: "provider/model-id" or bare model id
 *    (default: ollama/deepseek-v4.1-flash:1214-cloud)
 *  - /visionproxy command: status, on/off toggle (in-memory, per session)
 */

import type { ExtensionAPI, ExtensionContext } from "@earendil-works/pi-coding-agent";
import { createHash } from "node:crypto";
import { readFile } from "node:fs/promises";
import { basename, resolve } from "node:path";

const DEFAULT_VISION_MODEL = "ollama/deepseek-v4.1-flash:1214-cloud";

const IMAGE_EXTENSIONS: Record<string, string> = {
  png: "image/png",
  jpg: "image/jpeg",
  jpeg: "image/jpeg",
  gif: "image/gif",
  webp: "image/webp",
  bmp: "image/bmp",
  svg: "image/svg+xml",
};

const DESCRIBE_PROMPT = `You are describing an image for a software engineer who cannot see it. Be precise and complete. Include:
- All visible text, verbatim (labels, headings, code, errors, URLs).
- Layout structure and spatial relationships (what is where, top-to-bottom).
- UI elements and their state (buttons, inputs, menus, disabled/selected/error states).
- Colors, styling, and anything visually broken (overflow, misalignment, missing assets).
- Anything else relevant to building or debugging software.
Do not speculate about things not visible in the image.`;

type Block = { type: string; text?: string; data?: string; mimeType?: string };

interface DescribeResult {
  text: string | null;
  error?: string;
  usage?: unknown;
}

export default function (pi: ExtensionAPI) {
  const cache = new Map<string, { description: string; usage?: unknown }>();
  let enabled = true;
  let warnedNoModel = false;

  function isNonVisionModel(ctx: ExtensionContext): boolean {
    const model = ctx.model;
    return !!model && !model.input.includes("image");
  }

  function resolveVisionModel(ctx: ExtensionContext) {
    const spec = (process.env.PI_VISION_MODEL || DEFAULT_VISION_MODEL).trim();
    const slash = spec.indexOf("/");
    if (slash > 0) {
      return ctx.modelRegistry.find(spec.slice(0, slash), spec.slice(slash + 1));
    }
    // Bare id: search the available catalogue.
    return ctx.modelRegistry.getAvailable().find((m) => m.id === spec);
  }

  function cacheKey(mimeType: string, data: string, modelId: string): string {
    return createHash("sha1").update(modelId).update(mimeType).update(data).digest("hex");
  }

  async function describeImage(
    ctx: ExtensionContext,
    model: { id: string },
    mimeType: string,
    data: string,
  ): Promise<DescribeResult> {
    const key = cacheKey(mimeType, data, model.id);
    const hit = cache.get(key);
    if (hit) return { description: hit.description, usage: hit.usage };

    const visionModel = resolveVisionModel(ctx);
    if (!visionModel) {
      if (!warnedNoModel) {
        warnedNoModel = true;
        ctx.ui.notify(
          `vision-proxy: vision model not found (${process.env.PI_VISION_MODEL || DEFAULT_VISION_MODEL}). Images will be described as unavailable.`,
          "warning",
        );
      }
      return { description: null, error: `vision model not found: ${process.env.PI_VISION_MODEL || DEFAULT_VISION_MODEL}` };
    }

    try {
      const result = await ctx.modelRegistry.complete(
        visionModel,
        {
          systemPrompt:
            "You convert images into precise text descriptions for a colleague who cannot see them. Describe only what is visible.",
          messages: [
            {
              role: "user",
              content: [
                { type: "text", text: DESCRIBE_PROMPT },
                { type: "image", data, mimeType },
              ],
            },
          ],
        },
        { signal: ctx.signal },
      );

      if (result.stopReason === "error" || result.errorMessage) {
        throw new Error(result.errorMessage || `vision model returned stopReason=${result.stopReason}`);
      }
      const text = result.content
        .filter((b): b is { type: "text"; text: string } => b.type === "text")
        .map((b) => b.text)
        .join("\n")
        .trim();
      if (!text) throw new Error("vision model returned an empty description");

      const usage = result.usage;
      cache.set(key, { description: text, usage });
      return { description: text, usage };
    } catch (err) {
      if (ctx.signal?.aborted) return { description: null, error: "cancelled" };
      return { description: null, error: err instanceof Error ? err.message : String(err) };
    }
  }

  function replacementText(label: string, visionModelId: string, result: DescribeResult): string {
    if (result.description) {
      return `[${label}, described by vision model ${visionModelId}]\n${result.description}`;
    }
    return `[${label}, could not be described: ${result.error ?? "unknown error"}]`;
  }

  // Catch-all: strip/replace image blocks in the outgoing LLM context.
  pi.on("context", async (event, ctx) => {
    if (!enabled || !isNonVisionModel(ctx)) return;
    const model = resolveVisionModel(ctx);
    if (!model) return;

    let described = 0;
    for (const msg of event.messages) {
      if (msg.role === "user" && Array.isArray(msg.content)) {
        for (let i = 0; i < msg.content.length; i++) {
          const block = msg.content[i] as Block;
          if (block?.type !== "image" || !block.data) continue;
          ctx.ui.setStatus("vision-proxy", `Describing image via ${model.id}…`);
          const result = await describeImage(ctx, model, block.mimeType, block.data);
          msg.content[i] = {
            type: "text",
            text: replacementText("User-provided image", model.id, result),
          };
          if (result.description) described++;
        }
      } else if (msg.role === "toolResult") {
        for (let i = 0; i < msg.content.length; i++) {
          const block = msg.content[i] as Block;
          if (block?.type !== "image" || !block.data) continue;
          ctx.ui.setStatus("vision-proxy", `Describing image from ${msg.toolName} via ${model.id}…`);
          const result = await describeImage(ctx, model, block.mimeType, block.data);
          msg.content[i] = {
            type: "text",
            text: replacementText(`Image from ${msg.toolName} tool result`, model.id, result),
          };
          if (result.description) described++;
        }
      }
    }

    ctx.ui.setStatus("vision-proxy", undefined);
    return { messages: event.messages };
  });

  // Tool results: (a) image blocks returned directly, (b) read on an image file.
  pi.on("tool_result", async (event, ctx) => {
    if (!enabled || !isNonVisionModel(ctx)) return;
    const model = resolveVisionModel(ctx);
    if (!model) return;

    // (a) The tool itself returned image content blocks.
    const hasImageBlocks = event.content.some((b) => (b as Block).type === "image");
    if (hasImageBlocks) {
      const newContent = [...event.content];
      const usageParts: unknown[] = [];
      for (let i = 0; i < newContent.length; i++) {
        const block = newContent[i] as Block;
        if (block?.type !== "image" || !block.data) continue;
        ctx.ui.setStatus("vision-proxy", `Describing image via ${model.id}…`);
        const result = await describeImage(ctx, model, block.mimeType, block.data);
        if (result.usage) usageParts.push(result.usage);
        newContent[i] = {
          type: "text",
          text: replacementText(`Image returned by ${event.toolName}`, model.id, result),
        };
      }
      ctx.ui.setStatus("vision-proxy", undefined);
      return { content: newContent as typeof event.content, usage: usageParts[0] as never };
    }

    // (b) Built-in read on an image file: for non-vision models it returns only a
    // note ("Current model does not support images..."), so fetch and describe the
    // file ourselves.
    if (event.toolName === "read") {
      const rawPath = (event.input as { path?: string } | undefined)?.path;
      if (!rawPath) return;
      const ext = rawPath.split(".").pop()?.toLowerCase() ?? "";
      const mimeType = IMAGE_EXTENSIONS[ext];
      if (!mimeType) return;
      try {
        const abs = resolve(ctx.cwd, rawPath.replace(/^@/, ""));
        const data = (await readFile(abs)).toString("base64");
        ctx.ui.setStatus("vision-proxy", `Describing ${basename(rawPath)} via ${model.id}…`);
        const result = await describeImage(ctx, model, mimeType, data);
        ctx.ui.setStatus("vision-proxy", undefined);
        return {
          content: [
            ...event.content,
            {
              type: "text" as const,
              text: replacementText(`Image file ${rawPath}`, model.id, result),
            },
          ],
          usage: result.usage as never,
        };
      } catch (err) {
        ctx.ui.setStatus("vision-proxy", undefined);
        return {
          content: [
            ...event.content,
            {
              type: "text" as const,
              text: `[Image file ${rawPath}, could not be read for vision proxy: ${err instanceof Error ? err.message : String(err)}]`,
            },
          ],
        };
      }
    }
  });

  // Status / toggle command.
  pi.registerCommand("visionproxy", {
    description: "Vision proxy: status, or 'on'/'off' to toggle",
    handler: async (args, ctx) => {
      const arg = args.trim().toLowerCase();
      if (arg === "on" || arg === "off") {
        enabled = arg === "on";
      }
      const current = ctx.model;
      const currentSees =
        current?.input.includes("image")
          ? `${current.provider}/${current.id} (native vision, proxy idle)`
          : current
            ? `${current.provider}/${current.id} (no native vision, proxy active)`
            : "no model selected";
      const visionSpec = process.env.PI_VISION_MODEL || DEFAULT_VISION_MODEL;
      const visionFound = !!resolveVisionModel(ctx);
      ctx.ui.notify(
        [
          `Vision proxy: ${enabled ? "ON" : "OFF"}`,
          `Active model: ${currentSees}`,
          `Vision model: ${visionSpec}${visionFound ? "" : " (NOT FOUND)"}`,
          `Cached descriptions: ${cache.size}`,
        ].join("\n"),
        "info",
      );
    },
  });

  pi.on("session_start", async (_event, ctx) => {
    // Reset per-session state; keep the cache (image bytes are content-addressed).
    enabled = true;
    if (ctx.mode === "tui") {
      ctx.ui.setStatus("vision-proxy", undefined);
    }
  });
}