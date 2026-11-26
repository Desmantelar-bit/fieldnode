# S13-T11/T12 - evidência de bancada

Data da execução: 2026-11-26

## Diagnóstico

- O edge usa MySQL persistente em `FIELDNODE_EDGE_DB_PATH`.
- Já existiam `scripts/backup.sh` e `scripts/restore.sh`, mas eram voltados ao dump central e não verificavam o dispositivo separado nem o domínio completo do gateway.
- O overlay edge não possuía proxy HTTPS nem DNS local versionado.
- O frontend já usa proxy same-origin em `/api` e possui Service Worker em produção.

## Implementado

- `scripts/edge_backup.sh`: backup completo diário, destino absoluto explícito, recusa do mesmo dispositivo, lock, staging atômico, `mysqlcheck`, dump gzip cifrado com AES-256-CBC/PBKDF2, manifesto, identidade, hashes, contagens de tabelas e contagens exatas de `Decision`/`WorkOrder`.
- `scripts/edge_restore.sh`: validação de hashes, descriptografia, gzip, banco-alvo explícito, confirmação contra restauração acidental, `mysqlcheck` e comparação de contagens de `Decision`/`WorkOrder`.
- `scripts/edge_storage_guard.sh`: estado normal/alerta/crítico, alerta em 80%, log e falha segura quando não existe política aprovada para rotação de classe C.
- `deploy/edge/Caddyfile`: `fieldnode.local` com `tls internal`, proxy para o frontend e compressão.
- `deploy/edge/dnsmasq.conf`: resolução local parametrizável por adaptação do IP do hotspot.
- `docker-compose.edge.yml`: serviço Caddy com persistência de CA/certificados e portas 80/443.
- `scripts/preflight.sh`: aviso explícito de que celular, Service Worker e Bluetooth exigem navegador; validade TLS opcional por host/porta configurados.
- `Makefile`: alvos `edge-backup` e `edge-storage`.

## Verificações executadas

| Verificação | Resultado |
|---|---|
| Sintaxe `bash -n` dos quatro scripts | VERIFICADO |
| `git diff --check` | VERIFICADO, apenas avisos de normalização LF/CRLF em arquivos existentes |
| Compose `config --no-interpolate` | VERIFICADO |
| Guardião em volume de bancada | VERIFICADO: detectou 94%, estado de alerta e saiu com código 1 |
| Backup sem destino explícito | VERIFICADO: recusou com código 2 |
| Dump/restore real MySQL em mídia separada | NÃO VERIFICADO: Docker edge e mídia USB não estavam provisionados nesta bancada |
| Corrupção controlada e recuperação em máquina limpa | NÃO VERIFICADO |
| Celular novo, CA confiável, Service Worker e Web Bluetooth | NÃO VERIFICADO: exige dispositivo físico e captura DevTools/vídeo |

## Operação

```bash
export FIELDNODE_EDGE_BACKUP_DEVICE=/media/fieldnode-backup
export FIELDNODE_BACKUP_PASSPHRASE_FILE=/etc/fieldnode/backup.pass
make edge-backup

export FIELDNODE_RESTORE_DATABASE=fieldnode_restore_20261126
export FIELDNODE_RESTORE_CONFIRM=RESTORE_EDGE_fieldnode_restore_20261126
./scripts/edge_restore.sh /media/fieldnode-backup/fieldnode_YYYYMMDDTHHMMSSZ
```

## Estado honesto

S13-T11: **IMPLEMENTADA NO REPOSITÓRIO, RESTORE FÍSICO PENDENTE**.

S13-T12: **IMPLEMENTADA NO REPOSITÓRIO, VALIDAÇÃO FÍSICA DO CELULAR PENDENTE**.

O hash verifica integridade, não autenticidade. A CA local exige instalação confiável no celular. A cadeia de auditoria histórica e a comparação integral de `DomainChange`/HLC permanecem dependentes da validação do domínio restaurado e do trabalho previsto para S16-T8; não foram declaradas como concluídas por inferência.
