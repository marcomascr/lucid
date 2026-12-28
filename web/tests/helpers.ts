import type { Extraction, Facts } from "@/lib/facts";
import type { SalaryResult } from "@/lib/salary";

export const POST = `Line Cook
Harbor Kitchen, Portland, OR
Pay: $20 - $24 per hour
Schedule: Tuesday to Saturday, 2 pm to 10 pm
What you'll do:
- Prepare meals to order
- Keep the kitchen clean
Requirements:
- 2 years of kitchen experience
- Food handler card
Benefits: dental insurance`;

export const EXTRACTION: Extraction = {
  title: "Line Cook", location: "Portland, OR", work_type: null, workplace: null, salary: "$20 - $24 per hour",
  schedule: "Tuesday to Saturday, 2 pm to 10 pm", years_required: { value: 2, quote: "2 years of kitchen experience" },
  duties: ["Prepare meals to order", "Keep the kitchen clean"],
  requirements: ["2 years of kitchen experience", "Food handler card"], skills: null, benefits: ["dental insurance"],
};

export const FULL: Facts = { ...EXTRACTION, work_type: null, workplace: null, years_required: 2 };

export const SALARY: SalaryResult = {
  status: "ok", low: 38000, middle: 45000, high: 55000, currency: "USD", period: "year", location_used: true, limited_text: true, basis: "x",
};
