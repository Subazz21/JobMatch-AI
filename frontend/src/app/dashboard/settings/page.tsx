"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import { AlertCircle, CheckCircle2, Download, Loader2, Trash2 } from "lucide-react";
import { useAuth } from "@/components/auth-context";
import { apiFetch } from "@/lib/api";
import { Button } from "@/components/ui/button";

export default function SettingsPage() {
  const router = useRouter();
  const { user, refreshMe, logout } = useAuth();
  const [fullName, setFullName] = React.useState("");
  const [candidateType, setCandidateType] = React.useState<"fresher" | "experienced">("fresher");
  const [city, setCity] = React.useState("");
  const [degree, setDegree] = React.useState("");
  const [branch, setBranch] = React.useState("");
  const [gradYear, setGradYear] = React.useState("");
  const [skillsText, setSkillsText] = React.useState("");
  const [expYears, setExpYears] = React.useState("0");
  const [rolesText, setRolesText] = React.useState("");
  const [locsText, setLocsText] = React.useState("");
  const [workMode, setWorkMode] = React.useState<"any" | "remote" | "hybrid" | "onsite">("any");
  const [salaryMin, setSalaryMin] = React.useState("");
  const [salaryMax, setSalaryMax] = React.useState("");
  const [github, setGithub] = React.useState("");
  const [linkedin, setLinkedin] = React.useState("");
  const [dataConsent, setDataConsent] = React.useState(true);
  const [analyticsConsent, setAnalyticsConsent] = React.useState(false);

  const [saving, setSaving] = React.useState(false);
  const [savedMsg, setSavedMsg] = React.useState("");
  const [error, setError] = React.useState("");
  const [confirmDelete, setConfirmDelete] = React.useState(false);

  React.useEffect(() => {
    if (!user) return;
    setFullName(user.full_name || "");
    setCandidateType(user.candidate_type || "fresher");
    setCity(user.current_city || "");
    setDegree(user.education?.degree || "");
    setBranch(user.education?.branch || "");
    setGradYear(user.education?.graduation_year || "");
    setSkillsText((user.skills || []).join(", "));
    setExpYears(String(user.experience_years ?? 0));
    setRolesText((user.preferred_roles || []).join(", "));
    setLocsText((user.preferred_locations || []).join(", "));
    setWorkMode(user.work_mode_pref || "any");
    setSalaryMin(user.expected_salary_min_inr ? String(user.expected_salary_min_inr) : "");
    setSalaryMax(user.expected_salary_max_inr ? String(user.expected_salary_max_inr) : "");
    setGithub(user.github_url || "");
    setLinkedin(user.linkedin_url || "");
    setDataConsent(user.data_processing_consent);
    setAnalyticsConsent(user.analytics_consent);
  }, [user]);

  const splitCsv = (val: string) =>
    val.split(",").map((s) => s.trim()).filter(Boolean);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    setSavedMsg("");
    try {
      await apiFetch("/auth/me", {
        method: "PATCH",
        body: JSON.stringify({
          full_name: fullName,
          candidate_type: candidateType,
          current_city: city,
          education: { degree, branch, graduation_year: gradYear },
          skills: splitCsv(skillsText),
          experience_years: Number(expYears) || 0,
          preferred_roles: splitCsv(rolesText),
          preferred_locations: splitCsv(locsText),
          work_mode_pref: workMode,
          expected_salary_min_inr: salaryMin ? Number(salaryMin) : null,
          expected_salary_max_inr: salaryMax ? Number(salaryMax) : null,
          github_url: github,
          linkedin_url: linkedin,
          onboarding_completed: true,
          data_processing_consent: dataConsent,
          analytics_consent: analyticsConsent,
        }),
      });
      await refreshMe();
      setSavedMsg("Profile saved and match scores refreshed.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save profile.");
    } finally {
      setSaving(false);
    }
  };

  const handleExport = async () => {
    try {
      const data = await apiFetch<unknown>("/auth/export");
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "jobmatch_my_data.json";
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Export failed.");
    }
  };

  const handleDeleteAccount = async () => {
    try {
      await apiFetch("/auth/account", { method: "DELETE" });
      await logout();
      router.replace("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Account deletion failed.");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Onboarding, Profile &amp; Privacy</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Protected attributes (gender, age, caste, religion, college tier) are never collected or scored.
        </p>
      </div>

      <form onSubmit={handleSave} className="space-y-5 rounded-xl border border-border bg-card p-6">
        {error ? (
          <div role="alert" className="flex items-center gap-2 rounded-lg border border-red-500/40 bg-red-500/10 p-3 text-xs text-red-500">
            <AlertCircle className="h-4 w-4 shrink-0" /> {error}
          </div>
        ) : null}
        {savedMsg ? (
          <div className="flex items-center gap-2 rounded-lg border border-emerald-500/40 bg-emerald-500/10 p-3 text-xs text-emerald-600 dark:text-emerald-400">
            <CheckCircle2 className="h-4 w-4 shrink-0" /> {savedMsg}
          </div>
        ) : null}

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="block text-xs font-medium">Full name</label>
            <input value={fullName} onChange={(e) => setFullName(e.target.value)} className="mt-1 h-10 w-full rounded-md border border-border bg-background px-3 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-medium">Candidate type</label>
            <select value={candidateType} onChange={(e) => setCandidateType(e.target.value as "fresher" | "experienced")} className="mt-1 h-10 w-full rounded-md border border-border bg-background px-3 text-sm">
              <option value="fresher">Fresher / Final-year Student</option>
              <option value="experienced">Experienced Candidate</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium">Current city</label>
            <input value={city} onChange={(e) => setCity(e.target.value)} placeholder="Bengaluru" className="mt-1 h-10 w-full rounded-md border border-border bg-background px-3 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-medium">Experience (years)</label>
            <input type="number" step="0.5" min="0" max="40" value={expYears} onChange={(e) => setExpYears(e.target.value)} className="mt-1 h-10 w-full rounded-md border border-border bg-background px-3 text-sm" />
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-3">
          <div>
            <label className="block text-xs font-medium">Degree</label>
            <input value={degree} onChange={(e) => setDegree(e.target.value)} placeholder="B.Tech / BCA / MCA" className="mt-1 h-10 w-full rounded-md border border-border bg-background px-3 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-medium">Branch / Major</label>
            <input value={branch} onChange={(e) => setBranch(e.target.value)} placeholder="Computer Science" className="mt-1 h-10 w-full rounded-md border border-border bg-background px-3 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-medium">Graduation year</label>
            <input value={gradYear} onChange={(e) => setGradYear(e.target.value)} placeholder="2026" className="mt-1 h-10 w-full rounded-md border border-border bg-background px-3 text-sm" />
          </div>
        </div>

        <div>
          <label className="block text-xs font-medium">Skills (comma-separated)</label>
          <input value={skillsText} onChange={(e) => setSkillsText(e.target.value)} placeholder="Python, SQL, FastAPI, Git, React" className="mt-1 h-10 w-full rounded-md border border-border bg-background px-3 text-sm" />
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="block text-xs font-medium">Preferred roles (comma-separated)</label>
            <input value={rolesText} onChange={(e) => setRolesText(e.target.value)} placeholder="Backend Developer, Full Stack" className="mt-1 h-10 w-full rounded-md border border-border bg-background px-3 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-medium">Preferred locations (comma-separated)</label>
            <input value={locsText} onChange={(e) => setLocsText(e.target.value)} placeholder="Bengaluru, Hyderabad, Remote India" className="mt-1 h-10 w-full rounded-md border border-border bg-background px-3 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-medium">Work mode preference</label>
            <select value={workMode} onChange={(e) => setWorkMode(e.target.value as "any" | "remote" | "hybrid" | "onsite")} className="mt-1 h-10 w-full rounded-md border border-border bg-background px-3 text-sm">
              <option value="any">Any</option>
              <option value="remote">Remote</option>
              <option value="hybrid">Hybrid</option>
              <option value="onsite">Onsite</option>
            </select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium">Min CTC (INR/yr)</label>
              <input type="number" min="0" value={salaryMin} onChange={(e) => setSalaryMin(e.target.value)} placeholder="400000" className="mt-1 h-10 w-full rounded-md border border-border bg-background px-3 text-sm" />
            </div>
            <div>
              <label className="block text-xs font-medium">Max CTC (INR/yr)</label>
              <input type="number" min="0" value={salaryMax} onChange={(e) => setSalaryMax(e.target.value)} placeholder="800000" className="mt-1 h-10 w-full rounded-md border border-border bg-background px-3 text-sm" />
            </div>
          </div>
          <div>
            <label className="block text-xs font-medium">GitHub URL</label>
            <input value={github} onChange={(e) => setGithub(e.target.value)} placeholder="https://github.com/username" className="mt-1 h-10 w-full rounded-md border border-border bg-background px-3 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-medium">LinkedIn URL</label>
            <input value={linkedin} onChange={(e) => setLinkedin(e.target.value)} placeholder="https://linkedin.com/in/username" className="mt-1 h-10 w-full rounded-md border border-border bg-background px-3 text-sm" />
          </div>
        </div>

        <div className="space-y-2 border-t border-border pt-4 text-xs">
          <label className="flex items-center gap-2">
            <input type="checkbox" checked={dataConsent} onChange={(e) => setDataConsent(e.target.checked)} className="h-4 w-4 accent-brand-blue" />
            <span>Consent to profile and resume processing for matching &amp; ATS analysis.</span>
          </label>
          <label className="flex items-center gap-2">
            <input type="checkbox" checked={analyticsConsent} onChange={(e) => setAnalyticsConsent(e.target.checked)} className="h-4 w-4 accent-brand-blue" />
            <span>Allow anonymized product usage analytics (never includes resume content).</span>
          </label>
        </div>

        <Button type="submit" disabled={saving}>
          {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
          Save profile &amp; complete onboarding
        </Button>
      </form>

      <div className="rounded-xl border border-border bg-card p-6 space-y-4">
        <h2 className="text-base font-semibold">Data Export &amp; Account Deletion</h2>
        <div className="flex flex-wrap gap-3">
          <Button variant="outline" onClick={handleExport}>
            <Download className="h-4 w-4" /> Export my data (JSON)
          </Button>
          {!confirmDelete ? (
            <Button variant="outline" className="border-red-500/40 text-red-500 hover:bg-red-500/10" onClick={() => setConfirmDelete(true)}>
              <Trash2 className="h-4 w-4" /> Delete account permanently
            </Button>
          ) : (
            <div className="flex flex-wrap items-center gap-2 rounded-lg border border-red-500/40 bg-red-500/10 px-3 py-2 text-xs">
              <span className="text-red-500">This permanently deletes your profile, resumes, and records.</span>
              <Button size="sm" className="bg-red-600 hover:bg-red-700" onClick={handleDeleteAccount}>
                Confirm delete
              </Button>
              <Button size="sm" variant="ghost" onClick={() => setConfirmDelete(false)}>
                Cancel
              </Button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
