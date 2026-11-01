"use client";

import React, { useEffect, useState } from "react";
import {
  NarrativeInsightsResponse,
  getAnalysisNarrative,
} from "../lib/api";
import {
  Sparkles,
  CheckCircle2,
  AlertTriangle,
  Lightbulb,
  Copy,
  Check,
  RefreshCw,
  Cpu,
  ShieldCheck,
} from "lucide-react";

interface ExecutiveNarrativeCardProps {
  analysisId: string;
}

export const ExecutiveNarrativeCard: React.FC<ExecutiveNarrativeCardProps> = ({
  analysisId,
}) => {
  const [narrative, setNarrative] = useState<NarrativeInsightsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  const fetchNarrative = async () => {
    try {
      setLoading(true);
      setError(null);
      const data = await getAnalysisNarrative(analysisId);
      setNarrative(data);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to load executive narrative";
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchNarrative();
  }, [analysisId]);

  const copyToClipboard = () => {
    if (!narrative) return;
    const text = `EXECUTIVE PLACEMENT INTELLIGENCE SUMMARY
---------------------------------------------
${narrative.executive_summary}

KEY INSTITUTIONAL STRENGTHS:
${narrative.institutional_strengths.map((s) => `• ${s}`).join("\n")}

VULNERABILITY & RISK WATCH:
${narrative.vulnerability_areas.map((v) => `• ${v}`).join("\n")}

STRATEGIC TPO RECOMMENDATIONS (NAAC/NIRF):
${narrative.strategic_recommendations.map((r) => `• ${r}`).join("\n")}

Compliance Disclaimer: ${narrative.disclaimer}
`;
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2500);
  };

  if (loading) {
    return (
      <div className="rounded-2xl border border-slate-200 bg-white p-6 text-center dark:border-slate-800 dark:bg-slate-900/60">
        <div className="mx-auto h-7 w-7 animate-spin rounded-full border-2 border-indigo-400 border-t-transparent mb-3" />
        <p className="text-xs text-slate-600 dark:text-slate-400">
          Synthesizing qualitative institutional intelligence & accreditation recommendations...
        </p>
      </div>
    );
  }

  if (error || !narrative) {
    return (
      <div className="flex items-center justify-between rounded-2xl border border-slate-200 bg-slate-50 p-4 text-xs text-slate-600 dark:border-slate-800 dark:bg-slate-900/40 dark:text-slate-400">
        <span>Narrative synthesis temporarily unavailable.</span>
        <button
          type="button"
          onClick={fetchNarrative}
          className="flex items-center space-x-1 text-indigo-400 hover:text-indigo-300"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          <span>Retry</span>
        </button>
      </div>
    );
  }

  return (
    <div className="relative overflow-hidden rounded-2xl border border-indigo-200 bg-gradient-to-b from-indigo-50 via-white to-slate-50 p-6 shadow-xl backdrop-blur-sm dark:border-indigo-500/20 dark:from-indigo-950/20 dark:via-slate-900/60 dark:to-slate-900/40">
      {/* Decorative gradient glow */}
      <div className="absolute top-0 right-0 w-80 h-80 bg-indigo-500/5 rounded-full blur-3xl pointer-events-none" />

      {/* Header Badge & Action Controls */}
      <div className="flex flex-col justify-between gap-3 border-b border-slate-200 pb-4 sm:flex-row sm:items-center dark:border-slate-800/80">
        <div className="flex items-center space-x-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-500/10 text-indigo-400 ring-1 ring-indigo-500/30">
            <Sparkles className="h-4 w-4 animate-pulse" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <h2 className="text-sm font-bold tracking-tight text-slate-900 dark:text-white sm:text-base">
                Executive Qualitative Intelligence
              </h2>
              <span className="rounded-full bg-indigo-500/10 px-2 py-0.5 text-[10px] font-semibold text-indigo-300 ring-1 ring-inset ring-indigo-500/20 flex items-center space-x-1">
                <Cpu className="h-2.5 w-2.5" />
                <span className="capitalize">{narrative.provider_used.replace("_", " ")}</span>
              </span>
            </div>
            <p className="text-[11px] text-slate-600 dark:text-slate-400">
              Grounded strictly in mathematically verified placement calculations
            </p>
          </div>
        </div>

        <div className="flex items-center space-x-2">
          <button
            type="button"
            onClick={copyToClipboard}
            className="flex items-center space-x-1.5 rounded-lg border border-slate-300 bg-slate-100 px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:bg-slate-200 hover:text-slate-900 dark:border-slate-700 dark:bg-slate-800/80 dark:text-slate-300 dark:hover:bg-slate-800 dark:hover:text-white"
          >
            {copied ? (
              <>
                <Check className="h-3.5 w-3.5 text-emerald-400" />
                <span className="text-emerald-400">Copied</span>
              </>
            ) : (
              <>
                <Copy className="h-3.5 w-3.5" />
                <span>Copy Summary</span>
              </>
            )}
          </button>
        </div>
      </div>

      {/* Executive Narrative Paragraphs */}
      <div className="mt-4 font-sans text-xs leading-relaxed text-slate-700 dark:text-slate-300 sm:text-sm">
        <p>{narrative.executive_summary}</p>
      </div>

      {/* 3 Pillars Grid: Strengths, Vulnerabilities, Strategic Recommendations */}
      <div className="mt-6 grid grid-cols-1 md:grid-cols-3 gap-4">
        {/* Strengths */}
        <div className="rounded-xl border border-emerald-500/20 bg-emerald-500/5 p-4">
          <div className="flex items-center space-x-2 text-emerald-400 mb-2.5">
            <CheckCircle2 className="h-4 w-4" />
            <h4 className="text-xs font-bold uppercase tracking-wider">Institutional Strengths</h4>
          </div>
          <ul className="space-y-2 text-xs text-slate-700 dark:text-slate-300">
            {narrative.institutional_strengths.map((s, idx) => (
              <li key={idx} className="flex items-start space-x-1.5">
                <span className="text-emerald-400 font-bold shrink-0">•</span>
                <span>{s}</span>
              </li>
            ))}
          </ul>
        </div>

        {/* Vulnerabilities */}
        <div className="rounded-xl border border-amber-500/20 bg-amber-500/5 p-4">
          <div className="flex items-center space-x-2 text-amber-400 mb-2.5">
            <AlertTriangle className="h-4 w-4" />
            <h4 className="text-xs font-bold uppercase tracking-wider">Vulnerability Watch</h4>
          </div>
          <ul className="space-y-2 text-xs text-slate-700 dark:text-slate-300">
            {narrative.vulnerability_areas.map((v, idx) => (
              <li key={idx} className="flex items-start space-x-1.5">
                <span className="text-amber-400 font-bold shrink-0">•</span>
                <span>{v}</span>
              </li>
            ))}
          </ul>
        </div>

        {/* Strategic TPO Recommendations */}
        <div className="rounded-xl border border-indigo-500/20 bg-indigo-500/5 p-4">
          <div className="flex items-center space-x-2 text-indigo-400 mb-2.5">
            <Lightbulb className="h-4 w-4" />
            <h4 className="text-xs font-bold uppercase tracking-wider">Accreditation Actions</h4>
          </div>
          <ul className="space-y-2 text-xs text-slate-700 dark:text-slate-300">
            {narrative.strategic_recommendations.map((r, idx) => (
              <li key={idx} className="flex items-start space-x-1.5">
                <span className="text-indigo-400 font-bold shrink-0">•</span>
                <span>{r}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      {/* Compliance Disclaimer Footer */}
      <div className="mt-4 flex items-center space-x-2 border-t border-slate-200 pt-3 text-[11px] text-slate-600 dark:border-slate-800/60 dark:text-slate-500">
        <ShieldCheck className="h-3.5 w-3.5 text-cyan-400 shrink-0" />
        <span>{narrative.disclaimer}</span>
      </div>
    </div>
  );
};
