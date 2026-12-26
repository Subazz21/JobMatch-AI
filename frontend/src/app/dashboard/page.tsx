"use client";

import * as React from "react";
import Link from "next/link";
import { ArrowRight, Briefcase, FileText, Kanban, MessageSquare, Sparkles } from "lucide-react";
import { useAuth } from "@/components/auth-context";
import { apiFetch } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { buttonClasses } from "@/components/ui/button";

interface OverviewJob {
  id: string;
  title: string;
  company: string;
  location: string;
  is_demo: boolean;
  match?: { total_score: number; missing_skills: string[] };
}

export default function DashboardOverviewPage() {
  const { user, billing } = useAuth();
  const [recs, setRecs] = React.useState<OverviewJob[]>([]);
  const [counts, setCounts] = React.useState({ resumes: 0, apps: 0 });
  const [loading, setLoading] = React.useState(true);

  React.useEffect(() => {
    let active = true;
    async function load() {
      try {
        const [rRes, resList, appList] = await Promise.all([
          apiFetch<{ recommendations: OverviewJob[] }>("/jobs/recommendations?limit=3"),
          apiFetch<{ resumes: unknown[] }>("/resumes"),
          apiFetch<{ applications: unknown[] }>("/applications"),
        ]);
        if (!active) return;
        setRecs(rRes.recommendations);
        setCounts({ resumes: resList.resumes.length, apps: appList.applications.length });
      } catch {
        // Leave empty states gracefully
      } finally {
        if (active) setLoading(false);
      }
    }
    void load();
    return () => {
      active = false;
    };
  }, []);

  if (!user) return null;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">
            Hello, {user.full_name || "there"}
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Track your resume readiness, matched fresher roles, and applications in one workspace.
          </p>
        </div>
        <Link href="/dashboard/resumes" className={buttonClasses({ variant: "primary", size: "sm" })}>
          <FileText className="h-4 w-4" /> Upload resume
        </Link>
      </div>

      {user.profile_completion_pct < 100 ? (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-brand-blue/30 bg-brand-blue/10 p-4">
          <div>
            <p className="text-sm font-medium text-foreground">
              Complete your onboarding profile ({user.profile_completion_pct}%)
            </p>
            <p className="text-xs text-muted-foreground">
              Adding skills, preferred roles, city, and expected CTC sharpens your transparent match scores.
            </p>
          </div>
          <Link href="/dashboard/settings" className={buttonClasses({ variant: "outline", size: "sm" })}>
            Finish profile <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      ) : null}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl border border-border bg-card p-5">
          <p className="text-xs font-medium text-muted-foreground">Profile Completion</p>
          <p className="mt-2 font-mono text-3xl font-semibold">{user.profile_completion_pct}%</p>
        </div>
        <div className="rounded-xl border border-border bg-card p-5">
          <p className="text-xs font-medium text-muted-foreground">Uploaded Resumes</p>
          <p className="mt-2 font-mono text-3xl font-semibold">{counts.resumes}</p>
        </div>
        <div className="rounded-xl border border-border bg-card p-5">
          <p className="text-xs font-medium text-muted-foreground">Tracked Applications</p>
          <p className="mt-2 font-mono text-3xl font-semibold">{counts.apps}</p>
        </div>
        <div className="rounded-xl border border-border bg-card p-5">
          <p className="text-xs font-medium text-muted-foreground">Current Plan</p>
          <p className="mt-2 text-2xl font-semibold text-brand-blue">{billing?.plan_name || "Free"}</p>
          <p className="mt-1 text-[11px] text-muted-foreground">
            ATS checks used: {billing?.usage?.ats_check ?? 0} / {billing?.limits?.ats_check ?? 3}
          </p>
        </div>
      </div>

      <section className="rounded-xl border border-border bg-card p-5">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="flex items-center gap-2 text-base font-semibold">
            <Sparkles className="h-4 w-4 text-brand-violet" />
            Top Personalized Matches
          </h2>
          <Link href="/dashboard/jobs" className="text-xs font-medium text-brand-blue hover:underline">
            View all jobs
          </Link>
        </div>

        {loading ? (
          <div className="space-y-3">
            {[1, 2, 3].map((i) => (
              <div key={i} className="h-16 animate-pulse rounded-lg bg-muted" />
            ))}
          </div>
        ) : recs.length === 0 ? (
          <p className="py-6 text-center text-sm text-muted-foreground">
            No recommendations yet. Add skills or upload a resume to see ranked roles.
          </p>
        ) : (
          <div className="divide-y divide-border">
            {recs.map((job) => (
              <div key={job.id} className="flex flex-wrap items-center justify-between gap-3 py-3.5">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-medium text-foreground">{job.title}</span>
                    {job.is_demo ? <Badge variant="demo">Demo Data</Badge> : null}
                  </div>
                  <p className="text-xs text-muted-foreground">
                    {job.company} · {job.location}
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <span className="font-mono text-lg font-semibold text-brand-blue">
                    {job.match?.total_score ?? 0}%
                  </span>
                  <Link href="/dashboard/jobs" className={buttonClasses({ variant: "outline", size: "sm" })}>
                    Details
                  </Link>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      <div className="grid gap-4 sm:grid-cols-3">
        <Link href="/dashboard/assistant" className="rounded-xl border border-border bg-card p-5 transition-colors hover:border-brand-blue/50">
          <MessageSquare className="h-5 w-5 text-brand-blue" />
          <h3 className="mt-3 text-sm font-semibold">Run Heuristic ATS Check</h3>
          <p className="mt-1 text-xs text-muted-foreground">Check completeness, keyword coverage, and grounded bullet rewrites.</p>
        </Link>
        <Link href="/dashboard/interviews" className="rounded-xl border border-border bg-card p-5 transition-colors hover:border-brand-blue/50">
          <Briefcase className="h-5 w-5 text-brand-violet" />
          <h3 className="mt-3 text-sm font-semibold">Practice Mock Interview</h3>
          <p className="mt-1 text-xs text-muted-foreground">Answer tailored technical &amp; HR prompts with rubric feedback.</p>
        </Link>
        <Link href="/dashboard/applications" className="rounded-xl border border-border bg-card p-5 transition-colors hover:border-brand-blue/50">
          <Kanban className="h-5 w-5 text-sky-500" />
          <h3 className="mt-3 text-sm font-semibold">Manage Application Board</h3>
          <p className="mt-1 text-xs text-muted-foreground">Kanban &amp; list views with follow-ups and CSV export.</p>
        </Link>
      </div>
    </div>
  );
}
