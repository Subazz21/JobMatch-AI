import * as React from "react";
import { HOW_IT_WORKS_STEPS } from "@/lib/landing-data";

export function HowItWorks() {
  return (
    <section
      id="how-it-works"
      className="border-y border-border/70 bg-muted/30"
    >
      <div className="mx-auto max-w-6xl px-4 py-20 sm:px-6 md:py-24">
        <div className="max-w-2xl">
          <p className="text-xs font-semibold uppercase tracking-widest text-brand-violet">
            How it works
          </p>
          <h2 className="mt-2 text-3xl font-semibold tracking-tight text-foreground sm:text-4xl">
            From raw resume PDF to focused applications
          </h2>
        </div>

        <ol className="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {HOW_IT_WORKS_STEPS.map((item) => (
            <li
              key={item.step}
              className="rounded-xl border border-border bg-card p-6"
            >
              <span className="font-mono text-xs font-semibold text-brand-blue">
                STEP {item.step}
              </span>
              <h3 className="mt-3 text-base font-semibold text-foreground">
                {item.title}
              </h3>
              <p className="mt-2 text-sm leading-relaxed text-muted-foreground">
                {item.description}
              </p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
