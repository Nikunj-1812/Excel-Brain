"use client";

import React from "react";
import { useParams } from "next/navigation";
import { PipelineTracker } from "@/components/pipeline/PipelineTracker";

export default function PipelinePage() {
  const params = useParams();
  const sheetId = params.sheetId as string;

  return (
    <div className="flex-1 flex flex-col justify-center items-center p-6 md:p-12 bg-slate-50 min-h-screen">
      <PipelineTracker sheetId={sheetId} />
    </div>
  );
}
