import { afterEach, describe, expect, it, vi } from "vitest";
import { POST as route } from "@/app/api/analyze/route";
import { analyze } from "@/lib/analyze";
import { LlmError, type Llm } from "@/lib/llm";
import { estimateSalary } from "@/lib/salary";
import { EXTRACTION, POST, SALARY } from "./helpers";

const llm = (over: Partial<Llm> = {}): Llm => ({ extract: async () => EXTRACTION, rewrite: async () => "Line Cook", ...over });
const input = { post: POST, title: null, location: null };
const ok = async () => SALARY;

describe("analyze", () => {
  it("builds a full report", async () => {
    const estimate = vi.fn(ok);
    expect(await analyze(input, llm(), estimate)).toMatchObject({ mode: "llm", score: 100, rewrite: { status: "ok" }, salary: { middle: 45000 } });
    expect(estimate).toHaveBeenCalledWith("Line Cook", POST, "Portland, OR");
  });
  it("works without a key", async () =>
    expect(await analyze({ ...input, title: "Line Cook", location: "Portland, OR" }, null, ok)).toMatchObject({ mode: "basic", score: 100, rewrite: { status: "no_key" }, llm_error: null }));
  it("falls back to patterns when the LLM fails", async () =>
    expect(await analyze(input, llm({ extract: async () => { throw new LlmError("busy"); } }), ok)).toMatchObject({ mode: "basic", llm_error: "busy", rewrite: { status: "error", reason: "busy" } }));
  it("keeps the report when only the rewrite fails", async () =>
    expect(await analyze(input, llm({ rewrite: async () => { throw new LlmError("daily_limit"); } }), ok)).toMatchObject({ mode: "llm", score: 100, rewrite: { status: "error", reason: "daily_limit" } }));
  it("typed details do not hide a gap in the post", async () => {
    const r = await analyze({ ...input, location: "Austin, TX" }, llm({ extract: async () => ({ ...EXTRACTION, location: null }), rewrite: async () => "Line Cook [add location]" }), ok);
    expect(r.problems.map((p) => p.id)).toEqual(["location"]);
    expect(r.rewrite).toMatchObject({ status: "ok" });
  });
});

describe("salary service", () => {
  it.each([["down", async () => { throw new Error(); }], ["error", async () => new Response("", { status: 503 })], ["nonsense", async () => Response.json({ a: 1 })]])(
    "is optional when it is %s", async (_, f) => expect(await estimateSalary("Cook", "", null, f as typeof fetch)).toEqual({ status: "unavailable" }));
  it("asks for a title instead of guessing", async () => expect(await estimateSalary(null, "", null)).toEqual({ status: "needs_title" }));
});

describe("POST /api/analyze", () => {
  afterEach(() => { vi.unstubAllGlobals(); vi.unstubAllEnvs(); vi.restoreAllMocks(); });
  const call = (body: unknown, headers: Record<string, string> = {}) => {
    vi.stubEnv("ANTHROPIC_API_KEY", "");
    vi.stubGlobal("fetch", vi.fn(async () => Response.json(SALARY)));
    return route(new Request("http://localhost:3000/api/analyze", { method: "POST", body: typeof body === "string" ? body : JSON.stringify(body),
      headers: { host: "localhost:3000", "content-type": "application/json", ...headers } }));
  };
  it("returns a report and logs nothing", async () => {
    const logs = (["log", "info", "warn", "error"] as const).map((m) => vi.spyOn(console, m));
    const r = await call({ post: POST, title: "Line Cook", location: "Portland, OR" }, { origin: "http://localhost:3000", "sec-fetch-site": "same-origin" });
    expect(r.status).toBe(200);
    expect(r.headers.get("cache-control")).toBe("no-store");
    expect(await r.json()).toMatchObject({ score: 100, mode: "basic", salary: { status: "ok" } });
    for (const l of logs) expect(l).not.toHaveBeenCalled();
  });
  it.each([["too short", { post: "hi" }, 400, "too_short"], ["too long", { post: "x".repeat(20_001) }, 413, "too_long"], ["missing", {}, 400, "invalid_request"],
    ["not JSON", "{", 400, "invalid_request"], ["a long title", { post: POST, title: "x".repeat(201) }, 413, "too_long"]])("rejects %s", async (_, body, status, error) => {
    const r = await call(body);
    expect([r.status, await r.json()]).toEqual([status, { error }]);
  });
  it.each([["another website", { origin: "https://evil.com" }], ["a cross-site request", { "sec-fetch-site": "cross-site" }], ["a rebound domain", { host: "evil.com" }]] as [string, Record<string, string>][])(
    "blocks %s", async (_, headers) => expect((await call({ post: POST }, headers)).status).toBe(403));
});
