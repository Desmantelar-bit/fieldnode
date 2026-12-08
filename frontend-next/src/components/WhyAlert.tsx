type Contribution = { feature?: string; valor?: number; shap?: number; direcao?: string };

type Props = { explanation: unknown };

export function WhyAlert({ explanation }: Props) {
  if (!explanation || typeof explanation !== 'object') return null;
  const data = explanation as { metodo?: string; contribuicoes?: Contribution[] };
  const contributions = Array.isArray(data.contribuicoes) ? data.contribuicoes.filter((item) => item && typeof item === 'object') : [];
  if (!contributions.length) return null;
  const max = Math.max(...contributions.map((item) => Math.abs(item.shap ?? 0)), 1);
  return <section className="mt-4 rounded-xl border border-[var(--line)] p-4" aria-label="Por que o alerta">
    <h3 className="text-xs font-bold uppercase tracking-wider text-[var(--text-2)]">Por que este alerta</h3>
    <p className="mt-1 text-xs text-[var(--text-3)]">Top variáveis por contribuição · {data.metodo ?? 'explicação do modelo'}</p>
    <div className="mt-3 space-y-3">{contributions.map((item) => {
      const value = item.shap ?? 0;
      return <div key={item.feature}>
        <div className="flex items-center justify-between gap-3 text-sm"><span className="font-semibold text-[var(--text-1)]">{item.feature ?? 'variável'}</span><span className="text-xs text-[var(--text-2)]">{item.direcao ?? 'contribuição'} · {value >= 0 ? '+' : ''}{value.toFixed(3)}</span></div>
        <div className="mt-1 h-2 overflow-hidden rounded-full bg-[var(--panel-glass-mid)]" aria-hidden="true"><div className={`h-full rounded-full ${value >= 0 ? 'bg-[var(--status-critico)]' : 'bg-[var(--ui-accent)]'}`} style={{ width: `${Math.max(4, Math.min(100, Math.abs(value) / max * 100))}%` }} /></div>
      </div>;
    })}</div>
  </section>;
}
