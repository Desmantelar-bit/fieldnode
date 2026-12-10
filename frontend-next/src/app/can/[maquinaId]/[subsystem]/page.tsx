'use client';

import Link from 'next/link';
import { useParams } from 'next/navigation';
import { ArrowLeft, Gauge, Thermometer, Waves } from 'lucide-react';
import { useEffect, useMemo, useState } from 'react';
import { AppShell } from '@/components/AppShell';
import { EmptyState, ErrorState } from '@/components/EmptyState';
import { LoadingState } from '@/components/ui/FeedbackStates';
import { StatusBadge, riskTone } from '@/components/StatusBadge';
import { telemetryService } from '@/services/telemetryService';
import type { Telemetry } from '@/types/telemetry';

const MODULES = {
  corte: {
    label: 'Corte de base',
    description: 'Leitura operacional do conjunto de corte a partir dos sinais disponíveis da máquina.',
    action: 'Conferir altura, vibração e rotação antes do próximo ciclo.',
  },
  transbordo: {
    label: 'Despejamento no transbordo',
    description: 'Visão de apoio para o ritmo de transferência e a condição térmica da operação.',
    action: 'Comparar o ritmo de operação com a janela observada.',
  },
  picador: {
    label: 'Picador/Extrator',
    description: 'Leitura operacional do conjunto de processamento com os sinais disponíveis.',
    action: 'Observar vibração e rotação antes de intervir.',
  },
} as const;

type ModuleKey = keyof typeof MODULES;

function metricTone(value: number | null, attention: number, critical: number) {
  if (value === null) return 'muted' as const;
  if (value >= critical) return 'critical' as const;
  if (value >= attention) return 'warning' as const;
  return 'normal' as const;
}

export default function CanSubsystemPage() {
  const params = useParams<{ maquinaId: string; subsystem: string }>();
  const maquinaId = params?.maquinaId ?? '';
  const moduleKey = (params?.subsystem ?? '') as ModuleKey;
  const moduleConfig = MODULES[moduleKey];
  const [readings, setReadings] = useState<Telemetry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!maquinaId) return;
    telemetryService.getMachineReadings(maquinaId)
      .then(setReadings)
      .catch((reason: unknown) => setError(reason instanceof Error ? reason.message : 'Não foi possível carregar os sinais.'))
      .finally(() => setLoading(false));
  }, [maquinaId]);

  const latest = readings[0];
  const status = latest?.status_risco?.rotuloRisco ?? 'NORMAL';
  const metrics = useMemo(() => [
    { label: 'Temperatura', value: latest?.temperatura ?? null, unit: '°C', icon: Thermometer, tone: metricTone(latest?.temperatura ?? null, 75, 85) },
    { label: 'Vibração', value: latest?.vibracao ?? null, unit: 'g', icon: Waves, tone: metricTone(latest?.vibracao ?? null, 0.5, 0.8) },
    { label: 'Rotação', value: latest?.rpm ?? null, unit: 'RPM', icon: Gauge, tone: 'normal' as const },
  ], [latest]);

  if (!moduleConfig) {
    return <AppShell active="/colheitadeiras" eyebrow="Módulo operacional" title="Módulo não encontrado"><EmptyState title="Módulo não encontrado." message="Volte aos detalhes da máquina para escolher um módulo disponível." /></AppShell>;
  }

  if (loading) {
    return <AppShell active="/colheitadeiras" eyebrow={moduleConfig.label} title={`Máquina ${maquinaId}`}><LoadingState mensagem="Carregando sinais do módulo..." /></AppShell>;
  }

  if (error) {
    return <AppShell active="/colheitadeiras" eyebrow={moduleConfig.label} title={`Máquina ${maquinaId}`}><ErrorState title="Não foi possível carregar o módulo." message={error} /></AppShell>;
  }

  return (
    <AppShell
      active="/colheitadeiras"
      eyebrow={`Módulo operacional · ${moduleConfig.label}`}
      title={`${moduleConfig.label} · ${maquinaId}`}
      description={moduleConfig.description}
      actions={<Link href={`/detalhes?id=${encodeURIComponent(maquinaId)}`} className="inline-flex items-center gap-2 rounded-xl border border-[var(--line)] bg-[var(--panel-glass-mid)] px-3 py-2 text-xs font-semibold text-[var(--text-2)]"><ArrowLeft size={13} aria-hidden="true" /> Detalhes</Link>}
    >
      <div className="space-y-5">
        <section className="flex flex-wrap items-start justify-between gap-3 rounded-2xl border border-[color:var(--status-atencao)]/30 bg-[color:var(--status-atencao)]/8 px-4 py-3" aria-label="Origem dos dados">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.1em] text-[color:var(--status-atencao)]">Módulo demonstrativo</p>
            <p className="mt-1 text-xs leading-relaxed text-[var(--text-2)]">Os sinais desta tela vêm da telemetria simulada local e servem para demonstrar a leitura operacional do subsistema.</p>
          </div>
          <StatusBadge tone={riskTone(status)}>{status}</StatusBadge>
        </section>

        <section aria-label="Indicadores do módulo" className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          {metrics.map(({ label, value, unit, icon: Icon, tone }) => (
            <article key={label} className="metric-card">
              <div className="flex items-center justify-between gap-3"><p className="text-[10px] font-semibold uppercase tracking-[0.1em] text-[var(--text-3)]">{label}</p><Icon size={16} aria-hidden="true" className="text-[var(--ui-accent)]" /></div>
              <p className="mt-3 text-2xl font-bold text-[var(--text-1)]">{value === null ? 'N/D' : `${value} ${unit}`}</p>
              <StatusBadge tone={tone}>{value === null ? 'Sem leitura' : tone === 'normal' ? 'Normal' : tone === 'warning' ? 'Atenção' : 'Crítico'}</StatusBadge>
            </article>
          ))}
        </section>

        <section className="metric-card" aria-label="Orientação operacional">
          <h2 className="text-sm font-bold text-[var(--text-1)]">Leitura operacional</h2>
          <p className="mt-2 text-sm leading-relaxed text-[var(--text-2)]">{moduleConfig.action}</p>
          <p className="mt-3 text-[10px] text-[var(--text-3)]">Última leitura: {latest?.timestamp ? new Date(latest.timestamp).toLocaleString('pt-BR') : 'sem leitura disponível'}.</p>
        </section>
      </div>
    </AppShell>
  );
}
