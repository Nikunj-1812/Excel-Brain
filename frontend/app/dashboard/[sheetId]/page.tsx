"use client";

import React, { useEffect, useState, useCallback } from "react";
import { useParams, useRouter } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import { getDashboard, DashboardResponse } from "@/lib/api";
import { generatePdfReport } from "@/lib/pdfExport";
import { KpiCard } from "@/components/dashboard/KpiCard";
import { ChartRenderer } from "@/components/dashboard/ChartRenderer";
import { InsightCard } from "@/components/dashboard/InsightCard";
import { CleaningReport } from "@/components/dashboard/CleaningReport";
import { ChatPanel } from "@/components/dashboard/ChatPanel";
import { RawDataPreview } from "@/components/upload/RawDataPreview";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
  FileSpreadsheet,
  Download,
  ShieldCheck,
  BarChart3,
  Table as TableIcon,
  MessageSquareCode,
  Sparkles,
  ArrowLeft,
  Loader2,
} from "lucide-react";
import { toast } from "sonner";

export default function DashboardPage() {
  const params = useParams();
  const router = useRouter();
  const sheetId = params.sheetId as string;

  const [data, setData] = useState<DashboardResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<"dashboard" | "cleaning" | "data">("dashboard");
  const [isExporting, setIsExporting] = useState(false);
  const [isChatOpen, setIsChatOpen] = useState(false);

  const fetchDashboardData = useCallback(async () => {
    try {
      setLoading(true);
      const res = await getDashboard(sheetId);
      setData(res);
    } catch (err: any) {
      console.error(err);
      toast.error(err.message || "Failed to load dashboard data.");
    } finally {
      setLoading(false);
    }
  }, [sheetId]);

  useEffect(() => {
    fetchDashboardData();
  }, [fetchDashboardData]);

  const handlePdfExport = () => {
    if (!data) return;
    setIsExporting(true);
    toast.info("Generating executive PDF report...");
    try {
      generatePdfReport(data);
      toast.success("PDF report downloaded successfully!");
    } catch (err) {
      console.error(err);
      toast.error("Failed to generate PDF report.");
    } finally {
      setIsExporting(false);
    }
  };

  if (loading) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center p-8 sm:p-12 space-y-4">
        <Loader2 className="w-10 h-10 text-rose-500 animate-spin" />
        <p className="text-sm font-mono text-slate-500">Loading analysis dashboard...</p>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center p-8 sm:p-12 space-y-4">
        <p className="text-slate-500">Dashboard could not be loaded.</p>
        <Button onClick={() => router.push("/upload")} variant="outline" className="rounded-full">
          <ArrowLeft className="w-4 h-4 mr-2" /> Back to Upload
        </Button>
      </div>
    );
  }

  const rowCount = data.preview ? data.preview.length : 0;
  const nullsFixedCount = data.cleaning_logs
    ? data.cleaning_logs.reduce((acc, log) => acc + log.affected_rows, 0)
    : 0;
  const sheetTypeLabel = data.sheet.sheet_type || "Generic";

  return (
    <div className="flex-1 flex flex-col min-h-screen relative bg-[#f8fafc]">
      {/* Light Theme Header Bar */}
      <header className="min-h-16 py-3 border-b border-slate-200/80 bg-white/90 backdrop-blur-xl px-4 sm:px-8 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 sticky top-0 z-30 shadow-xs">
        <div className="flex items-center space-x-4 w-full sm:w-auto">
          <Button
            size="sm"
            variant="ghost"
            onClick={() => router.push("/upload")}
            className="text-slate-600 hover:text-slate-900 px-2 rounded-full"
          >
            <ArrowLeft className="w-4 h-4 mr-1.5" />
            <span className="hidden xs:inline font-bold">Upload</span>
          </Button>

          <div className="h-4 w-px bg-slate-200 hidden sm:block" />

          <div className="flex items-center space-x-3 overflow-hidden">
            <div className="p-2.5 rounded-2xl bg-teal-50 text-teal-600 border border-teal-200 flex-shrink-0">
              <FileSpreadsheet className="w-5 h-5" />
            </div>
            <div className="truncate">
              <h1 className="font-extrabold text-slate-900 text-sm sm:text-base leading-tight truncate">
                {data.sheet.filename}
              </h1>
              <div className="flex items-center space-x-2 text-xs mt-0.5">
                <span className="text-slate-500 font-mono text-[11px]">ID: {sheetId.slice(0, 8)}</span>
                <Badge variant="default" className="uppercase font-mono text-[10px] px-2 py-0.5 bg-teal-50 text-teal-700 border-teal-200 rounded-full">
                  {sheetTypeLabel}
                </Badge>
              </div>
            </div>
          </div>
        </div>

        {/* Header Action Controls */}
        <div className="flex items-center space-x-3 self-end sm:self-auto">
          <Button
            size="sm"
            onClick={handlePdfExport}
            disabled={isExporting}
            className="bg-rose-500 hover:bg-rose-600 text-white font-bold text-xs space-x-1.5 h-9 px-5 rounded-full shadow-md shadow-rose-500/20 transition-all hover:scale-105"
          >
            <Download className="w-4 h-4" />
            <span>{isExporting ? "Generating..." : "Export PDF Report"}</span>
          </Button>
        </div>
      </header>

      {/* Main Dashboard Responsive Layout Area */}
      <div className="flex-1 flex flex-col max-w-7xl w-full mx-auto p-4 sm:p-8 space-y-6">
        {/* Navigation View Tabs */}
        <div className="flex items-center space-x-2 border-b border-slate-200/80 pb-3 overflow-x-auto">
          <button
            onClick={() => setActiveTab("dashboard")}
            className={`flex items-center space-x-2 px-4 py-2.5 rounded-full text-xs sm:text-sm font-extrabold whitespace-nowrap transition-all ${
              activeTab === "dashboard"
                ? "bg-slate-900 text-white shadow-md shadow-slate-900/15"
                : "text-slate-600 hover:bg-slate-200/60 hover:text-slate-900"
            }`}
          >
            <BarChart3 className="w-4 h-4" />
            <span>Executive Dashboard</span>
          </button>

          <button
            onClick={() => setActiveTab("cleaning")}
            className={`flex items-center space-x-2 px-4 py-2.5 rounded-full text-xs sm:text-sm font-extrabold whitespace-nowrap transition-all ${
              activeTab === "cleaning"
                ? "bg-slate-900 text-white shadow-md shadow-slate-900/15"
                : "text-slate-600 hover:bg-slate-200/60 hover:text-slate-900"
            }`}
          >
            <ShieldCheck className="w-4 h-4" />
            <span>Cleaning Audit ({data.cleaning_logs?.length || 0})</span>
          </button>

          <button
            onClick={() => setActiveTab("data")}
            className={`flex items-center space-x-2 px-4 py-2.5 rounded-full text-xs sm:text-sm font-extrabold whitespace-nowrap transition-all ${
              activeTab === "data"
                ? "bg-slate-900 text-white shadow-md shadow-slate-900/15"
                : "text-slate-600 hover:bg-slate-200/60 hover:text-slate-900"
            }`}
          >
            <TableIcon className="w-4 h-4" />
            <span>Data Grid ({rowCount} rows)</span>
          </button>
        </div>

        {/* TAB 1: EXECUTIVE DASHBOARD */}
        {activeTab === "dashboard" && (
          <motion.div
            initial={{ opacity: 0, y: 15 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3 }}
            className="space-y-6"
          >
            {/* KPI Cards Grid */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 sm:gap-6">
              <KpiCard
                title="Total Sample Rows"
                value={rowCount}
                subtitle="Inspected dataset preview size"
                icon={FileSpreadsheet}
                accentColor="indigo"
              />
              <KpiCard
                title="Null Values Fixed"
                value={nullsFixedCount}
                subtitle="Automatically imputed by cleaning agent"
                icon={ShieldCheck}
                accentColor="emerald"
              />
              <KpiCard
                title="Detected Domain"
                value={sheetTypeLabel.toUpperCase()}
                subtitle="Agent classification framing"
                icon={Sparkles}
                accentColor="purple"
              />
            </div>

            {/* Recharts Grid */}
            {data.charts && data.charts.length > 0 && (
              <div className="space-y-3">
                <h3 className="text-xs font-black text-slate-500 uppercase tracking-wider">
                  Auto-Generated Data Visualizations
                </h3>
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  {data.charts.map((config, idx) => (
                    <ChartRenderer key={idx} config={config} data={data.preview} />
                  ))}
                </div>
              </div>
            )}

            {/* Executive Insight Card */}
            <InsightCard insights={data.insights} sheetType={data.sheet.sheet_type} />
          </motion.div>
        )}

        {/* TAB 2: CLEANING REPORT */}
        {activeTab === "cleaning" && (
          <motion.div
            initial={{ opacity: 0, y: 15 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3 }}
          >
            <CleaningReport
              report={data.cleaning_report}
              logs={data.cleaning_logs}
              sheetId={sheetId}
              onUndoSuccess={fetchDashboardData}
            />
          </motion.div>
        )}

        {/* TAB 3: DATA GRID */}
        {activeTab === "data" && (
          <motion.div
            initial={{ opacity: 0, y: 15 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3 }}
            className="space-y-4"
          >
            <h3 className="text-xs font-black text-slate-500 uppercase tracking-wider">
              Cleaned Data Table Preview
            </h3>
            <RawDataPreview data={data.preview} columns={data.columns || []} />
          </motion.div>
        )}
      </div>

      {/* Sleek Corner Floating Q&A Assistant Launcher (EXACTLY 1 ICON, NO TEXT) */}
      <div className="fixed bottom-6 right-6 z-50">
        <AnimatePresence mode="wait">
          {isChatOpen ? (
            <motion.div
              key="chat-popover"
              initial={{ opacity: 0, scale: 0.85, y: 25 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.85, y: 25 }}
              transition={{ type: "spring", stiffness: 300, damping: 25 }}
              className="w-[92vw] sm:w-[420px] h-[540px] max-h-[82vh] shadow-2xl"
            >
              <ChatPanel sheetId={sheetId} onClose={() => setIsChatOpen(false)} />
            </motion.div>
          ) : (
            <motion.button
              key="chat-trigger"
              initial={{ opacity: 0, scale: 0.8 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.8 }}
              whileHover={{ scale: 1.1 }}
              whileTap={{ scale: 0.9 }}
              onClick={() => setIsChatOpen(true)}
              className="w-14 h-14 rounded-full bg-rose-500 hover:bg-rose-600 text-white shadow-2xl shadow-rose-500/40 flex items-center justify-center border border-rose-400/40 relative group transition-colors"
              title="Q&A Assistant"
            >
              <MessageSquareCode className="w-6 h-6" />
              <span className="absolute top-1 right-1 w-3 h-3 bg-teal-400 rounded-full border-2 border-rose-500 animate-pulse" />
            </motion.button>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}
