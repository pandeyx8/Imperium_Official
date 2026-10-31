"use client";

import React, { useEffect, useState } from "react";
import {
  AuthUser,
  getAdminInquiries,
  getSavedAnalyses,
  InquiryRecord,
  SavedAnalysis,
} from "../lib/api";

interface ProfileViewProps {
  user: AuthUser;
  onOpenAnalysis: (analysisId: string) => void;
}

export const ProfileView: React.FC<ProfileViewProps> = ({ user, onOpenAnalysis }) => {
  const [analyses, setAnalyses] = useState<SavedAnalysis[]>([]);
  const [inquiries, setInquiries] = useState<InquiryRecord[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const load = async () => {
      try {
        if (user.role !== "admin") setAnalyses(await getSavedAnalyses());
        if (user.role === "admin") setInquiries(await getAdminInquiries());
      } catch (err: unknown) {
        setError(err instanceof Error ? err.message : "Unable to load profile data.");
      }
    };
    void load();
  }, [user.role]);

  return (
    <section className="mx-auto max-w-7xl px-4 py-8">
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
        <p className="text-xs uppercase tracking-wider text-indigo-300">
          {user.role === "admin" ? "Administrator profile" : "User profile"}
        </p>
        <h1 className="mt-1 text-2xl font-bold text-white">{user.name}</h1>
        <p className="mt-1 text-sm text-slate-400">{user.email}</p>
      </div>

      {error && <p className="mt-4 rounded-lg bg-rose-500/10 p-3 text-xs text-rose-300">{error}</p>}

      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        {user.role !== "admin" && <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
          <h2 className="text-lg font-semibold text-white">Previous analyzed files</h2>
          <p className="mt-1 text-xs text-slate-400">Open a saved analysis to return to its intelligence dashboard.</p>
          <div className="mt-4 space-y-2">
            {analyses.length === 0 && <p className="text-xs text-slate-500">No saved analyses yet.</p>}
            {analyses.map((analysis) => (
              <button
                key={analysis.id}
                type="button"
                onClick={() => onOpenAnalysis(analysis.id)}
                className="flex w-full items-center justify-between rounded-lg border border-slate-800 bg-slate-950/60 p-3 text-left hover:border-indigo-500/50"
              >
                <span>
                  <span className="block text-sm text-slate-200">{analysis.title}</span>
                  <span className="block text-[11px] text-slate-500">
                    {new Date(analysis.created_at).toLocaleString()}
                  </span>
                </span>
                <span className="text-[11px] text-indigo-300">{analysis.status}</span>
              </button>
            ))}
        </div>
        </div>}

        {user.role === "admin" && (
          <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
            <h2 className="text-lg font-semibold text-white">Advisor inquiries</h2>
            <p className="mt-1 text-xs text-slate-400">Institutional advisor requests submitted by users.</p>
            <div className="mt-4 overflow-x-auto">
              {inquiries.length === 0 ? (
                <p className="text-xs text-slate-500">No inquiries yet.</p>
              ) : (
                <table className="w-full text-left text-xs text-slate-300">
                  <thead>
                    <tr className="border-b border-slate-700 text-slate-400">
                      <th className="p-2">Contact</th>
                      <th className="p-2">Institution</th>
                      <th className="p-2">Submitted</th>
                    </tr>
                  </thead>
                  <tbody>
                    {inquiries.map((inquiry) => (
                      <tr key={inquiry.id} className="border-b border-slate-800">
                        <td className="p-2">
                          <span className="block">{inquiry.name}</span>
                          <span className="text-slate-500">{inquiry.official_email}</span>
                        </td>
                        <td className="p-2">{inquiry.institution}</td>
                        <td className="p-2">{new Date(inquiry.created_at).toLocaleDateString()}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          </div>
        )}
      </div>
    </section>
  );
};
