#!/usr/bin/env bash
# Uso: ./herdr-feature.sh <id> ["tarea"]
# Crea una copia aislada de este repositorio en la rama feat/<id>, dentro de
# ../<carpeta>_worktrees/<id>, y abre ahí un espacio de Herdr con su propio
# Claude. <id> es el de una feature (12) o el de una acción (D43).
# Ver docs/herdr.md.
set -euo pipefail
id="${1:?Uso: ./herdr-feature.sh <id> [tarea]}"
case "$id" in *[!A-Za-z0-9_-]*) echo "El id solo lleva letras, números, - y _: $id" >&2; exit 1;; esac
home="$(cd "$(dirname "$0")" && pwd)"

# ── Proyecto ─────────────────────────────────────────────
# Repositorios de código con su propio git dentro del home; vacío si el código
# vive en este mismo repositorio.
repos=()
# Config local que no se versiona y la copia necesita.
local_files=(.claude/settings.local.json .env)
# Lo que hay que instalar en la copia antes de trabajar.
setup() { :; }
copies="$(dirname "$home")/$(basename "$home")_worktrees"
max_copies=2
# ─────────────────────────────────────────────────────────

dest="$copies/$id"
branch="feat/$id"
task="${2:-Trabaja $id siguiendo tu flujo normal.} Estás en una copia: lee docs/herdr.md › Entregar."

if [ -f "$home/.git" ]; then echo "Ya estás en una copia: lanza las features desde el home." >&2; exit 1; fi
if [ ! -d "$dest" ]; then
  running="$(git -C "$home" worktree list --porcelain | grep -c '^branch refs/heads/feat/' || true)"
  if [ "$running" -ge "$max_copies" ]; then
    echo "Ya hay $running copias (como mucho $max_copies): integra una antes, o lánzala cuando termine." >&2
    exit 1
  fi
fi

# La copia sale de main: lo que necesita tiene que estar en un commit. Lo demás
# (otra sesión a medias) no entra en la copia y no la frena.
need=(specs .claude AGENTS.md CLAUDE.md docs/herdr.md docs/verification.md init.sh lint.sh herdr-feature.sh herdr-lock.sh)
case "$id" in *[!0-9]*) ;; *) need+=(feature_list.json);; esac
dirty="$(git -C "$home" status --porcelain -- "${need[@]}")"
if [ -n "$dirty" ]; then
  printf 'La copia necesita estos cambios del home y no están en un commit: hazlo primero.\n%s\n' "$dirty" >&2
  exit 1
fi
for r in "$home" ${repos[@]+"${repos[@]/#/$home/}"}; do
  if [ -n "$(git -C "$r" status --porcelain)" ]; then
    echo "Aviso: hay cambios sin commitear en $r; la copia no los lleva."
  fi
done

add_wt() {
  if git -C "$1" show-ref --verify --quiet "refs/heads/$branch"; then
    git -C "$1" worktree add "$2" "$branch"
  else
    git -C "$1" worktree add -b "$branch" "$2" main
  fi
}

if [ ! -d "$dest" ]; then
  mkdir -p "$copies"
  add_wt "$home" "$dest"
  for r in ${repos[@]+"${repos[@]}"}; do add_wt "$home/$r" "$dest/$r"; done
  for f in ${local_files[@]+"${local_files[@]}"}; do
    if [ -f "$home/$f" ]; then mkdir -p "$(dirname "$dest/$f")"; cp "$home/$f" "$dest/$f"; fi
  done
  setup "$dest"
fi

winpath() {
  if command -v cygpath >/dev/null 2>&1; then cygpath -w "$1"
  elif command -v wslpath >/dev/null 2>&1; then wslpath -w "$1"
  else echo "$1"; fi
}
ha="$(command -v herdr-app || command -v herdr-app.exe || true)"
hc="$(command -v hc || command -v hc.exe || true)"
if [ -z "$ha" ] || [ -z "$hc" ]; then
  echo "Copia lista en $dest, pero no encuentro herdr-app y hc para abrir el espacio." >&2
  exit 1
fi

# El terminal de esta sesión, a donde avisa la copia. Si la variable no llegó
# (WSL), lo dice hc: es el padre de cualquier terminal que se lance desde aquí.
me="${HC_TERMINAL_ID:-}"
if [ -z "$me" ]; then
  me="$("$hc" run --json --bg --rm --no-notify cmd.exe /c exit | sed -n 's/.*"parent":"\([^"]*\)".*/\1/p' || true)"
fi
if [ -n "$me" ]; then
  task="$task Al terminar o si te bloqueas, avisa al home con: $(basename "$hc") send $me \"$id lista -> $dest/progress/current.md\""
else
  task="$task No se sabe el terminal del home: al terminar, deja la entrega en progress/current.md."
fi

# La tarea va en un archivo y la lanza un script: así no hay comillas que
# atraviesen Herdr, Windows y bash.
mkdir -p "$dest/.claude/state"
printf '%s\n' "$task" > "$dest/.claude/state/task.md"
printf '%s\n' 'exec claude --dangerously-skip-permissions "$(cat .claude/state/task.md)"' > "$dest/.claude/state/launch.sh"
if command -v wslpath >/dev/null 2>&1; then
  argv="[\"wsl.exe\",\"--cd\",\"$dest\",\"-e\",\"bash\",\"-li\",\".claude/state/launch.sh\"]"
else
  argv='["bash","-li",".claude/state/launch.sh"]'
fi
"$ha" do space.new --name "$id" --folder "$(winpath "$dest")" --argv "$argv" --focus false
