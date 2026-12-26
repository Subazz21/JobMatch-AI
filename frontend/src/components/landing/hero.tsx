"use client";

import * as React from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import {
  ArrowRight,
  CheckCircle2,
  FileSearch,
  AlertCircle,
  ShieldCheck,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { buttonClasses } from "@/components/ui/button";
import { SCORING_WEIGHTS } from "@/lib/landing-data";

export function Hero() {
  const weightedTotal = Math.round(
    SCORING_WEIGHTS.reduce(
      (sum, item) => sum + (item.sampleScore * item.weight) / 100,
      0
    )
  );

  return (
    <section className="relative overflow-hidden border-b border-border/70">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 subtle-grid opacity-[0.35] [mask-image:radial-gradient(ellipse_at_top,black_30%,transparent_75%)]"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute left-1/2 top-0 h-72 w-[38rem] -translate-x-1/2 rounded-full bg-brand-blue/10 blur-3xl dark:bg-brand-violet/15"
      />

      <div className="relative mx-auto grid max-w-6xl gap-12 px-4 py-16 sm:px-6 md:py-24 lg:grid-cols-12 lg:items-center lg:gap-10">
        <motion.div
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.45, ease: "easeOut" }}
          className="lg:col-span-6"
        >
          <Badge variant="accent" className="mb-5">
            Built for Indian freshers &amp; early-career seekers
          </Badge>

          <h1 className="text-4xl font-semibold leading-[1.12] tracking-tight text-foreground sm:text-5xl">
            Stop guessing why resumes get skipped.{" "}
            <span className="accent-text">Match with evidence.</span>
          </h1>

          <p className="mt-5 max-w-xl text-base leading-relaxed text-muted-foreground sm:text-lg">
            JobMatch AI parses your PDF resume, runs a transparent heuristic ATS
            check, surfaces missing skills, ranks suitable jobs with visible
            weights, and prepares you for technical and HR interviews.
          </p>

          <div className="mt-8 flex flex-wrap items-center gap-3">
            <Link
              href="/register"
              className={buttonClasses({ variant: "primary", size: "lg" })}
            >
              Analyze my resume free
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
            <Link
              href="#scoring"
              className={buttonClasses({ variant: "outline", size: "lg" })}
            >
              Inspect scoring formula
            </Link>
          </div>

          <ul className="mt-8 grid gap-2.5 text-sm text-muted-foreground sm:grid-cols-2">
            <li className="flex items-center gap-2">
              <CheckCircle2
                className="h-4 w-4 shrink-0 text-brand-blue"
                aria-hidden="true"
              />
              <span>No fabricated skills or experience</span>
            </li>
            <li className="flex items-center gap-2">
              <ShieldCheck
                className="h-4 w-4 shrink-0 text-brand-violet"
                aria-hidden="true"
              />
              <span>No college-tier or bias ranking</span>
            </li>
          </ul>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.55, delay: 0.1, ease: "easeOut" }}
          className="lg:col-span-6"
        >
          <div className="rounded-xl border border-border bg-card p-5 shadow-lg shadow-black/[0.04] dark:shadow-black/30 sm:p-6">
            <div className="flex flex-wrap items-start justify-between gap-3 border-b border-border pb-4">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-sm font-semibold text-foreground">
                    Junior Backend Developer
                  </span>
                  <Badge variant="demo">Demo Preview</Badge>
                </div>
                <p className="mt-1 text-xs text-muted-foreground">
                  Bengaluru (Hybrid) · 0–1 yrs · ₹4.5–7.0 LPA (Synthetic sample)
                </p>
              </div>
              <div className="text-right">
                <div className="font-mono text-3xl font-semibold leading-none text-foreground">
                  {weightedTotal}
                  <span className="text-base font-normal text-muted-foreground">
                    %
                  </span>
                </div>
                <p className="mt-1 text-[11px] font-medium uppercase tracking-wider text-muted-foreground">
                  Weighted Match
                </p>
              </div>
            </div>

            <div className="mt-4 space-y-3">
              {SCORING_WEIGHTS.map((item) => (
                <div key={item.label}>
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-medium text-foreground">
                      {item.label}{" "}
                      <span className="font-normal text-muted-foreground">
                        ({item.weight}%)
                      </span>
                    </span>
                    <span className="font-mono text-muted-foreground">
                      {item.sampleScore}/100
                    </span>
                  </div>
                  <div className="mt-1.5 h-2 w-full overflow-hidden rounded-full bg-muted">
                    <div
                      className={`h-full rounded-full ${item.colorClass}`}
                      style={{ width: `${item.sampleScore}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>

            <div className="mt-5 grid gap-3 border-t border-border pt-4 sm:grid-cols-2">
              <div className="rounded-lg border border-border/80 bg-muted/40 p-3">
                <div className="flex items-center gap-1.5 text-xs font-medium text-foreground">
                  <FileSearch
                    className="h-3.5 w-3.5 text-brand-blue"
                    aria-hidden="true"
                  />
                  Heuristic ATS Score
                </div>
                <p className="mt-1 font-mono text-lg font-semibold text-foreground">
                  79<span className="text-xs font-normal text-muted-foreground">/100</span>
                </p>
                <p className="mt-0.5 text-[11px] text-muted-foreground">
                  Rule-based check — clearly labeled heuristic
                </p>
              </div>

              <div className="rounded-lg border border-border/80 bg-muted/40 p-3">
                <div className="flex items-center gap-1.5 text-xs font-medium text-foreground">
                  <AlertCircle
                    className="h-3.5 w-3.5 text-amber-500"
                    aria-hidden="true"
                  />
                  Missing Required Skills
                </div>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  <Badge variant="outline">Docker</Badge>
                  <Badge variant="outline">Unit Testing</Badge>
                  <Badge variant="outline">Redis</Badge>
                </div>
              </div>
            </div>
          </div>
        </motion.div>
      </div>
    </section>
  );
}
