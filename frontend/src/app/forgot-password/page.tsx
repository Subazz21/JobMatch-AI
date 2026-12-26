"use client";

import * as React from "react";
import Link from "next/link";
import { AlertCircle, CheckCircle2, Compass, Loader2 } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { Button } from "@/components/ui/button";

export default function ForgotPasswordPage() {
  const [email, setEmail] = React.useState("");
  const [token, setToken] = React.useState("");
  const [newPassword, setNewPassword] = React.useState("");
  const [step, setStep] = React.useState<"request" | "reset" | "done">("request");
  const [message, setMessage] = React.useState("");
  const [error, setError] = React.useState("");
  const [loading, setLoading] = React.useState(false);

  const handleRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await apiFetch<{ message: string; dev_reset_token?: string }>(
        "/auth/forgot-password",
        { method: "POST", body: JSON.stringify({ email }) }
      );
      setMessage(res.message);
      if (res.dev_reset_token) setToken(res.dev_reset_token);
      setStep("reset");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed.");
    } finally {
      setLoading(false);
    }
  };

  const handleReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await apiFetch("/auth/reset-password", {
        method: "POST",
        body: JSON.stringify({ token, new_password: newPassword }),
      });
      setStep("done");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Reset failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen flex-col bg-background">
      <header className="flex h-16 items-center border-b border-border px-4 sm:px-6">
        <Link href="/" className="inline-flex items-center gap-2 font-semibold">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-brand-blue to-brand-violet text-white">
            <Compass className="h-4 w-4" />
          </span>
          <span>JobMatch <span className="text-brand-blue">AI</span></span>
        </Link>
      </header>
      <main className="mx-auto flex w-full max-w-md flex-1 flex-col justify-center px-4 py-12">
        <div className="rounded-xl border border-border bg-card p-6 sm:p-8">
          <h1 className="text-xl font-semibold">Reset your password</h1>
          {error ? (
            <div role="alert" className="mt-4 flex items-start gap-2 rounded-lg border border-red-500/40 bg-red-500/10 p-3 text-xs text-red-600 dark:text-red-300">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          ) : null}

          {step === "request" ? (
            <form onSubmit={handleRequest} className="mt-5 space-y-4">
              <p className="text-xs text-muted-foreground">Enter your account email to generate a password reset token.</p>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className="h-10 w-full rounded-md border border-border bg-background px-3 text-sm"
              />
              <Button type="submit" disabled={loading} className="w-full">
                {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
                Send reset instructions
              </Button>
            </form>
          ) : step === "reset" ? (
            <form onSubmit={handleReset} className="mt-5 space-y-4">
              <p className="text-xs text-muted-foreground">{message}</p>
              <div>
                <label className="block text-xs font-medium">Reset token</label>
                <input
                  required
                  value={token}
                  onChange={(e) => setToken(e.target.value)}
                  className="mt-1 h-10 w-full rounded-md border border-border bg-background px-3 font-mono text-xs"
                />
              </div>
              <div>
                <label className="block text-xs font-medium">New password (min 8 chars)</label>
                <input
                  type="password"
                  required
                  minLength={8}
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  className="mt-1 h-10 w-full rounded-md border border-border bg-background px-3 text-sm"
                />
              </div>
              <Button type="submit" disabled={loading} className="w-full">
                Update password
              </Button>
            </form>
          ) : (
            <div className="mt-5 space-y-4 text-sm">
              <div className="flex items-center gap-2 text-emerald-600 dark:text-emerald-400">
                <CheckCircle2 className="h-5 w-5" />
                Password updated successfully.
              </div>
              <Link href="/login" className="block text-center text-brand-blue hover:underline">
                Return to sign in
              </Link>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
