"use client";

import React, { useEffect, useState } from "react";
import { AuthUser, checkBackendHealth, HealthResponse } from "../lib/api";
import { Database, UserCheck, Moon, Sun } from "lucide-react";

interface NavbarProps {
  currentStep: "upload" | "mapping" | "processing" | "dashboard";
  onStepClick?: (step: "upload" | "mapping" | "processing" | "dashboard") => void;
  onOpenLeadModal: () => void;
  onOpenAccountModal: () => void;
  onOpenProfile: () => void;
  user: AuthUser | null;
}

export const Navbar: React.FC<NavbarProps> = ({
  currentStep,
  onStepClick,
  onOpenLeadModal,
  onOpenAccountModal,
  onOpenProfile,
  user,
}) => {
  const [health, setHealth] = useState<{
    ok: boolean;
    data?: HealthResponse;
    latencyMs?: number;
    checking: boolean;
  }>({ ok: false, checking: true });
  const [isDark, setIsDark] = useState(false);

  const refreshHealth = async () => {
    const res = await checkBackendHealth();
    setHealth({ ok: res.ok, data: res.data, latencyMs: res.latencyMs, checking: false });
  };

  useEffect(() => {
    const dark = window.localStorage.getItem("placement_theme_v2") === "dark";
    setIsDark(dark);
    document.documentElement.classList.toggle("dark", dark);
    refreshHealth();
    const interval = setInterval(refreshHealth, 15000);
    return () => clearInterval(interval);
  }, []);

  const toggleTheme = () => {
    const nextIsDark = !isDark;
    setIsDark(nextIsDark);
    document.documentElement.classList.toggle("dark", nextIsDark);
    window.localStorage.setItem("placement_theme_v2", nextIsDark ? "dark" : "light");
  };

  const steps: { key: "upload" | "mapping" | "processing" | "dashboard"; label: string; num: string }[] = [
    { key: "upload", label: "Upload", num: "1" },
    { key: "mapping", label: "Schema Map", num: "2" },
    { key: "processing", label: "Process", num: "3" },
    { key: "dashboard", label: "Intelligence", num: "4" },
  ];

  const getStepIndex = (key: string) => steps.findIndex((s) => s.key === key);
  const activeIdx = getStepIndex(currentStep);

  return (
    <header className="sticky top-0 z-40 w-full border-b border-slate-200 bg-white/90 backdrop-blur-md dark:border-slate-800 dark:bg-slate-950/80">
      <div className="mx-auto flex max-w-7xl items-center justify-between gap-2 px-3 py-2.5 sm:px-6 sm:py-3 lg:px-8">
        {/* Brand */}
        <button
          type="button"
          onClick={() => onStepClick?.("upload")}
          aria-label="Go to PlacementIQ home"
          className="flex min-w-0 items-center space-x-2 text-left sm:space-x-3"
        >
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-tr from-indigo-600 via-indigo-500 to-cyan-400 shadow-lg shadow-indigo-500/25 sm:h-10 sm:w-10">
            <Database className="h-4 w-4 text-white sm:h-5 sm:w-5" />
          </div>
          <div className="min-w-0">
            <div className="flex items-center space-x-2">
              <span className="truncate text-sm font-bold tracking-tight text-slate-900 dark:text-white sm:text-lg">
                Placement<span className="text-indigo-600 dark:text-indigo-400">IQ</span>
              </span>
              <span className="hidden rounded-full bg-indigo-500/10 px-2 py-0.5 text-[10px] font-medium text-indigo-700 ring-1 ring-inset ring-indigo-500/20 dark:text-indigo-300 sm:inline">
                Deterministic Engine
              </span>
            </div>
            <p className="hidden text-xs text-slate-500 dark:text-slate-400 sm:block">
              Zero-Hallucination Institutional Placement Analytics
            </p>
          </div>
        </button>

        {/* Workflow Breadcrumbs */}
        <nav className="hidden md:flex items-center space-x-1 rounded-full bg-slate-100 p-1 ring-1 ring-slate-200 dark:bg-slate-900/90 dark:ring-slate-800">
          {steps.map((s, idx) => {
            const isCurrent = s.key === currentStep;
            const isCompleted = idx < activeIdx;
            return (
              <button
                key={s.key}
                type="button"
                onClick={() => onStepClick && onStepClick(s.key)}
                disabled={!isCompleted && !isCurrent}
                className={`flex items-center space-x-1.5 rounded-full px-3 py-1 text-xs font-medium transition-all ${
                  isCurrent
                    ? "bg-indigo-600 text-white shadow-sm"
                    : isCompleted
                    ? "text-slate-600 hover:bg-white hover:text-slate-900 dark:text-slate-300 dark:hover:bg-slate-800 dark:hover:text-white"
                    : "cursor-not-allowed text-slate-500"
                }`}
              >
                <span
                  className={`flex h-4 w-4 items-center justify-center rounded-full text-[10px] font-bold ${
                    isCurrent
                      ? "bg-white text-indigo-700"
                      : isCompleted
                      ? "bg-indigo-900/50 text-indigo-300"
                      : "bg-slate-200 text-slate-500 dark:bg-slate-800 dark:text-slate-500"
                  }`}
                >
                  {isCompleted ? "✓" : s.num}
                </span>
                <span>{s.label}</span>
              </button>
            );
          })}
        </nav>

        {/* Right Actions: Backend status and account controls */}
        <div className="flex shrink-0 items-center gap-1 sm:gap-3">
          <button type="button" onClick={toggleTheme} aria-label={isDark ? "Use light theme" : "Use dark theme"} title={isDark ? "Use light theme" : "Use dark theme"} className="rounded-lg border border-slate-200 p-1.5 text-slate-600 hover:bg-slate-100 sm:p-2 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800">
            {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>
          <div
            title={
              health.ok
                ? `PostgreSQL & FastAPI Live (${health.latencyMs}ms)`
                : "Backend Service Unavailable"
            }
            className={`flex items-center space-x-1.5 rounded-full px-2 py-1 text-xs font-medium ring-1 ring-inset transition-colors sm:px-2.5 ${
              health.ok
                ? "bg-emerald-500/10 text-emerald-300 ring-emerald-500/20"
                : "bg-amber-500/10 text-amber-300 ring-amber-500/20"
            }`}
          >
            <span
              className={`h-2 w-2 rounded-full ${
                health.ok ? "bg-emerald-400 animate-pulse" : "bg-amber-400"
              }`}
            />
            <span className="hidden sm:inline">
              {health.ok ? `Engine Active (${health.latencyMs}ms)` : "Connecting..."}
            </span>
          </div>

          {user ? (
            <>
              <button type="button" onClick={onOpenProfile} className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs text-slate-700 hover:bg-slate-100 hover:text-slate-900 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800 dark:hover:text-white">
                Profile
              </button>
            </>
          ) : (
            <button type="button" onClick={onOpenAccountModal} className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs text-slate-700 hover:bg-slate-100 hover:text-slate-900 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800 dark:hover:text-white">
              Sign in
            </button>
          )}
          <button
            type="button"
            onClick={onOpenLeadModal}
            className="flex items-center space-x-1.5 rounded-lg bg-gradient-to-r from-indigo-500 to-indigo-600 px-2 py-1.5 text-xs font-medium text-white shadow-sm transition hover:from-indigo-400 hover:to-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-400 focus:ring-offset-2 focus:ring-offset-white sm:px-3 dark:focus:ring-offset-slate-900"
          >
            <UserCheck className="h-3.5 w-3.5" />
            <span className="hidden sm:inline">Institutional Advisor</span>
          </button>
        </div>
      </div>
    </header>
  );
};
