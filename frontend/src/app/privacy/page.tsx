import * as React from "react";
import { Navbar } from "@/components/landing/navbar";
import { Footer } from "@/components/landing/footer";

export default function PrivacyPage() {
  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />
      <main className="mx-auto max-w-3xl flex-1 px-4 py-14 sm:px-6 space-y-6">
        <h1 className="text-3xl font-semibold">Privacy Policy (Template)</h1>
        <p className="text-sm text-muted-foreground">
          This template outlines JobMatch AI&apos;s privacy controls aligned with India&apos;s Digital Personal Data Protection (DPDP) Act 2023. Review with legal counsel before public launch.
        </p>
        <section className="space-y-2 text-sm leading-relaxed text-muted-foreground">
          <h2 className="text-base font-semibold text-foreground">1. Data We Collect</h2>
          <p>Account email, profile details you voluntarily provide (education, skills, role preferences, city, expected CTC), uploaded resumes (PDF/DOCX), and application tracking notes.</p>
          <h2 className="pt-2 text-base font-semibold text-foreground">2. Fairness &amp; Exclusion</h2>
          <p>We do not score or rank candidates using gender, age, caste, religion, marital status, photograph, or college-tier attributes.</p>
          <h2 className="pt-2 text-base font-semibold text-foreground">3. Your Controls</h2>
          <p>You may export your personal data as JSON, delete individual resumes, or permanently delete your account from <strong>Dashboard → Profile &amp; Privacy</strong>.</p>
        </section>
      </main>
      <Footer />
    </div>
  );
}
