"use client";

import * as React from "react";
import { AlertTriangle, CheckCircle2, FileText, Loader2, Star, Trash2, Upload } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

interface ResumeItem {
  id: string;
  original_filename: string;
  file_size_bytes: number;
  extracted_skills: string[];
  parsed_json: {
    contact?: { email?: string; phone?: string; github_url?: string; linkedin_url?: string };
    education?: Array<{ raw?: string }>;
    projects?: string[];
    experience?: string[];
    certifications?: string[];
  };
  parser_used: string;
  confidence_score: number;
  warnings: string[];
  is_scanned_warning: boolean;
  is_primary: boolean;
  created_at: string;
}

export default function ResumesPage() {
  const [resumes, setResumes] = React.useState<ResumeItem[]>([]);
  const [loading, setLoading] = React.useState(true);
  const [uploading, setUploading] = React.useState(false);
  const [message, setMessage] = React.useState("");
  const [error, setError] = React.useState("");
  const [editingSkills, setEditingSkills] = React.useState<Record<string, string>>({});

  const load = React.useCallback(async () => {
    try {
      const data = await apiFetch<{ resumes: ResumeItem[] }>("/resumes");
      setResumes(data.resumes);
      const map: Record<string, string> = {};
      data.resumes.forEach((r) => {
        map[r.id] = r.extracted_skills.join(", ");
      });
      setEditingSkills(map);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load resumes.");
    } finally {
      setLoading(false);
    }
  }, []);

  React.useEffect(() => {
    void load();
  }, [load]);

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setError("");
    setMessage("");
    try {
      const form = new FormData();
      form.append("file", file);
      const res = await apiFetch<{ duplicate_detected: boolean; message?: string }>("/resumes/upload", {
        method: "POST",
        body: form,
      });
      setMessage(
        res.duplicate_detected
          ? res.message || "Duplicate resume detected — reused existing upload."
          : "Resume uploaded and parsed cleanly."
      );
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const handleSaveSkills = async (id: string) => {
    const skills = (editingSkills[id] || "").split(",").map((s) => s.trim()).filter(Boolean);
    try {
      await apiFetch(`/resumes/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ skills }),
      });
      setMessage("Extracted skills updated and match cache refreshed.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Update failed.");
    }
  };

  const handleSetPrimary = async (id: string) => {
    await apiFetch(`/resumes/${id}`, { method: "PATCH", body: JSON.stringify({ is_primary: true }) });
    await load();
  };

  const handleDelete = async (id: string) => {
    await apiFetch(`/resumes/${id}`, { method: "DELETE" });
    await load();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Resume Intelligence</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Upload PDF or DOCX (max 5 MB). Verified by magic bytes; never fabricates missing sections.
          </p>
        </div>

        <label className="inline-flex cursor-pointer items-center gap-2 rounded-md bg-brand-blue px-4 py-2 text-sm font-medium text-white hover:bg-blue-600">
          {uploading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Upload className="h-4 w-4" />}
          <span>{uploading ? "Parsing..." : "Upload PDF / DOCX"}</span>
          <input type="file" accept=".pdf,.docx" className="hidden" onChange={handleUpload} disabled={uploading} />
        </label>
      </div>

      {error ? (
        <div role="alert" className="rounded-lg border border-red-500/40 bg-red-500/10 p-3 text-xs text-red-500">{error}</div>
      ) : null}
      {message ? (
        <div className="flex items-center gap-2 rounded-lg border border-emerald-500/40 bg-emerald-500/10 p-3 text-xs text-emerald-600 dark:text-emerald-400">
          <CheckCircle2 className="h-4 w-4" /> {message}
        </div>
      ) : null}

      {loading ? (
        <div className="h-32 animate-pulse rounded-xl bg-muted" />
      ) : resumes.length === 0 ? (
        <div className="rounded-xl border border-dashed border-border bg-card p-10 text-center">
          <FileText className="mx-auto h-8 w-8 text-muted-foreground" />
          <p className="mt-3 text-sm font-medium">No resumes uploaded yet</p>
          <p className="mt-1 text-xs text-muted-foreground">Upload a text-based PDF or DOCX to extract skills, education, projects, and contact info.</p>
        </div>
      ) : (
        <div className="space-y-4">
          {resumes.map((r) => (
            <div key={r.id} className="rounded-xl border border-border bg-card p-5 space-y-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-semibold text-foreground">{r.original_filename}</span>
                    {r.is_primary ? <Badge variant="accent">Primary</Badge> : null}
                    <Badge variant="outline">{r.parser_used}</Badge>
                    <Badge variant="default">Confidence: {r.confidence_score}%</Badge>
                  </div>
                  <p className="mt-1 text-xs text-muted-foreground">
                    {(r.file_size_bytes / 1024).toFixed(1)} KB · Uploaded {new Date(r.created_at).toLocaleDateString()}
                  </p>
                </div>
                <div className="flex gap-2">
                  {!r.is_primary ? (
                    <Button size="sm" variant="outline" onClick={() => handleSetPrimary(r.id)}>
                      <Star className="h-3.5 w-3.5" /> Set primary
                    </Button>
                  ) : null}
                  <Button size="sm" variant="ghost" onClick={() => handleDelete(r.id)} aria-label="Delete resume">
                    <Trash2 className="h-4 w-4 text-red-500" />
                  </Button>
                </div>
              </div>

              {r.warnings.length > 0 ? (
                <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-700 dark:text-amber-300 space-y-1">
                  <div className="flex items-center gap-1.5 font-medium">
                    <AlertTriangle className="h-3.5 w-3.5" />
                    {r.is_scanned_warning ? "Scanned / Low-Text Warning" : "Missing Information Warnings"}
                  </div>
                  <ul className="list-disc pl-5 space-y-0.5">
                    {r.warnings.map((w) => <li key={w}>{w}</li>)}
                  </ul>
                </div>
              ) : null}

              <div>
                <label className="block text-xs font-medium text-foreground">
                  Extracted Skills (edit to correct parser output)
                </label>
                <div className="mt-1.5 flex flex-wrap gap-2">
                  <input
                    value={editingSkills[r.id] || ""}
                    onChange={(e) => setEditingSkills((prev) => ({ ...prev, [r.id]: e.target.value }))}
                    className="h-9 min-w-[220px] flex-1 rounded-md border border-border bg-background px-3 text-xs"
                  />
                  <Button size="sm" variant="secondary" onClick={() => handleSaveSkills(r.id)}>
                    Save corrections
                  </Button>
                </div>
              </div>

              <div className="grid gap-3 text-xs text-muted-foreground sm:grid-cols-2">
                <div className="rounded-lg border border-border/70 bg-muted/30 p-3">
                  <p className="font-medium text-foreground">Contact &amp; Education</p>
                  <p className="mt-1">Email: {r.parsed_json.contact?.email || "Not detected"}</p>
                  <p>Phone: {r.parsed_json.contact?.phone || "Not detected"}</p>
                  <p>Education entries: {r.parsed_json.education?.length || 0}</p>
                </div>
                <div className="rounded-lg border border-border/70 bg-muted/30 p-3">
                  <p className="font-medium text-foreground">Extracted Sections</p>
                  <p className="mt-1">Experience bullets: {r.parsed_json.experience?.length || 0}</p>
                  <p>Projects: {r.parsed_json.projects?.length || 0}</p>
                  <p>Certifications: {r.parsed_json.certifications?.length || 0}</p>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
