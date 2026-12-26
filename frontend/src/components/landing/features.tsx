"use client";

import * as React from "react";
import { motion } from "framer-motion";
import {
  FileScan,
  Target,
  GitBranch,
  Sparkles,
  MessagesSquare,
  Kanban,
} from "lucide-react";
import { FEATURES, type FeatureItem } from "@/lib/landing-data";

const ICON_MAP: Record<FeatureItem["icon"], React.ElementType> = {
  "file-scan": FileScan,
  target: Target,
  "git-branch": GitBranch,
  sparkles: Sparkles,
  messages: MessagesSquare,
  kanban: Kanban,
};

export function Features() {
  return (
    <section
      id="features"
      className="mx-auto max-w-6xl px-4 py-20 sm:px-6 md:py-24"
    >
      <div className="max-w-2xl">
        <p className="text-xs font-semibold uppercase tracking-widest text-brand-blue">
          Modular AI architecture
        </p>
        <h2 className="mt-2 text-3xl font-semibold tracking-tight text-foreground sm:text-4xl">
          Every stage of your job search, grounded in real evidence
        </h2>
        <p className="mt-3 text-base text-muted-foreground">
          Each capability runs as an independent, testable AI module—swappable
          between zero-cost local dev mocks and configurable LLM providers.
        </p>
      </div>

      <div className="mt-12 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
        {FEATURES.map((feature, index) => {
          const Icon = ICON_MAP[feature.icon];
          return (
            <motion.article
              key={feature.id}
              initial={{ opacity: 0, y: 12 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.2 }}
              transition={{ duration: 0.35, delay: index * 0.05 }}
              className="group flex flex-col rounded-xl border border-border bg-card p-6 transition-colors hover:border-brand-blue/50"
            >
              <div className="mb-4 flex h-10 w-10 items-center justify-center rounded-lg border border-border bg-muted/60 text-brand-blue transition-colors group-hover:border-brand-blue/40 group-hover:bg-brand-blue/10">
                <Icon className="h-5 w-5" aria-hidden="true" />
              </div>
              <h3 className="text-base font-semibold text-foreground">
                {feature.title}
              </h3>
              <p className="mt-2 flex-1 text-sm leading-relaxed text-muted-foreground">
                {feature.description}
              </p>
              <p className="mt-4 font-mono text-[11px] text-muted-foreground">
                {feature.tag}
              </p>
            </motion.article>
          );
        })}
      </div>
    </section>
  );
}
