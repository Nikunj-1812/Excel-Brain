"use client";

import React from "react";
import { FileUploader } from "@/components/upload/FileUploader";
import { BrainCircuit, Sparkles, FileSpreadsheet, ArrowLeft } from "lucide-react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";

export default function UploadPage() {
  const router = useRouter();

  return (
    <div className="flex-1 flex flex-col items-center justify-center p-6 md:p-12 relative bg-slate-50">
      {/* Top Header Navigation */}
      <div className="absolute top-6 left-6">
        <Button
          variant="ghost"
          size="sm"
          onClick={() => router.push("/")}
          className="text-slate-600 hover:text-slate-900"
        >
          <ArrowLeft className="w-4 h-4 mr-1.5" />
          <span>Back to Home</span>
        </Button>
      </div>

      <div className="w-full max-w-4xl space-y-8 mt-12 sm:mt-0">
        {/* Hero Banner */}
        <div className="text-center space-y-4">
          <div className="inline-flex items-center space-x-2 px-4 py-1.5 rounded-full bg-indigo-50 border border-indigo-200 text-indigo-700 text-xs font-bold uppercase tracking-wider shadow-xs">
            <Sparkles className="w-4 h-4" />
            <span>Autonomous Multi-Agent Pipeline</span>
          </div>

          <h1 className="text-4xl md:text-5xl font-black text-slate-900 tracking-tight leading-tight">
            Upload Your Spreadsheet
          </h1>

          <p className="text-base md:text-lg text-slate-600 max-w-2xl mx-auto leading-relaxed">
            Upload any <span className="text-slate-900 font-semibold">.xlsx</span> or{" "}
            <span className="text-slate-900 font-semibold">.csv</span> file. Watch our autonomous multi-agent pipeline clean, analyze, and visualize your data live.
          </p>
        </div>

        {/* File Uploader Container */}
        <FileUploader />
      </div>
    </div>
  );
}
