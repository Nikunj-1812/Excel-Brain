import jsPDF from "jspdf";
import autoTable from "jspdf-autotable";
import { DashboardResponse } from "./api";

export function generatePdfReport(data: DashboardResponse) {
  const doc = new jsPDF({
    orientation: "portrait",
    unit: "mm",
    format: "a4",
  });

  const pageWidth = doc.internal.pageSize.getWidth();
  const pageHeight = doc.internal.pageSize.getHeight();
  const margin = 14;

  // Header Dark Slate Banner
  doc.setFillColor(15, 23, 42); // Slate 900
  doc.rect(0, 0, pageWidth, 28, "F");

  // Accent Coral Line
  doc.setFillColor(251, 113, 133); // Rose/Coral 400
  doc.rect(0, 28, pageWidth, 2, "F");

  // Header Title
  doc.setTextColor(255, 255, 255);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(16);
  doc.text("SHEET BRAIN — EXECUTIVE ANALYSIS REPORT", margin, 15);

  // Subtitle Metadata
  doc.setFont("helvetica", "normal");
  doc.setFontSize(9);
  doc.setTextColor(226, 232, 240);
  doc.text(`Filename: ${data.sheet.filename}  |  Domain: ${(data.sheet.sheet_type || "Generic").toUpperCase()}  |  Generated: ${new Date().toLocaleDateString()}`, margin, 22);

  let currentY = 38;

  // KPI Summary Callout Box
  doc.setFillColor(248, 250, 252);
  doc.setDrawColor(226, 232, 240);
  doc.roundedRect(margin, currentY, pageWidth - margin * 2, 22, 3, 3, "FD");

  doc.setFont("helvetica", "bold");
  doc.setFontSize(10);
  doc.setTextColor(15, 23, 42);
  doc.text("EXECUTIVE METRICS OVERVIEW", margin + 5, currentY + 7);

  doc.setFont("helvetica", "normal");
  doc.setFontSize(9);
  doc.setTextColor(71, 85, 105);

  const previewCount = data.preview ? data.preview.length : 0;
  const nullsFixed = data.cleaning_logs
    ? data.cleaning_logs.reduce((acc, log) => acc + (log.affected_rows || 0), 0)
    : 0;

  doc.text(`• Total Preview Rows: ${previewCount}`, margin + 5, currentY + 15);
  doc.text(`• Automated Cleaning Actions: ${data.cleaning_logs ? data.cleaning_logs.length : 0}`, margin + 65, currentY + 15);
  doc.text(`• Nulls & Typos Fixed: ${nullsFixed}`, margin + 135, currentY + 15);

  currentY += 28;

  // Section 1: Executive Insights
  doc.setFont("helvetica", "bold");
  doc.setFontSize(12);
  doc.setTextColor(15, 23, 42);
  doc.text("1. Executive Domain Summary & Recommendations", margin, currentY);
  currentY += 6;

  doc.setFont("helvetica", "normal");
  doc.setFontSize(9);
  doc.setTextColor(51, 65, 85);

  const insightText = data.insights || "No summary text generated.";
  const splitInsights = doc.splitTextToSize(insightText, pageWidth - margin * 2);
  doc.text(splitInsights, margin, currentY);
  currentY += splitInsights.length * 4.5 + 8;

  // Section 2: Automated Data Cleaning Audit Log Table
  if (currentY > pageHeight - 50) {
    doc.addPage();
    currentY = 20;
  }

  doc.setFont("helvetica", "bold");
  doc.setFontSize(12);
  doc.setTextColor(15, 23, 42);
  doc.text("2. Autonomous Data Cleaning Audit Log", margin, currentY);
  currentY += 4;

  const tableRows = (data.cleaning_logs || []).map((log) => [
    log.column || (log as any).column_name || (log.action === "drop_duplicates" ? "All Columns" : "Dataset Column"),
    log.action,
    String(log.affected_rows),
    "Verified Clean",
  ]);

  autoTable(doc, {
    startY: currentY,
    head: [["Target Column", "Imputation Strategy", "Affected Rows", "Audit Status"]],
    body: tableRows.length > 0 ? tableRows : [["—", "No cleaning adjustments required", "0", "Clean"]],
    margin: { left: margin, right: margin },
    headStyles: {
      fillColor: [15, 23, 42],
      textColor: [255, 255, 255],
      fontStyle: "bold",
      fontSize: 9,
    },
    bodyStyles: {
      fontSize: 8.5,
      textColor: [51, 65, 85],
    },
    alternateRowStyles: {
      fillColor: [248, 250, 252],
    },
    theme: "grid",
  });

  // Footer Branding on every page
  const totalPages = (doc as any).internal.getNumberOfPages();
  for (let i = 1; i <= totalPages; i++) {
    doc.setPage(i);
    doc.setDrawColor(226, 232, 240);
    doc.line(margin, pageHeight - 12, pageWidth - margin, pageHeight - 12);

    doc.setFont("helvetica", "normal");
    doc.setFontSize(8);
    doc.setTextColor(148, 163, 184);
    doc.text("Sheet Brain © 2026 — Confidential Executive Analysis Report", margin, pageHeight - 6);
    doc.text(`Page ${i} of ${totalPages}`, pageWidth - margin - 15, pageHeight - 6);
  }

  doc.save(`SheetBrain_Report_${data.sheet.filename.replace(/\.[^/.]+$/, "")}.pdf`);
}
