#!/usr/bin/env bash
set -Eeuo pipefail

# Backup operacional do gateway. O destino precisa ser configurado
# explicitamente e, por padrão, estar em outro dispositivo que o banco.
COMPOSE_FILE="${COMPOSE_FILE:-docker-compose.yml}"
EDGE_COMPOSE_FILE="${EDGE_COMPOSE_FILE:-docker-compose.edge.yml}"
BACKUP_DEVICE="${FIELDNODE_EDGE_BACKUP_DEVICE:-}"
DB_PATH="${FIELDNODE_EDGE_DB_PATH:-/srv/fieldnode/mysql}"
BACKUP_KEEP="${FIELDNODE_EDGE_BACKUP_KEEP:-7}"
PASSPHRASE_FILE="${FIELDNODE_BACKUP_PASSPHRASE_FILE:-}"
DATABASE="${FIELDNODE_BACKUP_DATABASE:-${DB_NAME:-fieldnode_db}}"
LOCK_FILE="${FIELDNODE_EDGE_BACKUP_LOCK:-/run/lock/fieldnode-edge-backup.lock}"

die() { echo "edge_backup: $*" >&2; exit 2; }
[[ -n "$BACKUP_DEVICE" && "$BACKUP_DEVICE" = /* && -d "$BACKUP_DEVICE" ]] || die "FIELDNODE_EDGE_BACKUP_DEVICE deve apontar para um diretório absoluto existente"
[[ "$BACKUP_KEEP" =~ ^[1-9][0-9]*$ ]] || die "FIELDNODE_EDGE_BACKUP_KEEP inválido"
[[ "$DATABASE" =~ ^[A-Za-z0-9_]+$ ]] || die "nome de banco inválido"
[[ -r "$PASSPHRASE_FILE" ]] || die "FIELDNODE_BACKUP_PASSPHRASE_FILE deve apontar para arquivo protegido"
[[ -d "$DB_PATH" ]] || die "FIELDNODE_EDGE_DB_PATH não existe: $DB_PATH"
command -v docker >/dev/null || die "docker não encontrado"
command -v sha256sum >/dev/null || die "sha256sum não encontrado"
command -v flock >/dev/null || die "flock não encontrado"

mkdir -p "$BACKUP_DEVICE/.staging" "$BACKUP_DEVICE/logs"
mkdir -p "$(dirname "$LOCK_FILE")"
exec 9>"$LOCK_FILE"
flock -n 9 || die "já existe um backup em execução"

device_id() { stat -c '%d' "$1" 2>/dev/null || true; }
db_device="$(device_id "$DB_PATH")"
backup_device="$(device_id "$BACKUP_DEVICE")"
if [[ -n "$db_device" && -n "$backup_device" && "$db_device" = "$backup_device" && "${FIELDNODE_EDGE_BACKUP_ALLOW_SAME_DEVICE:-}" != "1" ]]; then
  die "destino está no mesmo dispositivo do banco; use disco separado ou permita apenas um teste explícito"
fi

compose=( -f "$COMPOSE_FILE" -f "$EDGE_COMPOSE_FILE" --profile edge )
backup_id="$(date -u +%Y%m%dT%H%M%SZ)"
staging="$BACKUP_DEVICE/.staging/$backup_id"
final="$BACKUP_DEVICE/fieldnode_$backup_id"
mkdir -p "$staging"
cleanup() { rm -rf -- "$staging"; }
trap cleanup EXIT
started="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

docker compose "${compose[@]}" exec -T db sh -c 'MYSQL_PWD="$DB_PASSWORD" mysqlcheck --check "$1"' sh "$DATABASE" >"$staging/check-table.txt"
docker compose "${compose[@]}" exec -T db sh -c 'MYSQL_PWD="$DB_PASSWORD" mysqldump --single-transaction --routines --triggers --events --hex-blob "$1"' sh "$DATABASE" | gzip -c >"$staging/database.sql.gz"
openssl enc -aes-256-cbc -pbkdf2 -iter 600000 -salt -in "$staging/database.sql.gz" -out "$staging/database.sql.gz.enc" -pass "file:$PASSPHRASE_FILE"
rm -f "$staging/database.sql.gz"

docker compose "${compose[@]}" exec -T db sh -c 'MYSQL_PWD="$DB_PASSWORD" mysql "$1" -N -B -e "SELECT TABLE_NAME, TABLE_ROWS FROM information_schema.tables WHERE TABLE_SCHEMA = DATABASE() ORDER BY TABLE_NAME"' sh "$DATABASE" >"$staging/table-counts.tsv"
docker compose "${compose[@]}" exec -T db sh -c 'MYSQL_PWD="$DB_PASSWORD" mysql "$1" -N -B -e "SELECT '\''Decision'\'', COUNT(*) FROM api_tcc_decision; SELECT '\''WorkOrder'\'', COUNT(*) FROM api_tcc_workorder;"' sh "$DATABASE" >"$staging/domain-counts.tsv"
cat >"$staging/identity.env" <<EOF
NODE_ID=${NODE_ID:-}
NODE_ROLE=${NODE_ROLE:-edge}
DATABASE=$DATABASE
BACKUP_ID=$backup_id
EOF
sha256sum "$staging/database.sql.gz.enc" "$staging/table-counts.tsv" "$staging/domain-counts.tsv" "$staging/identity.env" >"$staging/checksums.sha256"
artifact_sha="$(sha256sum "$staging/database.sql.gz.enc" | awk '{print $1}')"
finished="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
cat >"$staging/manifest.env" <<EOF
backup_id=$backup_id
started_at=$started
finished_at=$finished
gateway=${NODE_ID:-unknown}
node_role=${NODE_ROLE:-edge}
database=$DATABASE
database_engine=mysql
artifact=database.sql.gz.enc
artifact_sha256=$artifact_sha
integrity=mysqlcheck
previous_backup=$(find "$BACKUP_DEVICE" -mindepth 1 -maxdepth 1 -type d -name 'fieldnode_*' -printf '%f\n' 2>/dev/null | sort | tail -n 1)
status=validated
EOF
mv -- "$staging" "$final"
trap - EXIT
printf 'backup_id=%s status=validated path=%s artifact_sha256=%s\n' "$backup_id" "$final" "$artifact_sha"

mapfile -t old_backups < <(find "$BACKUP_DEVICE" -mindepth 1 -maxdepth 1 -type d -name 'fieldnode_*' -printf '%T@ %p\n' | sort -nr | awk '{print $2}')
if (( ${#old_backups[@]} > BACKUP_KEEP )); then
  for old in "${old_backups[@]:BACKUP_KEEP}"; do
    [[ "$old" != "$final" ]] && rm -rf -- "$old"
  done
fi
