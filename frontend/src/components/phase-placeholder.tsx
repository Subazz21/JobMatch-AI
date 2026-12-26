import * as React from "react";
import Link from "next/link";
import { ArrowLeft, Layers } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { buttonClasses } from "@/components/ui/button";
import { Navbar } from "@/components/landing/navbar";
import { Footer } from "@/components/landing/footer";

interface PhasePlaceholderProps {
  phase: string;
  title: string;
  description: string;
  plannedItems: string[];
}

export function PhasePlaceholder({
  phase,
  title,
  description,
  plannedItems,
}: PhasePlaceholderProps) {
  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />
      <main
        id="main-content"
        className="mx-auto flex w-full max-w-2xl flex-1 flex-col items-center justify-center px-4 py-20 text-center sm:px-6"
      >
        <div className="w-full rounded-xl border border-border bg-card p-8 sm:p-10">
          <div className="mx-auto mb-5 flex h-12 w-12 items-center justify-center rounded-xl bg-brand-blue/10 text-brand-blue">
            <Layers className="h-6 w-6" aria-hidden="true" />
          </div>
          <Badge variant="accent">{phase}</Badge>
          <h1 className="mt-4 text-2xl font-semibold tracking-tight text-foreground sm:text-3xl">
            {title}
          </h1>
          <p className="mt-3 text-sm leading-relaxed text-muted-foreground sm:text-base">
            {description}
          </p>

          <ul className="mt-6 space-y-2 rounded-lg border border-border bg-muted/40 p-4 text-left text-xs text-muted-foreground sm:text-sm">
            {plannedItems.map((item) => (
              <li key={item} className="flex items-start gap-2">
                <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-brand-blue" />
                <span>{item}</span>
              </li>
            ))}
          </ul>

          <div className="mt-8 flex justify-center">
            <Link
              href="/"
              className={buttonClasses({ variant: "outline", size: "md" })}
            >
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
              Back to landing page
            </Link>
          </div>
        </div>
      </main>
      <Footer />
    </div>
  );
}
