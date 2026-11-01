"use client";

import React, { useState } from "react";
import { getTopStudents, TopStudentItem } from "../lib/api";
import { Sparkles } from "lucide-react";

interface TopStudentsProps {
  analysisId: string;
}

const formatPackage = (value: number) =>
  value >= 100000 ? `₹${(value / 100000).toFixed(2)} LPA` : `₹${value.toLocaleString("en-IN")}`;

export const TopStudents: React.FC<TopStudentsProps> = ({ analysisId }) => {
  const [students, setStudents] = useState<TopStudentItem[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const showTopStudents = async () => {
    if (loading) return;
    setLoading(true);
    setError(null);
    try {
      setStudents(await getTopStudents(analysisId));
    } catch (err: unknown) {
      setStudents(null);
      setError(err instanceof Error ? err.message : "Unable to load top students.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="rounded-2xl border border-cyan-200 bg-white p-5 shadow-lg dark:border-cyan-500/20 dark:bg-slate-900/60">
      <div className="flex items-center gap-2">
        <Sparkles className="h-4 w-4 text-cyan-400" />
        <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Top Students by Package</h2>
      </div>
      <button
        type="button"
        onClick={() => void showTopStudents()}
        disabled={loading}
        className="mt-3 rounded-lg border border-slate-300 bg-slate-50 px-3 py-1.5 text-[11px] text-slate-700 dark:border-slate-700 dark:bg-slate-950/60 dark:text-slate-500"
      >
        {loading ? "Loading top students..." : "Show top 10 students by package"}
      </button>
      {error && <p className="mt-3 text-xs text-rose-300">{error}</p>}
      {students && (
        <div className="mt-4 overflow-x-auto rounded-lg border border-slate-200 dark:border-slate-800">
          {students.length === 0 ? (
            <p className="p-3 text-xs text-slate-400">No placed students have a valid package.</p>
          ) : (
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-600 dark:bg-slate-950/70 dark:text-slate-400">
                <tr>
                  <th className="px-3 py-2 font-medium">Student</th>
                  <th className="px-3 py-2 font-medium">Department</th>
                  <th className="px-3 py-2 font-medium">Company</th>
                  <th className="px-3 py-2 text-right font-medium">Package</th>
                </tr>
              </thead>
              <tbody>
                {students.map((student, index) => (
                  <tr key={`${student.student_identifier || student.student_name || "student"}-${index}`} className="border-t border-slate-200 text-slate-700 dark:border-slate-800 dark:text-slate-300">
                    <td className="px-3 py-2">
                      {student.student_name || student.student_identifier || "Unknown"}
                    </td>
                    <td className="px-3 py-2">{student.department || "N/A"}</td>
                    <td className="px-3 py-2">{student.company_name || "N/A"}</td>
                    <td className="px-3 py-2 text-right font-medium text-cyan-300">
                      {formatPackage(student.package_value)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}
    </section>
  );
};