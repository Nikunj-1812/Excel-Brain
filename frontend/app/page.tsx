"use client";

import React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { FileUploader } from "@/components/upload/FileUploader";
import { Logo } from "@/components/ui/Logo";
import { HeroIllustration } from "@/components/landing/HeroIllustration";
import { Button } from "@/components/ui/button";
import { Card, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import {
  Sparkles,
  Zap,
  BarChart3,
  MessageSquareCode,
  Wand2,
  ArrowRight,
  Lock,
  CheckCircle2,
  ShieldCheck,
  Cpu,
  Undo2,
} from "lucide-react";

export default function LandingPage() {
  const router = useRouter();

  const handleNavClick = (e: React.MouseEvent<HTMLAnchorElement>, targetId: string) => {
    e.preventDefault();
    const elem = document.getElementById(targetId);
    if (elem) {
      elem.scrollIntoView({ behavior: "smooth" });
    }
  };

  return (
    <div className="flex-1 flex flex-col bg-[#f8fafc] text-slate-900 min-h-screen selection:bg-rose-500 selection:text-white">
      {/* Header Matching Reference Branding */}
      <header className="sticky top-0 z-40 bg-white/90 backdrop-blur-xl border-b border-slate-200/80 px-6 sm:px-12 py-4 shadow-xs">
        <div className="max-w-7xl mx-auto flex items-center justify-between">
          <Link href="/" className="flex items-center space-x-3 group">
            <Logo className="w-9 h-9 group-hover:scale-105 transition-transform" />
            <span className="text-xl sm:text-2xl font-black text-slate-900 tracking-tight">
              Sheet Brain<span className="text-rose-500">.</span>
            </span>
          </Link>

          <div className="flex items-center space-x-6">
            <a
              href="#about"
              onClick={(e) => handleNavClick(e, "about")}
              className="text-sm font-bold text-slate-600 hover:text-slate-900 transition-colors hidden md:block"
            >
              about us
            </a>
            <a
              href="#services"
              onClick={(e) => handleNavClick(e, "services")}
              className="text-sm font-bold text-slate-600 hover:text-slate-900 transition-colors hidden md:block"
            >
              services
            </a>
            <a
              href="#security"
              onClick={(e) => handleNavClick(e, "security")}
              className="text-sm font-bold text-slate-600 hover:text-slate-900 transition-colors hidden md:block"
            >
              security
            </a>
            <Button
              onClick={() => router.push("/upload")}
              className="bg-rose-500 hover:bg-rose-600 text-white font-extrabold text-xs sm:text-sm uppercase tracking-wide px-6 py-3 rounded-full shadow-md shadow-rose-500/25 transition-all hover:scale-105"
            >
              <span>I'm Interested, Let's Analyze!</span>
            </Button>
          </div>
        </div>
      </header>

      {/* Hero Section Split Layout (Text Left + SVG Vector Illustration Right) */}
      <section id="about" className="py-12 md:py-20 px-6 max-w-7xl mx-auto w-full grid grid-cols-1 lg:grid-cols-2 items-center gap-12">
        {/* Left Column: Headlines & CTA */}
        <div className="space-y-6 text-left">
          <div className="inline-flex items-center space-x-2 px-4 py-1.5 rounded-full bg-teal-50 border border-teal-200 text-teal-700 text-xs font-extrabold uppercase tracking-wider shadow-xs">
            <Sparkles className="w-4 h-4 text-teal-600" />
            <span>Autonomous Multi-Agent AI Spreadsheet Platform</span>
          </div>

          <h1 className="text-4xl sm:text-5xl md:text-6xl font-black text-slate-900 tracking-tight leading-[1.08]">
            The AI spreadsheet <br />
            analyzer <span className="text-slate-900">you can trust.</span>
          </h1>

          <p className="text-base sm:text-lg text-slate-600 max-w-xl leading-relaxed font-normal">
            Never get passed along from one broken formula to another again. Outsource spreadsheet cleaning, visual dashboards, and follow-up Q&A to autonomous AI agents built just for you.
          </p>

          <div className="pt-2 flex flex-col sm:flex-row items-start sm:items-center space-y-3 sm:space-y-0 sm:space-x-4">
            <Button
              onClick={() => router.push("/upload")}
              size="lg"
              className="bg-rose-500 hover:bg-rose-600 text-white font-black text-sm uppercase tracking-wider px-8 py-4 rounded-full shadow-xl shadow-rose-500/25 hover:scale-105 transition-all"
            >
              <span>I'm Interested, Let's Talk!</span>
              <ArrowRight className="w-5 h-5 ml-2" />
            </Button>
            <span className="text-xs font-bold text-slate-500 flex items-center space-x-1">
              <CheckCircle2 className="w-4 h-4 text-teal-500" />
              <span>No sign up required</span>
            </span>
          </div>
        </div>

        {/* Right Column: Custom SVG Vector Illustration */}
        <div className="w-full flex justify-center">
          <HeroIllustration />
        </div>
      </section>

      {/* Interactive File Upload Section */}
      <section className="py-12 px-6 max-w-7xl mx-auto w-full">
        <div className="bg-white p-6 sm:p-10 rounded-3xl border border-slate-200/90 shadow-xl shadow-slate-200/50 space-y-6">
          <div className="text-center space-y-2 max-w-xl mx-auto">
            <span className="text-xs font-extrabold uppercase tracking-wider text-rose-500 bg-rose-50 px-3 py-1 rounded-full border border-rose-200">
              Try It Live
            </span>
            <h2 className="text-2xl sm:text-3xl font-black text-slate-900 tracking-tight">
              Drop Your CSV or Excel File Below
            </h2>
            <p className="text-sm text-slate-600">
              Preview parsed rows client-side before kicking off the autonomous agent pipeline.
            </p>
          </div>

          <FileUploader />
        </div>
      </section>

      {/* Features / Services Grid Section */}
      <section id="services" className="py-20 px-6 bg-white border-y border-slate-200/80">
        <div className="max-w-7xl mx-auto space-y-16">
          <div className="text-center space-y-3 max-w-2xl mx-auto">
            <h2 className="text-3xl sm:text-4xl font-black text-slate-900 tracking-tight">
              Built For Complete Auditability
            </h2>
            <p className="text-base text-slate-600 font-medium">
              Every step is inspectable. Roll back single column modifications, inspect raw code, and view live pipeline progress.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            <Card className="h-full bg-slate-50/70 border-slate-200/80 hover:border-teal-300 hover:shadow-lg transition-all duration-300 rounded-3xl">
              <CardHeader>
                <div className="p-3.5 rounded-2xl bg-teal-50 text-teal-600 border border-teal-200 w-fit mb-3">
                  <Zap className="w-6 h-6" />
                </div>
                <CardTitle className="text-lg font-black text-slate-900">Instant Raw Preview</CardTitle>
                <CardDescription className="text-slate-600 leading-relaxed font-normal">
                  Parses files client-side with TanStack Table before submitting to the server.
                </CardDescription>
              </CardHeader>
            </Card>

            <Card className="h-full bg-slate-50/70 border-slate-200/80 hover:border-emerald-300 hover:shadow-lg transition-all duration-300 rounded-3xl">
              <CardHeader>
                <div className="p-3.5 rounded-2xl bg-emerald-50 text-emerald-600 border border-emerald-200 w-fit mb-3">
                  <Wand2 className="w-6 h-6" />
                </div>
                <CardTitle className="text-lg font-black text-slate-900">Autonomous Cleaning</CardTitle>
                <CardDescription className="text-slate-600 leading-relaxed font-normal">
                  Imputes nulls, coerces dtypes, deduplicates rows, and supports 1-click single column undo.
                </CardDescription>
              </CardHeader>
            </Card>

            <Card className="h-full bg-slate-50/70 border-slate-200/80 hover:border-purple-300 hover:shadow-lg transition-all duration-300 rounded-3xl">
              <CardHeader>
                <div className="p-3.5 rounded-2xl bg-purple-50 text-purple-600 border border-purple-200 w-fit mb-3">
                  <BarChart3 className="w-6 h-6" />
                </div>
                <CardTitle className="text-lg font-black text-slate-900">Smart Dashboards</CardTitle>
                <CardDescription className="text-slate-600 leading-relaxed font-normal">
                  Auto-generates Recharts line, bar, pie, and scatter charts matched to findings.
                </CardDescription>
              </CardHeader>
            </Card>

            <Card className="h-full bg-slate-50/70 border-slate-200/80 hover:border-rose-300 hover:shadow-lg transition-all duration-300 rounded-3xl">
              <CardHeader>
                <div className="p-3.5 rounded-2xl bg-rose-50 text-rose-600 border border-rose-200 w-fit mb-3">
                  <MessageSquareCode className="w-6 h-6" />
                </div>
                <CardTitle className="text-lg font-black text-slate-900">Sandboxed Q&A</CardTitle>
                <CardDescription className="text-slate-600 leading-relaxed font-normal">
                  Executes natural-language queries into pandas code safely inside RestrictedPython.
                </CardDescription>
              </CardHeader>
            </Card>
          </div>
        </div>
      </section>

      {/* Pure Text & Cards Security Section (No Buttons) */}
      <section id="security" className="py-20 px-6 max-w-7xl mx-auto w-full space-y-12">
        <div className="text-center space-y-4 max-w-3xl mx-auto">
          <div className="inline-flex items-center space-x-2 px-4 py-1.5 rounded-full bg-teal-50 border border-teal-200 text-teal-700 text-xs font-extrabold uppercase tracking-wider">
            <Lock className="w-4 h-4 text-teal-600" />
            <span>Enterprise Grade Security & Auditability</span>
          </div>

          <h2 className="text-3xl sm:text-4xl lg:text-5xl font-black text-slate-900 tracking-tight leading-tight">
            Sandboxed Execution. Zero Magic. Total Transparency.
          </h2>

          <p className="text-base sm:text-lg text-slate-600 leading-relaxed">
            Every data transformation is logged in full audit detail. Q&A pandas code executes strictly inside RestrictedPython with zero system access, enforced execution timeouts, and complete single-column rollback capabilities.
          </p>
        </div>

        {/* 3 Clean Light Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <Card className="bg-white border-slate-200/90 shadow-sm hover:shadow-md transition-shadow rounded-3xl">
            <CardHeader className="space-y-3">
              <div className="p-3.5 rounded-2xl bg-teal-50 text-teal-600 border border-teal-200 w-fit">
                <ShieldCheck className="w-6 h-6" />
              </div>
              <CardTitle className="text-xl font-black text-slate-900">RestrictedPython Sandbox</CardTitle>
              <CardDescription className="text-slate-600 text-sm leading-relaxed">
                Pandas code executes in an isolated environment with 5-second hard timeouts and zero access to files or network sockets.
              </CardDescription>
            </CardHeader>
          </Card>

          <Card className="bg-white border-slate-200/90 shadow-sm hover:shadow-md transition-shadow rounded-3xl">
            <CardHeader className="space-y-3">
              <div className="p-3.5 rounded-2xl bg-sky-50 text-sky-600 border border-sky-200 w-fit">
                <Cpu className="w-6 h-6" />
              </div>
              <CardTitle className="text-xl font-black text-slate-900">Deterministic Fallbacks</CardTitle>
              <CardDescription className="text-slate-600 text-sm leading-relaxed">
                If LLM providers reach rate limits, the system falls back to rule-based signatures so your workflow never stalls.
              </CardDescription>
            </CardHeader>
          </Card>

          <Card className="bg-white border-slate-200/90 shadow-sm hover:shadow-md transition-shadow rounded-3xl">
            <CardHeader className="space-y-3">
              <div className="p-3.5 rounded-2xl bg-rose-50 text-rose-600 border border-rose-200 w-fit">
                <Undo2 className="w-6 h-6" />
              </div>
              <CardTitle className="text-xl font-black text-slate-900">1-Click Full Column Undo</CardTitle>
              <CardDescription className="text-slate-600 text-sm leading-relaxed">
                Inspect every automated data cleaning operation in a static diff table and restore raw state for any column with a single click.
              </CardDescription>
            </CardHeader>
          </Card>
        </div>
      </section>

      {/* Footer */}
      <footer className="py-8 px-6 border-t border-slate-200 bg-white">
        <div className="max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-between text-xs text-slate-500 gap-4">
          <div className="flex items-center space-x-2 font-black text-slate-800">
            <Logo className="w-5 h-5" />
            <span>Sheet Brain © 2026 — AI Spreadsheet Analyzer</span>
          </div>
          <p className="font-medium">Built with Next.js 15, React 19, FastAPI, LangGraph & Recharts</p>
        </div>
      </footer>
    </div>
  );
}
