# Gateway edge: backup, recuperação e HTTPS local

Este documento fecha a operação de S13-T11 e S13-T12 sem misturar evidência de bancada com validação física.

## Backup local

O gateway usa MySQL persistente. O backup local é uma cópia completa diária, não um incremental disfarçado. Cada ponto é gravado em `FIELDNODE_EDGE_BACKUP_DEVICE`, que deve ser um volume USB ou SSD separado e explicitamente montado. O script recusa o mesmo dispositivo do banco, salvo em teste controlado com `FIELDNODE_EDGE_BACKUP_ALLOW_SAME_DEVICE=1`.

Configure a passphrase em arquivo fora do repositório:

```bash
export FIELDNODE_EDGE_BACKUP_DEVICE=/media/fieldnode-backup
export FIELDNODE_BACKUP_PASSPHRASE_FILE=/etc/fieldnode/backup.pass
make edge-backup
```

O pacote contém `database.sql.gz.enc`, `mysqlcheck`, `table-counts.tsv`, identidade (`NODE_ID`/`NODE_ROLE`), `checksums.sha256` e `manifest.env`. A criptografia protege confidencialidade; SHA-256 verifica integridade, mas não prova autenticidade. Proteja o disco e a passphrase separadamente. A retenção padrão é de sete pontos completos.

Restore em ambiente limpo:

```bash
export FIELDNODE_RESTORE_DATABASE=fieldnode_restore_20261126
export FIELDNODE_RESTORE_CONFIRM=RESTORE_EDGE_fieldnode_restore_20261126
./scripts/edge_restore.sh /media/fieldnode-backup/fieldnode_YYYYMMDDTHHMMSSZ
```

O restore não sobrescreve o banco ativo por padrão. Ele valida hashes, abre o artefato, importa em banco-alvo explícito, executa `mysqlcheck` e relata `restore_status=validated`. A comparação de Decision e WorkOrder deve usar `table-counts.tsv` e consultas no banco restaurado. Isso é a evidência de dados recuperados, não uma promessa de teste físico que ainda não ocorreu.

A restauração do mesmo nó exige desligar o gateway original antes de reativar o `NODE_ID`. Um equipamento substituto recebe novo `NODE_ID`, novas credenciais e nova identidade criptográfica. Nunca opere dois gateways ativos com a mesma identidade.

## Espaço em disco

`make edge-storage` mede o volume configurado, registra o estado e retorna alerta a partir de 80%. Em nível crítico não apaga decisões, OS, auditoria, evidências nem dados pendentes de replicação. A rotação de classe C bruta só deve ser ligada a uma política aprovada, com retenção e registro; o guardião atual falha com segurança quando essa política não está configurada.

## HTTPS offline

A decisão D-35 é Caddy com `tls internal`, servindo `https://fieldnode.local` e fazendo proxy para o frontend. A CA e os certificados persistem em `/srv/fieldnode/caddy/data`. O DNS do hotspot deve resolver o hostname para o IP real do gateway; `deploy/edge/dnsmasq.conf` traz `192.168.50.1` somente como exemplo parametrizável. Não crie um segundo DHCP.

O operador instala a CA raiz do Caddy no celular durante o onboarding, antes da operação offline. Não há bypass de aviso TLS. O frontend usa `/api` same-origin, então o browser não precisa acessar `http://fieldnode.local:8000`.

## Validação e limites

O preflight testa serviços, URL HTTPS e, quando recebe host/porta de certificado, validade mínima. Ele não declara `navigator.serviceWorker.ready`, `window.isSecureContext` ou Web Bluetooth: esses itens exigem navegador e dispositivo reais.

No celular de teste, registrar:

1. modelo, sistema e navegador;
2. CA confiável e ausência de aviso TLS;
3. `window.isSecureContext === true`;
4. resolução de `navigator.serviceWorker.ready`;
5. existência de `navigator.bluetooth`, se suportado;
6. operação sem internet mantendo o hotspot;
7. captura do DevTools remoto e vídeo.

Até essa execução física, HTTPS e PWA estão implementados no repositório, mas a aceitação física do celular permanece não verificada. Um `curl 200` não é um celular, por mais otimista que esteja o terminal.
