"use client";

import * as React from "react";
import { Check, CheckCircle2, Loader2 } from "lucide-react";
import { useAuth } from "@/components/auth-context";
import { apiFetch } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

interface PlanItem {
  code: string;
  name: string;
  description: string;
  price_inr: number;
  interval: string;
  features: string[];
}

interface PaymentItem {
  id: string;
  invoice_ref: string;
  plan_code: string;
  amount_inr_paise: number;
  status: string;
  provider: string;
  created_at: string;
}

export default function BillingPage() {
  const { billing, refreshMe } = useAuth();
  const [plans, setPlans] = React.useState<PlanItem[]>([]);
  const [payments, setPayments] = React.useState<PaymentItem[]>([]);
  const [billingMode, setBillingMode] = React.useState("mock");
  const [busyPlan, setBusyPlan] = React.useState<string | null>(null);
  const [msg, setMsg] = React.useState("");
  const [error, setError] = React.useState("");

  const load = React.useCallback(async () => {
    const [pRes, meRes] = await Promise.all([
      apiFetch<{ plans: PlanItem[]; billing_mode: string }>("/billing/plans"),
      apiFetch<{ payments: PaymentItem[] }>("/billing/me"),
    ]);
    setPlans(pRes.plans);
    setBillingMode(pRes.billing_mode);
    setPayments(meRes.payments);
  }, []);

  React.useEffect(() => {
    void load();
  }, [load]);

  const checkoutPlan = async (planCode: string) => {
    setBusyPlan(planCode);
    setError("");
    setMsg("");
    try {
      const created = await apiFetch<{ order: { razorpay_order_id: string; provider: string } }>(
        "/billing/orders",
        { method: "POST", body: JSON.stringify({ plan_code: planCode }) }
      );
      if (created.order.provider === "mock") {
        const payId = `pay_mock_${Date.now()}`;
        const signed = await apiFetch<{ razorpay_signature: string }>("/billing/mock-sign", {
          method: "POST",
          body: JSON.stringify({
            razorpay_order_id: created.order.razorpay_order_id,
            razorpay_payment_id: payId,
          }),
        });
        await apiFetch("/billing/verify", {
          method: "POST",
          body: JSON.stringify({
            razorpay_order_id: created.order.razorpay_order_id,
            razorpay_payment_id: payId,
            razorpay_signature: signed.razorpay_signature,
          }),
        });
        setMsg("Test-mode payment verified via HMAC signature and plan activated (no real money charged).");
        await refreshMe();
        await load();
      } else {
        setMsg(`Razorpay test order created (${created.order.razorpay_order_id}). Complete checkout in Razorpay test modal when test keys are configured.`);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Checkout failed.");
    } finally {
      setBusyPlan(null);
    }
  };

  const cancelSub = async () => {
    await apiFetch("/billing/cancel", { method: "POST" });
    setMsg("Subscription cancelled.");
    await refreshMe();
    await load();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Subscription &amp; Usage</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Billing runs in <strong className="text-foreground">{billingMode}</strong> mode (test only — no real money charged).
          </p>
        </div>
        <Badge variant="demo">Test Mode Only</Badge>
      </div>

      {error ? <div role="alert" className="rounded-lg border border-red-500/40 bg-red-500/10 p-3 text-xs text-red-500">{error}</div> : null}
      {msg ? (
        <div className="flex items-center gap-2 rounded-lg border border-emerald-500/40 bg-emerald-500/10 p-3 text-xs text-emerald-600 dark:text-emerald-400">
          <CheckCircle2 className="h-4 w-4" /> {msg}
        </div>
      ) : null}

      {billing ? (
        <div className="rounded-xl border border-border bg-card p-5 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <p className="text-xs text-muted-foreground">Active Plan ({billing.period_ym})</p>
              <p className="text-xl font-semibold text-brand-blue">{billing.plan_name}</p>
            </div>
            {billing.plan_code !== "free" ? (
              <Button size="sm" variant="outline" onClick={cancelSub}>Cancel subscription</Button>
            ) : null}
          </div>
          <div className="grid gap-3 sm:grid-cols-3 text-xs">
            {Object.entries(billing.limits).map(([key, limit]) => {
              const used = billing.usage[key] ?? 0;
              const pct = Math.min(100, Math.round((used / Math.max(limit, 1)) * 100));
              return (
                <div key={key} className="rounded-lg border border-border p-3">
                  <div className="flex justify-between">
                    <span className="capitalize">{key.replace("_", " ")}</span>
                    <span className="font-mono">{used}/{limit}</span>
                  </div>
                  <div className="mt-1.5 h-1.5 rounded-full bg-muted overflow-hidden">
                    <div className="h-full bg-brand-blue" style={{ width: `${pct}%` }} />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      ) : null}

      <div className="grid gap-4 lg:grid-cols-3">
        {plans.map((p) => {
          const isCurrent = billing?.plan_code === p.code;
          return (
            <div key={p.code} className="flex flex-col rounded-xl border border-border bg-card p-5">
              <h2 className="text-lg font-semibold">{p.name}</h2>
              <p className="mt-2 font-mono text-3xl font-semibold">
                ₹{p.price_inr.toLocaleString("en-IN")}
                <span className="text-xs font-sans font-normal text-muted-foreground">
                  {p.interval === "none" ? " / forever" : ` / ${p.interval}`}
                </span>
              </p>
              <p className="mt-2 text-xs text-muted-foreground">{p.description}</p>
              <ul className="mt-4 flex-1 space-y-2 border-t border-border pt-4 text-xs">
                {p.features.map((f) => (
                  <li key={f} className="flex items-start gap-2">
                    <Check className="mt-0.5 h-3.5 w-3.5 shrink-0 text-brand-blue" /> {f}
                  </li>
                ))}
              </ul>
              {p.code !== "free" ? (
                <Button className="mt-5 w-full" disabled={isCurrent || busyPlan === p.code} onClick={() => checkoutPlan(p.code)}>
                  {busyPlan === p.code ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
                  {isCurrent ? "Current plan" : "Upgrade (test checkout)"}
                </Button>
              ) : (
                <Badge variant="outline" className="mt-5 justify-center py-1.5">Default free tier</Badge>
              )}
            </div>
          );
        })}
      </div>

      {payments.length > 0 ? (
        <div className="overflow-x-auto rounded-xl border border-border bg-card">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-border bg-muted/40">
              <tr>
                <th className="p-3 font-medium">Invoice Ref</th>
                <th className="p-3 font-medium">Plan</th>
                <th className="p-3 font-medium">Amount</th>
                <th className="p-3 font-medium">Provider</th>
                <th className="p-3 font-medium">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {payments.map((pay) => (
                <tr key={pay.id}>
                  <td className="p-3 font-mono">{pay.invoice_ref}</td>
                  <td className="p-3">{pay.plan_code}</td>
                  <td className="p-3">₹{(pay.amount_inr_paise / 100).toFixed(0)}</td>
                  <td className="p-3">{pay.provider}</td>
                  <td className="p-3"><Badge variant={pay.status === "paid" ? "accent" : "outline"}>{pay.status}</Badge></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </div>
  );
}
