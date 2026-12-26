import * as React from "react";
import { Check, Lock } from "lucide-react";
import { FAIRNESS_GUARDS, SCORING_WEIGHTS } from "@/lib/landing-data";

export function ScoringTransparency() {
  return (
    <section
      id="scoring"
      className="mx-auto max-w-6xl px-4 py-20 sm:px-6 md:py-24"
    >
      <div className="grid gap-10 lg:grid-cols-12 lg:items-start">
        <div className="lg:col-span-5">
          <p className="text-xs font-semibold uppercase tracking-widest text-brand-blue">
            Transparent &amp; fair ranking
          </p>
          <h2 className="mt-2 text-3xl font-semibold tracking-tight text-foreground sm:text-4xl">
            No black-box scores. No hidden penalties.
          </h2>
          <p className="mt-4 text-sm leading-relaxed text-muted-foreground sm:text-base">
            Every recommendation shows the exact formula weights, matched
            evidence, and missing skills behind the number. Weights are
            configurable and stored with a version tag for reproducibility.
          </p>

          <ul className="mt-6 space-y-2.5">
            {FAIRNESS_GUARDS.map((guard) => (
              <li
                key={guard}
                className="flex items-start gap-2.5 text-sm text-foreground"
              >
                <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-brand-blue/10 text-brand-blue">
                  <Check className="h-3 w-3" aria-hidden="true" />
                </span>
                <span>{guard}</span>
              </li>
            ))}
          </ul>

          <div className="mt-6 flex items-start gap-2.5 rounded-lg border border-border bg-muted/40 p-3.5 text-xs text-muted-foreground">
            <Lock className="mt-0.5 h-4 w-4 shrink-0 text-brand-violet" aria-hidden="true" />
            <p>
              Privacy-by-design: raw PDFs are validated, restricted to 5 MB,
              stored privately, and permanently purged on account deletion.
            </p>
          </div>
        </div>

        <div className="lg:col-span-7">
          <div className="overflow-hidden rounded-xl border border-border bg-card">
            <div className="border-b border-border bg-muted/40 px-5 py-3.5">
              <p className="font-mono text-xs font-medium text-foreground">
                Default Hybrid Scoring Weights (sum = 100%)
              </p>
            </div>
            <div className="divide-y divide-border">
              {SCORING_WEIGHTS.map((row) => (
                <div
                  key={row.label}
                  className="grid gap-3 px-5 py-4 sm:grid-cols-12 sm:items-center"
                >
                  <div className="sm:col-span-5">
                    <p className="text-sm font-medium text-foreground">
                      {row.label}
                    </p>
                  </div>
                  <div className="sm:col-span-2">
                    <span className="inline-flex rounded-md bg-muted px-2 py-0.5 font-mono text-xs font-semibold text-foreground">
                      {row.weight}%
                    </span>
                  </div>
                  <div className="sm:col-span-5">
                    <p className="text-xs text-muted-foreground">
                      {row.evidence}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
