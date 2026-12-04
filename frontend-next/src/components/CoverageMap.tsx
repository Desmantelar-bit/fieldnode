"use client";

import { useEffect, useRef } from "react";
import "leaflet/dist/leaflet.css";
import type { LinkSample } from "./LinkPanel";

export default function CoverageMap({ samples }: { samples: LinkSample[] }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    let map: import("leaflet").Map | undefined;
    let cancelled = false;
    const points = samples.filter((sample) => sample.latitude != null && sample.longitude != null);
    void import("leaflet").then((L) => {
      if (cancelled || !ref.current) return;
      map = L.map(ref.current).setView(points.length ? [points[0].latitude!, points[0].longitude!] : [-15.8, -47.9], points.length ? 12 : 4);
      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", { attribution: "© OpenStreetMap contributors" }).addTo(map);
      points.forEach((point) => L.circleMarker([point.latitude!, point.longitude!], { radius: 7, color: point.measurement_status === "MEASURED" ? "#2d6a4f" : "#8a6d3b" }).bindPopup(`<strong>${point.machine_id}</strong><br/>${point.link_type} · ${point.link_id}<br/>RSSI: ${point.rssi_dbm ?? "n/d"}<br/>PER: ${point.per_percent ?? "n/d"}<br/>${point.measurement_status} · ${point.measurement_source}`).addTo(map!));
    });
    return () => { cancelled = true; map?.remove(); };
  }, [samples]);
  if (!samples.some((sample) => sample.latitude != null && sample.longitude != null)) return <div className="flex min-h-72 items-center justify-center rounded-xl border border-[var(--line)] p-6 text-center text-sm text-[var(--text-3)]">Mapa sem pontos georreferenciados persistidos. GPS, RSSI e PER não são estimados.</div>;
  return <div ref={ref} className="h-[28rem] w-full rounded-xl border border-[var(--line)]" aria-label="Mapa de amostras de cobertura" />;
}
