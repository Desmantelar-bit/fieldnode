"use client";

import dynamic from "next/dynamic";
import { useState } from "react";
import { AppShell } from "@/components/AppShell";
import { LinkPanel, type LinkSample } from "@/components/LinkPanel";

const CoverageMap = dynamic(() => import("@/components/CoverageMap"), { ssr: false });

export default function EnlacesPage() {
  const [samples, setSamples] = useState<LinkSample[]>([]);
  return <AppShell active="/enlaces" eyebrow="FieldNode / Conectividade" title="Enlaces observados" description="Último contato, qualidade e pontos persistidos por máquina"><div className="space-y-5"><LinkPanel onLoaded={setSamples} /><section><div className="mb-3 flex items-center justify-between gap-3"><h2 className="section-heading">Mapa de cobertura</h2><span className="text-xs text-[var(--text-3)]">pontos persistidos · sem interpolação</span></div><CoverageMap samples={samples} /></section></div></AppShell>;
}
