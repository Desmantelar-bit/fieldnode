import { enqueueAction } from '@/lib/offline/actions';
import { get, put } from '@/lib/offline/db';

export type ChecklistStep = { id: string; step_id: string; step_order: number; definition: Record<string, unknown>; status: string; observation: string; duration_seconds: number | null; measurements: Array<Record<string, unknown>>; evidence_count: number };
export type ChecklistRun = { id: string; work_order_id: string; status: string; sync_status: string; playbook: Record<string, string>; steps: ChecklistStep[] };

export async function loadChecklist(workOrderId: string): Promise<ChecklistRun> {
  try {
    const response = await fetch(`/api/workorders/${workOrderId}/checklist/`, { credentials: 'include', headers: { Accept: 'application/json' } });
    if (!response.ok) throw new Error('offline');
    const body = await response.json() as ChecklistRun;
    await put('checklist-runs', { localId: workOrderId, workOrderId, body, savedAt: Date.now() });
    return body;
  } catch {
    const cached = await get<{ body: ChecklistRun }>('checklist-runs', workOrderId);
    if (!cached) throw new Error('Checklist indisponível sem conexão. Inicie-o uma vez enquanto houver rede.');
    return cached.body;
  }
}

export async function startChecklist(workOrderId: string, deviceId = 'browser') {
  const response = await fetch(`/api/workorders/${workOrderId}/checklist/`, { method: 'POST', credentials: 'include', headers: { Accept: 'application/json', 'Content-Type': 'application/json', 'X-FieldNode-CSRF': '1' }, body: JSON.stringify({ device_id: deviceId }) });
  if (!response.ok) throw new Error(`Não foi possível iniciar o checklist (HTTP ${response.status}).`);
  return response.json() as Promise<ChecklistRun>;
}

export async function saveStepOffline(stepId: string, body: Record<string, unknown>) {
  const key = crypto.randomUUID();
  try {
    const response = await fetch(`/api/checklist-steps/${stepId}/`, { method: 'PATCH', credentials: 'include', headers: { Accept: 'application/json', 'Content-Type': 'application/json', 'X-FieldNode-CSRF': '1', 'Idempotency-Key': key }, body: JSON.stringify(body) });
    if (!response.ok) throw new Error('offline');
    return response.json() as Promise<ChecklistStep>;
  } catch {
    await enqueueAction({ type: 'checklist.step', id: stepId, body, key });
    return null;
  }
}
