"use client";

import { useEffect, useState, useCallback } from "react";
import {
  Activity,
  CheckCircle2,
  AlertTriangle,
  RefreshCw,
  Server,
  Layers,
  Database,
  Cpu,
  FileSpreadsheet,
  ShieldCheck,
  ArrowRight,
  Terminal,
} from "lucide-react";
import { checkBackendHealth, HealthResponse } from "@/lib/api";

export default function HomePage() {
  const [healthData, setHealthData] = useState<HealthResponse | null>(null);
  const [latency, setLatency] = useState<number | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [lastChecked, setLastChecked] = useState<Date | null>(null);

  const performHealthCheck = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    const result = await checkBackendHealth();
    if (result.ok && result.data) {
      setHealthData(result.data);
      setLatency(result.latencyMs ?? null);
      setError(null);
    } else {
      setError(result.error || "Unable to reach backend API");
      setLatency(result.latencyMs ?? null);
    }
    setLastChecked(new Date());
    setIsLoading(false);
  }, []);

  useEffect(() => {
    performHealthCheck();
    // Auto-ping every 10 seconds to maintain live heartbeat
    const interval = setInterval(performHealthCheck, 10000);
    return () => clearInterval(interval);
  }, [performHealthCheck]);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col justify-between selection:bg-blue-600">
      {/* Background ambient lighting */}
      <div className="fixed inset-0 pointer-events-none overflow-hidden">
        <div className="absolute -top-40 -left-40 w-96 h-96 bg-blue-600/15 rounded-full blur-3xl" />
        <div className="absolute top-1/3 -right-40 w-96 h-96 bg-indigo-600/10 rounded-full blur-3xl" />
        <div className="absolute -bottom-40 left-1/3 w-96 h-96 bg-emerald-600/10 rounded-full blur-3xl" />
      </div>

      {/* Navigation Header */}
      <header className="sticky top-0 z-50 border-b border-slate-800/80 bg-slate-950/80 backdrop-blur-md">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-blue-600 to-indigo-500 flex items-center justify-center shadow-lg shadow-blue-500/20">
              <FileSpreadsheet className="w-5 h-5 text-white" />
            </div>
            <div>
              <span className="font-bold text-lg text-white tracking-tight">Placement Excel Analyzer</span>
              <span className="hidden sm:inline-block ml-2 px-2 py-0.5 text-xs font-medium rounded-full bg-blue-500/10 text-blue-400 border border-blue-500/20">
                Phase 0 Foundation
              </span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg border border-slate-800 bg-slate-900/60 text-xs">
              <span className="relative flex h-2 w-2">
                <span
                  className={`animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 ${
                    healthData ? "bg-emerald-400" : "bg-rose-400"
                  }`}
                />
                <span
                  className={`relative inline-flex rounded-full h-2 w-2 ${
                    healthData ? "bg-emerald-500" : "bg-rose-500"
                  }`}
                />
              </span>
              <span className="text-slate-400 font-mono">
                {healthData ? "BACKEND CONNECTED" : "BACKEND OFFLINE"}
              </span>
            </div>

            <button
              onClick={performHealthCheck}
              disabled={isLoading}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-xs font-medium transition shadow-sm disabled:opacity-50"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? "animate-spin" : ""}`} />
              <span>Ping</span>
            </button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 flex-1 relative z-10 w-full space-y-10">
        {/* Hero Section */}
        <section className="text-center space-y-4 max-w-3xl mx-auto pt-4">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full border border-slate-800 bg-slate-900/80 text-xs text-slate-300">
            <ShieldCheck className="w-3.5 h-3.5 text-blue-400" />
            <span>Master PRD Compliance • Phase 0 Architecture Verified</span>
          </div>

          <h1 className="text-4xl sm:text-5xl font-extrabold tracking-tight text-white leading-tight">
            Institutional Placement Intelligence{" "}
            <span className="bg-gradient-to-r from-blue-400 via-indigo-300 to-teal-300 bg-clip-text text-transparent">
              Engineered for Precision
            </span>
          </h1>

          <p className="text-base sm:text-lg text-slate-400 leading-relaxed">
            Eliminate errors from messy university spreadsheets. All calculations are executed{" "}
            <span className="text-blue-400 font-semibold">100% deterministically</span>, backed by AI-grounded
            strategic analysis and executive PDF reports.
          </p>
        </section>

        {/* Live System Health Diagnostic Card */}
        <section className="glass-panel rounded-2xl p-6 sm:p-8 border border-slate-800 shadow-xl glow-blue">
          <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 pb-6 border-b border-slate-800/80">
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <Activity className="w-5 h-5 text-blue-400" />
                <h2 className="text-xl font-bold text-white">Live System Heartbeat Diagnostic</h2>
              </div>
              <p className="text-sm text-slate-400">
                Direct cross-tier verification between Next.js frontend and FastAPI backend health probe.
              </p>
            </div>

            <div className="flex items-center gap-4 text-xs font-mono">
              <div className="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-slate-300">
                Latency: <span className="text-emerald-400 font-bold">{latency !== null ? `${latency}ms` : "--"}</span>
              </div>
              <div className="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-slate-300">
                Last checked:{" "}
                <span className="text-slate-400">
                  {lastChecked ? lastChecked.toLocaleTimeString() : "--:--:--"}
                </span>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 pt-6">
            {/* Backend Service Status */}
            <div className="p-4 rounded-xl bg-slate-900/60 border border-slate-800/80 space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs uppercase tracking-wider text-slate-400 font-semibold">Backend Service</span>
                <Server className="w-4 h-4 text-blue-400" />
              </div>
              <div className="flex items-center gap-2">
                {healthData ? (
                  <>
                    <CheckCircle2 className="w-5 h-5 text-emerald-400" />
                    <span className="text-sm font-semibold text-emerald-400">OPERATIONAL (200 OK)</span>
                  </>
                ) : (
                  <>
                    <AlertTriangle className="w-5 h-5 text-rose-400" />
                    <span className="text-sm font-semibold text-rose-400">DISCONNECTED</span>
                  </>
                )}
              </div>
              <p className="text-xs text-slate-400">
                Service: <span className="font-mono text-slate-200">{healthData?.service || "Placement Excel Analyzer"}</span>
              </p>
              <p className="text-xs text-slate-400">
                Version: <span className="font-mono text-slate-200">{healthData?.version || "0.1.0"}</span>
              </p>
            </div>

            {/* Probe Response Payload */}
            <div className="p-4 rounded-xl bg-slate-900/60 border border-slate-800/80 space-y-2 md:col-span-2">
              <div className="flex items-center justify-between">
                <span className="text-xs uppercase tracking-wider text-slate-400 font-semibold">Health Payload (`GET /health`)</span>
                <Terminal className="w-4 h-4 text-indigo-400" />
              </div>
              {error ? (
                <div className="p-3 rounded-lg bg-rose-950/40 border border-rose-800/50 text-rose-300 text-xs font-mono">
                  Error: {error}
                  <div className="mt-1 text-slate-400 text-[11px]">
                    Ensure backend server is running on <code className="text-slate-200">http://localhost:8000</code>.
                  </div>
                </div>
              ) : (
                <pre className="p-3 rounded-lg bg-slate-950/80 border border-slate-800 text-emerald-400 text-xs font-mono overflow-x-auto">
                  {JSON.stringify(healthData || { status: "checking..." }, null, 2)}
                </pre>
              )}
            </div>
          </div>
        </section>

        {/* Core Architecture Pillars (PRD Section 48 & 52) */}
        <section className="space-y-4">
          <div className="flex items-center gap-2">
            <Layers className="w-5 h-5 text-indigo-400" />
            <h3 className="text-lg font-bold text-white">System Architecture & Guarantees</h3>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="p-5 rounded-xl bg-slate-900/50 border border-slate-800 hover:border-slate-700 transition">
              <div className="w-8 h-8 rounded-lg bg-blue-500/10 flex items-center justify-center mb-3">
                <Server className="w-4 h-4 text-blue-400" />
              </div>
              <h4 className="font-semibold text-white text-sm">Decoupled Monorepo</h4>
              <p className="text-xs text-slate-400 mt-1">
                FastAPI backend with Pydantic v2 schemas and Next.js 14 App Router frontend with Tailwind CSS.
              </p>
            </div>

            <div className="p-5 rounded-xl bg-slate-900/50 border border-slate-800 hover:border-slate-700 transition">
              <div className="w-8 h-8 rounded-lg bg-emerald-500/10 flex items-center justify-center mb-3">
                <Cpu className="w-4 h-4 text-emerald-400" />
              </div>
              <h4 className="font-semibold text-white text-sm">Deterministic Calculations</h4>
              <p className="text-xs text-slate-400 mt-1">
                All KPIs, percentages, and metrics are calculated via standard code (Pandas/NumPy), never guessed by AI.
              </p>
            </div>

            <div className="p-5 rounded-xl bg-slate-900/50 border border-slate-800 hover:border-slate-700 transition">
              <div className="w-8 h-8 rounded-lg bg-indigo-500/10 flex items-center justify-center mb-3">
                <ShieldCheck className="w-4 h-4 text-indigo-400" />
              </div>
              <h4 className="font-semibold text-white text-sm">Strict Privacy & Logs</h4>
              <p className="text-xs text-slate-400 mt-1">
                Raw student records, student names, and CTC entries are never dumped into application logs.
              </p>
            </div>

            <div className="p-5 rounded-xl bg-slate-900/50 border border-slate-800 hover:border-slate-700 transition">
              <div className="w-8 h-8 rounded-lg bg-teal-500/10 flex items-center justify-center mb-3">
                <Database className="w-4 h-4 text-teal-400" />
              </div>
              <h4 className="font-semibold text-white text-sm">Phased Execution</h4>
              <p className="text-xs text-slate-400 mt-1">
                Strict phase-by-phase implementation. Zero premature credentials or skipped dependencies.
              </p>
            </div>
          </div>
        </section>

        {/* Phase Roadmap Progression */}
        <section className="glass-panel rounded-2xl p-6 sm:p-8 border border-slate-800">
          <div className="flex items-center justify-between mb-6">
            <div>
              <h3 className="text-lg font-bold text-white">Master Implementation Roadmap</h3>
              <p className="text-xs text-slate-400">Strictly phased delivery per Master PRD Section 50</p>
            </div>
            <span className="text-xs font-mono text-blue-400 px-2.5 py-1 rounded bg-blue-500/10 border border-blue-500/20">
              Phase 0 Complete
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
            <div className="p-3 rounded-lg bg-blue-950/40 border border-blue-500/40 text-blue-200 flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-blue-400 shrink-0" />
              <span><strong>Phase 0:</strong> Architecture & Setup</span>
            </div>
            <div className="p-3 rounded-lg bg-slate-900/40 border border-slate-800 text-slate-400 flex items-center gap-2">
              <ArrowRight className="w-3.5 h-3.5 text-slate-500 shrink-0" />
              <span><strong>Phase 1:</strong> PostgreSQL & Core DB</span>
            </div>
            <div className="p-3 rounded-lg bg-slate-900/40 border border-slate-800 text-slate-400 flex items-center gap-2">
              <ArrowRight className="w-3.5 h-3.5 text-slate-500 shrink-0" />
              <span><strong>Phase 2:</strong> Upload & Storage</span>
            </div>
            <div className="p-3 rounded-lg bg-slate-900/40 border border-slate-800 text-slate-400 flex items-center gap-2">
              <ArrowRight className="w-3.5 h-3.5 text-slate-500 shrink-0" />
              <span><strong>Phase 3:</strong> Spreadsheet Parsing</span>
            </div>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-800/80 bg-slate-950/90 py-6 text-center text-xs text-slate-400">
        <div className="max-w-7xl mx-auto px-4">
          Placement Excel Analyzer • Production Internship Project • Phase 0 Verified
        </div>
      </footer>
    </div>
  );
}
