'use client';

import { useEffect, useState } from 'react';

type Scenario = { nome: string; horizonte_h: number; probabilidade_cruzar: number; tempo_ate_limite_h: { p10_h: number; p50_h: number; p90_h: number } | null; consequencia_grafo: Array<{ codigo?: string }> };
type WhatIfResponse = { status: string; motivo?: string; disclaimer: string; cenarios: Scenario[] };

export function WhatIf({ decisionId }: { decisionId: string }) {
  const [data, setData] = useState<WhatIfResponse | null>(null);
  const [error, setError] = useState('');
  useEffect(() => {
    let active = true;
    fetch(`/api/decisions/${decisionId}/what-if/`, { cache: 'no-store', headers: { Accept: 'application/json' } })
      .then(async (response) => { if (!response.ok) throw new Error('Não foi possível consultar os cenários.'); return response.json() as Promise<WhatIfResponse>; })
      .then((value) => { if (active) setData(value); })
      .catch((reason: unknown) => { if (active) setError(reason instanceof Error ? reason.message : 'Cenários indisponíveis.'); });
    return () => { active = false; };
  }, [decisionId]);

  return <section className="mt-5 rounded-2xl border border-[var(--line)] bg-[var(--panel-glass-mid)] p-4" aria-label="Cenários de adiamento" data-testid="what-if">
    <p className="section-heading">E se eu adiar?</p><h3 className="mt-1 text-base font-semibold text-[var(--text-1)]">Três janelas para decidir quando agir</h3>
    {error ? <p role="alert" className="mt-3 text-sm text-[var(--status-critico)]">{error}</p> : !data ? <p className="mt-3 text-sm text-[var(--text-3)]">Calculando estimativas...</p> : data.status !== 'estimativa_confiavel' ? <p className="mt-3 text-sm text-[var(--text-2)]">Sem estimativa confiável. {data.motivo}</p> : <>
      <div className="mt-4 grid gap-3 md:grid-cols-3">{data.cenarios.map((scenario) => <article key={scenario.nome} className="rounded-xl border border-[var(--line)] p-3"><p className="text-xs font-bold uppercase tracking-wider text-[var(--text-2)]">{scenario.nome}</p><p className="mt-2 text-xl font-semibold text-[var(--text-1)]">{Math.round(scenario.probabilidade_cruzar * 100)}%</p><p className="text-xs text-[var(--text-3)]">probabilidade estimada de cruzar o limite</p><p className="mt-3 text-xs text-[var(--text-2)]">Tempo até o limite: {scenario.tempo_ate_limite_h ? `p10 ${scenario.tempo_ate_limite_h.p10_h.toFixed(1)} h · p50 ${scenario.tempo_ate_limite_h.p50_h.toFixed(1)} h · p90 ${scenario.tempo_ate_limite_h.p90_h.toFixed(1)} h` : 'indisponível'}</p><p className="mt-2 text-xs text-[var(--text-2)]">Grafo: {scenario.consequencia_grafo.length ? scenario.consequencia_grafo.map((item) => item.codigo).filter(Boolean).join(', ') : 'sem impacto cadastrado'}</p></article>)}</div><p className="mt-3 text-xs text-[var(--text-3)]">{data.disclaimer}</p>
    </>}
  </section>;
}
