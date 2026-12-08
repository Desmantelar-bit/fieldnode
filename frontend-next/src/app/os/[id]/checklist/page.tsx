'use client';

import { useEffect, useState } from 'react';
import { loadChecklist, saveStepOffline, startChecklist, type ChecklistRun } from '@/services/checklistService';

export default function ChecklistPage({ params }: { params: Promise<{ id: string }> }) {
  const [run, setRun] = useState<ChecklistRun | null>(null);
  const [error, setError] = useState('');
  const [offline, setOffline] = useState(false);
  useEffect(() => { let active = true; void params.then(({ id }) => { if (!active) return; setOffline(!navigator.onLine); return loadChecklist(id).then(setRun).catch(async () => { try { setRun(await startChecklist(id)); } catch (e) { setError(e instanceof Error ? e.message : 'Checklist indisponível.'); } }); }); return () => { active = false; }; }, [params]);
  async function finish(stepId: string, observation: string) { const result = await saveStepOffline(stepId, { observation }); if (result) setRun((current) => current ? { ...current, steps: current.steps.map((step) => step.id === stepId ? result : step) } : current); else setOffline(true); }
  if (error) return <main className="mx-auto max-w-xl p-5"><p role="alert">{error}</p></main>;
  if (!run) return <main className="mx-auto max-w-xl p-5"><p>Carregando checklist…</p></main>;
  return <main className="mx-auto max-w-xl space-y-4 p-4 pb-10"><header><p className="text-xs uppercase tracking-wide text-[var(--text-3)]">Execução rastreável</p><h1 className="text-2xl font-semibold">Checklist da OS</h1><p className="text-sm">{offline ? 'Modo offline: alterações ficam na fila local.' : 'Conectado'} · {run.steps.filter((step) => step.status === 'CONCLUIDA').length}/{run.steps.length} passos</p></header>{run.steps.map((step) => <StepCard key={step.id} step={step} onFinish={finish} />)}</main>;
}

function StepCard({ step, onFinish }: { step: ChecklistRun['steps'][number]; onFinish: (id: string, observation: string) => Promise<void> }) {
  const [observation, setObservation] = useState(step.observation || '');
  return <article className="space-y-3 rounded-2xl border border-[var(--line)] bg-[var(--panel)] p-4 shadow-sm"><p className="text-xs text-[var(--text-3)]">Passo {step.step_order} · {step.status}</p><h2 className="text-lg font-medium">{String(step.definition.descricao || step.step_id)}</h2><textarea className="min-h-24 w-full rounded-xl border p-3" placeholder="Observação da execução" value={observation} onChange={(event) => setObservation(event.target.value)} /><button className="rounded-xl bg-[var(--accent)] px-4 py-3 text-sm font-semibold text-white disabled:opacity-50" disabled={step.status === 'CONCLUIDA'} onClick={() => void onFinish(step.id, observation)}>Concluir passo</button></article>;
}
