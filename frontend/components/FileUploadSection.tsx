"use client";

import React, { useState, useRef } from "react";
import { UploadCloud, Sparkles, Shield, AlertCircle } from "lucide-react";
import { uploadSpreadsheet, UploadResponse } from "../lib/api";

interface FileUploadSectionProps {
  onUploadSuccess: (uploadData: UploadResponse) => void;
}

export const FileUploadSection: React.FC<FileUploadSectionProps> = ({ onUploadSuccess }) => {
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileProcess = async (file: File) => {
    setErrorMessage(null);

    // Validate size (< 50MB)
    if (file.size > 50 * 1024 * 1024) {
      setErrorMessage("File exceeds the maximum allowable limit of 50MB.");
      return;
    }

    // Validate extension
    const ext = file.name.substring(file.name.lastIndexOf(".")).toLowerCase();
    if (![".xlsx", ".csv"].includes(ext)) {
      setErrorMessage("Unsupported file format. Please upload an Excel (.xlsx) or CSV (.csv) spreadsheet.");
      return;
    }

    try {
      setIsUploading(true);
      const res = await uploadSpreadsheet(file);
      onUploadSuccess(res);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to upload file.";
      setErrorMessage(msg);
    } finally {
      setIsUploading(false);
    }
  };

  const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileProcess(e.dataTransfer.files[0]);
    }
  };

  const handleDragOver = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(false);
  };

  return (
    <div className="mx-auto max-w-4xl py-6 px-4">
      {/* Hero Headline */}
      <div className="text-center mb-8">
        <div className="inline-flex items-center space-x-2 rounded-full bg-indigo-500/10 px-3 py-1 text-xs font-semibold text-indigo-400 ring-1 ring-inset ring-indigo-500/20 mb-4">
          <Sparkles className="h-3.5 w-3.5" />
          <span>Factual Mathematical Calculations & Audit Trail</span>
        </div>
        <h1 className="text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white sm:text-4xl">
          Institutional Placement Intelligence
        </h1>
        <p className="mt-3 max-w-2xl mx-auto text-base text-slate-600 dark:text-slate-400">
          Upload any university placement spreadsheet. The engine automatically reconciles inconsistent headers,
          normalizes compensation packages to INR, detects duplicates, and produces deterministic TPO audit metrics.
        </p>
      </div>

      {/* Upload Drop Zone */}
      <div
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onClick={() => fileInputRef.current?.click()}
        className={`relative cursor-pointer rounded-2xl border-2 border-dashed p-10 text-center transition-all ${
          isDragging
            ? "border-indigo-400 bg-indigo-500/10 shadow-xl shadow-indigo-500/10"
            : "border-slate-300 bg-slate-50 hover:border-slate-400 hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-900/60 dark:hover:border-slate-500 dark:hover:bg-slate-900/90"
        }`}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".xlsx,.csv"
          className="hidden"
          onChange={(e) => {
            if (e.target.files && e.target.files[0]) {
              handleFileProcess(e.target.files[0]);
            }
          }}
        />

        <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-indigo-600/20 ring-1 ring-indigo-500/30">
          <UploadCloud className="h-8 w-8 text-indigo-400" />
        </div>

        <h3 className="mt-4 text-lg font-semibold text-slate-900 dark:text-white">
          {isUploading ? "Reading and Validating Workbook..." : "Drop your placement file here, or browse"}
        </h3>
        <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">
          Supports .xlsx and .csv files up to 50MB (Multi-sheet workbooks automatically detected)
        </p>

        {isUploading && (
          <div className="mt-4 flex items-center justify-center space-x-2 text-indigo-400">
            <div className="h-4 w-4 animate-spin rounded-full border-2 border-indigo-400 border-t-transparent" />
            <span className="text-xs font-medium">Scanning sheets and computing header hashes...</span>
          </div>
        )}
      </div>

      {/* Error Banner */}
      {errorMessage && (
        <div className="mt-4 flex items-center space-x-2 rounded-xl bg-rose-500/10 p-3 text-rose-300 ring-1 ring-rose-500/20">
          <AlertCircle className="h-5 w-5 shrink-0 text-rose-400" />
          <span className="text-xs font-medium">{errorMessage}</span>
        </div>
      )}

      {/* Privacy & Determinism Guarantee Card */}
      <div className="mt-8 flex items-start space-x-3 rounded-2xl border border-slate-200 bg-slate-50 p-4 dark:border-slate-800/80 dark:bg-slate-900/30">
        <Shield className="h-5 w-5 shrink-0 text-cyan-400 mt-0.5" />
        <div className="text-xs text-slate-600 dark:text-slate-400">
          <p className="font-semibold text-slate-800 dark:text-slate-200">Strict Data Privacy & Computational Integrity</p>
          <p className="mt-0.5">
            Student names and personal identifiers are never shared with external AI APIs or stored in application log files.
            All statistics, averages, and placement percentages are computed purely by deterministic mathematical routines.
          </p>
        </div>
      </div>
    </div>
  );
};
