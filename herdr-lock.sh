#!/usr/bin/env bash
# Uso: ./herdr-lock.sh <recurso> <comando...>
# Reserva un recurso compartido entre copias (db, app), espera si otra copia
# lo tiene, ejecuta el comando y lo libera al terminar. Ver docs/herdr.md.
set -uo pipefail
res="${1:?Uso: ./herdr-lock.sh <recurso> <comando...>}"; shift
common="$(git rev-parse --git-common-dir)"
locks="$(cd "$common/.." && pwd)/.claude/state/locks"
mkdir -p "$locks"
lock="$locks/$res"
until mkdir "$lock" 2>/dev/null; do
  echo "Esperando a que se libere '$res' (lo usa: $(cat "$lock/owner" 2>/dev/null || echo '?'))..."
  sleep 10
done
echo "$PWD" > "$lock/owner"
trap 'rm -rf "$lock"' EXIT INT TERM
"$@"
