import * as React from "react";
import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { buttonClasses } from "@/components/ui/button";

export function CtaSection() {
  return (
    <section className="mx-auto max-w-6xl px-4 pb-20 sm:px-6">
      <div className="rounded-2xl border border-border bg-card px-6 py-12 text-center sm:px-12 md:py-16">
        <h2 className="mx-auto max-w-2xl text-2xl font-semibold tracking-tight text-foreground sm:text-3xl">
          Ready to see how your resume matches your target fresher roles?
        </h2>
        <p className="mx-auto mt-3 max-w-xl text-sm text-muted-foreground sm:text-base">
          Create a free account, upload one PDF resume, and inspect every skill
          match, gap, and heuristic ATS recommendation transparently.
        </p>
        <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
          <Link
            href="/register"
            className={buttonClasses({ variant: "primary", size: "lg" })}
          >
            Create free account
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
          <Link
            href="/dashboard"
            className={buttonClasses({ variant: "outline", size: "lg" })}
          >
            Preview workspace status
          </Link>
        </div>
      </div>
    </section>
  );
}
