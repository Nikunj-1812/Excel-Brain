"use client";

import React, { useMemo } from "react";
import {
  useReactTable,
  getCoreRowModel,
  flexRender,
  createColumnHelper,
} from "@tanstack/react-table";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";

interface RawDataPreviewProps {
  data: Record<string, any>[];
  columns: string[];
}

export function RawDataPreview({ data, columns }: RawDataPreviewProps) {
  const columnHelper = createColumnHelper<Record<string, any>>();

  const tableColumns = useMemo(() => {
    return columns.map((colName) =>
      columnHelper.accessor(colName, {
        header: () => colName,
        cell: (info) => {
          const val = info.getValue();
          if (val === null || val === undefined || val === "") {
            return <span className="text-slate-400 italic">null</span>;
          }
          return String(val);
        },
      })
    );
  }, [columns, columnHelper]);

  const table = useReactTable({
    data,
    columns: tableColumns,
    getCoreRowModel: getCoreRowModel(),
  });

  return (
    <div className="rounded-2xl border border-slate-200 bg-white overflow-hidden shadow-sm max-h-[350px] overflow-y-auto">
      <Table>
        <TableHeader className="sticky top-0 z-10 bg-slate-50 border-b border-slate-200">
          {table.getHeaderGroups().map((headerGroup) => (
            <TableRow key={headerGroup.id} className="border-slate-200">
              {headerGroup.headers.map((header) => (
                <TableHead
                  key={header.id}
                  className="font-bold text-slate-700 whitespace-nowrap text-xs uppercase"
                >
                  {flexRender(
                    header.column.columnDef.header,
                    header.getContext()
                  )}
                </TableHead>
              ))}
            </TableRow>
          ))}
        </TableHeader>
        <TableBody>
          {table.getRowModel().rows.map((row) => (
            <TableRow key={row.id} className="border-slate-100 hover:bg-slate-50/80">
              {row.getVisibleCells().map((cell) => (
                <TableCell key={cell.id} className="text-xs font-mono text-slate-800 whitespace-nowrap">
                  {flexRender(cell.column.columnDef.cell, cell.getContext())}
                </TableCell>
              ))}
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}
