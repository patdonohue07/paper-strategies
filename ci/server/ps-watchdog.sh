#!/bin/sh
# Paper Strategies shop watchdog. systemd timer, every 2 minutes, on the shop droplet.
# Restarts the live shop containers when one stops or turns unhealthy, or when the public health check
# (through the TLS proxy, from the server itself) fails 3 runs in a row. At most 3 restarts per rolling hour,
# after that it only logs, so a broken release never loops. Pause it: touch /etc/ps-watchdog.pause
# Test without touching anything: DRY=1 (commands are logged, not run).
set -u
PROJECT=${PROJECT:-ps-housing-smp-v5}
COMPOSE_FILE=${COMPOSE_FILE:-/root/ps-housing-smp-v6-transfer/release/compose.release.json}
ENV_FILE=${ENV_FILE:-/etc/ps-housing-smp-v5/controls}
HEALTH_URL=${HEALTH_URL:-https://shop.donohuecapital.com/health}
STATE=${STATE:-/var/lib/ps-watchdog}
LOG=${LOG:-/var/log/ps-watchdog.log}
DRY=${DRY:-0}
mkdir -p "$STATE"
log() { echo "$(date -u +%FT%TZ) $*" >> "$LOG"; }
do_run() { if [ "$DRY" = 1 ]; then log "DRY $*"; else "$@" >> "$LOG" 2>&1 || log "FAILED $*"; fi; }
[ -e /etc/ps-watchdog.pause ] && { log "paused"; exit 0; }

budget() {  # 0 when another restart is allowed this hour, and records it
  now=$(date +%s); touch "$STATE/restarts"
  awk -v n="$now" '$1 > n - 3600' "$STATE/restarts" > "$STATE/restarts.new" && mv "$STATE/restarts.new" "$STATE/restarts"
  if [ "$(wc -l < "$STATE/restarts")" -ge 3 ]; then log "SKIP $1: 3 restarts in the last hour"; return 1; fi
  echo "$now" >> "$STATE/restarts"
}

bad=""
missing=0
for svc in web worker proxy; do
  c="$PROJECT-$svc-1"
  st=$(docker inspect -f '{{.State.Status}}/{{if .State.Health}}{{.State.Health.Status}}{{end}}' "$c" 2>/dev/null) || st=missing/
  case "$st" in
    running/|running/healthy|running/starting) ;;
    missing/) missing=1; log "STATE $c missing" ;;
    *) bad="$bad $c"; log "STATE $c $st" ;;
  esac
done
if [ "$missing" = 1 ]; then
  budget "compose up" && { log "UP $PROJECT"; do_run docker compose -p "$PROJECT" -f "$COMPOSE_FILE" --env-file "$ENV_FILE" up -d; }
elif [ -n "$bad" ]; then
  # shellcheck disable=SC2086
  budget "restart$bad" && { log "RESTART$bad"; do_run docker restart $bad; }
fi

host=$(echo "$HEALTH_URL" | sed -E 's#^https://([^/:]+).*#\1#')
if curl -fsS -m 10 --resolve "$host:443:127.0.0.1" "$HEALTH_URL" 2>/dev/null | grep -q '"ok":true'; then
  echo 0 > "$STATE/fails"
else
  n=$(( $(cat "$STATE/fails" 2>/dev/null || echo 0) + 1 )); echo "$n" > "$STATE/fails"; log "HEALTH fail $n"
  if [ "$n" -ge 3 ]; then
    echo 0 > "$STATE/fails"
    budget "health restart" && { log "RESTART $PROJECT-web-1 $PROJECT-proxy-1 (health failed 3x)"; do_run docker restart "$PROJECT-web-1" "$PROJECT-proxy-1"; }
  fi
fi
date -u +%FT%TZ > "$STATE/last-run"
