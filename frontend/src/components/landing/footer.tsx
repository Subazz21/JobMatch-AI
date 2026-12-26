import * as React from "react";
import Link from "next/link";
import { Compass } from "lucide-react";
import { NAV_LINKS } from "@/lib/landing-data";

export function Footer() {
  return (
    <footer className="border-t border-border bg-background">
      <div className="mx-auto max-w-6xl px-4 py-12 sm:px-6">
        <div className="flex flex-col justify-between gap-8 md:flex-row md:items-start">
          <div className="max-w-sm">
            <Link
              href="/"
              className="inline-flex items-center gap-2 font-semibold tracking-tight text-foreground"
            >
              <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-gradient-to-br from-brand-blue to-brand-violet text-white">
                <Compass className="h-4 w-4" aria-hidden="true" />
              </span>
              <span>
                JobMatch <span className="text-brand-blue">AI</span>
              </span>
            </Link>
            <p className="mt-3 text-xs leading-relaxed text-muted-foreground">
              Transparent resume analysis, explainable job matching, skill gap
              roadmaps, and interview prep built for Indian freshers and
              early-career job seekers.
            </p>
          </div>

          <div className="flex flex-wrap gap-10 text-sm">
            <div>
              <p className="font-medium text-foreground">Product</p>
              <ul className="mt-3 space-y-2 text-muted-foreground">
                {NAV_LINKS.map((link) => (
                  <li key={link.href}>
                    <Link
                      href={link.href}
                      className="transition-colors hover:text-foreground"
                    >
                      {link.label}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>

            <div>
              <p className="font-medium text-foreground">Account</p>
              <ul className="mt-3 space-y-2 text-muted-foreground">
                <li>
                  <Link
                    href="/login"
                    className="transition-colors hover:text-foreground"
                  >
                    Log in
                  </Link>
                </li>
                <li>
                  <Link
                    href="/register"
                    className="transition-colors hover:text-foreground"
                  >
                    Create account
                  </Link>
                </li>
                <li>
                  <Link
                    href="/dashboard"
                    className="transition-colors hover:text-foreground"
                  >
                    Dashboard
                  </Link>
                </li>
              </ul>
            </div>

            <div>
              <p className="font-medium text-foreground">Legal &amp; Support</p>
              <ul className="mt-3 space-y-2 text-muted-foreground">
                <li>
                  <Link
                    href="/privacy"
                    className="transition-colors hover:text-foreground"
                  >
                    Privacy Policy
                  </Link>
                </li>
                <li>
                  <Link
                    href="/terms"
                    className="transition-colors hover:text-foreground"
                  >
                    Terms of Service
                  </Link>
                </li>
                <li>
                  <Link
                    href="/contact"
                    className="transition-colors hover:text-foreground"
                  >
                    Contact &amp; Support
                  </Link>
                </li>
              </ul>
            </div>
          </div>
        </div>

        <div className="mt-10 border-t border-border pt-6 text-xs leading-relaxed text-muted-foreground">
          <p>
            <strong className="font-medium text-foreground">Disclaimer:</strong>{" "}
            JobMatch AI provides informational recommendations and heuristic
            analyses only. Match scores, ATS checks, and AI-assisted suggestions
            do not guarantee interviews, shortlisting, or employment. Demo job
            listings shown in preview mode are synthetic data.
          </p>
          <p className="mt-3">
            &copy; {new Date().getFullYear()} JobMatch AI. Built with privacy
            and fairness controls.
          </p>
        </div>
      </div>
    </footer>
  );
}
