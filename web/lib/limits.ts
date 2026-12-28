import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname } from "node:path";

export const MIN_POST = 50;
export const MAX_POST = 20_000;
export const MAX_FIELD = 200;

/** Counts LLM calls per day. The file holds a date and a number, nothing else. */
export class DailyLimit {
  constructor(private file: string, readonly max: number, private now: () => Date = () => new Date()) {}

  private read(): { date: string; count: number } {
    const date = this.now().toISOString().slice(0, 10);
    try {
      const saved = JSON.parse(readFileSync(this.file, "utf8"));
      if (saved.date === date && Number.isInteger(saved.count) && saved.count >= 0) return { date, count: saved.count };
      if (typeof saved.date === "string") return { date, count: 0 };
      return { date, count: this.max }; // unreadable content: stop rather than overspend
    } catch (error) {
      const missing = (error as NodeJS.ErrnoException).code === "ENOENT";
      return { date, count: missing ? 0 : this.max };
    }
  }

  /** Reserve one call before making it. False when today's limit is used up. */
  take(): boolean {
    const today = this.read();
    if (today.count >= this.max) return false;
    mkdirSync(dirname(this.file), { recursive: true });
    writeFileSync(this.file, JSON.stringify({ date: today.date, count: today.count + 1 }));
    return true;
  }
}
