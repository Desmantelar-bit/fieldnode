# S13-T5/T6 · Relatório de replicação e conflitos

Data da bancada: 19/11/2026.

## Implementado

- `DomainChange` mantém identidade `(node_id, hlc_l, hlc_c)`, `origin_node` e
  `payload_hash`.
- `ReplicationPeer` guarda credencial por hash e cursores separados para o
  que foi recebido e o que o peer confirmou como recebido.
- `POST /api/v1/replication/push` aplica lote de até 1.000 mudanças e devolve
  ACK cumulativo.
- `GET /api/v1/replication/pull?since=l:c` entrega mudanças ordenadas por HLC,
  exclui o próprio `origin_node` e aceita gzip.
- `replicate <peer>` usa retry exponencial e registra falhas na DLQ com
  `contexto=REPLICATION`.
- `Proposal(PENDENTE)` e `ConflictLog` implementam autoridade e explicação de
  conflitos; decisões usam a precedência PENDENTE < ADIADA < APROVADA <
  EM_EXECUCAO < EXECUTADA. Rejeição/cancelamento exige papel autorizado.

## Evidência executada

| Verificação | Resultado |
|---|---|
| `manage.py check` | VERIFICADO, sem issues |
| push duplicado | VERIFICADO, segundo envio retorna `duplicate` |
| autoridade gateway/cloud | VERIFICADO, cria `Proposal` e `ConflictLog` |
| credencial HTTP + filtro de origem | VERIFICADO |
| 1.000 mudanças ordenadas | VERIFICADO, 3,317 s em SQLite de teste, aproximadamente 3,317 ms por mil mudanças |
| 10.000 mudanças ordenadas | VERIFICADO, 21,020 s em SQLite de teste |

Os tempos são de bancada local com SQLite e incluem persistência de cada
envelope. Não representam latência MySQL, rede real ou gateway físico.

## Limites preservados

Telemetria não foi movida para este canal: continua usando o protocolo S6 e
seu `SyncCursor`. O comando precisa de `FIELDNODE_REPLICATION_KEY` no ambiente;
o modelo persiste somente o hash da credencial.
