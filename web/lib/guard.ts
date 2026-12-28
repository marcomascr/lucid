const LOCAL = /^(?:localhost|127\.0\.0\.1|\[::1\])(?::\d+)?$/i;

/** Lucid runs on your computer. Stop other websites from using it, and your key, through your browser. */
export function isLocalRequest(headers: Headers): boolean {
  const host = headers.get("host") ?? "";
  if (!LOCAL.test(host)) return false;
  const site = headers.get("sec-fetch-site");
  if (site && site !== "same-origin") return false;
  const origin = headers.get("origin");
  if (!origin) return true;
  try {
    return new URL(origin).host === host;
  } catch {
    return false;
  }
}
