'use client';

import { useCallback, useEffect, useState } from 'react';
import { HardDriveDownload, RefreshCw, ShieldAlert } from 'lucide-react';
import { AppShell } from '@/components/AppShell';
import { SimulatedBadge } from '@/components/SimulatedBadge';
import { getAll, type MuleMessage } from '@/lib/offline/db';
import { MuleBleClient, checkBleSupport, syncPendingMuleMessages } from '@/lib/ble/muleClient';

type DeviceSyncSummary = {
  device_id: string;
  ultimo_ack: number;
  backlog: number;
  atraso_maximo_segundos: number | null;
};

type GatewaySyncSnapshot = {
  status: string;
  atualizadoEm: string;
  dispositivos: DeviceSyncSummary[];
  backlogTotal: number;
  perdasRegistradas: number;
};

export default function MulePage() {
  const [state, setState] = useState('pronto para conexão explícita (dados simulados)');
  const [messages, setMessages] = useState<MuleMessage[]>([]);
  const [gatewaySync, setGatewaySync] = useState<GatewaySyncSnapshot | null>(null);
  const [syncLoading, setSyncLoading] = useState(false);
  const [error, setError] = useState('');

  const loadGatewaySync = useCallback(async () => {
    setSyncLoading(true);
    try {
      const response = await fetch('/api/status-mqtt/', { cache: 'no-store' });
      if (!response.ok) return;
      const payload = (await response.json()) as {
        status?: string;
        sincronizacao?: {
          dispositivos?: DeviceSyncSummary[];
          backlog_total?: number;
          perdas_registradas?: number;
        };
      };
      setGatewaySync({
        status: payload.status ?? 'sem_dados',
        atualizadoEm: new Date().toLocaleTimeString('pt-BR'),
        dispositivos: payload.sincronizacao?.dispositivos ?? [],
        backlogTotal: payload.sincronizacao?.backlog_total ?? 0,
        perdasRegistradas: payload.sincronizacao?.perdas_registradas ?? 0,
      });
    } catch {
      // Falha silenciosa mantém o último estado simulado conhecido sem mascarar a fila BLE local.
    } finally {
      setSyncLoading(false);
    }
  }, []);

  const refresh = useCallback(async () => {
    setError('');
    try {
      const stored = await getAll<MuleMessage>('mule-messages');
      setMessages(stored);
      await loadGatewaySync();
    } catch (reason) {
      setError(String(reason));
    }
  }, [loadGatewaySync]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const connect = async () => {
    setError('');
    try {
      checkBleSupport();
      const client = new MuleBleClient({
        onState: setState,
        onMessage: () => void refresh(),
        onError: (reason) => setError(reason.message),
      });
      await client.connect();
      await refresh();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : String(reason));
    }
  };

  const sync = async () => {
    setError('');
    setState('sincronizando dados simulados com o gateway');
    try {
      const result = await syncPendingMuleMessages();
      await refresh();
      setState(`${result.delivered} ACK(s) final(is) confirmado(s) · dados simulados locais`);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : String(reason));
    }
  };

  return (
    <AppShell
      active="/mule"
      eyebrow="Conectividade · Dados simulados"
      title="Data Mule"
      description="Custódia local e sincronização com gateway em ambiente simulado, sem dispositivo BLE físico."
      actions={<SimulatedBadge />}
    >
      <div className="space-y-5">
        <section
          aria-label="Aviso de dados simulados"
          className="flex items-start gap-3 rounded-2xl border border-[color:var(--status-atencao)]/30 bg-[color:var(--status-atencao)]/8 px-4 py-3"
        >
          <ShieldAlert size={17} aria-hidden="true" className="mt-0.5 shrink-0 text-[color:var(--status-atencao)]" />
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <p className="text-xs font-bold uppercase tracking-[0.08em] text-[color:var(--status-atencao)]">
                DATA MULE SIMULADO · SEM BLE FÍSICO
              </p>
              <SimulatedBadge />
            </div>
            <p className="text-xs leading-relaxed text-[var(--text-2)]">
              Os estados, cursores e registros de sincronização exibidos nesta aba referem-se a dados simulados da bancada local. Recebido via BLE permanece em custódia local até o ACK final do gateway.
            </p>
          </div>
        </section>

        <section className="metric-card space-y-4" aria-label="Controles do Data Mule simulado">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <HardDriveDownload size={18} aria-hidden="true" className="text-[color:var(--ui-accent)]" />
              <div>
                <h2 className="text-base font-bold text-[var(--text-1)]">Custódia móvel e sincronização simulada</h2>
                <p className="text-xs text-[var(--text-3)]">Data Mule BLE · S14-T6 · execução local com dados simulados</p>
              </div>
            </div>
            <SimulatedBadge />
          </div>

          <div className="flex flex-wrap gap-3">
            <button
              type="button"
              onClick={connect}
              className="btn-brand min-h-10 rounded-xl px-4 py-2 text-xs font-bold"
            >
              Conectar nó BLE
            </button>
            <button
              type="button"
              onClick={sync}
              className="min-h-10 rounded-xl border border-[var(--line)] bg-[var(--panel-glass-mid)] px-4 py-2 text-xs font-semibold text-[var(--text-1)] transition hover:bg-[var(--panel-glass-strong)]"
            >
              Sincronizar gateway
            </button>
            <button
              type="button"
              onClick={() => void refresh()}
              disabled={syncLoading}
              className="inline-flex min-h-10 items-center gap-1.5 rounded-xl border border-[var(--line)] bg-[var(--panel-glass-mid)] px-4 py-2 text-xs font-semibold text-[var(--text-1)] transition hover:bg-[var(--panel-glass-strong)] disabled:opacity-50"
            >
              <RefreshCw size={13} aria-hidden="true" className={syncLoading ? 'animate-spin' : ''} />
              Atualizar estado
            </button>
          </div>

          <p className="rounded-xl border border-[var(--line)] bg-[var(--panel-glass-mid)] px-4 py-3 text-sm text-[var(--text-2)]">
            Estado (simulado): <strong className="text-[var(--text-1)]">{state}</strong>
          </p>

          {error ? (
            <p role="alert" className="rounded-xl border border-[color:var(--status-critico)]/30 bg-[color:var(--status-critico)]/10 p-3 text-sm text-[color:var(--status-critico)]">
              {error}
            </p>
          ) : null}
        </section>

        <section className="metric-card space-y-4" aria-label="Mensagens simuladas sob custódia">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-bold text-[var(--text-1)]">Mensagens sob custódia local</h2>
              <p className="text-xs text-[var(--text-3)]">Fila local IndexedDB para transporte simulado sem hardware BLE físico.</p>
            </div>
            <SimulatedBadge />
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-[10px] uppercase tracking-[0.08em] text-[var(--text-3)]">
                <tr className="border-b border-[var(--line)]">
                  <th className="p-2">Mensagem</th>
                  <th className="p-2">Origem</th>
                  <th className="p-2">Sequência</th>
                  <th className="p-2">Estado</th>
                </tr>
              </thead>
              <tbody>
                {messages.map((item) => (
                  <tr key={item.localId} className="border-b border-[var(--line)] last:border-0">
                    <td className="p-2 font-mono text-xs">{item.messageId}</td>
                    <td className="p-2">{item.deviceId}</td>
                    <td className="p-2">{item.sequenceNumber}</td>
                    <td className="p-2">{item.custodyState}</td>
                  </tr>
                ))}
                {messages.length === 0 ? (
                  <tr>
                    <td colSpan={4} className="p-4 text-xs text-[var(--text-3)]">
                      Nenhuma mensagem persistida ainda.
                    </td>
                  </tr>
                ) : null}
              </tbody>
            </table>
          </div>
        </section>

        <section className="metric-card space-y-4" aria-label="Estado de sincronização simulada no gateway">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-bold text-[var(--text-1)]">Sincronização no gateway (dados simulados)</h2>
              <p className="text-xs text-[var(--text-3)]">
                Leituras e cursores simulados da frota local{gatewaySync ? ` · atualizado às ${gatewaySync.atualizadoEm}` : ''}.
              </p>
            </div>
            <SimulatedBadge />
          </div>

          {gatewaySync ? (
            <>
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <div className="data-tile p-3">
                  <p className="text-[10px] uppercase tracking-[0.08em] text-[var(--text-3)]">Dispositivos simulados</p>
                  <p className="mt-1 text-xl font-bold text-[var(--text-1)]">{gatewaySync.dispositivos.length}</p>
                </div>
                <div className="data-tile p-3">
                  <p className="text-[10px] uppercase tracking-[0.08em] text-[var(--text-3)]">Backlog simulado</p>
                  <p className="mt-1 text-xl font-bold text-[var(--text-1)]">{gatewaySync.backlogTotal}</p>
                </div>
                <div className="data-tile p-3">
                  <p className="text-[10px] uppercase tracking-[0.08em] text-[var(--text-3)]">Perdas registradas</p>
                  <p className="mt-1 text-xl font-bold text-[var(--text-1)]">{gatewaySync.perdasRegistradas}</p>
                </div>
              </div>
              {gatewaySync.dispositivos.length > 0 ? (
                <div className="overflow-x-auto">
                  <table className="w-full min-w-[540px] text-left text-xs">
                    <thead className="text-[10px] uppercase tracking-[0.08em] text-[var(--text-3)]">
                      <tr className="border-b border-[var(--line)]">
                        <th className="p-2">Dispositivo (simulado)</th>
                        <th className="p-2">Último ACK</th>
                        <th className="p-2">Backlog</th>
                        <th className="p-2">Atraso máximo</th>
                      </tr>
                    </thead>
                    <tbody>
                      {gatewaySync.dispositivos.slice(0, 10).map((device) => (
                        <tr key={device.device_id} className="border-b border-[var(--line)] last:border-0 text-[var(--text-2)]">
                          <td className="p-2 font-mono font-semibold text-[var(--text-1)]">{device.device_id}</td>
                          <td className="p-2">seq. {device.ultimo_ack}</td>
                          <td className="p-2">{device.backlog}</td>
                          <td className="p-2">{device.atraso_maximo_segundos == null ? 'n/d' : `${device.atraso_maximo_segundos}s`}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : null}
            </>
          ) : (
            <p className="text-xs text-[var(--text-3)]">Consultando cursores simulados do gateway...</p>
          )}
        </section>

        <p className="text-xs text-[var(--text-3)]">
          Android + Chrome + HTTPS são pré-requisitos para Web Bluetooth real. iPhone, BLE físico e execução em segundo plano permanecem fora do contrato desta etapa.
        </p>
      </div>
    </AppShell>
  );
}
