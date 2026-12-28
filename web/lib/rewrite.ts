import type { Llm } from "./llm";
import type { Problem } from "./rules";

const MARKERS: Record<string, string> = {
  salary: "[add salary range]", location: "[add location]", schedule: "[add schedule]", duties: "[add main duties]",
};
export const missingMarkers = (problems: Problem[]) => problems.flatMap((p) => MARKERS[p.id] ?? []);

const PROMISES = ["401", "dental", "vision insurance", "health insurance", "medical insurance", "life insurance", "paid time off", "pto",
  "bonus", "commission", "equity", "stock", "overtime", "relocation", "visa", "tuition", "remote", "hybrid", "parental leave",
  "sick leave", "pension", "retirement", "flexible", "unlimited", "competitive"];

const numbers = (s: string) => new Set((s.match(/\d+(?:[.,]\d+)*/g) ?? []).map((n) => n.replace(/,/g, "").replace(/\.0+$/, "")));
const links = (s: string) => new Set((s.match(/https?:\/\/\S+|[\w.+-]+@[\w-]+\.[\w.]+/gi) ?? []).map((l) => l.toLowerCase().replace(/[.,;)]+$/, "")));

/** Facts code can check: numbers, links, emails, common promises and markers. Not every kind of added claim. */
export function findAddedFacts(rewrite: string, post: string, markers: string[]): string[] {
  const issues: string[] = [];
  const allowed = numbers(post);
  for (const n of numbers(rewrite)) if (!allowed.has(n)) issues.push(`The number ${n} is not in the post.`);
  const known = links(post);
  for (const l of links(rewrite)) if (!known.has(l)) issues.push(`${l} is not in the post.`);
  const [before, after] = [post.toLowerCase(), rewrite.toLowerCase()];
  const word = (text: string, w: string) => new RegExp(`(?<![a-z])${w}`).test(text);
  for (const p of PROMISES) if (word(after, p) && !word(before, p)) issues.push(`"${p}" is not mentioned in the post.`);
  for (const m of markers) if (!rewrite.includes(m)) issues.push(`The marker ${m} is missing.`);
  for (const m of rewrite.match(/\[add [^\]]*\]/gi) ?? []) if (!markers.includes(m)) issues.push(`The marker ${m} is not needed.`);
  return issues;
}

/** One retry with the exact problems, then give up rather than show an unsafe rewrite. */
export async function safeRewrite(llm: Llm, post: string, markers: string[]): Promise<string | null> {
  let feedback: string[] = [];
  for (let attempt = 0; attempt < 2; attempt++) {
    const text = await llm.rewrite(post, markers, feedback);
    feedback = text ? findAddedFacts(text, post, markers) : ["The rewrite was empty."];
    if (!feedback.length) return text;
  }
  return null;
}
