"use client";

import React, { useEffect, useState } from "react";
import {
  AuthUser,
  AdminMetrics,
  getAdminInquiries,
  getAdminMetrics,
  getSavedAnalyses,
  InquiryRecord,
  SavedAnalysis,
} from "../lib/api";

interface ProfileViewProps {
  user: AuthUser;
  onOpenAnalysis: (analysisId: string) => void;
  onLogout: () => void;
}

export const ProfileView: React.FC<ProfileViewProps> = ({ user, onOpenAnalysis, onLogout }) => {
  const [analyses, setAnalyses] = useState<SavedAnalysis[]>([]);
  const [inquiries, setInquiries] = useState<InquiryRecord[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [metrics, setMetrics] = useState<AdminMetrics | null>(null);
  const [inquiryQuery, setInquiryQuery] = useState("");
  const [showAllInquiries, setShowAllInquiries] = useState(false);

  useEffect(() => {
    const load = async () => {
      try {
        if (user.role !== "admin") setAnalyses(await getSavedAnalyses());
        if (user.role === "admin") {
          setInquiries(await getAdminInquiries());
          setMetrics(await getAdminMetrics());
        }
      } catch (err: unknown) {
        setError(err instanceof Error ? err.message : "Unable to load profile data.");
      }
    };
    void load();
  }, [user.role]);

  const filteredInquiries = inquiries.filter((inquiry) => {
    const query = inquiryQuery.trim().toLowerCase();
    if (!query) return true;
    return [
      inquiry.name,
      inquiry.official_email,
      inquiry.institution,
      inquiry.designation,
    ].some((value) => value.toLowerCase().includes(query));
  });
  const visibleInquiries = showAllInquiries ? filteredInquiries : filteredInquiries.slice(0, 5);

  return (
    <section className="mx-auto w-full max-w-6xl px-4 py-6 sm:px-6 sm:py-8">
      <div className="flex flex-col gap-5 rounded-2xl border border-slate-200 bg-white p-5 shadow-xl shadow-slate-200/50 sm:p-6 md:flex-row md:items-center md:justify-between dark:border-slate-800 dark:bg-slate-900/70 dark:shadow-slate-950/20">
        <div>
          <p className="text-xs uppercase tracking-wider text-indigo-300">
            {user.role === "admin" ? "Administrator profile" : "User profile"}
          </p>
          <h1 className="mt-1 text-2xl font-bold text-slate-900 dark:text-white">{user.name}</h1>
          <p className="mt-1 break-all text-sm text-slate-600 dark:text-slate-400">{user.email}</p>
        </div>
        <button type="button" onClick={onLogout} className="w-full rounded-lg border border-rose-500/30 px-4 py-2 text-sm text-rose-300 hover:bg-rose-500/10 sm:w-auto">
          Log out
        </button>
      </div>

      {error && <p className="mt-4 rounded-lg bg-rose-500/10 p-3 text-xs text-rose-300">{error}</p>}

      {user.role === "admin" && metrics && (
        <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-3">
          {[
            ["Total analyses", metrics.total_analyses],
            ["Registered users", metrics.total_users],
            ["Advisor inquiries", metrics.total_inquiries],
          ].map(([label, value]) => (
            <div key={String(label)} className="rounded-xl border border-slate-200 bg-white p-4 shadow-lg shadow-slate-200/40 dark:border-slate-800 dark:bg-slate-900/60 dark:shadow-slate-950/10">
              <p className="text-xs text-slate-400">{label}</p>
              <p className="mt-2 text-2xl font-bold text-slate-900 dark:text-white">{value}</p>
            </div>
          ))}
        </div>
      )}

      <div className="mt-6">
        {user.role !== "admin" &&         <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900/60">
        <h2 className="text-lg font-semibold text-slate-900 dark:text-white">Previous analyzed files</h2>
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
          <div className="space-y-6">
          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-lg shadow-slate-200/40 sm:p-5 dark:border-slate-800 dark:bg-slate-900/60 dark:shadow-slate-950/10">
            <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
              <div>
                <h2 className="text-lg font-semibold text-slate-900 dark:text-white">Advisor inquiries</h2>
                <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">Institutional advisor requests submitted by users.</p>
              </div>
              <div className="flex w-full flex-col gap-2 sm:flex-row lg:w-auto">
                <label className="relative min-w-0 flex-1 lg:w-72">
                  <span className="sr-only">Search advisor inquiries</span>
                  <input
                    type="search"
                    value={inquiryQuery}
                    onChange={(event) => setInquiryQuery(event.target.value)}
                    placeholder="Search name, college or email"
                    className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900 outline-none placeholder:text-slate-500 focus:border-indigo-400 dark:border-slate-700 dark:bg-slate-950/70 dark:text-slate-200"
                  />
                </label>
                <span className="self-center whitespace-nowrap text-xs text-slate-500">
                  {filteredInquiries.length} of {inquiries.length}
                </span>
              </div>
            </div>
            <div className="mt-4 overflow-x-auto">
              {inquiries.length === 0 ? (
                <p className="text-xs text-slate-500">No inquiries yet.</p>
              ) : filteredInquiries.length === 0 ? (
                <p className="rounded-lg border border-dashed border-slate-700 p-5 text-center text-xs text-slate-500">
                  No inquiries match “{inquiryQuery}”.
                </p>
              ) : (
                <table className="min-w-[620px] w-full text-left text-xs text-slate-700 dark:text-slate-300">
                  <thead>
                    <tr className="border-b border-slate-200 text-slate-600 dark:border-slate-700 dark:text-slate-400">
                      <th className="p-2">Contact</th>
                      <th className="p-2">Institution</th>
                      <th className="p-2">Submitted</th>
                    </tr>
                  </thead>
                  <tbody>
                    {visibleInquiries.map((inquiry) => (
                      <tr key={inquiry.id} className="border-b border-slate-200 dark:border-slate-800">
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
            {filteredInquiries.length > 5 && (
              <button
                type="button"
                onClick={() => setShowAllInquiries((current) => !current)}
                className="mt-4 rounded-lg border border-slate-700 px-3 py-2 text-xs font-medium text-indigo-300 hover:border-indigo-400 hover:bg-indigo-500/10"
              >
                {showAllInquiries ? "Show less" : `View all ${filteredInquiries.length} inquiries`}
              </button>
            )}
          </div>
          {metrics && <div className="grid gap-6 md:grid-cols-2">
            <div className="rounded-2xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900/60">
              <h2 className="text-base font-semibold text-slate-900 dark:text-white">Top institutions</h2>
              <div className="mt-3 space-y-2">{metrics.top_institutions.map((item) => <div key={item.institution} className="flex justify-between gap-3 text-xs"><span className="truncate text-slate-700 dark:text-slate-300">{item.institution}</span><span className="text-cyan-700 dark:text-cyan-300">{item.count}</span></div>)}</div>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900/60">
              <h2 className="text-base font-semibold text-slate-900 dark:text-white">Most active users</h2>
              <div className="mt-3 space-y-2">{metrics.most_active_users.map((item) => <div key={item.email} className="flex justify-between gap-3 text-xs"><span className="truncate text-slate-700 dark:text-slate-300">{item.name}</span><span className="text-emerald-700 dark:text-emerald-300">{item.analysis_count} analyses</span></div>)}</div>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white p-4 md:col-span-2 dark:border-slate-800 dark:bg-slate-900/60">
              <h2 className="text-base font-semibold text-slate-900 dark:text-white">Monthly users</h2>
              <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-4 lg:grid-cols-6">
                {metrics.monthly_users.map((item) => (
                  <div key={item.month} className="rounded-lg bg-slate-50 p-3 dark:bg-slate-950/60">
                    <p className="text-[11px] text-slate-600 dark:text-slate-500">{item.month}</p>
                    <p className="mt-1 text-lg font-semibold text-indigo-300">{item.count}</p>
                  </div>
                ))}
              </div>
            </div>
          </div>}
          </div>
        )}
      </div>
    </section>
  );
};
