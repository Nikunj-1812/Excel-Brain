"use client";

import React, { useState, useCallback } from "react";
import { useDropzone } from "react-dropzone";
import * as XLSX from "xlsx";
import { UploadCloud, FileSpreadsheet, AlertCircle, CheckCircle2, ArrowRight, Sparkles } from "lucide-react";
import { ShimmerButton } from "@/components/magic/ShimmerButton";
import { RawDataPreview } from "./RawDataPreview";
import { uploadSheet } from "@/lib/api";
import { formatBytes } from "@/lib/utils";
import { toast } from "sonner";
import { useRouter } from "next/navigation";

export function FileUploader() {
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [parsedData, setParsedData] = useState<Record<string, any>[]>([]);
  const [columns, setColumns] = useState<string[]>([]);
  const [isUploading, setIsUploading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const parseClientFile = (selectedFile: File) => {
    const reader = new FileReader();
    reader.onload = (e) => {
      try {
        const buffer = e.target?.result;
        const workbook = XLSX.read(buffer, { type: "binary" });
        const firstSheetName = workbook.SheetNames[0];
        const worksheet = workbook.Sheets[firstSheetName];
        const json = XLSX.utils.sheet_to_json<Record<string, any>>(worksheet, { header: 1 });

        if (json.length > 0) {
          const headerRow = (json[0] as unknown as any[]).map((c, i) => String(c || `Col_${i + 1}`));
          setColumns(headerRow);

          const rows = json.slice(1, 21).map((row: any) => {
            const obj: Record<string, any> = {};
            headerRow.forEach((col, idx) => {
              obj[col] = row[idx] !== undefined ? row[idx] : null;
            });
            return obj;
          });
          setParsedData(rows);
        }
      } catch (err) {
        console.error("Error parsing file client-side:", err);
        toast.error("Could not preview file content client-side.");
      }
    };
    reader.readAsBinaryString(selectedFile);
  };

  const onDrop = useCallback((acceptedFiles: File[], rejectedFiles: any[]) => {
    setErrorMessage(null);
    if (rejectedFiles.length > 0) {
      setErrorMessage("Please upload a valid .csv, .xlsx, or .xls file under 50MB.");
      return;
    }

    if (acceptedFiles.length > 0) {
      const selected = acceptedFiles[0];
      if (selected.size > 50 * 1024 * 1024) {
        setErrorMessage("File exceeds maximum allowed size of 50MB.");
        return;
      }
      setFile(selected);
      parseClientFile(selected);
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      "text/csv": [".csv"],
      "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": [".xlsx"],
      "application/vnd.ms-excel": [".xls"],
    },
    maxFiles: 1,
  });

  const handleUploadSubmit = async () => {
    if (!file) return;
    setIsUploading(true);
    try {
      toast.info("Uploading sheet to agent pipeline...");
      const res = await uploadSheet(file);
      toast.success("Upload successful! Initializing multi-agent pipeline.");
      router.push(`/pipeline/${res.sheet_id}`);
    } catch (err: any) {
      console.error(err);
      toast.error(err.message || "Failed to upload sheet.");
      setIsUploading(false);
    }
  };

  return (
    <div className="w-full max-w-4xl mx-auto space-y-8">
      {/* Light Theme Dropzone Container */}
      <div
        {...getRootProps()}
        className={`relative flex flex-col items-center justify-center p-8 sm:p-12 border-2 border-dashed rounded-3xl cursor-pointer transition-all duration-300 shadow-sm ${
          isDragActive
            ? "border-indigo-500 bg-indigo-50/80 scale-[1.01]"
            : file
            ? "border-emerald-400 bg-emerald-50/40 shadow-emerald-500/5"
            : "border-slate-300 bg-white hover:border-indigo-400 hover:bg-slate-50/80 hover:shadow-md"
        }`}
      >
        <input {...getInputProps()} />

        <div className="flex flex-col items-center text-center space-y-4">
          <div className={`p-4 rounded-2xl border transition-colors ${
            file
              ? "bg-emerald-100/60 text-emerald-600 border-emerald-200"
              : "bg-indigo-50 text-indigo-600 border-indigo-100"
          }`}>
            {file ? (
              <FileSpreadsheet className="w-10 h-10 text-emerald-600" />
            ) : (
              <UploadCloud className="w-10 h-10" />
            )}
          </div>

          {file ? (
            <div className="space-y-1">
              <div className="flex items-center justify-center space-x-2 text-emerald-700 font-semibold text-lg">
                <CheckCircle2 className="w-5 h-5 text-emerald-600" />
                <span>{file.name}</span>
              </div>
              <p className="text-xs sm:text-sm text-slate-500">{formatBytes(file.size)} • File loaded & ready for AI Analysis</p>
            </div>
          ) : (
            <div className="space-y-1.5">
              <p className="text-lg font-bold text-slate-900">
                {isDragActive ? "Drop spreadsheet here..." : "Drag & drop your CSV or Excel file"}
              </p>
              <p className="text-xs sm:text-sm text-slate-500">
                Supports <span className="font-medium text-slate-700">.csv</span>, <span className="font-medium text-slate-700">.xlsx</span>, <span className="font-medium text-slate-700">.xls</span> up to 50MB
              </p>
            </div>
          )}
        </div>
      </div>

      {errorMessage && (
        <div className="flex items-center space-x-2 p-4 rounded-2xl bg-rose-50 border border-rose-200 text-rose-700 text-sm">
          <AlertCircle className="w-5 h-5 flex-shrink-0" />
          <span>{errorMessage}</span>
        </div>
      )}

      {/* Raw Data Preview (Instant feedback before backend pipeline runs) */}
      {file && parsedData.length > 0 && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-bold text-slate-500 uppercase tracking-wider">
              Instant Raw Data Preview ({columns.length} columns, first {parsedData.length} rows)
            </h3>
            <span className="text-xs font-medium text-indigo-700 bg-indigo-50 px-3 py-1 rounded-full border border-indigo-200">
              Parsed Client-Side
            </span>
          </div>

          <RawDataPreview data={parsedData} columns={columns} />

          {/* ShimmerButton CTA */}
          <div className="flex justify-center pt-4">
            <ShimmerButton
              onClick={handleUploadSubmit}
              disabled={isUploading}
              background="rgba(79, 70, 229, 1)"
              className="text-base font-bold px-8 py-4 shadow-xl shadow-indigo-500/25"
            >
              <span className="flex items-center space-x-2">
                <span>{isUploading ? "Uploading Sheet..." : "Launch AI Analysis Pipeline"}</span>
                <ArrowRight className="w-5 h-5" />
              </span>
            </ShimmerButton>
          </div>
        </div>
      )}
    </div>
  );
}
