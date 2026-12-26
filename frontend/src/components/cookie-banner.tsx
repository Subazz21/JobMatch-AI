"use client";

import * as React from "react";
import Link from "next/link";
import { buttonClasses } from "@/components/ui/button";

const CONSENT_KEY = "jobmatch_cookie_consent";

export function CookieBanner() {
  const [visible, setVisible] = React.useState(false);

  React.useEffect(() => {
    try {
      if (!window.localStorage.getItem(CONSENT_KEY)) {
        setVisible(true);
      }
    } catch {
      // Ignore storage restrictions
    }
  }, []);

  if (!visible) return null;

  const choose = (choice: "essential" | "all") => {
    try {
      window.localStorage.setItem(CONSENT_KEY, choice);
    } catch {
      // Ignore
    }
    setVisible(false);
  };

  return (
    <div
      role="dialog"
      aria-label="Cookie and privacy preference"
      className="fixed bottom-4 left-4 right-4 z-50 mx-auto max-w-2xl rounded-xl border border-border bg-card p-4 shadow-xl"
    >
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <p className="text-xs leading-relaxed text-muted-foreground">
          We use essential local storage for authentication and theme preferences.{" "}
          <Link href="/privacy" className="underline hover:text-foreground">
            Privacy Policy
          </Link>
        </p>
        <div className="flex shrink-0 gap-2">
          <button
            type="button"
            onClick={() => choose("essential")}
            className={buttonClasses({ variant: "outline", size: "sm" })}
          >
            Essential only
          </button>
          <button
            type="button"
            onClick={() => choose("all")}
            className={buttonClasses({ variant: "primary", size: "sm" })}
          >
            Accept
          </button>
        </div>
      </div>
    </div>
  );
}
