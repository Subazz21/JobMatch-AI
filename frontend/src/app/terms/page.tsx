import * as React from "react";
import { Navbar } from "@/components/landing/navbar";
import { Footer } from "@/components/landing/footer";

export default function TermsPage() {
  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />
      <main className="mx-auto max-w-3xl flex-1 px-4 py-14 sm:px-6 space-y-6">
        <h1 className="text-3xl font-semibold">Terms of Service (Template)</h1>
        <p className="text-sm text-muted-foreground">
          Template terms for staging and development review. Consult qualified counsel before commercial launch.
        </p>
        <section className="space-y-2 text-sm leading-relaxed text-muted-foreground">
          <h2 className="text-base font-semibold text-foreground">No Guarantee of Employment</h2>
          <p>JobMatch AI provides informational match scores, heuristic ATS checks, and AI-assisted study guidance only. Nothing on the platform guarantees interviews, shortlisting, or employment.</p>
          <h2 className="pt-2 text-base font-semibold text-foreground">Demo Data &amp; Test Payments</h2>
          <p>Listings marked <strong>Demo Data</strong> are synthetic examples. Payments run in test mode during development and charge no real funds.</p>
        </section>
      </main>
      <Footer />
    </div>
  );
}
