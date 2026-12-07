#!/usr/bin/env bash
# Herdr conserva el cwd de la copia y carga el lanzador del home.
set -euo pipefail
raiz="$(cd -- "$(dirname -- "$0")" && pwd -P)"
exec python3 "$raiz/.codex/launch.py" "$@"
