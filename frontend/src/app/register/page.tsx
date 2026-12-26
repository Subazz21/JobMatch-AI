"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AlertCircle, CheckCircle2, Compass, Loader2 } from "lucide-react";
import { useAuth } from "@/components/auth-context";
import { apiFetch } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { ThemeToggle } from "@/components/theme-toggle";

export default function RegisterPage() {
  const router = useRouter();
  const { register } = useAuth();
  const [fullName, setFullName] = React.useState("");
  const [email, setEmail] = React.useState("");
  const [password, setPassword] = React.useState("");
  const [consent, setConsent] = React.useState(true);
  const [error, setError] = React.useState("");
  const [devToken, setDevToken] = React.useState<string | null>(null);
  const [verified, setVerified] = React.useState(false);
  const [submitting, setSubmitting] = React.useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    if (!consent) {
      setError("Please consent to processing your profile and resume data to create an account.");
      return;
    }
    setSubmitting(true);
    try {
      const res = await register(email, password, fullName, consent);
      if (res.devVerificationToken) {
        setDevToken(res.devVerificationToken);
      } else {
        router.push("/dashboard/settings");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDevVerify = async () => {
    if (!devToken) return;
    try {
      await apiFetch("/auth/verify-email", {
        method: "POST",
        body: JSON.stringify({ token: devToken }),
      });
      setVerified(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Verification failed.");
    }
  };

  return (
    <div className="flex min-h-screen flex-col bg-background">
      <header className="flex h-16 items-center justify-between border-b border-border px-4 sm:px-6">
        <Link href="/" className="inline-flex items-center gap-2 font-semibold">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-brand-blue to-brand-violet text-white">
            <Compass className="h-4 w-4" />
          </span>
          <span>JobMatch <span className="text-brand-blue">AI</span></span>
        </Link>
        <ThemeToggle />
      </header>

      <main className="mx-auto flex w-full max-w-md flex-1 flex-col justify-center px-4 py-12">
        <div className="rounded-xl border border-border bg-card p-6 sm:p-8 shadow-sm">
          <h1 className="text-2xl font-semibold tracking-tight">Create your account</h1>
          <p className="mt-1.5 text-sm text-muted-foreground">
            Free plan included — upload your resume and explore matched fresher roles.
          </p>

          {devToken ? (
            <div className="mt-6 space-y-4 rounded-lg border border-brand-blue/30 bg-brand-blue/10 p-4 text-sm">
              <div className="flex items-center gap-2 font-medium text-foreground">
                <CheckCircle2 className="h-4 w-4 text-brand-blue" />
                Account created (Dev mock-auth mode)
              </div>
              <p className="text-xs text-muted-foreground">
                Email delivery is simulated locally. Verify your email or jump straight to onboarding.
              </p>
              <div className="flex flex-wrap gap-2">
                {!verified ? (
                  <Button size="sm" variant="outline" onClick={handleDevVerify}>
                    Simulate email verification
                  </Button>
                ) : (
                  <span className="inline-flex items-center gap-1 text-xs font-medium text-emerald-600 dark:text-emerald-400">
                    <CheckCircle2 className="h-3.5 w-3.5" /> Verified
                  </span>
                )}
                <Button size="sm" onClick={() => router.push("/dashboard/settings")}>
                  Continue to onboarding
                </Button>
              </div>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="mt-6 space-y-4">
              {error ? (
                <div role="alert" className="flex items-start gap-2 rounded-lg border border-red-500/40 bg-red-500/10 p-3 text-xs text-red-600 dark:text-red-300">
                  <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                  <span>{error}</span>
                </div>
              ) : null}

              <div>
                <label htmlFor="fullName" className="block text-xs font-medium text-foreground">
                  Full name
                </label>
                <input
                  id="fullName"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Priya Sharma"
                  className="mt-1.5 h-10 w-full rounded-md border border-border bg-background px-3 text-sm"
                />
              </div>

              <div>
                <label htmlFor="reg-email" className="block text-xs font-medium text-foreground">
                  Email address
                </label>
                <input
                  id="reg-email"
                  type="email"
                  required
                  autoComplete="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  className="mt-1.5 h-10 w-full rounded-md border border-border bg-background px-3 text-sm"
                />
              </div>

              <div>
                <label htmlFor="reg-password" className="block text-xs font-medium text-foreground">
                  Password (min 8 characters)
                </label>
                <input
                  id="reg-password"
                  type="password"
                  required
                  minLength={8}
                  autoComplete="new-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="mt-1.5 h-10 w-full rounded-md border border-border bg-background px-3 text-sm"
                />
              </div>

              <label className="flex items-start gap-2.5 text-xs text-muted-foreground">
                <input
                  type="checkbox"
                  checked={consent}
                  onChange={(e) => setConsent(e.target.checked)}
                  className="mt-0.5 h-4 w-4 rounded border-border accent-brand-blue"
                />
                <span>
                  I consent to JobMatch AI processing my profile and uploaded resumes strictly to compute matches and ATS feedback. Read our{" "}
                  <Link href="/privacy" className="underline hover:text-foreground">Privacy Policy</Link> and{" "}
                  <Link href="/terms" className="underline hover:text-foreground">Terms</Link>.
                </span>
              </label>

              <Button type="submit" disabled={submitting} className="w-full">
                {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
                Create free account
              </Button>
            </form>
          )}

          <p className="mt-6 text-center text-xs text-muted-foreground">
            Already have an account?{" "}
            <Link href="/login" className="font-medium text-brand-blue hover:underline">
              Sign in
            </Link>
          </p>
        </div>
      </main>
    </div>
  );
}
