"use client";

import React, { useEffect, useState } from "react";
import { Navbar } from "../components/Navbar";
import { FileUploadSection } from "../components/FileUploadSection";
import { MappingModal } from "../components/MappingModal";
import { ProcessingScreen } from "../components/ProcessingScreen";
import { DashboardView } from "../components/DashboardView";
import { DetailedAnalysisTabs } from "../components/DetailedAnalysisTabs";
import { LeadCaptureModal } from "../components/LeadCaptureModal";
import { AccountModal } from "../components/AccountModal";
import { ProfileView } from "../components/ProfileView";
import {
  AuthUser,
  UploadResponse,
  AnalysisResultsResponse,
  getCurrentUser,
  getAnalysisResults,
} from "../lib/api";

export default function HomePage() {
  const [step, setStep] = useState<"upload" | "mapping" | "processing" | "dashboard" | "profile">("upload");
  const [uploadData, setUploadData] = useState<UploadResponse | null>(null);
  const [analysisId, setAnalysisId] = useState<string | null>(null);
  const [results, setResults] = useState<AnalysisResultsResponse | null>(null);
  const [isLeadModalOpen, setIsLeadModalOpen] = useState<boolean>(false);
  const [isLoadingResults, setIsLoadingResults] = useState<boolean>(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [isAccountModalOpen, setIsAccountModalOpen] = useState(false);
  const [user, setUser] = useState<AuthUser | null>(null);

  useEffect(() => {
    void getCurrentUser()
      .then(setUser)
      .catch(() => setUser(null));
  }, []);

  // Step 1: Upload Complete
  const handleUploadSuccess = (data: UploadResponse) => {
    setUploadData(data);
    setAnalysisId(data.analysis_id);
    setStep("mapping");
  };

  // Step 2: Mapping Confirmed
  const handleMappingConfirmed = () => {
    setStep("processing");
  };

  // Step 3: Background Job Complete
  const handleProcessingComplete = async () => {
    if (!analysisId) return;
    try {
      setIsLoadingResults(true);
      setLoadError(null);
      const res = await getAnalysisResults(analysisId);
      setResults(res);
      setStep("dashboard");
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to load computed results.";
      setLoadError(msg);
    } finally {
      setIsLoadingResults(false);
    }
  };

  // Reset to new analysis
  const handleReset = () => {
    setUploadData(null);
    setAnalysisId(null);
    setResults(null);
    setStep("upload");
  };

  const handleOpenSavedAnalysis = async (savedAnalysisId: string) => {
    try {
      setIsLoadingResults(true);
      setLoadError(null);
      const savedResults = await getAnalysisResults(savedAnalysisId);
      setAnalysisId(savedAnalysisId);
      setResults(savedResults);
      setStep("dashboard");
    } catch (err: unknown) {
      setLoadError(err instanceof Error ? err.message : "Failed to load saved analysis.");
    } finally {
      setIsLoadingResults(false);
    }
  };

  const handleLogout = () => {
    window.localStorage.removeItem("placement_auth_token");
    setUser(null);
    setStep("upload");
    setResults(null);
    setAnalysisId(null);
  };

  return (
    <div className="flex min-h-screen flex-col justify-between bg-white text-slate-900 selection:bg-indigo-600 dark:bg-slate-950 dark:text-slate-100">
      {/* Background ambient gradient lighting */}
      <div className="fixed inset-0 pointer-events-none overflow-hidden">
        <div className="absolute -top-40 -left-40 w-96 h-96 bg-indigo-600/10 rounded-full blur-3xl" />
        <div className="absolute top-1/3 -right-40 w-96 h-96 bg-blue-600/10 rounded-full blur-3xl" />
        <div className="absolute -bottom-40 left-1/3 w-96 h-96 bg-emerald-600/10 rounded-full blur-3xl" />
      </div>

      <div className="relative z-10 flex flex-col flex-1">
        {/* Navigation Bar */}
        <Navbar
          currentStep={step === "profile" ? "upload" : step}
          onStepClick={(targetStep) => {
            if (targetStep === "upload") handleReset();
            else if (targetStep === "mapping" && uploadData) setStep("mapping");
            else if (targetStep === "dashboard" && results) setStep("dashboard");
          }}
          onOpenLeadModal={() => setIsLeadModalOpen(true)}
          onOpenAccountModal={() => setIsAccountModalOpen(true)}
          onOpenProfile={() => setStep("profile")}
          user={user}
        />

        {/* Main Step Flow Container */}
        <main className="flex-1">
          {step === "upload" && (
            <FileUploadSection onUploadSuccess={handleUploadSuccess} />
          )}

          {step === "profile" && user && (
            <ProfileView user={user} onOpenAnalysis={handleOpenSavedAnalysis} onLogout={handleLogout} />
          )}

          {step === "mapping" && analysisId && uploadData && (
            <MappingModal
              analysisId={analysisId}
              sheetNames={uploadData.sheet_names || [uploadData.primary_sheet]}
              initialPrimarySheet={uploadData.primary_sheet}
              onConfirmSuccess={handleMappingConfirmed}
            />
          )}

          {step === "processing" && analysisId && (
            <ProcessingScreen
              analysisId={analysisId}
              onProcessingComplete={handleProcessingComplete}
              onRetry={handleReset}
            />
          )}

          {step === "dashboard" && results && analysisId && (
            <div>
              <DashboardView
                results={results}
                onReset={handleReset}
                onOpenAdvisorModal={() => setIsLeadModalOpen(true)}
              />
              <DetailedAnalysisTabs analysisId={analysisId} results={results} />
            </div>
          )}

          {/* Loading results fallback */}
          {isLoadingResults && (
            <div className="py-24 text-center">
              <div className="mx-auto h-8 w-8 animate-spin rounded-full border-2 border-indigo-400 border-t-transparent mb-3" />
              <p className="text-xs text-slate-600 dark:text-slate-400">Loading ground-truth metrics & leaderboard...</p>
            </div>
          )}

          {loadError && (
            <div className="mx-auto max-w-md my-8 rounded-2xl border border-rose-500/30 bg-rose-500/10 p-5 text-center text-xs text-rose-300">
              <p className="font-semibold text-sm">Failed to retrieve analysis results</p>
              <p className="mt-1">{loadError}</p>
              <button
                type="button"
                onClick={handleReset}
                className="mt-4 rounded-lg bg-rose-600 px-4 py-2 text-xs font-semibold text-white hover:bg-rose-500"
              >
                Return to Upload
              </button>
            </div>
          )}
        </main>
      </div>

      {/* Institutional Advisor Lead Capture Modal */}
      <LeadCaptureModal
        isOpen={isLeadModalOpen}
        onClose={() => setIsLeadModalOpen(false)}
        analysisId={analysisId}
      />
      <AccountModal
        isOpen={isAccountModalOpen}
        onClose={() => setIsAccountModalOpen(false)}
        onAuthenticated={(authenticatedUser) => {
          setUser(authenticatedUser);
          setStep("profile");
        }}
      />

      {/* Application Footer */}
      <footer className="relative z-10 border-t border-slate-200 bg-white py-4 text-center text-xs text-slate-600 dark:border-slate-800/80 dark:bg-slate-950/80 dark:text-slate-500">
        <div className="mx-auto max-w-7xl px-4 flex flex-col sm:flex-row items-center justify-between gap-2">
          <span>Placement Excel Analyzer &copy; 2026. Standalone Institutional Architecture.</span>
          <div className="flex items-center space-x-4">
            <span className="text-[11px] text-slate-600 dark:text-slate-400">100% Deterministic Calculations</span>
            <span>&bull;</span>
            <span className="text-[11px] text-slate-600 dark:text-slate-400">No Student PII Logged</span>
            <span>&bull;</span>
            <button
              type="button"
              onClick={() => setIsLeadModalOpen(true)}
              className="text-indigo-400 hover:text-indigo-300 transition"
            >
              Enterprise Advisory
            </button>
          </div>
        </div>
      </footer>
    </div>
  );
}
