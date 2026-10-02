"use client";

import React, { useState, useRef } from "react";
import { UploadCloud, FileSpreadsheet, Sparkles, Shield, AlertCircle, CheckCircle2, ArrowRight } from "lucide-react";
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
    if (![".xlsx", ".xls", ".csv"].includes(ext)) {
      setErrorMessage("Unsupported file format. Please upload an Excel (.xlsx, .xls) or CSV (.csv) spreadsheet.");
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

  // Preset sample generator
  const triggerCleanSample = () => {
    const csvContent =
      "Roll No,Student Name,Department,Company Name,Package,Placement Status\n" +
      "CS2001,Aarav Sharma,CSE,Google,1800000,Placed\n" +
      "CS2002,Ananya Verma,CSE,Microsoft,1600000,Placed\n" +
      "EC2001,Rohan Patel,ECE,Qualcomm,1400000,Placed\n" +
      "EC2002,Pooja Reddy,ECE,TCS,450000,Placed\n" +
      "ME2001,Vikas Singh,MECH,Tata Motors,650000,Placed\n" +
      "CS2003,Deepak Kumar,CSE,,,Not Placed\n";

    const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
    const sampleFile = new File([blob], "university_placement_sample_clean.csv", { type: "text/csv" });
    handleFileProcess(sampleFile);
  };

  const triggerMessySample = () => {
    const csvContent =
      "Scholar ID,Candidate Full Name,Branch,Organization,CTC Offered,Offer Status\n" +
      "19101,Aditi Rao,Computer Engineering,Amazon,22 LPA,Selected\n" +
      "19102,Siddharth Jain,Computer Engineering,Amazon,22 LPA,Selected\n" +
      "19103,Nisha Gupta,Electronics,Infosys,4.5 Lacs,Placed\n" +
      "19104,Rahul Nair,Mechanical,L&T,600000,Placed\n" +
      "19105,Sneha Pillai,Electronics,Wipro,3.8 LPA,Placed\n" +
      "19106,Manish Tiwari,Civil,,0,Unplaced\n";

    const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
    const sampleFile = new File([blob], "messy_realworld_format.csv", { type: "text/csv" });
    handleFileProcess(sampleFile);
  };

  return (
    <div className="mx-auto max-w-4xl py-6 px-4">
      {/* Hero Headline */}
      <div className="text-center mb-8">
        <div className="inline-flex items-center space-x-2 rounded-full bg-indigo-500/10 px-3 py-1 text-xs font-semibold text-indigo-400 ring-1 ring-inset ring-indigo-500/20 mb-4">
          <Sparkles className="h-3.5 w-3.5" />
          <span>Factual Mathematical Calculations & Audit Trail</span>
        </div>
        <h1 className="text-3xl font-extrabold tracking-tight text-white sm:text-4xl">
          Institutional Placement Intelligence
        </h1>
        <p className="mt-3 text-base text-slate-400 max-w-2xl mx-auto">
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
            : "border-slate-700 bg-slate-900/60 hover:border-slate-500 hover:bg-slate-900/90"
        }`}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".xlsx,.xls,.csv"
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

        <h3 className="mt-4 text-lg font-semibold text-white">
          {isUploading ? "Reading and Validating Workbook..." : "Drop your placement file here, or browse"}
        </h3>
        <p className="mt-1 text-xs text-slate-400">
          Supports .xlsx, .xls, and .csv files up to 50MB (Multi-sheet workbooks automatically detected)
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

      {/* 1-Click Interactive Demo Buttons */}
      <div className="mt-8 rounded-2xl border border-slate-800 bg-slate-900/40 p-5">
        <div className="flex items-center justify-between mb-3">
          <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Or test instantly with pre-built university datasets
          </span>
          <span className="text-[11px] text-slate-500">No file download required</span>
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <button
            type="button"
            onClick={triggerCleanSample}
            disabled={isUploading}
            className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-800/40 p-3.5 text-left transition hover:border-indigo-500/40 hover:bg-slate-800/80 group"
          >
            <div className="flex items-center space-x-3">
              <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-emerald-500/10 text-emerald-400 ring-1 ring-emerald-500/20">
                <FileSpreadsheet className="h-4 w-4" />
              </div>
              <div>
                <p className="text-xs font-semibold text-white group-hover:text-indigo-300">
                  Standard Batch (Clean)
                </p>
                <p className="text-[11px] text-slate-400">
                  Standard roll numbers, salaries in INR numeric, 83.3% placement rate
                </p>
              </div>
            </div>
            <ArrowRight className="h-4 w-4 text-slate-500 group-hover:text-indigo-400 group-hover:translate-x-0.5 transition" />
          </button>

          <button
            type="button"
            onClick={triggerMessySample}
            disabled={isUploading}
            className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-800/40 p-3.5 text-left transition hover:border-indigo-500/40 hover:bg-slate-800/80 group"
          >
            <div className="flex items-center space-x-3">
              <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-500/10 text-indigo-400 ring-1 ring-indigo-500/20">
                <FileSpreadsheet className="h-4 w-4" />
              </div>
              <div>
                <p className="text-xs font-semibold text-white group-hover:text-indigo-300">
                  Real-World Messy Format
                </p>
                <p className="text-[11px] text-slate-400">
                  Varied column headers, "22 LPA", "4.5 Lacs", mixed status tokens
                </p>
              </div>
            </div>
            <ArrowRight className="h-4 w-4 text-slate-500 group-hover:text-indigo-400 group-hover:translate-x-0.5 transition" />
          </button>
        </div>
      </div>

      {/* Privacy & Determinism Guarantee Card */}
      <div className="mt-8 flex items-start space-x-3 rounded-2xl border border-slate-800/80 bg-slate-900/30 p-4">
        <Shield className="h-5 w-5 shrink-0 text-cyan-400 mt-0.5" />
        <div className="text-xs text-slate-400">
          <p className="font-semibold text-slate-200">Strict Data Privacy & Computational Integrity</p>
          <p className="mt-0.5">
            Student names and personal identifiers are never shared with external AI APIs or stored in application log files.
            All statistics, averages, and placement percentages are computed purely by deterministic mathematical routines.
          </p>
        </div>
      </div>
    </div>
  );
};
