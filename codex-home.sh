#!/usr/bin/env bash
# Herdr conserva el cwd de la copia y carga el lanzador del home.
set -euo pipefail
raiz="$(cd -- "$(dirname -- "$0")" && pwd -P)"
base="$(git -C "$raiz" rev-parse --path-format=absolute --git-common-dir)"
exec python3 -IB "${base%/.git}/.codex/launch.py" "$@"
