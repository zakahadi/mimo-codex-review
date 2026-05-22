import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "mimo-codex-review · Multi-agent AI Code Review",
  description:
    "Multi-agent AI code review bot. Scout, Static, Review, Synthesis pipeline. OpenAI-compatible — works with Xiaomi MiMo, DeepSeek, Claude, OpenAI.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-bg text-fg">{children}</body>
    </html>
  );
}
