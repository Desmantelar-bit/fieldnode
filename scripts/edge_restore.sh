#!/usr/bin/env bash
set -Eeuo pipefail

COMPOSE_FILE="${COMPOSE_FILE:-docker-compose.yml}"
EDGE_COMPOSE_FILE="${EDGE_COMPOSE_FILE:-docker-compose.edge.yml}"
BACKUP="${1:-}"
PASSPHRASE_FILE="${FIELDNODE_BACKUP_PASSPHRASE_FILE:-}"
TARGET_DB="${FIELDNODE_RESTORE_DATABASE:-}"
CONFIRM="${FIELDNODE_RESTORE_CONFIRM:-}"
die() { echo "edge_restore: $*" >&2; exit 2; }
[[ -d "$BACKUP" && -r "$BACKUP/manifest.env" ]] || die "informe o diretório de backup validado"
[[ -r "$BACKUP/database.sql.gz.enc" && -r "$BACKUP/checksums.sha256" ]] || die "artefatos do backup ausentes"
[[ -r "$PASSPHRASE_FILE" ]] || die "FIELDNODE_BACKUP_PASSPHRASE_FILE obrigatório"
[[ "$TARGET_DB" =~ ^[A-Za-z0-9_]+$ ]] || die "FIELDNODE_RESTORE_DATABASE explícito e seguro obrigatório"
[[ "$CONFIRM" = "RESTORE_EDGE_$TARGET_DB" ]] || die "confirmação ausente; use RESTORE_EDGE_$TARGET_DB"
sha256sum --check "$BACKUP/checksums.sha256" || die "hash do backup diverge"
command -v docker >/dev/null || die "docker não encontrado"
tmp="$(mktemp -d "${TMPDIR:-/tmp}/fieldnode-edge-restore.XXXXXX")"
trap 'rm -rf -- "$tmp"' EXIT
compose=( -f "$COMPOSE_FILE" -f "$EDGE_COMPOSE_FILE" --profile edge )
openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -in "$BACKUP/database.sql.gz.enc" -out "$tmp/database.sql.gz" -pass "file:$PASSPHRASE_FILE"
gzip -t "$tmp/database.sql.gz"
docker compose "${compose[@]}" exec -T db sh -c 'MYSQL_PWD="$DB_PASSWORD" mysql -e "CREATE DATABASE IF NOT EXISTS $1"' sh "$TARGET_DB"
gzip -dc "$tmp/database.sql.gz" | docker compose "${compose[@]}" exec -T db sh -c 'MYSQL_PWD="$DB_PASSWORD" mysql "$1"' sh "$TARGET_DB"
docker compose "${compose[@]}" exec -T db sh -c 'MYSQL_PWD="$DB_PASSWORD" mysqlcheck --check "$1"' sh "$TARGET_DB"
actual_domain_counts="$(docker compose "${compose[@]}" exec -T db sh -c 'MYSQL_PWD="$DB_PASSWORD" mysql "$1" -N -B -e "SELECT '\''Decision'\'', COUNT(*) FROM api_tcc_decision; SELECT '\''WorkOrder'\'', COUNT(*) FROM api_tcc_workorder;"' sh "$TARGET_DB" | tr -d '\r')"
expected_domain_counts="$(tr -d '\r' <"$BACKUP/domain-counts.tsv")"
[[ "$actual_domain_counts" = "$expected_domain_counts" ]] || die "contagens de Decision/WorkOrder divergem"
echo "restore_status=validated target_database=$TARGET_DB backup=$(basename "$BACKUP")"
