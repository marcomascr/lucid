import type { ReactNode } from "react";

export const metadata = { title: "Lucid", description: "Find out what puts candidates off your job post." };

export default function Layout({ children }: { children: ReactNode }) {
  return <html lang="en"><body>{children}</body></html>;
}
