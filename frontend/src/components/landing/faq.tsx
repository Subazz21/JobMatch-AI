"use client";

import * as React from "react";
import { ChevronDown } from "lucide-react";
import { FAQS } from "@/lib/landing-data";
import { cn } from "@/lib/utils";

export function Faq() {
  const [openIndex, setOpenIndex] = React.useState<number | null>(0);

  return (
    <section
      id="faq"
      className="mx-auto max-w-4xl px-4 py-20 sm:px-6 md:py-24"
    >
      <div className="text-center">
        <p className="text-xs font-semibold uppercase tracking-widest text-brand-blue">
          FAQ
        </p>
        <h2 className="mt-2 text-3xl font-semibold tracking-tight text-foreground sm:text-4xl">
          Honest answers before you upload a resume
        </h2>
      </div>

      <div className="mt-10 divide-y divide-border rounded-xl border border-border bg-card">
        {FAQS.map((item, index) => {
          const isOpen = openIndex === index;
          const panelId = `faq-panel-${index}`;
          const buttonId = `faq-trigger-${index}`;
          return (
            <div key={item.question}>
              <h3>
                <button
                  id={buttonId}
                  type="button"
                  aria-expanded={isOpen}
                  aria-controls={panelId}
                  onClick={() => setOpenIndex(isOpen ? null : index)}
                  className="flex w-full items-center justify-between gap-4 px-5 py-4 text-left text-sm font-medium text-foreground transition-colors hover:bg-muted/40 sm:text-base"
                >
                  <span>{item.question}</span>
                  <ChevronDown
                    className={cn(
                      "h-4 w-4 shrink-0 text-muted-foreground transition-transform duration-200",
                      isOpen && "rotate-180 text-brand-blue"
                    )}
                    aria-hidden="true"
                  />
                </button>
              </h3>
              {isOpen ? (
                <div
                  id={panelId}
                  role="region"
                  aria-labelledby={buttonId}
                  className="px-5 pb-5 text-sm leading-relaxed text-muted-foreground"
                >
                  {item.answer}
                </div>
              ) : null}
            </div>
          );
        })}
      </div>
    </section>
  );
}
