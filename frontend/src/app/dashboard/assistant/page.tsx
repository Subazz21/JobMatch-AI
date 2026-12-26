"use client";

import * as React from "react";
import { AlertCircle, CheckCircle2, Loader2, Send, Sparkles } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

interface ResumeOpt {
  id: string;
  original_filename: string;
}

interface ATSReport {
  id: string;
  target_role: string;
  heuristic_score: number;
  completeness_score: number;
  keyword_coverage_pct: number;
  formatting_warnings: string[];
  matched_keywords: string[];
  missing_keywords: string[];
  recommendations: string[];
  bullet_rewrites: Array<{ original: string; suggested: string; rationale: string }>;
  roadmap: Array<{ priority: number; skill: string; estimated_time: string; recommended_action: string }>;
  created_at: string;
}

interface ChatMsg {
  id: string;
  role: "user" | "assistant";
  content: string;
  provider_used?: string;
}

export default function AssistantPage() {
  const [resumes, setResumes] = React.useState<ResumeOpt[]>([]);
  const [resumeId, setResumeId] = React.useState("");
  const [targetRole, setTargetRole] = React.useState("Backend Developer");
  const [customJd, setCustomJd] = React.useState("");
  const [report, setReport] = React.useState<ATSReport | null>(null);
  const [analyzing, setAnalyzing] = React.useState(false);
  const [error, setError] = React.useState("");

  const [conversationId, setConversationId] = React.useState<string | null>(null);
  const [messages, setMessages] = React.useState<ChatMsg[]>([]);
  const [chatInput, setChatInput] = React.useState("");
  const [chatting, setChatting] = React.useState(false);

  React.useEffect(() => {
    void (async () => {
      try {
        const [rRes, repRes, convRes] = await Promise.all([
          apiFetch<{ resumes: ResumeOpt[] }>("/resumes"),
          apiFetch<{ reports: ATSReport[] }>("/assistant/ats/reports"),
          apiFetch<{ conversations: Array<{ id: string; messages: ChatMsg[] }> }>("/assistant/conversations"),
        ]);
        setResumes(rRes.resumes);
        if (rRes.resumes[0]) setResumeId(rRes.resumes[0].id);
        if (repRes.reports[0]) setReport(repRes.reports[0]);
        if (convRes.conversations[0]) {
          setConversationId(convRes.conversations[0].id);
          setMessages(convRes.conversations[0].messages);
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load assistant data.");
      }
    })();
  }, []);

  const runAts = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!resumeId) {
      setError("Upload a resume first on the Resumes tab.");
      return;
    }
    setAnalyzing(true);
    setError("");
    try {
      const res = await apiFetch<{ report: ATSReport }>("/assistant/ats/analyze", {
        method: "POST",
        body: JSON.stringify({
          resume_id: resumeId,
          target_role: targetRole,
          custom_job_description: customJd,
        }),
      });
      setReport(res.report);
    } catch (err) {
      setError(err instanceof Error ? err.message : "ATS analysis failed.");
    } finally {
      setAnalyzing(false);
    }
  };

  const sendChat = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!chatInput.trim()) return;
    const userMsg = chatInput.trim();
    setChatInput("");
    setMessages((prev) => [...prev, { id: `tmp-${Date.now()}`, role: "user", content: userMsg }]);
    setChatting(true);
    setError("");
    try {
      const res = await apiFetch<{ conversation_id: string; reply: ChatMsg }>("/assistant/chat", {
        method: "POST",
        body: JSON.stringify({
          conversation_id: conversationId,
          message: userMsg,
          resume_id: resumeId || null,
        }),
      });
      setConversationId(res.conversation_id);
      setMessages((prev) => [...prev, res.reply]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Chat failed.");
    } finally {
      setChatting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Heuristic ATS Analyzer &amp; AI Career Coach</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          ATS scores are deterministic heuristic estimates — employer systems vary. Suggestions never invent experience or metrics.
        </p>
      </div>

      {error ? (
        <div role="alert" className="flex items-center gap-2 rounded-lg border border-red-500/40 bg-red-500/10 p-3 text-xs text-red-500">
          <AlertCircle className="h-4 w-4 shrink-0" /> {error}
        </div>
      ) : null}

      <div className="grid gap-6 lg:grid-cols-12">
        <section className="space-y-5 lg:col-span-7">
          <form onSubmit={runAts} className="space-y-4 rounded-xl border border-border bg-card p-5">
            <h2 className="text-base font-semibold">Run Heuristic ATS Check</h2>
            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label className="block text-xs font-medium">Resume</label>
                <select value={resumeId} onChange={(e) => setResumeId(e.target.value)} className="mt-1 h-9 w-full rounded-md border border-border bg-background px-2 text-sm">
                  <option value="">Select resume...</option>
                  {resumes.map((r) => (
                    <option key={r.id} value={r.id}>{r.original_filename}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium">Target role</label>
                <input value={targetRole} onChange={(e) => setTargetRole(e.target.value)} className="mt-1 h-9 w-full rounded-md border border-border bg-background px-3 text-sm" />
              </div>
            </div>
            <div>
              <label className="block text-xs font-medium">Optional job description</label>
              <textarea rows={3} value={customJd} onChange={(e) => setCustomJd(e.target.value)} placeholder="Paste a job description to compare exact keywords..." className="mt-1 w-full rounded-md border border-border bg-background p-2.5 text-sm" />
            </div>
            <Button type="submit" disabled={analyzing}>
              {analyzing ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
              Analyze resume
            </Button>
          </form>

          {report ? (
            <div className="space-y-4 rounded-xl border border-border bg-card p-5">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border pb-3">
                <div>
                  <h3 className="font-semibold">Latest Report — {report.target_role}</h3>
                  <p className="text-xs text-muted-foreground">Clearly labeled heuristic estimate</p>
                </div>
                <div className="font-mono text-3xl font-semibold text-brand-blue">
                  {report.heuristic_score}<span className="text-sm font-normal text-muted-foreground">/100</span>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="rounded-lg bg-muted/50 p-3">
                  <p className="text-muted-foreground">Completeness</p>
                  <p className="mt-1 font-mono text-lg font-semibold">{report.completeness_score}%</p>
                </div>
                <div className="rounded-lg bg-muted/50 p-3">
                  <p className="text-muted-foreground">Keyword Coverage</p>
                  <p className="mt-1 font-mono text-lg font-semibold">{report.keyword_coverage_pct}%</p>
                </div>
              </div>

              <div className="flex flex-wrap gap-1.5">
                {report.matched_keywords.map((kw) => <Badge key={kw} variant="accent">✓ {kw}</Badge>)}
                {report.missing_keywords.map((kw) => <Badge key={kw} variant="outline">Missing: {kw}</Badge>)}
              </div>

              {report.formatting_warnings.length > 0 ? (
                <div className="space-y-1 text-xs">
                  <p className="font-medium text-amber-600 dark:text-amber-400">Formatting &amp; Content Warnings</p>
                  <ul className="list-disc pl-5 text-muted-foreground space-y-1">
                    {report.formatting_warnings.map((w) => <li key={w}>{w}</li>)}
                  </ul>
                </div>
              ) : null}

              {report.roadmap.length > 0 ? (
                <div className="space-y-2 text-xs">
                  <p className="font-semibold text-foreground">Skill Gap Learning Roadmap</p>
                  <div className="space-y-1.5">
                    {report.roadmap.map((step) => (
                      <div key={step.skill} className="rounded-md border border-border bg-muted/30 p-2.5">
                        <span className="font-medium text-foreground">#{step.priority} {step.skill}</span>{" "}
                        <span className="text-muted-foreground">({step.estimated_time}) — {step.recommended_action}</span>
                      </div>
                    ))}
                  </div>
                </div>
              ) : null}

              {report.bullet_rewrites.length > 0 ? (
                <div className="space-y-2 text-xs">
                  <p className="font-semibold text-foreground">Grounded Bullet Suggestions (review before adopting)</p>
                  {report.bullet_rewrites.map((b, i) => (
                    <div key={i} className="rounded-md border border-border p-3 space-y-1">
                      <p className="text-muted-foreground">Original: {b.original}</p>
                      <p className="font-medium text-foreground flex items-start gap-1.5">
                        <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-brand-blue" /> {b.suggested}
                      </p>
                      <p className="text-[11px] text-muted-foreground">{b.rationale}</p>
                    </div>
                  ))}
                </div>
              ) : null}
            </div>
          ) : null}
        </section>

        <section className="flex flex-col rounded-xl border border-border bg-card lg:col-span-5">
          <div className="border-b border-border p-4">
            <h2 className="text-base font-semibold">AI Career Assistant</h2>
            <p className="text-xs text-muted-foreground">Grounded mock/local mode by default; configurable LLM API.</p>
          </div>
          <div className="flex-1 space-y-3 overflow-y-auto p-4 max-h-[460px]">
            {messages.length === 0 ? (
              <p className="py-8 text-center text-xs text-muted-foreground">
                Ask about your ATS score, skill roadmap, fresher interview tips, or CTC expectations.
              </p>
            ) : (
              messages.map((m) => (
                <div key={m.id} className={m.role === "user" ? "ml-6 rounded-lg bg-brand-blue p-3 text-xs text-white" : "mr-6 rounded-lg border border-border bg-muted/40 p-3 text-xs text-foreground whitespace-pre-wrap"}>
                  {m.content}
                  {m.provider_used ? (
                    <p className="mt-1.5 text-[10px] opacity-70">Provider: {m.provider_used}</p>
                  ) : null}
                </div>
              ))
            )}
          </div>
          <form onSubmit={sendChat} className="flex gap-2 border-t border-border p-3">
            <input
              value={chatInput}
              onChange={(e) => setChatInput(e.target.value)}
              placeholder="Ask a career question..."
              className="h-9 flex-1 rounded-md border border-border bg-background px-3 text-xs"
            />
            <Button size="sm" type="submit" disabled={chatting} aria-label="Send message">
              {chatting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
            </Button>
          </form>
        </section>
      </div>
    </div>
  );
}
