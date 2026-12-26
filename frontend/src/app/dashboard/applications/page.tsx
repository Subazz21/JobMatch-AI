"use client";

import * as React from "react";
import { Download, Plus, Trash2 } from "lucide-react";
import { apiFetch, getApiBase, getStoredToken } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

const STATUSES = ["saved", "applied", "shortlisted", "interview", "rejected", "offer"] as const;
type AppStatus = (typeof STATUSES)[number];

interface ApplicationItem {
  id: string;
  company_name: string;
  role_title: string;
  location: string;
  status: AppStatus;
  confirmed_submitted: boolean;
  notes: string;
  interview_date: string | null;
  follow_up_date: string | null;
}

export default function ApplicationsPage() {
  const [apps, setApps] = React.useState<ApplicationItem[]>([]);
  const [view, setView] = React.useState<"kanban" | "list">("kanban");
  const [company, setCompany] = React.useState("");
  const [role, setRole] = React.useState("");
  const [status, setStatus] = React.useState<AppStatus>("saved");
  const [confirmed, setConfirmed] = React.useState(false);
  const [error, setError] = React.useState("");

  const load = React.useCallback(async () => {
    const res = await apiFetch<{ applications: ApplicationItem[] }>("/applications");
    setApps(res.applications);
  }, []);

  React.useEffect(() => {
    void load();
  }, [load]);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await apiFetch("/applications", {
        method: "POST",
        body: JSON.stringify({
          company_name: company,
          role_title: role,
          status,
          confirmed_submitted: confirmed,
        }),
      });
      setCompany("");
      setRole("");
      setConfirmed(false);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not add application.");
    }
  };

  const moveStatus = async (item: ApplicationItem, nextStatus: AppStatus) => {
    setError("");
    try {
      await apiFetch(`/applications/${item.id}`, {
        method: "PATCH",
        body: JSON.stringify({
          status: nextStatus,
          confirmed_submitted:
            nextStatus === "saved" ? item.confirmed_submitted : true,
        }),
      });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Status update failed.");
    }
  };

  const removeApp = async (id: string) => {
    await apiFetch(`/applications/${id}`, { method: "DELETE" });
    await load();
  };

  const exportCsv = async () => {
    const token = getStoredToken();
    const resp = await fetch(`${getApiBase()}/applications/export/csv`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    const text = await resp.text();
    const blob = new Blob([text], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "jobmatch_applications.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Application Tracker</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Jobs are only marked applied once you explicitly confirm external submission.
          </p>
        </div>
        <div className="flex gap-2">
          <Button size="sm" variant={view === "kanban" ? "primary" : "outline"} onClick={() => setView("kanban")}>Kanban</Button>
          <Button size="sm" variant={view === "list" ? "primary" : "outline"} onClick={() => setView("list")}>List</Button>
          <Button size="sm" variant="outline" onClick={exportCsv}>
            <Download className="h-3.5 w-3.5" /> CSV
          </Button>
        </div>
      </div>

      {error ? (
        <div role="alert" className="rounded-lg border border-red-500/40 bg-red-500/10 p-3 text-xs text-red-500">{error}</div>
      ) : null}

      <form onSubmit={handleAdd} className="grid gap-3 rounded-xl border border-border bg-card p-4 sm:grid-cols-12 sm:items-end">
        <div className="sm:col-span-3">
          <label className="block text-xs font-medium">Company</label>
          <input required value={company} onChange={(e) => setCompany(e.target.value)} placeholder="Company name" className="mt-1 h-9 w-full rounded-md border border-border bg-background px-3 text-sm" />
        </div>
        <div className="sm:col-span-3">
          <label className="block text-xs font-medium">Role</label>
          <input required value={role} onChange={(e) => setRole(e.target.value)} placeholder="Role title" className="mt-1 h-9 w-full rounded-md border border-border bg-background px-3 text-sm" />
        </div>
        <div className="sm:col-span-2">
          <label className="block text-xs font-medium">Status</label>
          <select value={status} onChange={(e) => setStatus(e.target.value as AppStatus)} className="mt-1 h-9 w-full rounded-md border border-border bg-background px-2 text-sm">
            {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
        </div>
        <label className="flex items-center gap-1.5 text-xs sm:col-span-2 h-9">
          <input type="checkbox" checked={confirmed} onChange={(e) => setConfirmed(e.target.checked)} className="h-4 w-4 accent-brand-blue" />
          Submitted externally
        </label>
        <Button type="submit" size="sm" className="sm:col-span-2 h-9">
          <Plus className="h-4 w-4" /> Add
        </Button>
      </form>

      {view === "kanban" ? (
        <div className="grid gap-3 md:grid-cols-3 lg:grid-cols-6">
          {STATUSES.map((col) => {
            const colItems = apps.filter((a) => a.status === col);
            return (
              <div key={col} className="rounded-xl border border-border bg-muted/30 p-3 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wide">{col}</span>
                  <Badge variant="default">{colItems.length}</Badge>
                </div>
                {colItems.length === 0 ? (
                  <p className="py-4 text-center text-[11px] text-muted-foreground">Empty</p>
                ) : (
                  colItems.map((item) => (
                    <div key={item.id} className="rounded-lg border border-border bg-card p-2.5 text-xs space-y-2">
                      <p className="font-medium text-foreground">{item.role_title}</p>
                      <p className="text-muted-foreground">{item.company_name}</p>
                      <div className="flex items-center justify-between gap-1">
                        <select
                          aria-label={`Move ${item.role_title}`}
                          value={item.status}
                          onChange={(e) => moveStatus(item, e.target.value as AppStatus)}
                          className="h-7 rounded border border-border bg-background px-1 text-[11px]"
                        >
                          {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
                        </select>
                        <button type="button" onClick={() => removeApp(item.id)} aria-label="Delete application" className="p-1 text-muted-foreground hover:text-red-500">
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </div>
                  ))
                )}
              </div>
            );
          })}
        </div>
      ) : (
        <div className="overflow-x-auto rounded-xl border border-border bg-card">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-border bg-muted/40">
              <tr>
                <th className="p-3 font-medium">Company</th>
                <th className="p-3 font-medium">Role</th>
                <th className="p-3 font-medium">Status</th>
                <th className="p-3 font-medium">Confirmed</th>
                <th className="p-3 font-medium">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {apps.map((item) => (
                <tr key={item.id}>
                  <td className="p-3">{item.company_name}</td>
                  <td className="p-3 font-medium">{item.role_title}</td>
                  <td className="p-3"><Badge variant="accent">{item.status}</Badge></td>
                  <td className="p-3">{item.confirmed_submitted ? "Yes" : "Saved only"}</td>
                  <td className="p-3">
                    <button type="button" onClick={() => removeApp(item.id)} className="text-red-500 hover:underline">Delete</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
