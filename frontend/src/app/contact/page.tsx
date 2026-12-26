import * as React from "react";
import { Navbar } from "@/components/landing/navbar";
import { Footer } from "@/components/landing/footer";

export default function ContactPage() {
  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />
      <main className="mx-auto max-w-3xl flex-1 px-4 py-14 sm:px-6 space-y-4">
        <h1 className="text-3xl font-semibold">Contact &amp; Support</h1>
        <p className="text-sm text-muted-foreground">
          For support, data export requests, or privacy inquiries during local/staging testing, configure your official support email before public launch.
        </p>
        <div className="rounded-xl border border-border bg-card p-6 text-sm text-muted-foreground">
          <p><strong className="text-foreground">Support Email:</strong> support@example.com (placeholder — replace in production)</p>
          <p className="mt-2"><strong className="text-foreground">Data Requests:</strong> Self-service export and deletion are available inside Dashboard → Profile &amp; Privacy.</p>
        </div>
      </main>
      <Footer />
    </div>
  );
}
