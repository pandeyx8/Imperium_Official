"use client";

import React, { useEffect, useState } from "react";
import {
  getColumnMapping,
  saveColumnMapping,
  MappingResponse,
  DatasetColumnInfo,
} from "../lib/api";
import {
  Check,
  AlertTriangle,
  HelpCircle,
  ArrowRight,
  RefreshCw,
  FileSpreadsheet,
} from "lucide-react";

interface MappingModalProps {
  analysisId: string;
  sheetNames: string[];
  initialPrimarySheet: string;
  onConfirmSuccess: () => void;
}

export const MappingModal: React.FC<MappingModalProps> = ({
  analysisId,
  sheetNames,
  initialPrimarySheet,
  onConfirmSuccess,
}) => {
  const [selectedSheet, setSelectedSheet] = useState<string>(initialPrimarySheet);
  const [mappingData, setMappingData] = useState<MappingResponse | null>(null);
  const [columnOverrides, setColumnOverrides] = useState<Record<string, string | null>>({});
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [isSaving, setIsSaving] = useState<boolean>(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const fetchMappings = async (sheet: string) => {
    try {
      setIsLoading(true);
      setErrorMessage(null);
      const data = await getColumnMapping(analysisId, sheet);
      setMappingData(data);

      // Pre-fill initial overrides
      const initialMap: Record<string, string | null> = {};
      data.columns.forEach((col) => {
        initialMap[col.source_name] = col.canonical_field;
      });
      setColumnOverrides(initialMap);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to load column mappings.";
      setErrorMessage(msg);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchMappings(selectedSheet);
  }, [selectedSheet]);

  const handleFieldChange = (sourceName: string, canonicalField: string) => {
    setColumnOverrides((prev) => ({
      ...prev,
      [sourceName]: canonicalField === "IGNORE" ? null : canonicalField,
    }));
  };

  const handleConfirm = async () => {
    try {
      setIsSaving(true);
      setErrorMessage(null);
      await saveColumnMapping(analysisId, columnOverrides, selectedSheet);
      onConfirmSuccess();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to confirm mappings.";
      setErrorMessage(msg);
      setIsSaving(false);
    }
  };

  // Check if multiple source columns point to the same target field
  const fieldCounts: Record<string, number> = {};
  Object.values(columnOverrides).forEach((val) => {
    if (val) {
      fieldCounts[val] = (fieldCounts[val] || 0) + 1;
    }
  });

  const availableCanonicalFields = mappingData?.canonical_fields || [
    "student_id",
    "student_name",
    "department",
    "placement_status",
    "company_name",
    "package_amount",
    "eligibility_flag",
    "batch_year",
    "gender",
    "job_role",
  ];

  return (
    <div className="mx-auto max-w-5xl py-6 px-4">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-6 border-b border-slate-800 gap-4">
        <div>
          <span className="text-xs font-semibold uppercase tracking-wider text-indigo-400">
            Step 2: Canonical Column Alignment
          </span>
          <h2 className="text-2xl font-bold tracking-tight text-white mt-1">
            Review & Adjust Schema Mapping
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            The engine matched headers using semantic heuristics. Confirm or override fields before computing metrics.
          </p>
        </div>

        <button
          type="button"
          onClick={handleConfirm}
          disabled={isLoading || isSaving}
          className="inline-flex items-center justify-center space-x-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-xs font-semibold text-white shadow-sm hover:bg-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-400 disabled:opacity-50 transition"
        >
          {isSaving ? (
            <>
              <div className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-white border-t-transparent" />
              <span>Saving Schema...</span>
            </>
          ) : (
            <>
              <span>Confirm & Start Processing</span>
              <ArrowRight className="h-4 w-4" />
            </>
          )}
        </button>
      </div>

      {/* Multi-sheet selection tabs if > 1 sheet */}
      {sheetNames.length > 1 && (
        <div className="mt-4 flex items-center space-x-2 overflow-x-auto pb-2">
          <span className="text-xs font-medium text-slate-400 mr-2">Worksheet:</span>
          {sheetNames.map((sheet) => (
            <button
              key={sheet}
              type="button"
              onClick={() => setSelectedSheet(sheet)}
              className={`flex items-center space-x-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition ${
                selectedSheet === sheet
                  ? "bg-indigo-500/20 text-indigo-300 ring-1 ring-indigo-500/40"
                  : "bg-slate-900 text-slate-400 hover:bg-slate-800"
              }`}
            >
              <FileSpreadsheet className="h-3.5 w-3.5" />
              <span>{sheet}</span>
            </button>
          ))}
        </div>
      )}

      {errorMessage && (
        <div className="mt-4 flex items-center space-x-2 rounded-xl bg-rose-500/10 p-3 text-rose-300 ring-1 ring-rose-500/20 text-xs">
          <AlertTriangle className="h-4 w-4 shrink-0 text-rose-400" />
          <span>{errorMessage}</span>
        </div>
      )}

      {/* Mappings Table */}
      <div className="mt-6 rounded-2xl border border-slate-800 bg-slate-900/60 overflow-hidden shadow-xl">
        {isLoading ? (
          <div className="py-20 text-center">
            <div className="mx-auto h-8 w-8 animate-spin rounded-full border-2 border-indigo-500 border-t-transparent mb-3" />
            <p className="text-xs text-slate-400">Loading column mappings from database...</p>
          </div>
        ) : mappingData ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-800 bg-slate-950/70 text-slate-400 uppercase tracking-wider text-[11px]">
                <tr>
                  <th scope="col" className="px-4 py-3.5 font-semibold">
                    Original Header
                  </th>
                  <th scope="col" className="px-4 py-3.5 font-semibold">
                    Sample Data Values
                  </th>
                  <th scope="col" className="px-4 py-3.5 font-semibold">
                    Confidence
                  </th>
                  <th scope="col" className="px-4 py-3.5 font-semibold">
                    Target Canonical Field
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 font-mono">
                {mappingData.columns.map((col: DatasetColumnInfo) => {
                  const currentMapped = columnOverrides[col.source_name] ?? col.canonical_field;
                  const isAmbiguous = currentMapped && (fieldCounts[currentMapped] || 0) > 1;

                  return (
                    <tr
                      key={col.source_name}
                      className="hover:bg-slate-800/30 transition-colors"
                    >
                      {/* Original Header */}
                      <td className="px-4 py-3 font-semibold text-slate-200">
                        {col.source_name}
                      </td>

                      {/* Sample Values Preview */}
                      <td className="px-4 py-3">
                        <div className="flex flex-wrap gap-1 max-w-xs font-sans">
                          {col.sample_values && col.sample_values.length > 0 ? (
                            col.sample_values.slice(0, 3).map((val, idx) => (
                              <span
                                key={idx}
                                className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-slate-300 truncate max-w-[100px]"
                                title={String(val)}
                              >
                                {String(val)}
                              </span>
                            ))
                          ) : (
                            <span className="text-[10px] text-slate-500 italic">empty</span>
                          )}
                        </div>
                      </td>

                      {/* Confidence Score Badge */}
                      <td className="px-4 py-3 font-sans">
                        <span
                          className={`inline-flex items-center space-x-1 rounded-full px-2 py-0.5 text-[10px] font-medium ring-1 ring-inset ${
                            col.confidence_score >= 0.85
                              ? "bg-emerald-500/10 text-emerald-300 ring-emerald-500/20"
                              : col.confidence_score >= 0.5
                              ? "bg-amber-500/10 text-amber-300 ring-amber-500/20"
                              : "bg-slate-700/30 text-slate-400 ring-slate-700"
                          }`}
                        >
                          <span>{Math.round(col.confidence_score * 100)}%</span>
                        </span>
                      </td>

                      {/* Canonical Field Selector */}
                      <td className="px-4 py-3 font-sans">
                        <div className="flex items-center space-x-2">
                          <select
                            value={currentMapped || "IGNORE"}
                            onChange={(e) => handleFieldChange(col.source_name, e.target.value)}
                            className="rounded-lg border border-slate-700 bg-slate-800 px-2.5 py-1.5 text-xs text-white focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
                          >
                            <option value="IGNORE">-- Ignore / Do Not Map --</option>
                            {availableCanonicalFields.map((field) => (
                              <option key={field} value={field}>
                                {field}
                              </option>
                            ))}
                          </select>

                          {isAmbiguous && (
                            <span
                              title="Multiple source columns are mapped to this same canonical target."
                              className="inline-flex items-center text-amber-400"
                            >
                              <AlertTriangle className="h-4 w-4" />
                            </span>
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        ) : null}
      </div>
    </div>
  );
};
