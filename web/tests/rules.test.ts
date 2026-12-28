import { describe, expect, it } from "vitest";
import { detectFacts } from "@/lib/detect";
import { ground } from "@/lib/facts";
import { findProblems, score } from "@/lib/rules";
import { EXTRACTION, FULL, POST } from "./helpers";

const ids = (...a: Parameters<typeof findProblems>) => findProblems(...a).map((p) => p.id);

describe("rules and score", () => {
  it("gives a complete post 100", () => {
    expect(findProblems(FULL, POST)).toEqual([]);
    expect(score([])).toBe(100);
  });
  it.each([["salary", 75], ["duties", 80], ["location", 90], ["schedule", 90]] as const)("flags missing %s", (field, expected) => {
    const problems = findProblems({ ...FULL, [field]: null }, POST);
    expect(problems.map((p) => p.id)).toEqual([field]);
    expect(problems[0]!.reason).not.toBe("");
    expect(score(problems)).toBe(expected);
  });
  it("accepts remote as a location", () => expect(ids({ ...FULL, location: null, workplace: "remote" }, POST)).toEqual([]));
  it("flags entry level only from 3 years", () => {
    expect(ids({ ...FULL, title: "Junior Cook", years_required: 3 }, POST)).toEqual(["entry_level"]);
    expect(ids({ ...FULL, title: "Junior Cook", years_required: 2 }, POST)).toEqual([]);
    expect(ids({ ...FULL, title: "Cook", years_required: 5 }, POST + "\nYou will mentor entry-level staff.")).toEqual([]);
    expect(ids({ ...FULL, title: "Cook", years_required: 5 }, POST + "\nThis is an entry-level position.")).toEqual(["entry_level"]);
  });
  it("flags more than 12 requirements and more than 1,000 words", () => {
    const many = (n: number) => Array.from({ length: n }, (_, i) => `r${i}`);
    expect(ids({ ...FULL, requirements: many(12) }, "w ".repeat(1000))).toEqual([]);
    expect(ids({ ...FULL, requirements: many(13) }, "w ".repeat(1001))).toEqual(["requirements", "length"]);
  });
  it("reaches exactly 0 when everything is wrong", () => {
    const worst = { ...FULL, title: "Junior Cook", salary: null, duties: null, location: null, schedule: null, years_required: 9, requirements: Array(20).fill("x") };
    expect(score(findProblems(worst, "w ".repeat(2000)))).toBe(0);
  });
});

describe("grounding", () => {
  it("keeps what the post says", () => expect(ground(EXTRACTION, POST)).toEqual(FULL));
  it("drops anything the post does not say", () => {
    const g = ground({ ...EXTRACTION, title: "Head Chef", salary: "$90,000", benefits: ["free car", "dental insurance"],
      workplace: { value: "remote", quote: "work from anywhere" }, years_required: { value: 7, quote: "2 years of kitchen experience" } }, POST);
    expect(g).toMatchObject({ title: null, salary: null, benefits: ["dental insurance"], workplace: null, years_required: null });
  });
  it("does not accept a salary without a number", () => expect(ground({ ...EXTRACTION, salary: "Pay" }, POST).salary).toBeNull());
  it("reads number words and ignores case, spacing and dash style", () => {
    const g = ground({ ...EXTRACTION, title: "line  cook", years_required: { value: 3, quote: "Three years" } }, "LINE COOK\nthree years");
    expect(g).toMatchObject({ title: "line  cook", years_required: 3 });
  });
});

describe("detection without an LLM", () => {
  it("reads a complete post", () => {
    const f = detectFacts(POST, "Line Cook", "Portland, OR");
    expect(f).toMatchObject({ years_required: 2, requirements: ["2 years of kitchen experience", "Food handler card"] });
    expect(findProblems(f, POST)).toEqual([]);
  });
  it.each(["Salary: $90,000 - $110,000", "$45/hr on W2", "We pay £30k to £35k annually", "The pay range is $17.87 - $23.05", "$214,600 — $321,800 USD"])("finds pay in %s", (t) =>
    expect(detectFacts(t, null, null).salary).not.toBeNull());
  it.each(["We raised $20 million last year", "Get a $500 sign-on bonus", "401k match", "Deals of $5 - $10 million", "Competitive salary"])("finds no pay in %s", (t) =>
    expect(detectFacts(t, null, null).salary).toBeNull());
  it("does not read company age as experience", () => expect(detectFacts("In business for 40 years. Great team.", null, null).years_required).toBeNull());
});
