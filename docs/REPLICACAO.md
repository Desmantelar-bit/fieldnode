# Replicação bidirecional de domínio

Este contrato replica somente mudanças de domínio. Telemetria continua no
protocolo S6, com `message_id`, `sequence_number` e `SyncCursor` próprios.

## Envelope e transporte

`POST /api/v1/replication/push` recebe `{ "changes": [...] }`. Cada mudança
tem `node_id`, `origin_node`, HLC (`hlc_l`, `hlc_c`), entidade, operação,
payload e `payload_hash`. O receptor responde com ACK cumulativo `l:c`.

`GET /api/v1/replication/pull?since=l:c` devolve até 1.000 mudanças em ordem
HLC. Pode responder gzip quando o peer anuncia `Accept-Encoding: gzip`.
Reenvio é seguro: a identidade `(node_id, hlc_l, hlc_c)` é única.

## Matriz S13-T6

| Caso | Resultado | Registro |
|---|---|---|
| Mudança nova, mesma autoridade | aplica uma vez | `DomainChange` |
| Replay da mesma mudança | `duplicate`, sem nova aplicação | nenhum conflito |
| Edição da nuvem em entidade nascida no gateway | não altera a entidade | `Proposal(PENDENTE)` + `ConflictLog` |
| `PENDENTE` contra `APROVADA` | `APROVADA` ganha | `ConflictLog(status_precedence)` |
| `APROVADA` contra `EXECUTADA` | `EXECUTADA` ganha | `ConflictLog(status_precedence)` |
| Aprovação simultânea | maior HLC ganha; depois maior `node_id` | `ConflictLog` |
| Rejeição/cancelamento sem papel autorizado | rejeitado | `ConflictLog(protected_terminal_status)` |
| Exclusão contra edição | segue a ordem do envelope; a exclusão vencedora é aplicada | `DomainChange` |
| Mudança com `origin_node` igual ao peer | não é reenviada ao próprio autor | filtro de pull |

Toda falha de aplicação vai para `DeadLetterEntry(contexto=REPLICATION)`.
O comando `replicate <peer>` usa retry exponencial e só atualiza seu ACK
depois da resposta do peer.
