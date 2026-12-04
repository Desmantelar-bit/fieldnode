import { getAll, putMuleMessage, updateMuleMessage, type MuleMessage } from '@/lib/offline/db';

type BluetoothRemoteGATTCharacteristicLike = {
  startNotifications(): Promise<BluetoothRemoteGATTCharacteristicLike>;
  addEventListener(type: 'characteristicvaluechanged', listener: (event: Event) => void): void;
  writeValue(value: BufferSource): Promise<void>;
  value?: DataView;
};
type BluetoothDeviceLike = {
  name?: string;
  gatt?: { connect(): Promise<{ getPrimaryService(uuid: string): Promise<{ getCharacteristic(uuid: string): Promise<BluetoothRemoteGATTCharacteristicLike> }> }> };
  addEventListener(type: 'gattserverdisconnected', listener: () => void): void;
};

export const NUS_SERVICE_UUID = '6e400001-b5a3-f393-e0a9-e50e24dcca9e';
export const NUS_TX_UUID = '6e400003-b5a3-f393-e0a9-e50e24dcca9e';
export const NUS_RX_UUID = '6e400002-b5a3-f393-e0a9-e50e24dcca9e';

type Frame = {
  v: 1; type: 'message' | 'hello' | 'ack'; session_id: string;
  message_id?: string; device_id?: string; sequence_number?: number;
  fragment?: number; total?: number; payload?: Record<string, unknown>; payload_chunk?: string;
  payload_hash?: string; ack_kind?: 'custody' | 'final'; status?: string;
};

export type MuleClientEvents = {
  onState?: (state: string) => void;
  onMessage?: (message: MuleMessage) => void;
  onError?: (error: Error) => void;
};

function stable(value: unknown): string {
  if (value === null || typeof value !== 'object') return JSON.stringify(value);
  if (Array.isArray(value)) return `[${value.map(stable).join(',')}]`;
  return `{${Object.entries(value as Record<string, unknown>).sort(([a], [b]) => a.localeCompare(b)).map(([key, item]) => `${JSON.stringify(key)}: ${stable(item)}`).join(', ')}}`;
}

async function sha256(payload: Record<string, unknown>) {
  const bytes = new TextEncoder().encode(stable(Object.fromEntries(Object.entries(payload).filter(([key]) => key !== 'via'))));
  const digest = await crypto.subtle.digest('SHA-256', bytes);
  return [...new Uint8Array(digest)].map((byte) => byte.toString(16).padStart(2, '0')).join('');
}

function encode(frame: Frame) { return new TextEncoder().encode(JSON.stringify(frame)); }

export function checkBleSupport() {
  if (!window.isSecureContext) throw new Error('Web Bluetooth exige HTTPS ou localhost.');
  if (!('bluetooth' in navigator)) throw new Error('Este navegador não disponibiliza Web Bluetooth. Use Chrome no Android.');
}

export class MuleBleClient {
  private device?: BluetoothDeviceLike;
  private rx?: BluetoothRemoteGATTCharacteristicLike;
  private tx?: BluetoothRemoteGATTCharacteristicLike;
  private readonly fragments = new Map<string, Map<number, Frame>>();
  private readonly events: MuleClientEvents;

  constructor(events: MuleClientEvents = {}) { this.events = events; }

  async connect() {
    checkBleSupport();
    this.events.onState?.('procurando dispositivo');
    const bluetooth = (navigator as Navigator & { bluetooth: { requestDevice(options: unknown): Promise<BluetoothDeviceLike> } }).bluetooth;
    this.device = await bluetooth.requestDevice({ filters: [{ services: [NUS_SERVICE_UUID] }] });
    this.device.addEventListener('gattserverdisconnected', () => this.events.onState?.('desconectado; mensagens persistidas permanecem pendentes'));
    const server = await this.device.gatt?.connect();
    if (!server) throw new Error('GATT indisponível no dispositivo.');
    const service = await server.getPrimaryService(NUS_SERVICE_UUID);
    this.tx = await service.getCharacteristic(NUS_TX_UUID);
    this.rx = await service.getCharacteristic(NUS_RX_UUID);
    await this.tx.startNotifications();
    this.tx.addEventListener('characteristicvaluechanged', (event: Event) => void this.consume((event.target as unknown as BluetoothRemoteGATTCharacteristicLike).value));
    await this.rx.writeValue(encode({ v: 1, type: 'hello', session_id: crypto.randomUUID() }));
    this.events.onState?.(`conectado: ${this.device.name || 'dispositivo BLE'}`);
  }

  private async consume(value?: DataView) {
    if (!value) return;
    try {
      const frame = JSON.parse(new TextDecoder().decode(value)) as Frame;
      if (frame.v !== 1 || frame.type !== 'message' || !frame.message_id || !frame.device_id || (frame.payload === undefined && frame.payload_chunk === undefined)) return;
      const key = `${frame.session_id}:${frame.message_id}`;
      const parts = this.fragments.get(key) || new Map<number, Frame>();
      parts.set(frame.fragment || 0, frame);
      this.fragments.set(key, parts);
      if (parts.size < (frame.total || 1)) return;
      const ordered = [...parts.values()].sort((a, b) => (a.fragment || 0) - (b.fragment || 0));
      const payload = ordered[0].payload_chunk !== undefined
        ? JSON.parse(ordered.map((part) => part.payload_chunk || '').join('')) as Record<string, unknown>
        : ordered[0].payload!;
      const hash = await sha256(payload);
      if (hash !== frame.payload_hash) throw new Error(`hash inválido para ${frame.message_id}`);
      const message: MuleMessage = { localId: crypto.randomUUID(), deviceId: frame.device_id, messageId: frame.message_id,
        sequenceNumber: frame.sequence_number || 0, payload, payloadHash: hash, custodyState: 'CUSTODY_ACCEPTED',
        sessionId: frame.session_id, receivedAt: new Date().toISOString(), attempts: 0, lastError: null };
      await putMuleMessage(message);
      if (!this.rx) throw new Error('canal BLE de retorno indisponível');
      await this.rx.writeValue(encode({ v: 1, type: 'ack', session_id: frame.session_id, message_id: frame.message_id,
        device_id: frame.device_id, sequence_number: frame.sequence_number, payload_hash: hash, ack_kind: 'custody', status: 'acked' }));
      this.events.onMessage?.(message);
      this.fragments.delete(key);
    } catch (error) { this.events.onError?.(error instanceof Error ? error : new Error(String(error))); }
  }
}

export async function syncPendingMuleMessages(apiUrl = '/api/telemetria/') {
  const pending = (await getAll<MuleMessage>('mule-messages')).filter((item) => item.custodyState !== 'DELIVERED');
  let delivered = 0;
  for (const item of pending) {
    const response = await fetch(apiUrl, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(item.payload) });
    if (!response.ok) { await updateMuleMessage(item.localId, { custodyState: 'RETRY_PENDING', attempts: item.attempts + 1, lastError: `HTTP ${response.status}` }); continue; }
    const ack = await response.json() as Record<string, unknown>;
    if (ack.message_id !== item.messageId || ack.payload_hash !== item.payloadHash || !['acked', 'duplicate'].includes(String(ack.status))) {
      await updateMuleMessage(item.localId, { custodyState: 'RETRY_PENDING', lastError: 'ACK final não corresponde à mensagem' }); continue;
    }
    await updateMuleMessage(item.localId, { custodyState: 'DELIVERED', lastError: null });
    delivered++;
  }
  return { attempted: pending.length, delivered };
}
