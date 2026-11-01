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
  Layers,
  Sparkles,
  BookmarkCheck,
  Info,
} from "lucide-react";

interface MappingModalProps {
  analysisId: string;
  sheetNames: string[];
  initialPrimarySheet: string;
  onConfirmSuccess: () => void;
}

const CANONICAL_ALIASES: Record<string, string> = {
  package_amount: "package_value",
  package: "package_value",
  ctc: "package_value",
  salary: "package_value",
  student_id: "student_identifier",
  roll_no: "student_identifier",
  batch_year: "placement_period",
  year: "placement_period",
  passing_year: "placement_period",
  course: "programme",
  degree: "programme",
};

const DEFAULT_CANONICAL_OPTIONS: Record<string, string> = {
  student_identifier: "Student Identifier / Roll No",
  student_name: "Student Name",
  department: "Department / Branch",
  programme: "Programme / Course / Degree",
  placement_status: "Placement Status",
  company_name: "Company / Recruiter",
  package_value: "Package / CTC",
  placement_period: "Placement Year / Period",
  gender: "Gender",
};

const TYPE_BADGES: Record<string, { label: string; color: string }> = {
  currency_lpa: { label: "CTC (LPA)", color: "bg-emerald-500/10 text-emerald-300 ring-emerald-500/20" },
  currency_inr: { label: "CTC (INR)", color: "bg-teal-500/10 text-teal-300 ring-teal-500/20" },
  numeric: { label: "Numeric", color: "bg-cyan-500/10 text-cyan-300 ring-cyan-500/20" },
  identifier: { label: "Student ID / Code", color: "bg-purple-500/10 text-purple-300 ring-purple-500/20" },
  status_boolean: { label: "Outcome / Status", color: "bg-blue-500/10 text-blue-300 ring-blue-500/20" },
  gender: { label: "Gender", color: "bg-pink-500/10 text-pink-300 ring-pink-500/20" },
  year: { label: "Academic Year", color: "bg-amber-500/10 text-amber-300 ring-amber-500/20" },
  string: { label: "Text", color: "bg-slate-700/30 text-slate-400 ring-slate-700" },
};

const SHEET_CLASSIFICATIONS: Record<string, { label: string; color: string; desc: string }> = {
  STUDENT_PLACEMENTS: {
    label: "Student Placement Records",
    color: "bg-emerald-500/10 text-emerald-400 ring-emerald-500/20",
    desc: "Primary individual student-level placement dataset.",
  },
  INTERNSHIPS: {
    label: "Internship Records",
    color: "bg-cyan-500/10 text-cyan-400 ring-cyan-500/20",
    desc: "Summer internship & stipend data (distinguished from full-time CTC).",
  },
  COMPANY_SUMMARY: {
    label: "Recruiter Summary",
    color: "bg-amber-500/10 text-amber-400 ring-amber-500/20",
    desc: "Aggregate recruiter statistics table (not individual students).",
  },
  DEPARTMENT_SUMMARY: {
    label: "Department Summary",
    color: "bg-violet-500/10 text-violet-400 ring-violet-500/20",
    desc: "Aggregate department summary table.",
  },
  DASHBOARD_STATS: {
    label: "Overview Dashboard",
    color: "bg-blue-500/10 text-blue-400 ring-blue-500/20",
    desc: "Summary KPI matrix.",
  },
  UNKNOWN: {
    label: "Unclassified Sheet",
    color: "bg-slate-500/10 text-slate-400 ring-slate-500/20",
    desc: "Format requires manual verification.",
  },
};

export const MappingModal: React.FC<MappingModalProps> = ({
  analysisId,
  sheetNames,
  initialPrimarySheet,
  onConfirmSuccess,
}) => {
  const selectedSheet = initialPrimarySheet;
  const [mappingData, setMappingData] = useState<MappingResponse | null>(null);
  const [columnOverrides, setColumnOverrides] = useState<Record<string, string | null>>({});
  const [saveAsProfile, setSaveAsProfile] = useState<boolean>(false);
  const [institutionName, setInstitutionName] = useState<string>("");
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
        const canonical = col.canonical_field
          ? CANONICAL_ALIASES[col.canonical_field] || col.canonical_field
          : null;
        initialMap[col.reconstructed_name || col.source_name] = canonical;
        initialMap[col.source_name] = canonical;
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

  const handleFieldChange = (col: DatasetColumnInfo, canonicalField: string) => {
    const resolved =
      !canonicalField || canonicalField === "IGNORE"
        ? null
        : CANONICAL_ALIASES[canonicalField] || canonicalField;

    setColumnOverrides((prev) => {
      const updated = { ...prev };
      updated[col.source_name] = resolved;
      if (col.reconstructed_name) {
        updated[col.reconstructed_name] = resolved;
      }
      return updated;
    });
  };

  const getCurrentMappedField = (col: DatasetColumnInfo): string | null => {
    if (col.reconstructed_name && col.reconstructed_name in columnOverrides) {
      return columnOverrides[col.reconstructed_name];
    }
    if (col.source_name in columnOverrides) {
      return columnOverrides[col.source_name];
    }
    return col.canonical_field ? (CANONICAL_ALIASES[col.canonical_field] || col.canonical_field) : null;
  };

  const handleConfirm = async () => {
    try {
      setIsSaving(true);
      setErrorMessage(null);

      // Build payload ensuring each column uses its current mapped value
      const finalMappings: Record<string, string | null> = {};
      if (mappingData) {
        mappingData.columns.forEach((col) => {
          const mapped = getCurrentMappedField(col);
          finalMappings[col.source_name] = mapped;
          if (col.reconstructed_name) {
            finalMappings[col.reconstructed_name] = mapped;
          }
        });
      }

      await saveColumnMapping(
        analysisId,
        finalMappings,
        selectedSheet,
        institutionName.trim() || undefined,
        saveAsProfile,
        saveAsProfile ? `${institutionName.trim() || "Default"} Profile` : undefined
      );
      onConfirmSuccess();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to confirm mappings.";
      setErrorMessage(msg);
      setIsSaving(false);
    }
  };

  // Check if multiple source columns point to the same target field
  const fieldCounts: Record<string, number> = {};
  if (mappingData) {
    mappingData.columns.forEach((col) => {
      const mapped = getCurrentMappedField(col);
      if (mapped) {
        fieldCounts[mapped] = (fieldCounts[mapped] || 0) + 1;
      }
    });
  }

  const canonicalOptions: Record<string, string> =
    mappingData?.canonical_options && Object.keys(mappingData.canonical_options).length > 0
      ? mappingData.canonical_options
      : DEFAULT_CANONICAL_OPTIONS;

  const currentClassification =
    mappingData?.sheet_classification && SHEET_CLASSIFICATIONS[mappingData.sheet_classification]
      ? SHEET_CLASSIFICATIONS[mappingData.sheet_classification]
      : null;

  return (
    <div className="mx-auto max-w-6xl py-6 px-4">
      {/* Header */}
      <div className="flex flex-col justify-between gap-4 border-b border-slate-200 pb-6 sm:flex-row sm:items-center dark:border-slate-800">
        <div>
          <div className="flex items-center space-x-2">
            <span className="text-xs font-semibold uppercase tracking-wider text-indigo-400">
              Step 2: Context-Aware Schema Alignment
            </span>
            {currentClassification && (
              <span
                className={`inline-flex items-center space-x-1 rounded-full px-2.5 py-0.5 text-[10px] font-medium ring-1 ring-inset ${currentClassification.color}`}
                title={currentClassification.desc}
              >
                <Layers className="h-3 w-3" />
                <span>{currentClassification.label}</span>
              </span>
            )}
          </div>
          <h2 className="mt-1 text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Review Column Mappings & Profiling
          </h2>
          <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">
            Reconstructed parent-child headers and data-value profiling have pre-aligned candidate fields. Confirm or override fields before deterministic analytics are calculated.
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

      {/* Institutional Profile Match Banner */}
      {mappingData?.institution_profile_applied && (
        <div className="mt-4 flex items-center space-x-2 rounded-xl bg-indigo-500/10 p-3 text-indigo-300 ring-1 ring-indigo-500/20 text-xs">
          <BookmarkCheck className="h-4 w-4 shrink-0 text-indigo-400" />
          <span>
            Applied previously approved institutional profile:{" "}
            <strong>{mappingData.institution_profile_applied}</strong>.
          </span>
        </div>
      )}

      <div className="mt-4 flex items-center space-x-2 rounded-xl bg-slate-50 p-3 text-xs text-slate-600 ring-1 ring-slate-200 dark:bg-slate-900/50 dark:text-slate-400 dark:ring-slate-800">
        <FileSpreadsheet className="h-4 w-4 shrink-0 text-indigo-400" />
        <span>
          Mapping the primary worksheet: <strong className="text-slate-800 dark:text-slate-200">{selectedSheet}</strong>.
          Other worksheets are detected and excluded from the student-level calculation to prevent double-counting summary tables.
        </span>
      </div>

      {errorMessage && (
        <div className="mt-4 flex items-center space-x-2 rounded-xl bg-rose-500/10 p-3 text-rose-300 ring-1 ring-rose-500/20 text-xs">
          <AlertTriangle className="h-4 w-4 shrink-0 text-rose-400" />
          <span>{errorMessage}</span>
        </div>
      )}

      {/* Mappings Table */}
      <div className="mt-6 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xl dark:border-slate-800 dark:bg-slate-900/60">
        {isLoading ? (
          <div className="py-20 text-center">
            <div className="mx-auto h-8 w-8 animate-spin rounded-full border-2 border-indigo-500 border-t-transparent mb-3" />
            <p className="text-xs text-slate-600 dark:text-slate-400">Loading column mappings from database...</p>
          </div>
        ) : mappingData ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 bg-slate-50 text-slate-600 uppercase tracking-wider text-[11px] dark:border-slate-800 dark:bg-slate-950/70 dark:text-slate-400">
                <tr>
                  <th scope="col" className="px-4 py-3.5 font-semibold w-1/4">
                    Header & Reconstructed Hierarchy
                  </th>
                  <th scope="col" className="px-4 py-3.5 font-semibold w-2/5">
                    Data Profiling & Sample Values
                  </th>
                  <th scope="col" className="px-4 py-3.5 font-semibold w-1/6">
                    Confidence & Signals
                  </th>
                  <th scope="col" className="px-4 py-3.5 font-semibold w-1/4">
                    Target Canonical Field
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 font-sans dark:divide-slate-800/60">
                {mappingData.columns.map((col: DatasetColumnInfo) => {
                  const key = col.reconstructed_name || col.source_name;
                  const currentMapped = getCurrentMappedField(col);
                  const isAmbiguous = Boolean(currentMapped && (fieldCounts[currentMapped] || 0) > 1);

                  const inferredType = col.inferred_type || col.profiling_info?.inferred_type;
                  const typeBadge = inferredType && TYPE_BADGES[inferredType] ? TYPE_BADGES[inferredType] : null;
                  const isReconstructed = col.reconstructed_name && col.reconstructed_name !== col.source_name;
                  const evidenceList = col.match_evidence?.profile_evidence || [];

                  return (
                    <tr
                      key={key}
                      className="transition-colors hover:bg-slate-50 dark:hover:bg-slate-800/30"
                    >
                      {/* Header & Hierarchy */}
                      <td className="px-4 py-3">
                        <div className="flex flex-col space-y-1">
                          <span className="text-sm font-semibold text-slate-800 dark:text-slate-200">
                            {col.reconstructed_name || col.source_name}
                          </span>
                          {isReconstructed && (
                            <span className="text-[10px] text-slate-400 font-mono">
                              Raw: {col.source_name}
                            </span>
                          )}
                          {typeBadge && (
                            <div className="pt-0.5">
                              <span
                                className={`inline-flex items-center rounded px-1.5 py-0.5 text-[10px] font-medium ring-1 ring-inset ${typeBadge.color}`}
                              >
                                {typeBadge.label}
                              </span>
                            </div>
                          )}
                        </div>
                      </td>

                      {/* Data Profiling & Sample Values */}
                      <td className="px-4 py-3">
                        <div className="flex flex-col space-y-2">
                          {/* Sample Values Chips */}
                          <div className="flex flex-wrap gap-1">
                            {col.sample_values && col.sample_values.length > 0 ? (
                              col.sample_values.slice(0, 4).map((val, idx) => (
                                <span
                                  key={idx}
                                  className="max-w-[140px] truncate rounded border border-slate-200 bg-slate-100 px-2 py-0.5 font-mono text-[11px] text-slate-700 dark:border-slate-700/50 dark:bg-slate-800 dark:text-slate-300"
                                  title={String(val)}
                                >
                                  {String(val)}
                                </span>
                              ))
                            ) : (
                              <span className="text-[11px] text-slate-500 italic">No sample values</span>
                            )}
                          </div>

                          {/* Profile Evidence Text */}
                          {evidenceList.length > 0 && (
                            <div className="text-[10px] text-slate-400 leading-tight">
                              {evidenceList.slice(0, 2).map((ev, i) => (
                                <div key={i} className="flex items-center space-x-1">
                                  <Sparkles className="h-2.5 w-2.5 text-indigo-400 shrink-0" />
                                  <span>{ev}</span>
                                </div>
                              ))}
                            </div>
                          )}

                          {/* Warnings */}
                          {col.warnings && col.warnings.length > 0 && (
                            <div className="text-[10px] text-amber-300 bg-amber-500/10 px-2 py-1 rounded border border-amber-500/20">
                              {col.warnings[0]}
                            </div>
                          )}
                        </div>
                      </td>

                      {/* Confidence Score & Signals */}
                      <td className="px-4 py-3">
                        <div className="flex flex-col space-y-1.5">
                          <span
                            className={`inline-flex items-center space-x-1 rounded-full px-2 py-0.5 text-[10px] font-semibold ring-1 ring-inset w-fit ${
                              col.confidence_score >= 0.85
                                ? "bg-emerald-500/10 text-emerald-300 ring-emerald-500/20"
                                : col.confidence_score >= 0.5
                                ? "bg-amber-500/10 text-amber-300 ring-amber-500/20"
                                : "bg-slate-700/30 text-slate-400 ring-slate-700"
                            }`}
                          >
                            <span>{Math.round(col.confidence_score * 100)}% match</span>
                          </span>

                          {col.match_evidence?.source === "college_profile" && (
                            <span className="text-[10px] text-indigo-400 font-medium">
                              Approved profile match
                            </span>
                          )}

                          {/* Competing candidates quick-switch */}
                          {col.competing_candidates && col.competing_candidates.length > 0 && (
                            <div className="text-[10px] text-slate-400 pt-1">
                              <span>Also matches:</span>
                              <div className="flex flex-wrap gap-1 mt-0.5">
                                {col.competing_candidates.map((cand, idx) => (
                                  <button
                                    key={idx}
                                    type="button"
                                    onClick={() => handleFieldChange(col, cand.canonical_field)}
                                    className="rounded border border-indigo-200 bg-indigo-50 px-1.5 py-0.5 text-[9px] text-indigo-700 hover:bg-indigo-100 dark:border-indigo-800/50 dark:bg-indigo-950/60 dark:text-indigo-300 dark:hover:bg-indigo-900"
                                    title={`Click to set to ${cand.canonical_field} (${Math.round(cand.score * 100)}%)`}
                                  >
                                    {canonicalOptions[cand.canonical_field] || cand.canonical_field}
                                  </button>
                                ))}
                              </div>
                            </div>
                          )}
                        </div>
                      </td>

                      {/* Canonical Field Selector */}
                      <td className="px-4 py-3">
                        <div className="flex items-center space-x-2">
                          <select
                            value={currentMapped || "IGNORE"}
                            onChange={(e) => handleFieldChange(col, e.target.value)}
                            className={`w-full rounded-lg border px-2.5 py-1.5 text-xs text-slate-900 focus:outline-none focus:ring-1 dark:text-white ${
                              isAmbiguous
                                ? "border-amber-300 bg-amber-50 text-amber-900 focus:border-amber-400 focus:ring-amber-400 dark:border-amber-500/60 dark:bg-amber-950/30 dark:text-amber-200"
                                : "border-slate-300 bg-white focus:border-indigo-500 focus:ring-indigo-500 dark:border-slate-700 dark:bg-slate-800"
                            }`}
                          >
                            <option value="IGNORE">-- Ignore / Do Not Map --</option>
                            {Object.entries(canonicalOptions).map(([k, label]) => (
                              <option key={k} value={k}>
                                {label}
                              </option>
                            ))}
                          </select>

                          {isAmbiguous && (
                            <span
                              title="Multiple columns mapped to this canonical field! Check for double counting."
                              className="inline-flex items-center text-amber-400 shrink-0"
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

      {/* College Profile Persistence Footer */}
      <div className="mt-4 flex flex-col justify-between gap-3 rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs sm:flex-row sm:items-center dark:border-slate-800/80 dark:bg-slate-900/40">
        <label className="flex items-center space-x-2 cursor-pointer select-none">
          <input
            type="checkbox"
            checked={saveAsProfile}
            onChange={(e) => setSaveAsProfile(e.target.checked)}
            className="rounded border-slate-700 bg-slate-800 text-indigo-600 focus:ring-indigo-500 h-4 w-4"
          />
          <span className="font-medium text-slate-700 dark:text-slate-300">
            Save this mapping layout as an approved institutional profile
          </span>
        </label>

        {saveAsProfile && (
          <div className="flex items-center space-x-2">
            <span className="text-slate-600 dark:text-slate-400">Institution:</span>
            <input
              type="text"
              placeholder="e.g. National Institute of Tech"
              value={institutionName}
              onChange={(e) => setInstitutionName(e.target.value)}
              className="w-56 rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs text-slate-900 placeholder-slate-500 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500 dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            />
          </div>
        )}
      </div>
    </div>
  );
};
