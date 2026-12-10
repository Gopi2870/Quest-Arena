import React, { useEffect, useState } from "react";
import { CreditCard, Check } from "lucide-react";
import { apiRequest } from "../api/client";
import { useAuth } from "../context/AuthContext";

interface Plan {
  tier: "free" | "pro" | "enterprise";
  name: string;
  price_monthly_cents: number;
  monthly_ai_quota: number;
  features: string[];
}

interface Subscription {
  tier: string;
  status: string;
  monthly_ai_quota: number;
}

interface Invoice {
  id: number;
  amount_cents: number;
  currency: string;
  tier: string;
  status: string;
  created_at: string;
}

interface PaidEventItem {
  id: number;
  title: string;
  ticket_price_cents: number;
  capacity: number;
  tickets_sold: number;
}

export function BillingPage() {
  const { user } = useAuth();
  const [plans, setPlans] = useState<Plan[]>([]);
  const [sub, setSub] = useState<Subscription | null>(null);
  const [summary, setSummary] = useState<{ total_invoices: number; total_spent_cents: number } | null>(null);
  const [invoices, setInvoices] = useState<Invoice[]>([]);
  const [paidEvents, setPaidEvents] = useState<PaidEventItem[]>([]);
  const [eventTitle, setEventTitle] = useState("");
  const [eventPriceCents, setEventPriceCents] = useState(1500);
  const [message, setMessage] = useState("");

  const load = async () => {
    const [p, evs] = await Promise.all([
      apiRequest<Plan[]>("/billing/plans"),
      apiRequest<PaidEventItem[]>("/billing/paid-events").catch(() => []),
    ]);
    setPlans(p);
    setPaidEvents(evs);
    if (user) {
      const [s, inv, sum] = await Promise.all([
        apiRequest<Subscription>("/billing/subscription"),
        apiRequest<Invoice[]>("/billing/invoices"),
        apiRequest<{ total_invoices: number; total_spent_cents: number }>("/billing/summary").catch(() => null),
      ]);
      setSub(s);
      setInvoices(inv);
      setSummary(sum);
    }
  };

  useEffect(() => {
    void load().catch(() => {});
  }, [user]);

  const handleCreatePaidEvent = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!eventTitle.trim()) return;
    try {
      await apiRequest("/billing/paid-events", {
        method: "POST",
        body: JSON.stringify({ title: eventTitle.trim(), ticket_price_cents: Number(eventPriceCents), capacity: 100 }),
      });
      setEventTitle("");
      setMessage("Paid event published!");
      await load();
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Upgrade to Pro to host paid events.");
    }
  };

  const handleBuyTicket = async (eventId: number) => {
    const res = await apiRequest<{ ticket_id: number }>(`/billing/paid-events/${eventId}/purchase`, {
      method: "POST",
      body: JSON.stringify({}),
    });
    setMessage(`Ticket #${res.ticket_id} confirmed!`);
    await load();
  };

  const handleCheckout = async (tier: string) => {
    await apiRequest<Subscription>("/billing/checkout", {
      method: "POST",
      body: JSON.stringify({ tier }),
    });
    setMessage(`Switched to ${tier.toUpperCase()} plan!`);
    await load();
  };

  const handleCancel = async () => {
    await apiRequest<Subscription>("/billing/cancel", { method: "POST" });
    setMessage("Subscription canceled; reverted to Free tier.");
    await load();
  };

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <CreditCard className="w-6 h-6 text-indigo-400" /> Plans & Billing
          </h1>
          <p className="text-slate-400 text-sm">Scale your AI quota, private orgs, and tournament capacity.</p>
        </div>
        {sub && (
          <div className="px-4 py-2 rounded-xl bg-indigo-950/50 border border-indigo-500/40 text-sm">
            Active Plan: <span className="font-bold uppercase text-indigo-300">{sub.tier}</span> ({sub.monthly_ai_quota} AI/mo)
            {summary && (
              <span className="ml-3 text-xs text-slate-300">
                Invoices: {summary.total_invoices} · Total Spent: ${(summary.total_spent_cents / 100).toFixed(2)}
              </span>
            )}
          </div>
        )}
      </div>

      {message && <div className="p-3 rounded-lg bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-sm">{message}</div>}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {plans.map((p) => {
          const isCurrent = sub?.tier === p.tier;
          return (
            <div
              key={p.tier}
              className={`rounded-2xl p-6 border flex flex-col justify-between ${
                isCurrent ? "bg-indigo-950/30 border-indigo-500" : "bg-slate-900 border-slate-800"
              }`}
            >
              <div>
                <div className="text-lg font-bold">{p.name}</div>
                <div className="text-3xl font-extrabold mt-2">
                  ${(p.price_monthly_cents / 100).toFixed(0)}
                  <span className="text-sm font-normal text-slate-400">/mo</span>
                </div>
                <ul className="mt-5 space-y-2 text-sm text-slate-300">
                  {p.features.map((f) => (
                    <li key={f} className="flex items-center gap-2">
                      <Check className="w-4 h-4 text-emerald-400 shrink-0" /> {f}
                    </li>
                  ))}
                </ul>
              </div>
              {user && (
                <button
                  onClick={() => void handleCheckout(p.tier)}
                  disabled={isCurrent}
                  className="mt-6 w-full py-2.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-sm font-semibold"
                >
                  {isCurrent ? "Current Plan" : `Select ${p.name}`}
                </button>
              )}
            </div>
          );
        })}
      </div>

      {user && sub && sub.tier !== "free" && (
        <div>
          <button onClick={handleCancel} className="text-sm text-rose-400 hover:underline">
            Cancel Subscription
          </button>
        </div>
      )}

      {invoices.length > 0 && (
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
          <h2 className="font-semibold text-lg mb-3">Billing History</h2>
          <div className="space-y-2 text-sm">
            {invoices.map((inv) => (
              <div key={inv.id} className="flex justify-between p-3 rounded-lg bg-slate-950 border border-slate-800">
                <span className="capitalize">{inv.tier} Plan</span>
                <span className="text-emerald-400 uppercase">{inv.status}</span>
                <span className="font-semibold">${(inv.amount_cents / 100).toFixed(2)}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 space-y-4">
        <h2 className="font-semibold text-lg">Hosted Paid Events & Tickets</h2>
        {user && (
          <form onSubmit={handleCreatePaidEvent} className="flex flex-wrap gap-2 text-sm">
            <input
              type="text"
              placeholder="Event title (Pro/Enterprise)..."
              value={eventTitle}
              onChange={(e) => setEventTitle(e.target.value)}
              className="flex-1 px-3 py-2 rounded-lg bg-slate-950 border border-slate-700"
            />
            <input
              type="number"
              min={100}
              value={eventPriceCents}
              onChange={(e) => setEventPriceCents(Number(e.target.value))}
              className="w-32 px-3 py-2 rounded-lg bg-slate-950 border border-slate-700"
            />
            <button type="submit" className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 font-medium">
              Host Paid Event
            </button>
          </form>
        )}
        <div className="space-y-2 text-sm">
          {paidEvents.map((ev) => (
            <div key={ev.id} className="flex items-center justify-between p-3 rounded-lg bg-slate-950 border border-slate-800">
              <div>
                <div className="font-semibold">{ev.title}</div>
                <div className="text-xs text-slate-400">
                  ${(ev.ticket_price_cents / 100).toFixed(2)} • {ev.tickets_sold}/{ev.capacity} sold
                </div>
              </div>
              {user && (
                <button
                  onClick={() => void handleBuyTicket(ev.id)}
                  className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-semibold"
                >
                  Buy Ticket
                </button>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
