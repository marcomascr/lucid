import type { Facts } from "./facts";

/** Plain code rules. Points add up to 100, so the worst possible score is 0. */

export const MAX_REQUIREMENTS = 12;
export const MAX_WORDS = 1000; // about 1 in 10 posts in the training data is longer
export const ENTRY_LEVEL_YEARS = 3;

export type Problem = { id: string; label: string; points: number; reason: string };

const ENTRY_TITLE = /\b(?:entry[- ]level|junior|jr|trainee|intern(?:ship)?|graduate|no experience)\b/i;
const ENTRY_TEXT = /\bentry[- ]level\s+(?:role|position|job|opportunity|opening|candidate)s?\b|\bno (?:prior |previous )?experience (?:is )?(?:needed|required|necessary)\b/i;

export const wordCount = (text: string) => text.split(/\s+/).filter(Boolean).length;

export function findProblems(facts: Facts, post: string): Problem[] {
  const problems: Problem[] = [];
  const add = (id: string, label: string, points: number, reason: string) => problems.push({ id, label, points, reason });

  if (!facts.salary) add("salary", "No salary", 25, "The post gives no pay amount, so candidates can't tell if it is worth applying.");
  if (!facts.duties) add("duties", "No duties", 20, "The post doesn't say what the person will do.");
  if (!facts.location && facts.workplace !== "remote") add("location", "No location", 10, "The post doesn't say where the work is or that it is remote.");
  if (!facts.schedule) add("schedule", "No schedule", 10, "The post doesn't give working days, hours or shifts.");

  const entry = ENTRY_TITLE.test(facts.title ?? "") || ENTRY_TEXT.test(post);
  if (entry && facts.years_required !== null && facts.years_required >= ENTRY_LEVEL_YEARS) {
    add("entry_level", "Entry level, but experience required", 15,
      `The post is described as entry level but asks for ${facts.years_required} years of experience.`);
  }
  const count = facts.requirements?.length ?? 0;
  if (count > MAX_REQUIREMENTS) {
    add("requirements", "Too many requirements", 10, `The post lists ${count} requirements. Keep it to ${MAX_REQUIREMENTS} or fewer.`);
  }
  const words = wordCount(post);
  if (words > MAX_WORDS) {
    add("length", "Very long", 10, `The post has ${words.toLocaleString("en-US")} words. Aim for under ${MAX_WORDS.toLocaleString("en-US")}.`);
  }
  return problems;
}

export const score = (problems: Problem[]) => Math.max(0, 100 - problems.reduce((sum, p) => sum + p.points, 0));
