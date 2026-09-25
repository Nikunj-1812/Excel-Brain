"use client";

import React, { useEffect, useState, useRef } from "react";
import { useRouter } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import confetti from "canvas-confetti";
import { getStatus, StatusResponse } from "@/lib/api";
import { BorderBeam } from "@/components/magic/BorderBeam";
import {
  Sparkles,
  Search,
  Wand2,
  BarChart3,
  PieChart,
  BrainCircuit,
  CheckCircle2,
  AlertTriangle,
  RotateCcw,
  Loader2,
} from "lucide-react";
import { Button } from "@/components/ui/button";

interface PipelineStage {
  id: string;
  name: string;
  description: string;
  icon: React.ElementType;
}

const STAGES: PipelineStage[] = [
  {
    id: "detect_type",
    name: "Domain Type Detection",
    description: "Classifying spreadsheet domain structure (Sales, Student, HR, Medical, etc.)",
    icon: Search,
  },
  {
    id: "clean",
    name: "Autonomous Data Cleaning",
    description: "Imputing null values, fixing data types, and running duplicate resolution",
    icon: Wand2,
  },
  {
    id: "analyze",
    name: "Statistical Analysis",
    description: "Computing statistical summary, correlations, trends, and z-score outliers",
    icon: BarChart3,
  },
  {
    id: "chart_select",
    name: "Chart Architecture",
    description: "Mapping analytical findings to optimal Recharts visual configurations",
    icon: PieChart,
  },
  {
    id: "insight_gen",
    name: "Executive Insight Synthesis",
    description: "Synthesizing domain-framed narrative summary and actionable recommendations",
    icon: BrainCircuit,
  },
];

interface PipelineTrackerProps {
  sheetId: string;
}

export function PipelineTracker({ sheetId }: PipelineTrackerProps) {
  const router = useRouter();
  const [statusData, setStatusData] = useState<StatusResponse | null>(null);
  const [activeStageIndex, setActiveStageIndex] = useState<number>(0);
  const [isError, setIsError] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string>("");
  const confettiFiredRef = useRef(false);
  const consecutiveErrorsRef = useRef(0);

  useEffect(() => {
    let intervalId: NodeJS.Timeout;

    const checkStatus = async () => {
      try {
        const data = await getStatus(sheetId);
        consecutiveErrorsRef.current = 0;
        setStatusData(data);

        if (data.status === "error") {
          setIsError(true);
          setErrorMessage(data.error_message || "An error occurred in the agent execution pipeline.");
          clearInterval(intervalId);
          return;
        }

        if (data.status === "ready") {
          setActiveStageIndex(STAGES.length);

          if (!confettiFiredRef.current) {
            confettiFiredRef.current = true;
            confetti({
              particleCount: 120,
              spread: 80,
              origin: { y: 0.6 },
              colors: ["#ff6b6b", "#2dd4bf", "#38bdf8", "#a855f7"],
            });
          }

          setTimeout(() => {
            router.push(`/dashboard/${sheetId}`);
          }, 1800);

          clearInterval(intervalId);
          return;
        }

        if (data.current_node) {
          const idx = STAGES.findIndex((s) => s.id === data.current_node);
          if (idx !== -1) setActiveStageIndex(idx);
        } else {
          if (data.status === "cleaning") setActiveStageIndex(1);
          else if (data.status === "analyzing") setActiveStageIndex(2);
          else setActiveStageIndex(0);
        }
      } catch (err: any) {
        console.warn("Pipeline status check retry:", err?.message || err);
        consecutiveErrorsRef.current += 1;

        // If backend connection fails consistently 5 times in a row, show error card
        if (consecutiveErrorsRef.current >= 5) {
          setIsError(true);
          setErrorMessage(err?.message || "Lost connection to backend server.");
          clearInterval(intervalId);
        }
      }
    };

    checkStatus();
    intervalId = setInterval(checkStatus, 1500);

    return () => clearInterval(intervalId);
  }, [sheetId, router]);

  const handleRetry = () => {
    router.push("/upload");
  };

  return (
    <div className="w-full max-w-3xl mx-auto space-y-8 py-4">
      {/* Top Header */}
      <div className="text-center space-y-2">
        <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-teal-50 border border-teal-200 text-teal-700 text-xs font-black uppercase tracking-wider shadow-xs">
          <Sparkles className="w-3.5 h-3.5" />
          <span>Live Multi-Agent Pipeline</span>
        </div>
        <h2 className="text-3xl font-black text-slate-900 tracking-tight">
          Analyzing Spreadsheet Data
        </h2>
        <p className="text-sm text-slate-500 font-mono">
          Sheet ID: <span className="text-slate-800 font-semibold">{sheetId}</span>
        </p>
      </div>

      {/* Error State */}
      {isError ? (
        <div className="p-8 rounded-3xl border border-rose-200 bg-rose-50/80 shadow-md space-y-6 text-center">
          <div className="inline-flex p-4 rounded-full bg-rose-100 text-rose-600">
            <AlertTriangle className="w-8 h-8" />
          </div>
          <div className="space-y-2">
            <h3 className="text-xl font-bold text-rose-900">Pipeline Execution Issue</h3>
            <p className="text-sm text-rose-700 max-w-lg mx-auto">
              {errorMessage || statusData?.error_message || "An unexpected error occurred during execution."}
            </p>
          </div>
          <Button onClick={handleRetry} variant="destructive" className="space-x-2 rounded-full font-bold">
            <RotateCcw className="w-4 h-4" />
            <span>Return to Upload & Retry</span>
          </Button>
        </div>
      ) : (
        /* Stages List */
        <div className="space-y-4">
          <AnimatePresence mode="sync">
            {STAGES.map((stage, idx) => {
              const isCompleted = idx < activeStageIndex;
              const isActive = idx === activeStageIndex;
              const Icon = stage.icon;

              return (
                <motion.div
                  key={stage.id}
                  initial={{ opacity: 0, y: 15 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -15 }}
                  transition={{ duration: 0.35, delay: idx * 0.08 }}
                  className={`relative overflow-hidden rounded-2xl border p-5 transition-all duration-300 ${
                    isActive
                      ? "border-teal-500 bg-white shadow-xl shadow-teal-500/10 scale-[1.01]"
                      : isCompleted
                      ? "border-emerald-200 bg-white text-slate-700 shadow-sm"
                      : "border-slate-200 bg-slate-50/60 text-slate-400 opacity-70"
                  }`}
                >
                  {/* BorderBeam on ACTIVE stage ONLY */}
                  {isActive && <BorderBeam size={300} duration={8} colorFrom="#2dd4bf" colorTo="#fb7185" />}

                  <div className="flex items-center justify-between">
                    <div className="flex items-center space-x-4">
                      <div
                        className={`p-3 rounded-xl border ${
                          isActive
                            ? "bg-teal-50 text-teal-600 border-teal-200"
                            : isCompleted
                            ? "bg-emerald-50 text-emerald-600 border-emerald-200"
                            : "bg-slate-100 text-slate-400 border-slate-200"
                        }`}
                      >
                        <Icon className="w-6 h-6" />
                      </div>

                      <div className="space-y-0.5">
                        <div className="flex items-center space-x-2">
                          <h4
                            className={`font-black ${
                              isActive
                                ? "text-slate-900"
                                : isCompleted
                                ? "text-slate-800"
                                : "text-slate-500"
                            }`}
                          >
                            {stage.name}
                          </h4>
                          {statusData?.sheet_type && idx === 0 && (
                            <span className="text-[10px] font-extrabold uppercase tracking-wide bg-teal-50 text-teal-700 px-2 py-0.5 rounded-full border border-teal-200">
                              {statusData.sheet_type}
                            </span>
                          )}
                        </div>
                        <p className="text-xs text-slate-500">{stage.description}</p>
                      </div>
                    </div>

                    <div className="flex items-center">
                      {isCompleted ? (
                        <div className="flex items-center space-x-1 text-emerald-700 text-xs font-bold bg-emerald-50 px-3 py-1 rounded-full border border-emerald-200">
                          <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                          <span>Complete</span>
                        </div>
                      ) : isActive ? (
                        <div className="flex items-center space-x-1.5 text-teal-700 text-xs font-bold bg-teal-50 px-3 py-1 rounded-full border border-teal-200">
                          <Loader2 className="w-4 h-4 animate-spin text-teal-600" />
                          <span>Processing...</span>
                        </div>
                      ) : (
                        <span className="text-xs text-slate-400 font-mono">Waiting</span>
                      )}
                    </div>
                  </div>
                </motion.div>
              );
            })}
          </AnimatePresence>
        </div>
      )}
    </div>
  );
}
