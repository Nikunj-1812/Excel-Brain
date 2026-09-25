import type { Metadata } from "next";
import { Inter, Plus_Jakarta_Sans } from "next/font/google";
import "./globals.css";
import { Toaster } from "sonner";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
});

const plusJakarta = Plus_Jakarta_Sans({
  subsets: ["latin"],
  variable: "--font-plus-jakarta",
});

export const metadata: Metadata = {
  title: "Sheet Brain — Autonomous AI Spreadsheet Analyzer",
  description:
    "Turn messy CSV or Excel files into clean, interactive executive dashboards with autonomous AI agents, plain-language insights, and sandboxed Q&A.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="light" suppressHydrationWarning>
      <body
        suppressHydrationWarning
        className={`${inter.variable} ${plusJakarta.variable} font-sans bg-[#f8fafc] text-slate-900 min-h-screen antialiased selection:bg-rose-500 selection:text-white`}
      >
        <div className="relative min-h-screen flex flex-col overflow-x-hidden">
          {/* Organic Soft Mint & Coral Shapes matching reference screenshot */}
          <div className="fixed inset-0 pointer-events-none z-0 overflow-hidden">
            <div className="absolute -top-40 -left-40 w-[650px] h-[650px] bg-teal-100/50 rounded-full blur-3xl opacity-80" />
            <div className="absolute top-1/4 -right-40 w-[650px] h-[650px] bg-sky-100/60 rounded-full blur-3xl opacity-70" />
            <div className="absolute -bottom-40 left-1/4 w-[650px] h-[650px] bg-rose-100/40 rounded-full blur-3xl opacity-60" />
          </div>

          <div className="relative z-10 flex-1 flex flex-col">
            {children}
          </div>
        </div>
        <Toaster position="top-right" theme="light" richColors />
      </body>
    </html>
  );
}
