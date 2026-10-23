import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "Instaply — Agentic job applications",
  description:
    "Instaply files real job applications on your behalf. $1 per confirmed submission. By Ravendise.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="bg-ink text-white min-h-screen antialiased">
        {process.env.NEXT_PUBLIC_STAGING_PREVIEW === "true" && (
          <div role="status" className="bg-amber-200 px-6 py-3 text-center text-sm text-black">
            Staging preview: application submission, billing, and AI analysis are disabled.
          </div>
        )}
        <header className="border-b border-white/10">
          <nav className="mx-auto max-w-5xl flex items-center justify-between px-6 py-4">
            <Link href="/" className="font-semibold tracking-tight">
              Instaply
            </Link>
            <div className="flex gap-5 text-sm text-white/70">
              <Link href="/applications" className="hover:text-white">Applications</Link>
              <Link href="/billing" className="hover:text-white">Billing</Link>
              <Link href="/settings/mcp" className="hover:text-white">MCP</Link>
              <Link href="/signup" className="hover:text-white">Sign in</Link>
            </div>
          </nav>
        </header>
        <main className="mx-auto max-w-5xl px-6 py-10">{children}</main>
        <footer className="mx-auto max-w-5xl px-6 py-10 text-xs text-white/50 space-y-3 border-t border-white/10 mt-10">
          <nav className="flex flex-wrap gap-x-5 gap-y-2">
            <Link href="/pricing" className="hover:text-white">Pricing</Link>
            <Link href="/terms" className="hover:text-white">Terms of Service</Link>
            <Link href="/privacy" className="hover:text-white">Privacy Policy</Link>
            <Link href="/refund" className="hover:text-white">Refund Policy</Link>
            <a href="mailto:support@asion.ai" className="hover:text-white">Contact</a>
          </nav>
          <div>
            © {new Date().getFullYear()} Ravendise. Instaply is a product of Ravendise.
            We file applications — we do not guarantee interviews or offers.
          </div>
        </footer>
      </body>
    </html>
  );
}
