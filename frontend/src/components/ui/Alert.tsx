import React from "react";

type AlertTone = "success" | "error" | "info";

const alertStyles: Record<AlertTone, string> = {
  success: "bg-emerald-500/15 border-emerald-500/40 text-emerald-300",
  error: "bg-rose-500/15 border-rose-500/40 text-rose-300",
  info: "bg-sky-500/15 border-sky-500/40 text-sky-300",
};

export function Alert({ tone = "info", children }: { tone?: AlertTone; children: React.ReactNode }) {
  return <div className={`p-3 rounded-lg border text-sm ${alertStyles[tone]}`}>{children}</div>;
}
