"use client";

import * as React from "react";
import { Loader2, MessagesSquare } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

interface Question {
  id: string;
  category: string;
  difficulty: string;
  question: string;
  rubric_points: string[];
}

interface Evaluation {
  score_out_of_10: number;
  strengths: string[];
  improvements: string[];
}

interface Session {
  id: string;
  target_role: string;
  difficulty: string;
  overall_score: number | null;
  questions: Question[];
  answers: Record<string, string>;
  evaluations: Record<string, Evaluation>;
  created_at: string;
}

export default function InterviewsPage() {
  const [sessions, setSessions] = React.useState<Session[]>([]);
  const [active, setActive] = React.useState<Session | null>(null);
  const [role, setRole] = React.useState("Junior Backend Developer");
  const [difficulty, setDifficulty] = React.useState<"beginner" | "intermediate" | "advanced">("beginner");
  const [drafts, setDrafts] = React.useState<Record<string, string>>({});
  const [creating, setCreating] = React.useState(false);
  const [submittingId, setSubmittingId] = React.useState<string | null>(null);
  const [error, setError] = React.useState("");

  const load = React.useCallback(async () => {
    try {
      const res = await apiFetch<{ sessions: Session[] }>("/interviews");
      setSessions(res.sessions);
      if (res.sessions[0]) setActive(res.sessions[0]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load interviews.");
    }
  }, []);

  React.useEffect(() => {
    void load();
  }, [load]);

  const startSession = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreating(true);
    setError("");
    try {
      const res = await apiFetch<{ session: Session }>("/interviews", {
        method: "POST",
        body: JSON.stringify({ target_role: role, difficulty }),
      });
      setSessions((prev) => [res.session, ...prev]);
      setActive(res.session);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to start interview session.");
    } finally {
      setCreating(false);
    }
  };

  const submitAnswer = async (qid: string) => {
    if (!active || !(drafts[qid] || "").trim()) return;
    setSubmittingId(qid);
    try {
      const res = await apiFetch<{ session: Session }>(`/interviews/${active.id}/answer`, {
        method: "POST",
        body: JSON.stringify({ question_id: qid, answer: drafts[qid] }),
      });
      setActive(res.session);
      setSessions((prev) => prev.map((s) => (s.id === res.session.id ? res.session : s)));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to evaluate answer.");
    } finally {
      setSubmittingId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Interview Preparation &amp; Practice</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Technical, HR, behavioral, and situational prompts tailored to your skills with evidence-based rubric feedback.
        </p>
      </div>

      {error ? (
        <div role="alert" className="rounded-lg border border-red-500/40 bg-red-500/10 p-3 text-xs text-red-500">{error}</div>
      ) : null}

      <form onSubmit={startSession} className="grid gap-3 rounded-xl border border-border bg-card p-4 sm:grid-cols-12 sm:items-end">
        <div className="sm:col-span-6">
          <label className="block text-xs font-medium">Target role</label>
          <input value={role} onChange={(e) => setRole(e.target.value)} className="mt-1 h-9 w-full rounded-md border border-border bg-background px-3 text-sm" />
        </div>
        <div className="sm:col-span-3">
          <label className="block text-xs font-medium">Difficulty</label>
          <select value={difficulty} onChange={(e) => setDifficulty(e.target.value as "beginner" | "intermediate" | "advanced")} className="mt-1 h-9 w-full rounded-md border border-border bg-background px-2 text-sm">
            <option value="beginner">Beginner</option>
            <option value="intermediate">Intermediate</option>
            <option value="advanced">Advanced</option>
          </select>
        </div>
        <Button type="submit" disabled={creating} className="sm:col-span-3">
          {creating ? <Loader2 className="h-4 w-4 animate-spin" /> : <MessagesSquare className="h-4 w-4" />}
          Generate session
        </Button>
      </form>

      {active ? (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-semibold">
              {active.target_role} <Badge variant="outline" className="ml-2">{active.difficulty}</Badge>
            </h2>
            {active.overall_score !== null ? (
              <Badge variant="accent">Overall score: {active.overall_score}/10</Badge>
            ) : null}
          </div>

          {active.questions.map((q) => {
            const ev = active.evaluations[q.id];
            return (
              <div key={q.id} className="rounded-xl border border-border bg-card p-5 space-y-3">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge variant="accent">{q.category}</Badge>
                  <span className="text-xs text-muted-foreground">Rubric: {q.rubric_points.join(", ")}</span>
                </div>
                <p className="text-sm font-medium text-foreground">{q.question}</p>
                <textarea
                  rows={3}
                  value={drafts[q.id] ?? active.answers[q.id] ?? ""}
                  onChange={(e) => setDrafts((prev) => ({ ...prev, [q.id]: e.target.value }))}
                  placeholder="Write your practice answer (use STAR format with concrete project examples)..."
                  className="w-full rounded-md border border-border bg-background p-2.5 text-sm"
                />
                <Button size="sm" variant="secondary" disabled={submittingId === q.id} onClick={() => submitAnswer(q.id)}>
                  {submittingId === q.id ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : null}
                  Evaluate answer
                </Button>
                {ev ? (
                  <div className="rounded-lg border border-border bg-muted/40 p-3 text-xs space-y-1.5">
                    <p className="font-semibold text-brand-blue">Score: {ev.score_out_of_10}/10</p>
                    {ev.strengths.map((s) => <p key={s} className="text-emerald-600 dark:text-emerald-400">✓ {s}</p>)}
                    {ev.improvements.map((i) => <p key={i} className="text-amber-600 dark:text-amber-400">• {i}</p>)}
                  </div>
                ) : null}
              </div>
            );
          })}
        </div>
      ) : (
        <div className="rounded-xl border border-dashed border-border bg-card p-10 text-center text-sm text-muted-foreground">
          No practice sessions yet. Generate your first interview set above.
        </div>
      )}

      {sessions.length > 1 ? (
        <div className="rounded-xl border border-border bg-card p-4">
          <h3 className="text-sm font-semibold mb-2">Session History</h3>
          <div className="flex flex-wrap gap-2">
            {sessions.map((s) => (
              <Button key={s.id} size="sm" variant={active?.id === s.id ? "primary" : "outline"} onClick={() => setActive(s)}>
                {s.target_role} ({s.difficulty})
              </Button>
            ))}
          </div>
        </div>
      ) : null}
    </div>
  );
}
