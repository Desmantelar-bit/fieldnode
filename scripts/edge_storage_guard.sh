#!/usr/bin/env bash
set -Eeuo pipefail

VOLUME="${FIELDNODE_EDGE_STORAGE_VOLUME:-/srv/fieldnode}"
ALERT_PERCENT="${FIELDNODE_EDGE_STORAGE_ALERT_PERCENT:-80}"
CRITICAL_PERCENT="${FIELDNODE_EDGE_STORAGE_CRITICAL_PERCENT:-95}"
RAW_DIR="${FIELDNODE_EDGE_RAW_CLASS_C_DIR:-}"
LOG_FILE="${FIELDNODE_EDGE_STORAGE_LOG:-/var/log/fieldnode-storage.log}"
command -v df >/dev/null || { echo "df não encontrado" >&2; exit 2; }
used="$(df -P "$VOLUME" | awk 'NR==2 {gsub(/%/,"",$5); print $5}')"
[[ "$used" =~ ^[0-9]+$ ]] || { echo "não foi possível medir $VOLUME" >&2; exit 2; }
timestamp="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
state=normal
(( used >= ALERT_PERCENT )) && state=alert
(( used >= CRITICAL_PERCENT )) && state=critical
line="timestamp=$timestamp volume=$VOLUME used_percent=$used alert_percent=$ALERT_PERCENT state=$state"
mkdir -p "$(dirname "$LOG_FILE")" 2>/dev/null || true
echo "$line" | tee -a "$LOG_FILE"
if [[ "$state" = critical && -n "$RAW_DIR" && -d "$RAW_DIR" ]]; then
  echo "raw_class_c_rotation=not_automatic; decisions_and_workorders_preserved=true" | tee -a "$LOG_FILE"
  echo "critical storage: configure an approved, audited raw-class-C retention job before deletion" >&2
  exit 1
fi
(( used >= ALERT_PERCENT )) && exit 1
