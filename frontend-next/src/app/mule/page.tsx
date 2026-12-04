'use client';

import { useState } from 'react';
import { getAll, type MuleMessage } from '@/lib/offline/db';
import { MuleBleClient, checkBleSupport, syncPendingMuleMessages } from '@/lib/ble/muleClient';

export default function MulePage() {
  const [state, setState] = useState('pronto para conexão explícita');
  const [messages, setMessages] = useState<MuleMessage[]>([]);
  const [error, setError] = useState('');
  const refresh = () => getAll<MuleMessage>('mule-messages').then(setMessages).catch((reason) => setError(String(reason)));
  const connect = async () => {
    setError('');
    try { checkBleSupport(); const client = new MuleBleClient({ onState: setState, onMessage: () => void refresh(), onError: (reason) => setError(reason.message) }); await client.connect(); await refresh(); }
    catch (reason) { setError(reason instanceof Error ? reason.message : String(reason)); }
  };
  const sync = async () => { setState('sincronizando com gateway'); try { const result = await syncPendingMuleMessages(); setState(`${result.delivered} ACK(s) final(is) confirmado(s)`); await refresh(); } catch (reason) { setError(reason instanceof Error ? reason.message : String(reason)); } };
  return <main className="mx-auto w-full max-w-5xl space-y-6 px-6 py-10">
    <header><p className="text-sm uppercase tracking-[0.2em] text-emerald-700">Data Mule BLE · S14-T6</p><h1 className="mt-2 text-4xl font-semibold">custódia móvel, sem teatro de porcentagem</h1><p className="mt-3 max-w-2xl text-slate-600">Recebido via BLE é custódia local. Só vira entregue depois do ACK final do gateway.</p></header>
    <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm"><div className="flex flex-wrap gap-3"><button onClick={connect} className="rounded-xl bg-slate-900 px-4 py-3 text-white">Conectar nó BLE</button><button onClick={sync} className="rounded-xl border border-slate-300 px-4 py-3">Sincronizar gateway</button><button onClick={() => void refresh()} className="rounded-xl border border-slate-300 px-4 py-3">Atualizar estado</button></div><p className="mt-4 text-sm text-slate-600">Estado: <strong>{state}</strong></p>{error && <p role="alert" className="mt-3 rounded-xl bg-red-50 p-3 text-sm text-red-800">{error}</p>}</section>
    <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm"><h2 className="text-xl font-semibold">Mensagens sob custódia</h2><div className="mt-4 overflow-x-auto"><table className="w-full text-left text-sm"><thead><tr className="border-b"><th className="p-2">Mensagem</th><th className="p-2">Origem</th><th className="p-2">Sequência</th><th className="p-2">Estado</th></tr></thead><tbody>{messages.map((item) => <tr key={item.localId} className="border-b last:border-0"><td className="p-2 font-mono">{item.messageId}</td><td className="p-2">{item.deviceId}</td><td className="p-2">{item.sequenceNumber}</td><td className="p-2">{item.custodyState}</td></tr>)}{messages.length === 0 && <tr><td colSpan={4} className="p-4 text-slate-500">Nenhuma mensagem persistida ainda.</td></tr>}</tbody></table></div></section>
    <p className="text-xs text-slate-500">Android + Chrome + HTTPS são pré-requisitos. iPhone e execução BLE em segundo plano permanecem fora do contrato desta etapa.</p>
  </main>;
}
