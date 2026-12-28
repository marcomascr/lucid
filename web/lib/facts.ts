import { z } from "zod";

/** What the LLM returns. Quotes are copied from the post, so code can check them. */
const quoted = <T extends z.ZodType>(value: T) => z.object({ value, quote: z.string() }).nullable();

export const ExtractionSchema = z.object({
  title: z.string().nullable(),
  location: z.string().nullable(),
  work_type: quoted(z.enum(["full_time", "part_time", "contract", "temporary", "internship", "volunteer"])),
  workplace: quoted(z.enum(["remote", "hybrid", "on_site"])),
  salary: z.string().nullable(),
  schedule: z.string().nullable(),
  years_required: quoted(z.number()),
  duties: z.array(z.string()).nullable(),
  requirements: z.array(z.string()).nullable(),
  skills: z.array(z.string()).nullable(),
  benefits: z.array(z.string()).nullable(),
});
export type Extraction = z.infer<typeof ExtractionSchema>;

export type Facts = {
  title: string | null;
  location: string | null;
  work_type: string | null;
  workplace: string | null;
  salary: string | null;
  schedule: string | null;
  years_required: number | null;
  duties: string[] | null;
  requirements: string[] | null;
  skills: string[] | null;
  benefits: string[] | null;
};

const squash = (s: string) =>
  s.normalize("NFKC").toLowerCase().replace(/[‘’]/g, "'").replace(/[“”]/g, '"').replace(/[‐-―]/g, "-").replace(/\s+/g, " ").trim();

const NUMBER_WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
  "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty"];

/** Keep only what the post really says. Anything the LLM made up becomes null. */
export function ground(x: Extraction, post: string): Facts {
  const source = squash(post);
  const has = (s: string) => squash(s) !== "" && source.includes(squash(s));
  const text = (s: string | null) => (s !== null && has(s) ? s.trim() : null);
  const list = (items: string[] | null) => {
    const kept = [...new Set((items ?? []).filter(has).map((s) => s.trim()))];
    return kept.length ? kept : null;
  };
  const value = <T>(q: { value: T; quote: string } | null) => (q && has(q.quote) ? q.value : null);

  let years = value(x.years_required);
  if (years !== null) {
    const quote = squash(x.years_required!.quote);
    const word = NUMBER_WORDS[years];
    const stated = new RegExp(`(?<![\\d.])${years}(?![\\d.]*\\d)`).test(quote) || (word !== undefined && new RegExp(`\\b${word}\\b`).test(quote));
    if (!stated) years = null;
  }
  return {
    title: text(x.title), location: text(x.location),
    work_type: value(x.work_type), workplace: value(x.workplace),
    salary: x.salary !== null && /\d/.test(x.salary) ? text(x.salary) : null,
    schedule: text(x.schedule), years_required: years,
    duties: list(x.duties), requirements: list(x.requirements), skills: list(x.skills), benefits: list(x.benefits),
  };
}
