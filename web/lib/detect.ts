import type { Facts } from "./facts";

/** Fallback without an LLM: plain patterns, less precise than extraction. */

const AMOUNT = String.raw`(?:\$|£|€|usd\s?)\s?\d[\d,.]*\s?k?`;
const RANGE = String.raw`${AMOUNT}(?:\s?(?:-|–|—|to|and)\s?(?:\$|£|€)?\s?\d[\d,.]*\s?k?)?`;
const PAY = [
  new RegExp(String.raw`${RANGE}\+?\s?(?:\/|per|an?)\s?(?:hr|hour|year|yr|annum|week|month|day)\b`, "i"),
  new RegExp(String.raw`${RANGE}\+?\s?(?:hourly|annual(?:ly)?|yearly|weekly|monthly|doe)\b`, "i"),
  new RegExp(String.raw`(?:salary|pay|compensation|wages?|earn|rate)\b[^.\n$£€]{0,60}${RANGE}`, "i"),
];
// A bare range such as "$33.19 - $49.25" is nearly always pay, unless it counts millions or a bonus.
PAY.push(/\$\s?\d[\d,.]*\s?k?(?:\s?usd)?\s?(?:-|–|—|to)\s?\$\s?\d[\d,.]*\s?k?(?![\d,.]|\s?(?:m|b|mm|bn|million|billion|sign|bonus|referral|stipend)\b)/i);
const SCHEDULE = /\b(?:mon(?:day)?s?\s?(?:-|–|to|through)\s?(?:fri|sat|sun|thu)\w*|(?:day|night|evening|morning|weekend|rotating|first|second|third|1st|2nd|3rd|swing|overnight)\s+shifts?|\d{1,2}(?::\d{2})?\s?(?:am|pm)\s?(?:-|–|to)\s?\d{1,2}(?::\d{2})?\s?(?:am|pm)|\d{2}\+?\s?hours?\s?(?:per|a|\/|each)\s?week|flexible (?:hours|schedule)|(?:schedule|shift|hours)\s*:\s*\S[^\n]{2,60})/i;
const DUTIES = /\b(?:responsibilities|duties|what you(?:'|’)?ll (?:do|be doing)|what you will (?:do|be doing)|day[- ]to[- ]day|your role|in this role,? you|you(?:'|’)?ll be responsible|you will|the role)\b/i;
const YEARS = /(\d{1,2})\s?\+?\s?(?:(?:-|–|to)\s?\d{1,2}\s?\+?\s?)?(?:years?|yrs?)(?:'|’)?\s(?:of\s)?(?:[\w-]+\s){0,4}(?:experience|exp\b)/gi;
const REQUIREMENTS_HEADING = /^\W*(?:(?:minimum |basic |key |job |required |preferred )?(?:requirements|qualifications|skills)|what (?:you(?:'|’)?ll need|we(?:'|’)?re looking for|you bring)|must[- ]haves?|you have)\b[^\n]{0,40}$/i;
const BULLET = /^\s*(?:[-*•·▪◦‣–]|\d{1,2}[.)])\s+(.{3,})$/;

function requirementBullets(post: string): string[] | null {
  const found: string[] = [];
  let inside = false;
  for (const line of post.split(/\r?\n/)) {
    if (REQUIREMENTS_HEADING.test(line)) { inside = true; continue; }
    const bullet = BULLET.exec(line);
    if (inside && bullet) found.push(bullet[1]!.trim());
    else if (inside && line.trim() && found.length) inside = false;
  }
  return found.length ? found : null;
}

export function detectFacts(post: string, title: string | null, location: string | null): Facts {
  const match = (rx: RegExp) => rx.exec(post)?.[0]?.trim() ?? null;
  const years = [...post.matchAll(YEARS)].map((m) => Number(m[1])).filter((n) => n <= 30);
  const duties = match(DUTIES);
  return {
    title, location,
    work_type: null,
    workplace: /\b(?:fully |100% )?remote\b/i.test(location ?? "") ? "remote" : null,
    salary: PAY.map(match).find((s) => s !== null) ?? null,
    schedule: match(SCHEDULE),
    years_required: years.length ? Math.max(...years) : null,
    duties: duties ? [duties] : null,
    requirements: requirementBullets(post), skills: null, benefits: null,
  };
}
