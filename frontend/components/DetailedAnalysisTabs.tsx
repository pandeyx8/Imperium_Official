"use client";

import React, { useState, useEffect } from "react";
import {
  AnalysisResultsResponse,
  DepartmentMetric,
  RecruiterMetric,
  ValidationResponse,
  getValidationIssues,
} from "../lib/api";
import {
  GraduationCap,
  Building2,
  TrendingUp,
  AlertTriangle,
  CheckCircle,
  FileCheck,
  Search,
  Filter,
} from "lucide-react";

interface DetailedAnalysisTabsProps {
  analysisId: string;
  results: AnalysisResultsResponse;
}

const formatINR = (val?: number | null) => {
  if (val === null || val === undefined) return "N/A";
  if (val >= 100000) {
    const lpa = (val / 100000).toFixed(2);
    return `₹${lpa} LPA`;
  }
  return `₹${val.toLocaleString("en-IN")}`;
};

export const DetailedAnalysisTabs: React.FC<DetailedAnalysisTabsProps> = ({
  analysisId,
  results,
}) => {
  const [activeTab, setActiveTab] = useState<"departments" | "recruiters" | "trends" | "quality">(
    "departments"
  );
  const [validationData, setValidationData] = useState<ValidationResponse | null>(null);
  const [recruiterSearch, setRecruiterSearch] = useState("");

  useEffect(() => {
    getValidationIssues(analysisId)
      .then((data) => setValidationData(data))
      .catch(() => {});
  }, [analysisId]);

  const filteredRecruiters = results.recruiters.filter((r) =>
    r.company_name.toLowerCase().includes(recruiterSearch.toLowerCase())
  );

  return (
    <div className="mx-auto max-w-7xl px-4 pb-16">
      {/* Tab Navigation */}
      <div className="flex gap-4 overflow-x-auto border-b border-slate-200 pb-px dark:border-slate-800">
        <button
          type="button"
          onClick={() => setActiveTab("departments")}
          className={`flex items-center space-x-2 py-3 px-1 text-xs sm:text-sm font-semibold border-b-2 transition ${
            activeTab === "departments"
              ? "border-indigo-500 text-indigo-400"
              : "border-transparent text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200"
          }`}
        >
          <GraduationCap className="h-4 w-4" />
          <span>Department Breakdown ({results.departments.length})</span>
        </button>

        <button
          type="button"
          onClick={() => setActiveTab("recruiters")}
          className={`flex items-center space-x-2 py-3 px-1 text-xs sm:text-sm font-semibold border-b-2 transition ${
            activeTab === "recruiters"
              ? "border-indigo-500 text-indigo-400"
              : "border-transparent text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200"
          }`}
        >
          <Building2 className="h-4 w-4" />
          <span>Recruiter Leaderboard ({results.recruiters.length})</span>
        </button>

        <button
          type="button"
          onClick={() => setActiveTab("trends")}
          className={`flex items-center space-x-2 py-3 px-1 text-xs sm:text-sm font-semibold border-b-2 transition ${
            activeTab === "trends"
              ? "border-indigo-500 text-indigo-400"
              : "border-transparent text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200"
          }`}
        >
          <TrendingUp className="h-4 w-4" />
          <span>Multi-Period Trends</span>
        </button>

        <button
          type="button"
          onClick={() => setActiveTab("quality")}
          className={`flex items-center space-x-2 py-3 px-1 text-xs sm:text-sm font-semibold border-b-2 transition ${
            activeTab === "quality"
              ? "border-indigo-500 text-indigo-400"
              : "border-transparent text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200"
          }`}
        >
          <FileCheck className="h-4 w-4" />
          <span>Data Quality & Audit ({results.anomalies.length} Anomaly Alerts)</span>
        </button>
      </div>

      {/* Tab 1: Departments */}
      {activeTab === "departments" && (
        <div className="mt-6 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xl dark:border-slate-800 dark:bg-slate-900/60">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 bg-slate-50 text-slate-600 uppercase tracking-wider text-[11px] dark:border-slate-800 dark:bg-slate-950/70 dark:text-slate-400">
                <tr>
                  <th scope="col" className="px-4 py-3.5 font-semibold">Department</th>
                  <th scope="col" className="px-4 py-3.5 font-semibold">Total Students</th>
                  <th scope="col" className="px-4 py-3.5 font-semibold">Placed</th>
                  <th scope="col" className="px-4 py-3.5 font-semibold">Unplaced</th>
                  <th scope="col" className="px-4 py-3.5 font-semibold">Placement %</th>
                  <th scope="col" className="px-4 py-3.5 font-semibold">Avg CTC</th>
                  <th scope="col" className="px-4 py-3.5 font-semibold">Highest CTC</th>
                  <th scope="col" className="px-4 py-3.5 font-semibold">Top Hiring Partners</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 font-mono">
                {results.departments.map((dept: DepartmentMetric) => (
                  <tr key={dept.department} className="hover:bg-slate-800/30 transition-colors">
                    <td className="px-4 py-3 font-sans font-semibold text-slate-900 dark:text-white">{dept.department}</td>
                    <td className="px-4 py-3 text-slate-700 dark:text-slate-300">{dept.total_students}</td>
                    <td className="px-4 py-3 text-emerald-400 font-semibold">{dept.placed_students}</td>
                    <td className="px-4 py-3 text-slate-400">{dept.unplaced_students}</td>
                    <td className="px-4 py-3 text-indigo-300 font-bold">{dept.placement_percentage}%</td>
                    <td className="px-4 py-3 text-slate-800 dark:text-slate-200">{formatINR(dept.average_package)}</td>
                    <td className="px-4 py-3 text-purple-300">{formatINR(dept.highest_package)}</td>
                    <td className="px-4 py-3 font-sans">
                      <div className="flex flex-wrap gap-1">
                        {dept.top_recruiters && dept.top_recruiters.length > 0 ? (
                          dept.top_recruiters.map((r, i) => (
                            <span
                              key={i}
                              className="rounded bg-indigo-950/60 px-2 py-0.5 text-[10px] text-indigo-300 ring-1 ring-inset ring-indigo-500/20"
                            >
                              {r.company_name} ({r.hires_count})
                            </span>
                          ))
                        ) : (
                          <span className="text-[10px] text-slate-500 italic">None recorded</span>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab 2: Recruiters */}
      {activeTab === "recruiters" && (
        <div className="mt-6 space-y-4">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="relative w-full sm:w-72">
              <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
              <input
                type="text"
                placeholder="Search recruiter name..."
                value={recruiterSearch}
                onChange={(e) => setRecruiterSearch(e.target.value)}
                className="w-full rounded-xl border border-slate-300 bg-white py-1.5 pl-9 pr-4 text-xs text-slate-900 placeholder-slate-500 focus:border-indigo-500 focus:outline-none dark:border-slate-700 dark:bg-slate-900/80 dark:text-white"
              />
            </div>
            <span className="text-xs text-slate-600 dark:text-slate-400">
              Showing {filteredRecruiters.length} recruiting organizations
            </span>
          </div>

          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xl dark:border-slate-800 dark:bg-slate-900/60">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-200 bg-slate-50 text-slate-600 uppercase tracking-wider text-[11px] dark:border-slate-800 dark:bg-slate-950/70 dark:text-slate-400">
                  <tr>
                    <th scope="col" className="px-4 py-3.5 font-semibold">Company Name</th>
                    <th scope="col" className="px-4 py-3.5 font-semibold">Offers Made</th>
                    <th scope="col" className="px-4 py-3.5 font-semibold">Batch Share (%)</th>
                    <th scope="col" className="px-4 py-3.5 font-semibold">Average CTC</th>
                    <th scope="col" className="px-4 py-3.5 font-semibold">Highest CTC</th>
                    <th scope="col" className="px-4 py-3.5 font-semibold">Departments Hired</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60 font-mono">
                  {filteredRecruiters.map((rec: RecruiterMetric) => (
                    <tr key={rec.company_name} className="transition-colors hover:bg-slate-50 dark:hover:bg-slate-800/30">
                      <td className="px-4 py-3 font-sans font-semibold text-slate-900 dark:text-white">{rec.company_name}</td>
                      <td className="px-4 py-3 text-emerald-400 font-semibold">{rec.hires_count}</td>
                      <td className="px-4 py-3 text-indigo-300">{rec.placement_contribution_pct}%</td>
                      <td className="px-4 py-3 text-slate-800 dark:text-slate-200">{formatINR(rec.average_package)}</td>
                      <td className="px-4 py-3 text-purple-300">{formatINR(rec.highest_package)}</td>
                      <td className="px-4 py-3 font-sans">
                        <div className="flex flex-wrap gap-1">
                          {rec.departments_hired_from.map((d, idx) => (
                            <span
                              key={idx}
                              className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] text-slate-700 dark:bg-slate-800 dark:text-slate-300"
                            >
                              {d}
                            </span>
                          ))}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* Tab 3: Trends */}
      {activeTab === "trends" && (
        <div className="mt-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-xl dark:border-slate-800 dark:bg-slate-900/60">
          {results.trend_analysis &&
          results.trend_analysis.is_available &&
          results.trend_analysis.periods.length > 1 ? (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-200 bg-slate-50 text-slate-600 uppercase tracking-wider text-[11px] dark:border-slate-800 dark:bg-slate-950/70 dark:text-slate-400">
                  <tr>
                    <th scope="col" className="px-4 py-3 font-semibold">Period / Batch</th>
                    <th scope="col" className="px-4 py-3 font-semibold">Total Students</th>
                    <th scope="col" className="px-4 py-3 font-semibold">Placed Count</th>
                    <th scope="col" className="px-4 py-3 font-semibold">Placement Rate</th>
                    <th scope="col" className="px-4 py-3 font-semibold">Average CTC</th>
                    <th scope="col" className="px-4 py-3 font-semibold">Highest CTC</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60 font-mono">
                  {results.trend_analysis.periods.map((p) => (
                    <tr key={p.period} className="hover:bg-slate-50 dark:hover:bg-slate-800/30">
                      <td className="px-4 py-3 font-semibold text-slate-900 dark:text-white">{p.period}</td>
                      <td className="px-4 py-3 text-slate-700 dark:text-slate-300">{p.total_students}</td>
                      <td className="px-4 py-3 text-emerald-400 font-semibold">{p.placed_students}</td>
                      <td className="px-4 py-3 text-indigo-300">{p.placement_percentage}%</td>
                      <td className="px-4 py-3 text-slate-800 dark:text-slate-200">{formatINR(p.average_package)}</td>
                      <td className="px-4 py-3 text-purple-300">{formatINR(p.highest_package)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="py-12 text-center max-w-md mx-auto">
              <TrendingUp className="h-10 w-10 text-slate-600 mx-auto mb-3" />
              <h4 className="text-base font-semibold text-slate-900 dark:text-slate-200">
                Single Batch Dataset Detected
              </h4>
              <p className="mt-1 text-xs text-slate-400">
                {results.trend_analysis?.reason ||
                  "The uploaded spreadsheet contains records from a single academic batch. Deterministic calculations do not fabricate multi-period trends without factual multi-year batch identifiers."}
              </p>
            </div>
          )}
        </div>
      )}

      {/* Tab 4: Quality & Audit */}
      {activeTab === "quality" && (
        <div className="mt-6 space-y-6">
          {/* Missing Data Field Coverage Bars */}
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-lg dark:border-slate-800 dark:bg-slate-900/60">
            <h3 className="mb-3 text-sm font-semibold text-slate-900 dark:text-white">Field Data Completeness & Coverage</h3>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {results.missing_data_summary.map((f) => (
                <div key={f.field} className="rounded-xl border border-slate-200 bg-slate-50 p-3.5 dark:border-slate-800 dark:bg-slate-950/60">
                  <div className="flex items-center justify-between text-xs font-semibold">
                    <span className="text-slate-800 dark:text-slate-200">{f.field}</span>
                    <span
                      className={`font-mono ${
                        f.coverage_percentage >= 90
                          ? "text-emerald-400"
                          : f.coverage_percentage >= 60
                          ? "text-amber-400"
                          : "text-rose-400"
                      }`}
                    >
                      {f.coverage_percentage}%
                    </span>
                  </div>
                  <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
                    <div
                      className={`h-full rounded-full ${
                        f.coverage_percentage >= 90
                          ? "bg-emerald-500"
                          : f.coverage_percentage >= 60
                          ? "bg-amber-500"
                          : "bg-rose-500"
                      }`}
                      style={{ width: `${f.coverage_percentage}%` }}
                    />
                  </div>
                  <p className="mt-1.5 text-[10px] text-slate-500">
                    {f.present_count} present / {f.missing_count} blank
                  </p>
                </div>
              ))}
            </div>
          </div>

          {/* Validation and cleaning warnings */}
          {validationData && (
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-lg dark:border-slate-800 dark:bg-slate-900/60">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-sm font-semibold text-slate-900 dark:text-white">Validation & Cleaning Warnings</h3>
                <span className="text-[11px] text-slate-600 dark:text-slate-400">
                  {validationData.error_count} errors · {validationData.warning_count} warnings ·{" "}
                  {validationData.info_count} notices
                </span>
              </div>
              {validationData.issues.length === 0 ? (
                <div className="flex items-center space-x-2 text-emerald-400 py-2 text-xs font-medium">
                  <CheckCircle className="h-4 w-4" />
                  <span>No validation issues were identified.</span>
                </div>
              ) : (
                <div className="space-y-2">
                  {validationData.issues.map((issue, index) => (
                    <div
                      key={`${issue.type}-${issue.field || "dataset"}-${index}`}
                      className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs dark:border-slate-800 dark:bg-slate-950/50"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span
                          className={`font-semibold uppercase text-[10px] tracking-wider ${
                            issue.severity === "ERROR"
                              ? "text-rose-300"
                              : issue.severity === "WARNING"
                              ? "text-amber-300"
                              : "text-cyan-300"
                          }`}
                        >
                          {issue.severity}
                        </span>
                        <span className="text-[10px] text-slate-500">
                          {issue.affected_records} affected record{issue.affected_records === 1 ? "" : "s"}
                        </span>
                      </div>
                      <p className="mt-1 text-slate-700 dark:text-slate-300">{issue.message}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Anomaly Alerts List */}
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-lg dark:border-slate-800 dark:bg-slate-900/60">
            <div className="mb-4 flex items-center justify-between">
              <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
                Detected Data Inconsistencies & Anomalies
              </h3>
              <span className="font-mono text-xs text-slate-600 dark:text-slate-400">
                {results.anomalies.length} items flagged
              </span>
            </div>

            {results.anomalies.length === 0 ? (
              <div className="flex items-center space-x-2 text-emerald-400 py-4 text-xs font-medium">
                <CheckCircle className="h-5 w-5" />
                <span>Zero data discrepancies or severe mathematical anomalies identified.</span>
              </div>
            ) : (
              <div className="space-y-2">
                {results.anomalies.map((a) => (
                  <div
                    key={a.id}
                    className="flex items-start space-x-3 rounded-xl border border-amber-500/20 bg-amber-500/5 p-3 text-xs"
                  >
                    <AlertTriangle className="h-4 w-4 text-amber-400 shrink-0 mt-0.5" />
                    <div className="flex-1">
                      <div className="flex items-center justify-between">
                        <span className="text-[10px] font-semibold uppercase tracking-wider text-amber-700 dark:text-amber-300">
                          {a.category}
                        </span>
                        {a.student_reference && (
                          <span className="font-mono text-[10px] text-slate-600 dark:text-slate-400">
                            Ref: {a.student_reference}
                          </span>
                        )}
                      </div>
                      <p className="mt-0.5 text-slate-700 dark:text-slate-300">{a.description}</p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
