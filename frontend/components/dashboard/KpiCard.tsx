"use client";

import React from "react";
import NumberFlow from "@number-flow/react";
import { Card, CardContent } from "@/components/ui/card";
import { LucideIcon } from "lucide-react";

interface KpiCardProps {
  title: string;
  value: number | string;
  subtitle?: string;
  icon: LucideIcon;
  accentColor?: "indigo" | "emerald" | "amber" | "purple";
}

export function KpiCard({
  title,
  value,
  subtitle,
  icon: Icon,
  accentColor = "indigo",
}: KpiCardProps) {
  const isNumeric = typeof value === "number";

  const colorStyles = {
    indigo: "text-indigo-600 bg-indigo-50 border-indigo-200",
    emerald: "text-emerald-600 bg-emerald-50 border-emerald-200",
    amber: "text-amber-600 bg-amber-50 border-amber-200",
    purple: "text-purple-600 bg-purple-50 border-purple-200",
  }[accentColor];

  return (
    <Card className="relative overflow-hidden bg-white border-slate-200 shadow-sm hover:shadow-md transition-all">
      <CardContent className="p-6">
        <div className="flex items-center justify-between">
          <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">{title}</span>
          <div className={`p-2.5 rounded-2xl border ${colorStyles}`}>
            <Icon className="w-5 h-5" />
          </div>
        </div>

        <div className="mt-4">
          {isNumeric ? (
            <div className="text-3xl font-black text-slate-900 tracking-tight font-mono">
              <NumberFlow value={value} />
            </div>
          ) : (
            <div className="text-2xl font-bold text-slate-900 tracking-tight truncate">
              {value}
            </div>
          )}
          {subtitle && (
            <p className="mt-1.5 text-xs text-slate-500 font-medium">{subtitle}</p>
          )}
        </div>
      </CardContent>
    </Card>
  );
}
