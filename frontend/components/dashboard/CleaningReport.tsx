"use client";

import React, { useState } from "react";
import { CleaningLog, CleaningReport as CleaningReportType, undoCleaningAction } from "@/lib/api";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Button } from "@/components/ui/button";
import { Dialog, DialogHeader, DialogTitle, DialogDescription, DialogFooter } from "@/components/ui/dialog";
import { ShieldCheck, Undo2, AlertCircle, Sparkles } from "lucide-react";
import { toast } from "sonner";

interface CleaningReportProps {
  report: CleaningReportType;
  logs: CleaningLog[];
  sheetId: string;
  onUndoSuccess?: () => void;
}

export function CleaningReport({ report, logs, sheetId, onUndoSuccess }: CleaningReportProps) {
  const [selectedLog, setSelectedLog] = useState<CleaningLog | null>(null);
  const [isUndoDialogOpen, setIsUndoDialogOpen] = useState(false);
  const [isUndoing, setIsUndoing] = useState(false);

  const handleOpenUndoDialog = (log: CleaningLog) => {
    setSelectedLog(log);
    setIsUndoDialogOpen(true);
  };

  const handleConfirmUndo = async () => {
    if (!selectedLog) return;
    setIsUndoing(true);
    try {
      const logIdToUndo = selectedLog.id || sheetId;
      await undoCleaningAction(logIdToUndo, sheetId);
      toast.success(`Successfully reverted cleaning action for ${getTargetColumnDisplay(selectedLog)}.`);
      setIsUndoDialogOpen(false);
      if (onUndoSuccess) onUndoSuccess();
    } catch (err: any) {
      console.error(err);
      toast.error(err.message || "Failed to execute undo operation.");
    } finally {
      setIsUndoing(false);
    }
  };

  const getTargetColumnDisplay = (log: CleaningLog) => {
    const rawCol = log.column || (log as any).column_name || (log as any).col_name || (log as any).col;
    if (rawCol && rawCol !== "ALL_COLUMNS" && rawCol !== "None") {
      return String(rawCol);
    }
    if (log.action === "drop_duplicates" || rawCol === "ALL_COLUMNS") {
      return "All Columns";
    }
    return "Dataset Column";
  };

  const totalAffectedRows = logs ? logs.reduce((acc, log) => acc + (log.affected_rows || 0), 0) : 0;
  const droppedRowsCount = logs ? logs.filter((l) => l.action === "drop_rows").reduce((acc, l) => acc + l.affected_rows, 0) : 0;
  const cleanedColsCount = logs ? logs.length : 0;

  return (
    <div className="space-y-6">
      {/* Summary Banner — Matching Pastel Mint / Teal Aesthetic */}
      <div className="p-6 rounded-3xl border border-teal-200/80 bg-white shadow-sm flex items-center justify-between">
        <div className="flex items-center space-x-4">
          <div className="p-3 rounded-2xl bg-teal-50 text-teal-600 border border-teal-200">
            <ShieldCheck className="w-6 h-6" />
          </div>
          <div>
            <h4 className="font-extrabold text-slate-900 text-base">Autonomous Data Cleaning Audit Log</h4>
            <p className="text-xs sm:text-sm text-slate-600 font-medium">
              {cleanedColsCount} columns cleaned, {totalAffectedRows} rows affected, {droppedRowsCount} rows dropped.
            </p>
          </div>
        </div>
        <span className="hidden sm:inline-flex items-center space-x-1 text-xs font-bold bg-teal-50 text-teal-700 px-3 py-1 rounded-full border border-teal-200">
          <Sparkles className="w-3.5 h-3.5" />
          <span>Audit Verified</span>
        </span>
      </div>

      {/* Diff Table — Strictly Static (Target Column Never Empty) */}
      <div className="rounded-3xl border border-slate-200 bg-white overflow-hidden shadow-sm">
        <Table>
          <TableHeader className="bg-slate-50/90 border-b border-slate-200">
            <TableRow className="border-slate-200">
              <TableHead className="font-extrabold text-slate-800 text-xs uppercase tracking-wider">Target Column</TableHead>
              <TableHead className="font-extrabold text-slate-800 text-xs uppercase tracking-wider">Imputation / Action Strategy</TableHead>
              <TableHead className="font-extrabold text-slate-800 text-xs uppercase tracking-wider">Affected Rows</TableHead>
              <TableHead className="font-extrabold text-slate-800 text-xs uppercase tracking-wider text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {logs && logs.length > 0 ? (
              logs.map((log, index) => {
                const targetColName = getTargetColumnDisplay(log);
                return (
                  <TableRow key={index} className="border-slate-100 hover:bg-slate-50/70">
                    <TableCell className="font-mono text-sm font-bold text-slate-900">
                      {targetColName}
                    </TableCell>
                    <TableCell>
                      <span className="inline-flex items-center px-3 py-1 rounded-full text-xs font-mono font-bold bg-teal-50 text-teal-700 border border-teal-200">
                        {log.action}
                      </span>
                    </TableCell>
                    <TableCell className="font-mono text-sm font-bold text-slate-700">
                      {log.affected_rows}
                    </TableCell>
                    <TableCell className="text-right">
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => handleOpenUndoDialog(log)}
                        className="h-8 text-xs border-slate-300 hover:bg-rose-50 hover:text-rose-600 hover:border-rose-200 rounded-full font-bold space-x-1 transition-colors"
                      >
                        <Undo2 className="w-3.5 h-3.5" />
                        <span>Undo</span>
                      </Button>
                    </TableCell>
                  </TableRow>
                );
              })
            ) : (
              <TableRow>
                <TableCell colSpan={4} className="text-center py-8 text-slate-500 font-medium">
                  No automated cleaning adjustments were necessary for this dataset.
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </div>

      {/* Confirmation Dialog */}
      <Dialog open={isUndoDialogOpen} onOpenChange={setIsUndoDialogOpen}>
        <DialogHeader>
          <div className="flex items-center space-x-2 text-rose-600">
            <AlertCircle className="w-5 h-5" />
            <DialogTitle>Confirm Undo Cleaning Action</DialogTitle>
          </div>
          <DialogDescription className="pt-2 text-slate-600">
            Are you sure you want to revert the cleaning action <strong className="text-slate-900">{selectedLog?.action}</strong> for <strong className="text-slate-900">{selectedLog ? getTargetColumnDisplay(selectedLog) : "this column"}</strong>? This will restore the dataset to raw state.
          </DialogDescription>
        </DialogHeader>
        <DialogFooter>
          <Button variant="ghost" onClick={() => setIsUndoDialogOpen(false)} className="rounded-full">
            Cancel
          </Button>
          <Button variant="destructive" onClick={handleConfirmUndo} disabled={isUndoing} className="rounded-full font-bold">
            {isUndoing ? "Restoring..." : "Yes, Revert Action"}
          </Button>
        </DialogFooter>
      </Dialog>
    </div>
  );
}
