"use client";

import { useEffect, useState } from "react";
import { resolveApiUrl } from "@/services/telemetryService";

export type LinkSample = {
  machine_id: string; device_id: string; link_type: string; link_id: string;
  observed_status: "ACTIVE" | "DEGRADED" | "INACTIVE" | "UNKNOWN" | "STALE";
  last_contact_at: string | null; observed_at: string; latency_ms: number | null;
  backlog_count: number | null; rssi_dbm: number | null; snr_db: number | null;
  per_percent: number | null; latitude: number | null; longitude: number | null;
  measurement_source: string; measurement_status: "MEASURED" | "CALCULATED" | "SIMULATED" | "UNAVAILABLE"; sample_id: string;
};

const tone: Record<LinkSample["observed_status"], string> = {
  ACTIVE: "text-[color:var(--status-normal)]", DEGRADED: "text-[color:var(--status-atencao)]",
  INACTIVE: "text-[color:var(--status-critico)]", STALE: "text-[var(--text-3)]", UNKNOWN: "text-[var(--text-3)]",
};

export function LinkPanel({ onLoaded }: { onLoaded?: (items: LinkSample[]) => void }) {
  const [items, setItems] = useState<LinkSample[]>([]);
  const [state, setState] = useState<"loading" | "ready" | "error">("loading");

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      try {
        const response = await fetch(`${resolveApiUrl()}/links/?limit=500`, { cache: "no-store", headers: { Accept: "application/json" } });
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        const body = await response.json() as { results?: LinkSample[] };
        if (!cancelled) { const next = body.results ?? []; setItems(next); onLoaded?.(next); setState("ready"); }
      } catch { if (!cancelled) setState("error"); }
    };
    void load();
    const timer = window.setInterval(load, 30000);
    return () => { cancelled = true; window.clearInterval(timer); };
  }, [onLoaded]);

  if (state === "loading") return <p className="rounded-xl border border-[var(--line)] p-5 text-sm text-[var(--text-3)]">Carregando enlaces observados...</p>;
  if (state === "error") return <p role="alert" className="rounded-xl border border-[var(--line)] p-5 text-sm text-[var(--status-critico)]">Não foi possível consultar os enlaces.</p>;
  if (!items.length) return <p className="rounded-xl border border-[var(--line)] p-5 text-sm text-[var(--text-3)]">Nenhuma observação de enlace persistida. Configuração não é evidência de conexão.</p>;

  return <div className="overflow-x-auto rounded-xl border border-[var(--line)]"><table className="w-full min-w-[760px] text-left text-sm"><caption className="sr-only">Estado observado dos enlaces</caption><thead className="bg-[var(--panel-glass-mid)] text-xs uppercase tracking-wide text-[var(--text-3)]"><tr><th className="p-3">Máquina</th><th className="p-3">Enlace</th><th className="p-3">Estado</th><th className="p-3">Último contato</th><th className="p-3">Latência</th><th className="p-3">Backlog</th><th className="p-3">Medição</th></tr></thead><tbody>{items.map((item) => <tr key={item.sample_id} className="border-t border-[var(--line)]"><td className="p-3 font-semibold">{item.machine_id}</td><td className="p-3">{item.link_type} · {item.link_id}</td><td className={`p-3 font-semibold ${tone[item.observed_status]}`}>{item.observed_status}</td><td className="p-3">{item.last_contact_at ? new Date(item.last_contact_at).toLocaleString("pt-BR") : "indisponível"}</td><td className="p-3">{item.latency_ms == null ? "n/d" : `${item.latency_ms} ms`}</td><td className="p-3">{item.backlog_count == null ? "n/d" : item.backlog_count}</td><td className="p-3"><span className="rounded-full border border-[var(--line)] px-2 py-1 text-[10px] font-bold">{item.measurement_status}</span><span className="ml-2 text-xs text-[var(--text-3)]">{item.measurement_source}</span></td></tr>)}</tbody></table></div>;
}
