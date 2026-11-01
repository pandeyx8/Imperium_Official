"use client";

import React, { useState } from "react";
import { AuthUser, loginUser, registerUser } from "../lib/api";
import { X } from "lucide-react";

interface AccountModalProps {
  isOpen: boolean;
  onClose: () => void;
  onAuthenticated: (user: AuthUser) => void;
}

export const AccountModal: React.FC<AccountModalProps> = ({ isOpen, onClose, onAuthenticated }) => {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [error, setError] = useState<string | null>(null);

  if (!isOpen) return null;

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError(null);
    try {
      const response = mode === "login"
        ? await loginUser(email, password)
        : await registerUser(name, email, password);
      window.localStorage.setItem("placement_auth_token", response.token);
      onAuthenticated(response.user);
      onClose();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Unable to authenticate.");
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-sm dark:bg-slate-950/80">
      <div className="relative max-h-[85vh] w-full max-w-2xl overflow-y-auto rounded-2xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
        <button type="button" onClick={onClose} className="absolute right-4 top-4 text-slate-500 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white">
          <X className="h-5 w-5" />
        </button>
        <>
            <h2 className="text-xl font-bold text-slate-900 dark:text-white">{mode === "login" ? "Sign in" : "Create account"}</h2>
            <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">Sign in to save analyses, preferences, and advisor inquiries.</p>
            <form onSubmit={submit} className="mt-5 space-y-3">
              {mode === "register" && <input required value={name} onChange={(e) => setName(e.target.value)} placeholder="Name" className="w-full rounded-lg border border-slate-300 bg-white p-2 text-sm text-slate-900 placeholder:text-slate-500 dark:border-slate-700 dark:bg-slate-950 dark:text-white dark:placeholder:text-slate-500" />}
              <input required type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Email" className="w-full rounded-lg border border-slate-300 bg-white p-2 text-sm text-slate-900 placeholder:text-slate-500 dark:border-slate-700 dark:bg-slate-950 dark:text-white dark:placeholder:text-slate-500" />
              <input required minLength={8} type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Password (8+ characters)" className="w-full rounded-lg border border-slate-300 bg-white p-2 text-sm text-slate-900 placeholder:text-slate-500 dark:border-slate-700 dark:bg-slate-950 dark:text-white dark:placeholder:text-slate-500" />
              {error && <p className="text-xs text-rose-300">{error}</p>}
              <button className="w-full rounded-lg bg-indigo-600 py-2 text-sm font-semibold text-white hover:bg-indigo-500">{mode === "login" ? "Sign in" : "Create account"}</button>
            </form>
            <button type="button" onClick={() => setMode(mode === "login" ? "register" : "login")} className="mt-3 text-xs text-indigo-700 dark:text-indigo-300">
              {mode === "login" ? "Need an account? Register" : "Already have an account? Sign in"}
            </button>
        </>
      </div>
    </div>
  );
};
