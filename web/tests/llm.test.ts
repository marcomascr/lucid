import Anthropic from "@anthropic-ai/sdk";
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { describe, expect, it, vi } from "vitest";
import { DailyLimit } from "@/lib/limits";
import { createLlm } from "@/lib/llm";
import { findAddedFacts, safeRewrite } from "@/lib/rewrite";
import { EXTRACTION, POST } from "./helpers";

const file = () => path.join(mkdtempSync(path.join(tmpdir(), "lucid-")), "s", "usage.json");

/** The real SDK with a fake network, so request shape and response parsing are really exercised. */
function setup(reply: unknown, { stop = "end_turn", status = 200, max = 10 } = {}) {
  const fetcher = vi.fn(async (_url: unknown, _init?: RequestInit) => new Response(JSON.stringify(status === 200
    ? { id: "m", type: "message", role: "assistant", model: "x", stop_reason: stop, stop_sequence: null, usage: { input_tokens: 1, output_tokens: 1 },
        content: [{ type: "text", text: typeof reply === "string" ? reply : JSON.stringify(reply) }] }
    : { type: "error", error: { type: "e", message: `bad ${POST}` } }), { status, headers: { "content-type": "application/json" } }));
  const client = new Anthropic({ apiKey: "test", fetch: fetcher as unknown as typeof fetch, maxRetries: 0 });
  return { llm: createLlm(new DailyLimit(file(), max), client), sent: () => JSON.parse(fetcher.mock.calls[0]![1]!.body as string), fetcher };
}

describe("LLM calls", () => {
  it("extracts validated JSON and keeps the post out of the instructions", async () => {
    const { llm, sent } = setup(EXTRACTION);
    expect(await llm.extract(POST)).toEqual(EXTRACTION);
    const body = sent();
    expect(body.output_config.format.type).toBe("json_schema");
    expect(body.system).not.toContain("Harbor Kitchen");
    expect(body.system).toContain("untrusted");
    expect(body.messages[0].content).toMatch(/^<(job_post_\w{8})>\n[\s\S]*\n<\/\1>/);
  });
  it.each([[{ title: 5 }, "failed"], ["not json", "failed"]])("rejects bad output %j", async (reply, reason) =>
    expect(setup(reply).llm.extract(POST)).rejects.toMatchObject({ reason }));
  it.each([["refusal", "declined"], ["max_tokens", "failed"], ["schema_enforcement_failed", "failed"]])("handles stop reason %s", async (stop, reason) =>
    expect(setup(EXTRACTION, { stop }).llm.extract(POST)).rejects.toMatchObject({ reason }));
  it.each([[401, "key_rejected"], [429, "busy"], [500, "busy"], [400, "failed"]])("maps HTTP %i without leaking the post", async (status, reason) => {
    const error = await setup({}, { status }).llm.extract(POST).catch((e) => e);
    expect(error.reason).toBe(reason);
    expect(String(error.stack)).not.toContain("Harbor Kitchen");
  });
  it("stops at the daily limit before calling", async () => {
    const { llm, fetcher } = setup(EXTRACTION, { max: 1 });
    await llm.extract(POST);
    await expect(llm.extract(POST)).rejects.toMatchObject({ reason: "daily_limit" });
    expect(fetcher).toHaveBeenCalledTimes(1);
  });
});

describe("daily limit", () => {
  it("survives restarts, resets the next day, and stores only a date and a count", () => {
    const f = file();
    let day = new Date("2026-01-01T10:00:00Z");
    const limit = () => new DailyLimit(f, 1, () => day);
    expect([limit().take(), limit().take()]).toEqual([true, false]);
    expect(JSON.parse(readFileSync(f, "utf8"))).toEqual({ date: "2026-01-01", count: 1 });
    day = new Date("2026-01-02T10:00:00Z");
    expect(limit().take()).toBe(true);
    writeFileSync(f, "broken");
    expect(limit().take()).toBe(false);
  });
});

describe("rewrite checks", () => {
  const good = "Line Cook\nPay\n- $20 - $24 per hour\n- Dental insurance";
  it("accepts a faithful rewrite", () => expect(findAddedFacts(good, POST, [])).toEqual([]));
  it.each([["Bonus of $500", "500"], ["Apply at jobs@evil.com", "jobs@evil.com"], ["Remote work", "remote"], ["[add schedule]", "[add schedule]"]])(
    "rejects %s", (extra, named) => expect(findAddedFacts(`${good}\n${extra}`, POST, []).join()).toContain(named));
  it("requires markers for missing details", () => expect(findAddedFacts(good, POST, ["[add location]"])).toHaveLength(1));
  it("retries once with the reason, then hides the rewrite", async () => {
    const rewrite = vi.fn().mockResolvedValueOnce("Pay $999").mockResolvedValueOnce(good);
    expect(await safeRewrite({ rewrite, extract: vi.fn() }, POST, [])).toBe(good);
    expect(rewrite.mock.calls[1]![2]).toEqual(["The number 999 is not in the post."]);
    expect(await safeRewrite({ rewrite: vi.fn().mockResolvedValue("Pay $999"), extract: vi.fn() }, POST, [])).toBeNull();
  });
});
