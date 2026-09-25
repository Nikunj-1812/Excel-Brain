"use client";

import React from "react";
import { ChartConfig } from "@/lib/api";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  LineChart,
  Line,
  ScatterChart,
  Scatter,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from "recharts";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";

interface ChartRendererProps {
  config: ChartConfig;
  data: Record<string, any>[];
}

const COLORS = ["#4f46e5", "#7c3aed", "#2563eb", "#059669", "#d97706", "#db2777", "#9333ea"];

export function ChartRenderer({ config, data }: ChartRendererProps) {
  if (!data || data.length === 0) {
    return (
      <Card className="h-full flex items-center justify-center p-6 bg-white border-slate-200">
        <p className="text-sm text-slate-400 font-medium">No chart data available</p>
      </Card>
    );
  }

  const renderChartBody = () => {
    switch (config.type) {
      case "line":
        return (
          <LineChart data={data} margin={{ top: 10, right: 30, left: 0, bottom: 25 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" opacity={0.8} />
            <XAxis dataKey={config.x} stroke="#64748b" tick={{ fill: "#64748b", fontSize: 12 }} />
            <YAxis stroke="#64748b" tick={{ fill: "#64748b", fontSize: 12 }} />
            <Tooltip
              contentStyle={{
                backgroundColor: "#ffffff",
                borderColor: "#cbd5e1",
                borderRadius: "12px",
                color: "#0f172a",
                boxShadow: "0 10px 15px -3px rgba(0,0,0,0.1)",
              }}
            />
            <Legend wrapperStyle={{ color: "#475569", paddingTop: "10px" }} />
            <Line
              type="monotone"
              dataKey={config.y}
              stroke="#4f46e5"
              strokeWidth={3}
              dot={{ r: 4, fill: "#6366f1" }}
              activeDot={{ r: 7 }}
            />
          </LineChart>
        );

      case "pie":
        return (
          <PieChart margin={{ top: 10, right: 10, left: 10, bottom: 10 }}>
            <Tooltip
              contentStyle={{
                backgroundColor: "#ffffff",
                borderColor: "#cbd5e1",
                borderRadius: "12px",
                color: "#0f172a",
                boxShadow: "0 10px 15px -3px rgba(0,0,0,0.1)",
              }}
            />
            <Legend wrapperStyle={{ color: "#475569" }} />
            <Pie
              data={data.slice(0, 7)}
              dataKey={config.y}
              nameKey={config.x}
              cx="50%"
              cy="50%"
              outerRadius={90}
              innerRadius={45}
              paddingAngle={4}
              label={({ name, percent }: any) => `${name}: ${((percent || 0) * 100).toFixed(0)}%`}
            >
              {data.slice(0, 7).map((_, index) => (
                <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
              ))}
            </Pie>
          </PieChart>
        );

      case "scatter":
        return (
          <ScatterChart margin={{ top: 10, right: 30, left: 0, bottom: 25 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" opacity={0.8} />
            <XAxis dataKey={config.x} stroke="#64748b" tick={{ fill: "#64748b", fontSize: 12 }} name={config.x} />
            <YAxis dataKey={config.y} stroke="#64748b" tick={{ fill: "#64748b", fontSize: 12 }} name={config.y} />
            <Tooltip
              cursor={{ strokeDasharray: "3 3" }}
              contentStyle={{
                backgroundColor: "#ffffff",
                borderColor: "#cbd5e1",
                borderRadius: "12px",
                color: "#0f172a",
                boxShadow: "0 10px 15px -3px rgba(0,0,0,0.1)",
              }}
            />
            <Scatter name={config.title} data={data} fill="#7c3aed" />
          </ScatterChart>
        );

      case "histogram":
      case "bar":
      default:
        return (
          <BarChart data={data.slice(0, 20)} margin={{ top: 10, right: 30, left: 0, bottom: 25 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" opacity={0.8} />
            <XAxis dataKey={config.x} stroke="#64748b" tick={{ fill: "#64748b", fontSize: 11 }} angle={-20} textAnchor="end" />
            <YAxis stroke="#64748b" tick={{ fill: "#64748b", fontSize: 12 }} />
            <Tooltip
              contentStyle={{
                backgroundColor: "#ffffff",
                borderColor: "#cbd5e1",
                borderRadius: "12px",
                color: "#0f172a",
                boxShadow: "0 10px 15px -3px rgba(0,0,0,0.1)",
              }}
            />
            <Bar dataKey={config.y} fill="#4f46e5" radius={[6, 6, 0, 0]}>
              {data.slice(0, 20).map((_, index) => (
                <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
              ))}
            </Bar>
          </BarChart>
        );
    }
  };

  return (
    <Card className="bg-white border-slate-200 shadow-sm flex flex-col h-[380px]">
      <CardHeader className="pb-2">
        <CardTitle className="text-base font-bold text-slate-900 flex items-center justify-between">
          <span>{config.title}</span>
          <span className="text-xs font-mono font-bold uppercase text-indigo-700 bg-indigo-50 px-2.5 py-0.5 rounded-full border border-indigo-200">
            {config.type}
          </span>
        </CardTitle>
      </CardHeader>
      <CardContent className="flex-1 w-full pt-4 min-h-0">
        <ResponsiveContainer width="100%" height="100%">
          {renderChartBody()}
        </ResponsiveContainer>
      </CardContent>
    </Card>
  );
}
