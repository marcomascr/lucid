import path from "node:path";
import { z } from "zod";
import { analyze } from "@/lib/analyze";
import { isLocalRequest } from "@/lib/guard";
import { DailyLimit, MAX_FIELD, MAX_POST, MIN_POST } from "@/lib/limits";
import { createLlm } from "@/lib/llm";
import { estimateSalary } from "@/lib/salary";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const optional = z.string().trim().max(MAX_FIELD).optional().transform((s) => s || null);
const Body = z.object({ post: z.string().trim().min(MIN_POST).max(MAX_POST), title: optional, location: optional });

const fail = (error: string, status: number) => Response.json({ error }, { status, headers: { "cache-control": "no-store" } });

function dailyMax(): number {
  const n = Number(process.env.DAILY_LLM_CALLS || 100);
  return Number.isInteger(n) && n >= 0 ? n : 0;
}

export async function POST(request: Request) {
  if (!isLocalRequest(request.headers)) return fail("forbidden", 403);
  if (!request.headers.get("content-type")?.startsWith("application/json")) return fail("invalid_request", 415);
  if (Number(request.headers.get("content-length") ?? 0) > MAX_POST * 6) return fail("too_long", 413);

  let raw: unknown;
  try {
    raw = await request.json();
  } catch {
    return fail("invalid_request", 400);
  }
  const body = Body.safeParse(raw);
  if (!body.success) {
    const issue = body.error.issues[0];
    if (issue?.path[0] === "post" && issue.code === "too_small") return fail("too_short", 400);
    if (issue?.code === "too_big") return fail("too_long", 413);
    return fail("invalid_request", 400);
  }
  try {
    const hasKey = Boolean(process.env.ANTHROPIC_API_KEY);
    const usage = path.join(process.env.LUCID_STATE_DIR || path.join(process.cwd(), ".state"), "usage.json");
    const llm = hasKey ? createLlm(new DailyLimit(usage, dailyMax())) : null;
    return Response.json(await analyze(body.data, llm, estimateSalary), { headers: { "cache-control": "no-store" } });
  } catch (error) {
    console.error("analyze failed:", error instanceof Error ? error.name : "unknown"); // never the post
    return fail("server_error", 500);
  }
}
