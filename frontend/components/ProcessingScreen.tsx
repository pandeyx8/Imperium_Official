"use client";

import React, { useEffect, useRef, useState } from "react";
import { startProcessingJob, getJobStatus, JobStatusResponse } from "../lib/api";
import { CheckCircle2, Clock, AlertCircle, Sparkles, RefreshCw } from "lucide-react";

interface ProcessingScreenProps {
  analysisId: string;
  onProcessingComplete: () => void;
  onRetry: () => void;
}

const STAGES = [
  "Reading workbook",
  "Detecting structure",
  "Mapping columns",
  "Normalizing data",
  "Validating records",
  "Calculating metrics",
  "Preparing dashboard",
];

export const ProcessingScreen: React.FC<ProcessingScreenProps> = ({
  analysisId,
  onProcessingComplete,
  onRetry,
}) => {
  const [jobStatus, setJobStatus] = useState<JobStatusResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const hasTriggeredRef = useRef(false);

  useEffect(() => {
    let isSubscribed = true;
    let pollInterval: NodeJS.Timeout | null = null;

    const initiateAndPoll = async () => {
      try {
        // Kick off asynchronous job if not already running (guarded against React StrictMode double mounts)
        if (!hasTriggeredRef.current) {
          hasTriggeredRef.current = true;
          await startProcessingJob(analysisId).catch(() => {
            // May already have been started; polling will pick it up
          });
        }

        const checkStatus = async () => {
          try {
            const status = await getJobStatus(analysisId);
            if (!isSubscribed) return;
            setJobStatus(status);

            if (status.status === "COMPLETED") {
              if (pollInterval) clearInterval(pollInterval);
              setTimeout(() => {
                if (isSubscribed) onProcessingComplete();
              }, 700);
            } else if (status.status === "FAILED") {
              if (pollInterval) clearInterval(pollInterval);
              setError(status.error_message || status.stage_message || "Processing encountered a failure.");
            }
          } catch (err: unknown) {
            const msg = err instanceof Error ? err.message : "Error polling processing status.";
            if (isSubscribed) setError(msg);
          }
        };

        // First poll immediately, then every 600ms
        await checkStatus();
        pollInterval = setInterval(checkStatus, 600);
      } catch (err: unknown) {
        const msg = err instanceof Error ? err.message : "Failed to start pipeline.";
        if (isSubscribed) setError(msg);
      }
    };

    initiateAndPoll();

    return () => {
      isSubscribed = false;
      if (pollInterval) clearInterval(pollInterval);
    };
  }, [analysisId, onProcessingComplete]);

  const currentStageName = jobStatus?.current_stage || "Reading workbook";
  const progressPct = jobStatus?.progress_percentage ?? 5;
  const currentStageIdx = STAGES.findIndex((s) =>
    s.toLowerCase().includes(currentStageName.toLowerCase())
  );

  return (
    <div className="mx-auto max-w-3xl py-12 px-4 text-center">
      {/* Hero Animation */}
      <div className="mx-auto flex h-20 w-20 items-center justify-center rounded-3xl bg-indigo-500/10 ring-1 ring-indigo-500/20 mb-6">
        <Sparkles className="h-10 w-10 text-indigo-400 animate-pulse" />
      </div>

      <h2 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white sm:text-3xl">
        Deterministic Processing In Progress
      </h2>
      <p className="mx-auto mt-2 max-w-lg text-sm text-slate-600 dark:text-slate-400">
        Normalizing currency representations, resolving company variants, verifying duplicate students, and computing
        ground-truth institutional metrics.
      </p>

      {/* Progress Bar Container */}
      <div className="mt-8 rounded-2xl border border-slate-200 bg-white p-6 text-left shadow-xl dark:border-slate-800 dark:bg-slate-900/60">
        <div className="flex items-center justify-between text-xs font-semibold mb-2">
          <span className="text-indigo-400 uppercase tracking-wider">
            {jobStatus?.current_stage || "Initializing Pipeline..."}
          </span>
          <span className="font-mono text-slate-700 dark:text-slate-300">{progressPct}%</span>
        </div>

        {/* Progress Bar Fill */}
        <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
          <div
            className="h-full rounded-full bg-gradient-to-r from-indigo-500 via-indigo-400 to-cyan-400 transition-all duration-300"
            style={{ width: `${progressPct}%` }}
          />
        </div>

        <p className="mt-3 text-xs italic text-slate-600 dark:text-slate-400">
          {jobStatus?.stage_message || "Synchronizing background worker tasks..."}
        </p>

        {/* Real-time Stage Stepper List */}
        <div className="mt-6 space-y-2.5 border-t border-slate-200 pt-5 dark:border-slate-800/80">
          {STAGES.map((stage, idx) => {
            const isFinished = currentStageIdx > idx || jobStatus?.status === "COMPLETED";
            const isCurrent = currentStageIdx === idx && jobStatus?.status !== "COMPLETED";

            return (
              <div
                key={stage}
                className={`flex items-center justify-between text-xs py-1 transition-colors ${
                  isCurrent
                    ? "text-indigo-300 font-medium"
                    : isFinished
                    ? "text-slate-300"
                    : "text-slate-600"
                }`}
              >
                <div className="flex items-center space-x-2.5">
                  {isFinished ? (
                    <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0" />
                  ) : isCurrent ? (
                    <div className="h-4 w-4 animate-spin rounded-full border-2 border-indigo-400 border-t-transparent shrink-0" />
                  ) : (
                    <Clock className="h-4 w-4 text-slate-600 shrink-0" />
                  )}
                  <span>{stage}</span>
                </div>
                <span className="font-mono text-[11px]">
                  {isFinished ? "Completed" : isCurrent ? "Active" : "Queued"}
                </span>
              </div>
            );
          })}
        </div>
      </div>

      {/* Failure State */}
      {error && (
        <div className="mt-6 rounded-2xl border border-rose-500/30 bg-rose-500/10 p-5 text-rose-300 text-left">
          <div className="flex items-center space-x-2 text-sm font-semibold text-rose-400">
            <AlertCircle className="h-5 w-5" />
            <span>Processing Pipeline Failed</span>
          </div>
          <p className="mt-1 text-xs">{error}</p>
          <button
            type="button"
            onClick={onRetry}
            className="mt-4 inline-flex items-center space-x-1.5 rounded-lg bg-rose-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-rose-500 transition"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            <span>Return to Upload / Retry</span>
          </button>
        </div>
      )}
    </div>
  );
};
