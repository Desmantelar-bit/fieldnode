'use client';

import type { SaudeMaquina } from '@/schemas/saude';

const labels = {
  modelo_ok: 'IA local ativa',
  modelo_ausente: 'Modelo indisponível',
  modelo_invalido: 'Modelo rejeitado',
  dados_insuficientes: 'Janela insuficiente',
} as const;

export function ModelHealthBadge({ health }: { health: SaudeMaquina | null }) {
  const model = health?.model_health;
  if (!model) return null;
  const detail = model.inference_state === 'modelo_ok'
    ? `${model.active_model?.version ?? 'versão não informada'} · inferência ML`
    : `${model.fallback_seal ?? 'Baseline estatístico'} · resultado não é ML`;
  return (
    <div className="rounded-xl border border-[var(--line)] bg-[var(--panel-glass-mid)] px-3 py-2" role="status">
      <p className="text-[10px] font-semibold uppercase tracking-[0.1em] text-[var(--text-3)]">Inteligência local</p>
      <p className="mt-1 text-sm font-semibold text-[var(--text-1)]">{labels[model.inference_state]}</p>
      <p className="mt-0.5 text-[10px] text-[var(--text-3)]">{detail}</p>
    </div>
  );
}
