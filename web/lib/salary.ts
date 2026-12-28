import { z } from "zod";

const Answer = z.object({
  status: z.enum(["ok", "outside_us"]),
  low: z.number().nullable(), middle: z.number().nullable(), high: z.number().nullable(),
  currency: z.string(), period: z.string(), location_used: z.boolean(), limited_text: z.boolean(), basis: z.string(),
});
export type SalaryResult = z.infer<typeof Answer> | { status: "unavailable" } | { status: "needs_title" };

/** Never throws: without the salary model, the rest of the report still works. */
export async function estimateSalary(title: string | null, description: string, location: string | null, fetcher: typeof fetch = fetch): Promise<SalaryResult> {
  if (!title) return { status: "needs_title" };
  try {
    const response = await fetcher(`${process.env.SALARY_API_URL || "http://127.0.0.1:8000"}/estimate`, {
      method: "POST", headers: { "content-type": "application/json" },
      body: JSON.stringify({ title: title.slice(0, 300), description, location: location?.slice(0, 300) ?? null }),
      signal: AbortSignal.timeout(10_000), cache: "no-store",
    });
    if (!response.ok) return { status: "unavailable" };
    return Answer.parse(await response.json());
  } catch {
    return { status: "unavailable" };
  }
}
