"use client";

import React from "react";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Sparkles, Lightbulb, CheckCircle2, TrendingUp } from "lucide-react";

interface InsightCardProps {
  insights: string;
  sheetType?: string;
}

export function InsightCard({ insights, sheetType = "generic" }: InsightCardProps) {
  // Parse markdown bold blocks or bullet lists cleanly for presentation
  const renderFormattedContent = (content: string) => {
    if (!content) return <p className="text-slate-500 italic">No summary generated.</p>;

    // Split content by paragraphs or double linebreaks
    const paragraphs = content.split(/\n\s*\n/).filter(Boolean);

    return (
      <div className="space-y-6">
        {paragraphs.map((p, idx) => {
          const trimmed = p.trim();

          // Check if paragraph starts with heading like **Title**
          if (trimmed.startsWith("**") && trimmed.includes("**\n")) {
            const parts = trimmed.split("**\n");
            const heading = parts[0].replace(/\*\*/g, "");
            const body = parts.slice(1).join("\n");

            return (
              <div key={idx} className="space-y-2">
                <h4 className="text-base font-extrabold text-slate-900 tracking-tight flex items-center space-x-2">
                  <TrendingUp className="w-4 h-4 text-teal-600" />
                  <span>{heading}</span>
                </h4>
                <p className="text-sm text-slate-700 leading-relaxed">{body}</p>
              </div>
            );
          }

          // Check if paragraph is Recommendations or bullet list
          if (trimmed.toLowerCase().includes("recommendation") || /^\d\./.test(trimmed)) {
            const lines = trimmed.split("\n");
            return (
              <div key={idx} className="p-5 rounded-2xl bg-teal-50/50 border border-teal-100/80 space-y-3">
                <div className="flex items-center space-x-2 text-teal-900 font-extrabold text-sm">
                  <Lightbulb className="w-4 h-4 text-amber-500" />
                  <span>Actionable Domain Recommendations</span>
                </div>

                <div className="space-y-2.5 pt-1">
                  {lines.map((line, lIdx) => {
                    const cleanLine = line.replace(/^\d+\.\s*/, "").replace(/\*\*/g, "").trim();
                    if (!cleanLine || cleanLine.toLowerCase().includes("recommendation")) return null;

                    return (
                      <div key={lIdx} className="flex items-start space-x-3 p-3 rounded-xl bg-white border border-teal-100/60 shadow-xs">
                        <span className="flex-shrink-0 w-6 h-6 rounded-full bg-teal-100 text-teal-800 font-bold text-xs flex items-center justify-center mt-0.5">
                          {lIdx}
                        </span>
                        <p className="text-xs sm:text-sm text-slate-800 leading-relaxed font-medium">
                          {cleanLine}
                        </p>
                      </div>
                    );
                  })}
                </div>
              </div>
            );
          }

          // Default clean text paragraph with bold rendering support
          return (
            <p key={idx} className="text-sm text-slate-700 leading-relaxed">
              {trimmed.split("**").map((chunk, cIdx) =>
                cIdx % 2 === 1 ? (
                  <strong key={cIdx} className="font-extrabold text-slate-900">
                    {chunk}
                  </strong>
                ) : (
                  chunk
                )
              )}
            </p>
          );
        })}
      </div>
    );
  };

  return (
    <Card className="bg-white border-slate-200/90 shadow-sm rounded-3xl overflow-hidden">
      <CardHeader className="border-b border-slate-100 bg-slate-50/50 py-5 px-6 sm:px-8">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="p-2.5 rounded-2xl bg-teal-50 text-teal-700 border border-teal-200">
              <Sparkles className="w-5 h-5" />
            </div>
            <div>
              <CardTitle className="text-base sm:text-lg font-black text-slate-900 tracking-tight">
                Executive Insights & Recommendations
              </CardTitle>
              <p className="text-xs text-slate-500 font-medium">
                Automated plain-language narrative framed for <span className="font-bold text-slate-700 uppercase">{sheetType}</span> domain
              </p>
            </div>
          </div>

          <span className="text-[11px] font-extrabold uppercase tracking-wider bg-teal-50 text-teal-700 px-3 py-1 rounded-full border border-teal-200">
            {sheetType}
          </span>
        </div>
      </CardHeader>

      <CardContent className="p-6 sm:p-8">
        {renderFormattedContent(insights)}
      </CardContent>
    </Card>
  );
}
