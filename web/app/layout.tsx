import type { Metadata } from "next";
import { Figtree } from "next/font/google";

import { API_URL } from "../lib/api";
import "./globals.css";

const font = Figtree({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: "Portfolio Optimizer",
  description: "The highest expected return within the risk you accept.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={font.className}>
      <body className="text-ink">
        <header className="border-b border-line">
          <nav className="mx-auto flex h-16 max-w-4xl items-center gap-6 px-5 text-sm font-medium text-muted">
            <span className="mr-auto text-lg text-ink">Portfolio Optimizer</span>
            <a href={`${API_URL}/docs`} className="hover:text-accent">
              API docs
            </a>
            <a
              href="https://github.com/NicoBrito/portfolio-optimizer"
              className="hover:text-accent"
            >
              GitHub
            </a>
          </nav>
        </header>
        {children}
      </body>
    </html>
  );
}
