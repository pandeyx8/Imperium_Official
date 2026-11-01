"use client";

import React, { useState } from "react";
import { submitInstitutionalLead, LeadResponse } from "../lib/api";
import { X, UserCheck, CheckCircle2, AlertCircle, Building, Mail, User, Briefcase } from "lucide-react";

interface LeadCaptureModalProps {
  isOpen: boolean;
  onClose: () => void;
  analysisId?: string | null;
}

export const LeadCaptureModal: React.FC<LeadCaptureModalProps> = ({
  isOpen,
  onClose,
  analysisId,
}) => {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [institution, setInstitution] = useState("");
  const [designation, setDesignation] = useState("Head, Training & Placement");
  const [consentGiven, setConsentGiven] = useState(true);
  const [communicationPreference, setCommunicationPreference] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [successResponse, setSuccessResponse] = useState<LeadResponse | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);

    if (!name.trim() || !email.trim() || !institution.trim()) {
      setErrorMessage("Please fill out all required fields.");
      return;
    }

    try {
      setIsSubmitting(true);
      const res = await submitInstitutionalLead({
        name,
        official_email: email,
        institution,
        designation,
        analysis_id: analysisId || null,
        consent_given: consentGiven,
        communication_preference: communicationPreference,
      });
      setSuccessResponse(res);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to register institutional inquiry.";
      setErrorMessage(msg);
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-sm dark:bg-slate-950/80">
      <div className="relative w-full max-w-lg rounded-2xl border border-slate-200 bg-white p-6 shadow-2xl dark:border-slate-800 dark:bg-slate-900">
        <button
          type="button"
          onClick={onClose}
          className="absolute right-4 top-4 text-slate-500 transition hover:text-slate-900 dark:text-slate-400 dark:hover:text-white"
        >
          <X className="h-5 w-5" />
        </button>

        {successResponse ? (
          <div className="text-center py-6">
            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-500/10 text-emerald-400 ring-1 ring-emerald-500/20 mb-4">
              <CheckCircle2 className="h-8 w-8" />
            </div>
            <h3 className="text-xl font-bold text-slate-900 dark:text-white">Inquiry Registered</h3>
            <p className="mx-auto mt-2 max-w-sm text-xs text-slate-700 dark:text-slate-300">
              {successResponse.message}
            </p>
            <div className="mt-4 space-y-1 rounded-xl border border-slate-200 bg-slate-50 p-3 text-left font-mono text-[11px] text-slate-600 dark:border-slate-800 dark:bg-slate-950/60 dark:text-slate-400">
              <div>Representative: <span className="text-slate-900 dark:text-white">{successResponse.name}</span></div>
              <div>Institution: <span className="text-slate-900 dark:text-white">{successResponse.institution}</span></div>
              <div>Official Email: <span className="text-slate-900 dark:text-white">{successResponse.official_email}</span></div>
            </div>
            <button
              type="button"
              onClick={onClose}
              className="mt-6 w-full rounded-xl bg-indigo-600 py-2.5 text-xs font-semibold text-white hover:bg-indigo-500 transition"
            >
              Close Window
            </button>
          </div>
        ) : (
          <div>
            <div className="flex items-center space-x-2.5 text-indigo-400 mb-2">
              <UserCheck className="h-5 w-5" />
              <span className="text-xs font-semibold uppercase tracking-wider">
                Institutional Partnership
              </span>
            </div>
            <h3 className="text-xl font-bold text-slate-900 dark:text-white">Connect with a Placement Specialist</h3>
            <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">
              Request automated multi-year NAAC / NIRF accreditation placement reports, campus drive automation, or API integration for your university.
            </p>

            {errorMessage && (
              <div className="mt-4 flex items-center space-x-2 rounded-xl bg-rose-500/10 p-3 text-rose-300 ring-1 ring-rose-500/20 text-xs">
                <AlertCircle className="h-4 w-4 shrink-0 text-rose-400" />
                <span>{errorMessage}</span>
              </div>
            )}

            <form onSubmit={handleSubmit} className="mt-5 space-y-3.5">
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                  Full Name *
                </label>
                <div className="relative">
                  <User className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
                  <input
                    type="text"
                    required
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Prof. Ramesh Sharma"
                    className="w-full rounded-xl border border-slate-300 bg-white py-2 pl-9 pr-3 text-xs text-slate-900 placeholder-slate-500 focus:border-indigo-500 focus:outline-none dark:border-slate-700 dark:bg-slate-950/80 dark:text-white"
                  />
                </div>
              </div>

              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                  Official Institutional Email *
                </label>
                <div className="relative">
                  <Mail className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="tpo@university.edu.in"
                    className="w-full rounded-xl border border-slate-300 bg-white py-2 pl-9 pr-3 text-xs text-slate-900 placeholder-slate-500 focus:border-indigo-500 focus:outline-none dark:border-slate-700 dark:bg-slate-950/80 dark:text-white"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                    Institution / University *
                  </label>
                  <div className="relative">
                    <Building className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
                    <input
                      type="text"
                      required
                      value={institution}
                      onChange={(e) => setInstitution(e.target.value)}
                      placeholder="National Institute of Tech"
                      className="w-full rounded-xl border border-slate-300 bg-white py-2 pl-9 pr-3 text-xs text-slate-900 placeholder-slate-500 focus:border-indigo-500 focus:outline-none dark:border-slate-700 dark:bg-slate-950/80 dark:text-white"
                    />
                  </div>
                </div>

                <div>
                  <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                    Designation / Role
                  </label>
                  <div className="relative">
                    <Briefcase className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
                    <select
                      value={designation}
                      onChange={(e) => setDesignation(e.target.value)}
                      className="w-full rounded-xl border border-slate-300 bg-white py-2 pl-9 pr-3 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none dark:border-slate-700 dark:bg-slate-950/80 dark:text-white"
                    >
                      <option value="Head, Training & Placement">Head, Training & Placement</option>
                      <option value="Placement Officer">Placement Officer</option>
                      <option value="Dean of Student Affairs">Dean of Student Affairs</option>
                      <option value="Principal / Director">Principal / Director</option>
                      <option value="Vice Chancellor / Chancellor">Vice Chancellor / Chancellor</option>
                    </select>
                  </div>
                </div>
              </div>

              <div className="pt-2 space-y-2">
                <label className="flex items-start space-x-2 text-[11px] text-slate-600 dark:text-slate-400">
                  <input
                    type="checkbox"
                    checked={consentGiven}
                    onChange={(e) => setConsentGiven(e.target.checked)}
                    className="mt-0.5 rounded border-slate-300 bg-white text-indigo-600 focus:ring-indigo-500 dark:border-slate-700 dark:bg-slate-950"
                  />
                  <span>
                    I confirm this is an official inquiry on behalf of the university placement cell.
                  </span>
                </label>

                <label className="flex items-start space-x-2 text-[11px] text-slate-600 dark:text-slate-400">
                  <input
                    type="checkbox"
                    checked={communicationPreference}
                    onChange={(e) => setCommunicationPreference(e.target.checked)}
                    className="mt-0.5 rounded border-slate-300 bg-white text-indigo-600 focus:ring-indigo-500 dark:border-slate-700 dark:bg-slate-950"
                  />
                  <span>
                    Send comprehensive annual benchmark placement intelligence reports to this email.
                  </span>
                </label>
              </div>

              <button
                type="submit"
                disabled={isSubmitting}
                className="mt-4 w-full rounded-xl bg-indigo-600 py-2.5 text-xs font-semibold text-white shadow-sm hover:bg-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-400 disabled:opacity-50 transition"
              >
                {isSubmitting ? "Registering Inquiry..." : "Submit Institutional Inquiry"}
              </button>
            </form>
          </div>
        )}
      </div>
    </div>
  );
};
