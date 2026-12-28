import { detectFacts } from "./detect";
import { ground, type Facts } from "./facts";
import { LlmError, type Llm, type LlmFailure } from "./llm";
import { missingMarkers, safeRewrite } from "./rewrite";
import { findProblems, score, type Problem } from "./rules";
import type { SalaryResult } from "./salary";

export type Rewrite =
  | { status: "ok"; text: string }
  | { status: "no_key" }
  | { status: "unverified" } // it kept adding facts, so it is not shown
  | { status: "error"; reason: LlmFailure };

export type Report = {
  mode: "llm" | "basic"; // basic: patterns only, no LLM
  llm_error: LlmFailure | null;
  score: number;
  problems: Problem[];
  facts: Facts;
  salary: SalaryResult;
  rewrite: Rewrite;
};

export type Input = { post: string; title: string | null; location: string | null };
type Estimate = (title: string | null, description: string, location: string | null) => Promise<SalaryResult>;

const reasonOf = (error: unknown): LlmFailure => (error instanceof LlmError ? error.reason : "failed");

export async function analyze({ post, title, location }: Input, llm: Llm | null, estimate: Estimate): Promise<Report> {
  let facts: Facts | null = null;
  let llmError: LlmFailure | null = null;
  if (llm) {
    try {
      facts = ground(await llm.extract(post), post);
    } catch (error) {
      llmError = reasonOf(error);
    }
  }
  const mode = facts ? "llm" : "basic";
  facts ??= detectFacts(post, title, location);

  const problems = findProblems(facts, post);
  const rewriting = async (): Promise<Rewrite> => {
    if (!llm) return { status: "no_key" };
    if (llmError) return { status: "error", reason: llmError };
    try {
      const text = await safeRewrite(llm, post, missingMarkers(problems));
      return text ? { status: "ok", text } : { status: "unverified" };
    } catch (error) {
      return { status: "error", reason: reasonOf(error) };
    }
  };
  // What the person typed wins for the estimate, but never hides a gap in the post itself.
  const [salary, rewrite] = await Promise.all([
    estimate(title ?? facts.title, post, location ?? facts.location ?? (facts.workplace === "remote" ? "Remote" : null)), rewriting(),
  ]);
  return { mode, llm_error: llmError, score: score(problems), problems, facts, salary, rewrite };
}
