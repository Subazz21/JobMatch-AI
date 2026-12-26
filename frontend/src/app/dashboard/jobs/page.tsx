"use client";

import * as React from "react";
import { Bookmark, CheckCircle2, ExternalLink, Search } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

interface MatchComponent {
  score: number;
  weight: number;
  weighted: number;
}

interface JobItem {
  id: string;
  title: string;
  company: string;
  location: string;
  work_mode: string;
  employment_type: string;
  experience_min: number;
  experience_max: number;
  salary_min_inr: number | null;
  salary_max_inr: number | null;
  description: string;
  required_skills: string[];
  preferred_skills: string[];
  apply_url: string | null;
  source_name: string;
  is_demo: boolean;
  is_saved: boolean;
  match?: {
    total_score: number;
    matched_skills: string[];
    missing_skills: string[];
    reasons: string[];
    breakdown: {
      components: Record<string, MatchComponent>;
      fairness_note: string;
    };
  };
}

function formatInr(min: number | null, max: number | null): string {
  if (!min && !max) return "Not disclosed";
  const fmt = (v: number) => `₹${(v / 100000).toFixed(1)}L`;
  if (min && max) return `${fmt(min)} – ${fmt(max)} / yr`;
  return min ? `${fmt(min)}+` : `Up to ${fmt(max!)}`;
}

export default function JobsPage() {
  const [jobs, setJobs] = React.useState<JobItem[]>([]);
  const [loading, setLoading] = React.useState(true);
  const [q, setQ] = React.useState("");
  const [workMode, setWorkMode] = React.useState("");
  const [empType, setEmpType] = React.useState("");
  const [savedOnly, setSavedOnly] = React.useState(false);
  const [expandedId, setExpandedId] = React.useState<string | null>(null);
  const [notice, setNotice] = React.useState("");

  const loadJobs = React.useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (q.trim()) params.set("q", q.trim());
      if (workMode) params.set("work_mode", workMode);
      if (empType) params.set("employment_type", empType);
      if (savedOnly) params.set("saved_only", "true");
      params.set("page_size", "25");
      const data = await apiFetch<{ items: JobItem[] }>(`/jobs?${params.toString()}`);
      const sorted = [...data.items].sort(
        (a, b) => (b.match?.total_score ?? 0) - (a.match?.total_score ?? 0)
      );
      setJobs(sorted);
    } finally {
      setLoading(false);
    }
  }, [q, workMode, empType, savedOnly]);

  React.useEffect(() => {
    void loadJobs();
  }, [loadJobs]);

  const toggleSave = async (jobId: string) => {
    const res = await apiFetch<{ saved: boolean }>(`/jobs/${jobId}/save`, { method: "POST" });
    setJobs((prev) => prev.map((j) => (j.id === jobId ? { ...j, is_saved: res.saved } : j)));
  };

  const trackAsSaved = async (job: JobItem) => {
    await apiFetch("/applications", {
      method: "POST",
      body: JSON.stringify({
        job_id: job.id,
        company_name: job.company,
        role_title: job.title,
        location: job.location,
        status: "saved",
        confirmed_submitted: false,
        external_url: job.apply_url || "",
      }),
    });
    setNotice(`Added "${job.title}" to your Application Tracker (status: saved).`);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Job Discovery &amp; Hybrid Matches</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Demo listings use fictional employers and are labeled clearly. Match scores show exact weights and exclude protected attributes.
        </p>
      </div>

      {notice ? (
        <div className="flex items-center gap-2 rounded-lg border border-emerald-500/40 bg-emerald-500/10 p-3 text-xs text-emerald-600 dark:text-emerald-400">
          <CheckCircle2 className="h-4 w-4" /> {notice}
        </div>
      ) : null}

      <div className="grid gap-3 rounded-xl border border-border bg-card p-4 sm:grid-cols-12">
        <div className="relative sm:col-span-5">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search role, skill, or company..."
            className="h-9 w-full rounded-md border border-border bg-background pl-9 pr-3 text-sm"
          />
        </div>
        <select value={workMode} onChange={(e) => setWorkMode(e.target.value)} className="h-9 rounded-md border border-border bg-background px-2 text-sm sm:col-span-2">
          <option value="">All modes</option>
          <option value="remote">Remote</option>
          <option value="hybrid">Hybrid</option>
          <option value="onsite">Onsite</option>
        </select>
        <select value={empType} onChange={(e) => setEmpType(e.target.value)} className="h-9 rounded-md border border-border bg-background px-2 text-sm sm:col-span-3">
          <option value="">All types</option>
          <option value="full_time">Full-time</option>
          <option value="internship">Internship</option>
          <option value="contract">Contract</option>
        </select>
        <label className="flex items-center gap-2 text-xs font-medium sm:col-span-2">
          <input type="checkbox" checked={savedOnly} onChange={(e) => setSavedOnly(e.target.checked)} className="h-4 w-4 accent-brand-blue" />
          Saved only
        </label>
      </div>

      {loading ? (
        <div className="space-y-3">
          {[1, 2, 3].map((i) => <div key={i} className="h-28 animate-pulse rounded-xl bg-muted" />)}
        </div>
      ) : jobs.length === 0 ? (
        <div className="rounded-xl border border-dashed border-border bg-card p-10 text-center text-sm text-muted-foreground">
          No jobs match the current filters.
        </div>
      ) : (
        <div className="space-y-4">
          {jobs.map((job) => {
            const expanded = expandedId === job.id;
            return (
              <article key={job.id} className="rounded-xl border border-border bg-card p-5 space-y-3">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <h2 className="text-base font-semibold text-foreground">{job.title}</h2>
                      {job.is_demo ? <Badge variant="demo">Demo Data</Badge> : null}
                      <Badge variant="outline">{job.work_mode}</Badge>
                      <Badge variant="outline">{job.employment_type.replace("_", " ")}</Badge>
                    </div>
                    <p className="mt-1 text-xs text-muted-foreground">
                      {job.company} · {job.location} · {job.experience_min}–{job.experience_max} yrs · {formatInr(job.salary_min_inr, job.salary_max_inr)}
                    </p>
                  </div>
                  <div className="text-right">
                    <div className="font-mono text-2xl font-semibold text-brand-blue">
                      {job.match?.total_score ?? 0}%
                    </div>
                    <p className="text-[11px] text-muted-foreground">Hybrid Match</p>
                  </div>
                </div>

                <p className="text-sm text-muted-foreground">{job.description}</p>

                <div className="flex flex-wrap gap-1.5">
                  {job.match?.matched_skills.slice(0, 6).map((s) => (
                    <Badge key={s} variant="accent">✓ {s}</Badge>
                  ))}
                  {job.match?.missing_skills.slice(0, 4).map((s) => (
                    <Badge key={s} variant="outline">Missing: {s}</Badge>
                  ))}
                </div>

                <div className="flex flex-wrap items-center gap-2 border-t border-border pt-3">
                  <Button size="sm" variant="secondary" onClick={() => setExpandedId(expanded ? null : job.id)}>
                    {expanded ? "Hide breakdown" : "Inspect score breakdown"}
                  </Button>
                  <Button size="sm" variant="outline" onClick={() => trackAsSaved(job)}>
                    Track application
                  </Button>
                  <Button size="sm" variant="ghost" onClick={() => toggleSave(job.id)}>
                    <Bookmark className={`h-4 w-4 ${job.is_saved ? "fill-brand-blue text-brand-blue" : ""}`} />
                    {job.is_saved ? "Saved" : "Save"}
                  </Button>
                  {job.apply_url ? (
                    <a href={job.apply_url} target="_blank" rel="noopener noreferrer" className="ml-auto inline-flex items-center gap-1 text-xs font-medium text-brand-blue hover:underline">
                      Apply externally <ExternalLink className="h-3.5 w-3.5" />
                    </a>
                  ) : (
                    <span className="ml-auto text-[11px] text-muted-foreground">{job.source_name}</span>
                  )}
                </div>

                {expanded && job.match ? (
                  <div className="rounded-lg border border-border bg-muted/40 p-4 text-xs space-y-3">
                    <div className="grid gap-2 sm:grid-cols-5">
                      {Object.entries(job.match.breakdown.components).map(([key, c]) => (
                        <div key={key} className="rounded-md border border-border bg-card p-2">
                          <p className="capitalize font-medium text-foreground">{key} ({Math.round(c.weight * 100)}%)</p>
                          <p className="font-mono text-sm font-semibold text-brand-blue">{c.score}/100</p>
                        </div>
                      ))}
                    </div>
                    <ul className="list-disc pl-5 text-muted-foreground space-y-1">
                      {job.match.reasons.map((reason) => <li key={reason}>{reason}</li>)}
                    </ul>
                    <p className="text-[11px] text-muted-foreground">{job.match.breakdown.fairness_note}</p>
                  </div>
                ) : null}
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
}
