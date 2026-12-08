'use client';

type CurvePoint = {
  round_id: string;
  false_alarm_per_hour: number | null;
  actionable_percent: number | null;
  valid_feedback: number;
  sufficient: boolean;
};

export function FalseAlarmCurve({ data, title = 'Curva de feedback' }: { data: CurvePoint[]; title?: string }) {
  const width = 640;
  const height = 220;
  const points = data.map((item, index) => ({ ...item, x: data.length === 1 ? width / 2 : 32 + index * ((width - 64) / (data.length - 1)) }));
  const maxFalse = Math.max(1, ...points.map((item) => item.false_alarm_per_hour ?? 0));
  const line = (key: 'false_alarm_per_hour' | 'actionable_percent', max: number) => points.filter((item) => item[key] != null).map((item, index) => `${index ? 'L' : 'M'} ${item.x} ${height - 30 - ((Number(item[key]) / max) * (height - 60))}`).join(' ');
  return <section aria-label={title} className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--panel-glass-mid)] p-4">
    <div className="flex items-start justify-between gap-3"><div><h3 className="text-sm font-bold text-[var(--text-1)]">{title}</h3><p className="mt-1 text-xs text-[var(--text-3)]">Falso alarme/h e alertas acionáveis por rodada</p></div><span className="text-[10px] text-[var(--text-3)]">{data.length} rodadas</span></div>
    {!data.length ? <p className="mt-8 text-sm text-[var(--text-2)]">Ainda não há feedback suficiente para desenhar a curva.</p> : <><svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Curva de falso alarme e alertas acionáveis" className="mt-4 h-52 w-full overflow-visible"><path d={`M32 ${height - 30} H${width - 32}`} stroke="currentColor" opacity=".15" /><path d={line('false_alarm_per_hour', maxFalse)} fill="none" stroke="var(--status-atencao)" strokeWidth="3" /><path d={line('actionable_percent', 100)} fill="none" stroke="var(--ui-accent)" strokeWidth="3" />{points.map((item) => <circle key={item.round_id} cx={item.x} cy={height - 30 - ((Number(item.actionable_percent ?? 0) / 100) * (height - 60))} r="4" fill="var(--ui-accent)" />)}</svg><div className="flex flex-wrap gap-3 text-[10px] text-[var(--text-3)]"><span>● acionáveis (%)</span><span className="text-[color:var(--status-atencao)]">● falso alarme/h</span><span>dados insuficientes: {data.filter((item) => !item.sufficient).length}</span></div></>}
  </section>;
}
