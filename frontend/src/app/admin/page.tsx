"use client";

import * as React from "react";
import { RefreshCw, Shield } from "lucide-react";
import { DashboardShell } from "@/components/dashboard/shell";
import { useAuth } from "@/components/auth-context";
import { apiFetch } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

interface Metrics {
  total_users: number;
  total_resumes_count_only: number;
  active_jobs: number;
  total_applications_tracked: number;
  active_paid_subscriptions: number;
  test_mode_revenue_inr: number;
  total_ai_and_analysis_requests: number;
  estimated_ai_cost_usd: number;
  logged_errors: number;
}

interface AdminUser {
  id: string;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
  profile_completion_pct: number;
}

interface FlagItem {
  key: string;
  description: string;
  enabled: boolean;
}

interface SyncSource {
  provider_key: string;
  display_name: string;
  is_demo: boolean;
  last_synced_at: string | null;
}

function AdminContent() {
  const { user } = useAuth();
  const [metrics, setMetrics] = React.useState<Metrics | null>(null);
  const [users, setUsers] = React.useState<AdminUser[]>([]);
  const [flags, setFlags] = React.useState<FlagItem[]>([]);
  const [sources, setSources] = React.useState<SyncSource[]>([]);
  const [msg, setMsg] = React.useState("");
  const [error, setError] = React.useState("");

  const load = React.useCallback(async () => {
    try {
      const [ov, uRes, fRes, jRes] = await Promise.all([
        apiFetch<{ metrics: Metrics }>("/admin/overview"),
        apiFetch<{ users: AdminUser[] }>("/admin/users"),
        apiFetch<{ flags: FlagItem[] }>("/admin/flags"),
        apiFetch<{ sources: SyncSource[] }>("/admin/job-sources"),
      ]);
      setMetrics(ov.metrics);
      setUsers(uRes.users);
      setFlags(fRes.flags);
      setSources(jRes.sources);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Admin access required.");
    }
  }, []);

  React.useEffect(() => {
    if (user?.role === "admin") void load();
  }, [user, load]);

  if (user?.role !== "admin") {
    return (
      <div className="rounded-xl border border-red-500/40 bg-red-500/10 p-8 text-center text-sm text-red-500">
        Administrator privileges are required to view this console.
      </div>
    );
  }

  const toggleFlag = async (f: FlagItem) => {
    await apiFetch(`/admin/flags/${f.key}`, {
      method: "PATCH",
      body: JSON.stringify({ enabled: !f.enabled }),
    });
    setMsg(`Flag "${f.key}" updated.`);
    await load();
  };

  const syncProvider = async (key: string) => {
    const res = await apiFetch<{ status: string; added: number; updated: number }>(
      `/admin/job-sources/${key}/sync`,
      { method: "POST" }
    );
    setMsg(`Synced "${key}": ${res.status} (added ${res.added}, updated ${res.updated}).`);
    await load();
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-2.5">
        <Shield className="h-6 w-6 text-brand-violet" />
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Admin Console</h1>
          <p className="text-xs text-muted-foreground">Private resume contents are strictly excluded from analytics.</p>
        </div>
      </div>

      {error ? <div className="rounded-lg border border-red-500/40 bg-red-500/10 p-3 text-xs text-red-500">{error}</div> : null}
      {msg ? <div className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 p-3 text-xs text-emerald-600 dark:text-emerald-400">{msg}</div> : null}

      {metrics ? (
        <div className="grid gap-3 sm:grid-cols-3 lg:grid-cols-5">
          {[
            ["Users", metrics.total_users],
            ["Resumes (count)", metrics.total_resumes_count_only],
            ["Active Jobs", metrics.active_jobs],
            ["AI Requests", metrics.total_ai_and_analysis_requests],
            ["Test Rev (₹)", metrics.test_mode_revenue_inr],
          ].map(([label, val]) => (
            <div key={String(label)} className="rounded-xl border border-border bg-card p-4">
              <p className="text-xs text-muted-foreground">{label}</p>
              <p className="mt-1 font-mono text-2xl font-semibold">{val}</p>
            </div>
          ))}
        </div>
      ) : null}

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="rounded-xl border border-border bg-card p-5 space-y-3">
          <h2 className="text-base font-semibold">Job Sources</h2>
          {sources.map((s) => (
            <div key={s.provider_key} className="flex items-center justify-between gap-2 rounded-lg border border-border p-3 text-xs">
              <div>
                <p className="font-medium">{s.display_name} {s.is_demo ? <Badge variant="demo" className="ml-1">Demo</Badge> : null}</p>
                <p className="text-muted-foreground">Key: {s.provider_key}</p>
              </div>
              <Button size="sm" variant="outline" onClick={() => syncProvider(s.provider_key)}>
                <RefreshCw className="h-3.5 w-3.5" /> Sync
              </Button>
            </div>
          ))}
        </section>

        <section className="rounded-xl border border-border bg-card p-5 space-y-3">
          <h2 className="text-base font-semibold">Feature Flags</h2>
          {flags.map((f) => (
            <div key={f.key} className="flex items-center justify-between gap-2 rounded-lg border border-border p-3 text-xs">
              <div>
                <p className="font-mono font-medium">{f.key}</p>
                <p className="text-muted-foreground">{f.description}</p>
              </div>
              <Button size="sm" variant={f.enabled ? "primary" : "outline"} onClick={() => toggleFlag(f)}>
                {f.enabled ? "Enabled" : "Disabled"}
              </Button>
            </div>
          ))}
        </section>
      </div>

      <section className="overflow-x-auto rounded-xl border border-border bg-card">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-border bg-muted/40">
            <tr>
              <th className="p-3 font-medium">Email</th>
              <th className="p-3 font-medium">Name</th>
              <th className="p-3 font-medium">Role</th>
              <th className="p-3 font-medium">Profile %</th>
              <th className="p-3 font-medium">Active</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {users.map((u) => (
              <tr key={u.id}>
                <td className="p-3">{u.email}</td>
                <td className="p-3">{u.full_name}</td>
                <td className="p-3"><Badge variant={u.role === "admin" ? "accent" : "default"}>{u.role}</Badge></td>
                <td className="p-3 font-mono">{u.profile_completion_pct}%</td>
                <td className="p-3">{u.is_active ? "Yes" : "No"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}

export default function AdminPage() {
  return (
    <DashboardShell>
      <AdminContent />
    </DashboardShell>
  );
}
