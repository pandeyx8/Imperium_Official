"use client";

import React from "react";
import {
  AnalysisResultsResponse,
  DepartmentMetric,
  RecruiterMetric,
  getExportExcelUrl,
  getExportPdfUrl,
} from "../lib/api";
import { ExecutiveNarrativeCard } from "./ExecutiveNarrativeCard";
import { TopStudents } from "./TopStudents";
import {
  Users,
  Award,
  TrendingUp,
  Briefcase,
  AlertCircle,
  Building2,
  GraduationCap,
  Sparkles,
  Download,
  RotateCcw,
  FileSpreadsheet,
} from "lucide-react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Cell,
  PieChart,
  Pie,
} from "recharts";

interface DashboardViewProps {
  results: AnalysisResultsResponse;
  onReset: () => void;
  onOpenAdvisorModal: () => void;
}

const formatINR = (val?: number | null) => {
  if (val === null || val === undefined) return "N/A";
  if (val >= 100000) {
    const lpa = (val / 100000).toFixed(2);
    return `₹${lpa} LPA`;
  }
  return `₹${val.toLocaleString("en-IN")}`;
};

const COLORS = ["#6366f1", "#3b82f6", "#06b6d4", "#10b981", "#f59e0b", "#8b5cf6", "#ec4899"];

export const DashboardView: React.FC<DashboardViewProps> = ({
  results,
  onReset,
  onOpenAdvisorModal,
}) => {
  const { kpis, departments, recruiters } = results;

  // Prepare chart data for departments
  const deptChartData = departments.map((d) => ({
    name: d.department,
    placementRate: d.placement_percentage,
    avgPackageLPA: d.average_package ? parseFloat((d.average_package / 100000).toFixed(2)) : 0,
    placed: d.placed_students,
    total: d.total_students,
  }));

  // Prepare chart data for recruiters
  const recruiterChartData = recruiters.slice(0, 6).map((r) => ({
    name: r.company_name,
    hires: r.hires_count,
    share: r.placement_contribution_pct,
  }));

  return (
    <div className="mx-auto max-w-7xl space-y-6 px-3 py-4 sm:space-y-8 sm:px-4 sm:py-6">
      {/* Dashboard Top Header */}
      <div className="flex flex-col justify-between gap-4 border-b border-slate-200 pb-5 sm:flex-row sm:items-center sm:pb-6 dark:border-slate-800">
        <div className="min-w-0">
          <div className="flex items-center space-x-2">
            <span className="rounded-full bg-emerald-500/10 px-2.5 py-0.5 text-xs font-semibold text-emerald-400 ring-1 ring-inset ring-emerald-500/20">
              Audit Verified
            </span>
          </div>
          <h1 className="mt-1 break-words text-2xl font-bold tracking-tight text-slate-900 dark:text-white sm:text-3xl">
            {results.title || "Institutional Placement Analytics"}
          </h1>
        </div>

        <div className="grid w-full grid-cols-2 gap-2 sm:flex sm:w-auto sm:flex-wrap sm:items-center sm:gap-2.5">
          <a
            href={getExportPdfUrl(results.analysis_id)}
            download
            className="flex items-center justify-center space-x-1.5 rounded-xl border border-indigo-500/30 bg-indigo-500/10 px-2 py-2 text-xs font-semibold text-indigo-300 transition hover:bg-indigo-500/20 hover:text-white sm:px-3"
          >
            <Download className="h-3.5 w-3.5 text-indigo-400" />
            <span>Export PDF</span>
          </a>

          <a
            href={getExportExcelUrl(results.analysis_id)}
            download
            className="flex items-center justify-center space-x-1.5 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-2 py-2 text-xs font-semibold text-emerald-300 transition hover:bg-emerald-500/20 hover:text-white sm:px-3"
          >
            <FileSpreadsheet className="h-3.5 w-3.5 text-emerald-400" />
            <span>Export Excel</span>
          </a>

          <button
            type="button"
            onClick={onReset}
            className="flex items-center justify-center space-x-1.5 rounded-xl border border-slate-300 bg-slate-100 px-2 py-2 text-xs font-medium text-slate-700 transition hover:bg-slate-200 hover:text-slate-900 sm:px-3 dark:border-slate-700 dark:bg-slate-800/80 dark:text-slate-300 dark:hover:bg-slate-800 dark:hover:text-white"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            <span>New Dataset</span>
          </button>

          <button
            type="button"
            onClick={onOpenAdvisorModal}
            className="flex items-center justify-center space-x-1.5 rounded-xl bg-indigo-600 px-2 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-indigo-500 sm:px-3.5"
          >
            <Sparkles className="h-3.5 w-3.5" />
            <span>TPO Advisor</span>
          </button>
        </div>
      </div>

      {/* AI Qualitative Narrative Synthesis Card */}
      <ExecutiveNarrativeCard analysisId={results.analysis_id} />

      <TopStudents analysisId={results.analysis_id} />

      {/* 5 Top KPI Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
        {/* Total Students */}
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm transition hover:border-slate-300 dark:border-slate-800 dark:bg-slate-900/60 dark:hover:border-slate-700">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium">Total Registered</span>
            <Users className="h-4 w-4 text-indigo-400" />
          </div>
          <p className="mt-2 font-mono text-2xl font-bold text-slate-900 dark:text-white">{kpis.total_students}</p>
          <div className="mt-2 text-[11px] text-slate-400">
            {kpis.eligibility_determinable ? (
              <span className="text-emerald-400 font-medium">
                {kpis.eligible_students} verified eligible
              </span>
            ) : (
              <span className="text-slate-500 italic">Eligibility column omitted</span>
            )}
          </div>
        </div>

        {/* Placement Rate */}
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm transition hover:border-slate-300 dark:border-slate-800 dark:bg-slate-900/60 dark:hover:border-slate-700">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium">Placement Rate</span>
            <Award className="h-4 w-4 text-emerald-400" />
          </div>
          <p className="mt-2 text-2xl font-bold text-emerald-400 font-mono">
            {kpis.placement_percentage}%
          </p>
          <p className="mt-2 text-[11px] text-slate-400">
            <strong className="text-slate-800 dark:text-slate-200">{kpis.placed_students}</strong> placed /{" "}
            <span className="text-slate-600 dark:text-slate-400">{kpis.unplaced_students} unplaced</span>
          </p>
        </div>

        {/* Average CTC */}
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm transition hover:border-slate-300 dark:border-slate-800 dark:bg-slate-900/60 dark:hover:border-slate-700">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium">Average Package</span>
            <TrendingUp className="h-4 w-4 text-cyan-400" />
          </div>
          <p className="mt-2 font-mono text-2xl font-bold text-slate-900 dark:text-white">
            {formatINR(kpis.average_package)}
          </p>
          <p className="mt-2 text-[11px] text-slate-400">
            Based on {kpis.placed_with_package_count} offers with CTC
          </p>
        </div>

        {/* Median CTC */}
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm transition hover:border-slate-300 dark:border-slate-800 dark:bg-slate-900/60 dark:hover:border-slate-700">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium">Median Package</span>
            <Briefcase className="h-4 w-4 text-amber-400" />
          </div>
          <p className="mt-2 text-2xl font-bold text-amber-300 font-mono">
            {formatINR(kpis.median_package)}
          </p>
          <p className="mt-2 text-[11px] text-slate-400">Resistant to high compensation skew</p>
        </div>

        {/* Highest Package */}
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm transition hover:border-slate-300 dark:border-slate-800 dark:bg-slate-900/60 dark:hover:border-slate-700">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium">Highest Package</span>
            <Sparkles className="h-4 w-4 text-purple-400" />
          </div>
          <p className="mt-2 text-2xl font-bold text-purple-300 font-mono">
            {formatINR(kpis.highest_package)}
          </p>
          <p className="mt-2 text-[11px] text-slate-400">
            Min package: {formatINR(kpis.lowest_package)}
          </p>
        </div>
      </div>

      {/* Two Interactive Visual Charts */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Department Placement & CTC Chart */}
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-lg dark:border-slate-800 dark:bg-slate-900/60">
          <div className="mb-4 flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-center space-x-2">
              <GraduationCap className="h-4 w-4 text-indigo-400" />
              <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
                Department Placement Rate (%) & Average CTC (LPA)
              </h3>
            </div>
            <span className="text-[11px] text-slate-600 dark:text-slate-500">Per Academic Department</span>
          </div>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={deptChartData} margin={{ top: 10, right: 10, left: -20, bottom: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="name" stroke="#94a3b8" fontSize={11} tickLine={false} />
                <YAxis stroke="#94a3b8" fontSize={11} tickLine={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0f172a",
                    borderColor: "#334155",
                    borderRadius: "0.75rem",
                    fontSize: "12px",
                    color: "#f8fafc",
                  }}
                  formatter={(value: any, name?: any) => [
                    name === "placementRate" ? `${value}%` : `₹${value} LPA`,
                    name === "placementRate" ? "Placement Rate" : "Avg Package",
                  ]}
                />
                <Bar dataKey="placementRate" fill="#6366f1" radius={[4, 4, 0, 0]} name="placementRate" />
                <Bar dataKey="avgPackageLPA" fill="#06b6d4" radius={[4, 4, 0, 0]} name="avgPackageLPA" />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-2 flex flex-wrap items-center justify-center gap-x-6 gap-y-2 text-xs text-slate-600 dark:text-slate-400">
            <div className="flex items-center space-x-1.5">
              <span className="h-2.5 w-2.5 rounded-full bg-indigo-500" />
              <span>Placement Rate (%)</span>
            </div>
            <div className="flex items-center space-x-1.5">
              <span className="h-2.5 w-2.5 rounded-full bg-cyan-400" />
              <span>Average Package (LPA)</span>
            </div>
          </div>
        </div>

        {/* Top Recruiting Partners Share */}
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-lg dark:border-slate-800 dark:bg-slate-900/60">
          <div className="mb-4 flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-center space-x-2">
              <Building2 className="h-4 w-4 text-cyan-400" />
              <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
                Top Recruiting Partners (Hires Count)
              </h3>
            </div>
            <span className="text-[11px] text-slate-600 dark:text-slate-500">Leading Employers</span>
          </div>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                layout="vertical"
                data={recruiterChartData}
                margin={{ top: 10, right: 20, left: 40, bottom: 10 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis type="number" stroke="#94a3b8" fontSize={11} tickLine={false} />
                <YAxis type="category" dataKey="name" stroke="#94a3b8" fontSize={11} tickLine={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0f172a",
                    borderColor: "#334155",
                    borderRadius: "0.75rem",
                    fontSize: "12px",
                    color: "#f8fafc",
                  }}
                  formatter={(value: any) => [`${value} Offers`, "Hires Count"]}
                />
                <Bar dataKey="hires" fill="#10b981" radius={[0, 4, 4, 0]}>
                  {recruiterChartData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-2 text-center text-[11px] text-slate-600 dark:text-slate-400">
            Contribution percentage reflects the share of total batch offers made by each company.
          </div>
        </div>
      </div>
    </div>
  );
};
