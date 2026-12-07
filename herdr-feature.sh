#!/usr/bin/env bash
# Uso: ./herdr-feature.sh [--agent <nombre>] <id> ["tarea"]
#      ./herdr-feature.sh --cerrar <id>   cierra la sesión de una copia que ya entregó
#      ./herdr-feature.sh --pasos <id>    pasos y tokens de cada sesión y subagente de una copia
# Crea una copia aislada del home y de cada repositorio de código en la rama
# feat/<id>, dentro de ../<carpeta del home>_worktrees/<id>, y abre ahí un
# espacio de Herdr con el agente elegido. <id> es el de una feature (12) o el
# de una acción (D43). La copia del home sale de la rama actual del home
# (normalmente main); la del código, de main. Ver docs/herdr.md y las skills
# lanzar, construir e integrar.
set -euo pipefail
agent=codex
if [[ ${1:-} == --agent ]]; then
  agent="${2:?Falta el nombre del agente}"
  shift 2
fi
id="${1:?Uso: ./herdr-feature.sh [--agent <nombre>] <id> [tarea]}"
home="$(cd "$(dirname "$0")" && pwd -P)"
registro="$home/arnes/agentes"
adaptador() {
  local nombre="$1" ruta="arnes/agentes/$1"
  if [[ -L "$home/arnes" || -L "$registro" || ! "$nombre" =~ ^[a-z][a-z0-9-]*$ || ! -f "$home/$ruta" || ! -x "$home/$ruta" || -L "$home/$ruta" ]]; then
    echo "Agente sin adaptador registrado: $nombre. Consulta --listar-agentes." >&2
    return 1
  fi
  if ! git -C "$home" ls-files --error-unmatch -- "$ruta" >/dev/null 2>&1 || ! git -C "$home" diff --quiet HEAD -- "$ruta"; then
    echo "El adaptador $nombre debe estar en un commit del home para ejecutarlo." >&2
    return 1
  fi
  printf '%s\n' "$home/$ruta"
}
if [[ "$id" == --listar-agentes ]]; then
  for archivo in "$registro"/*; do
    [[ -f "$archivo" ]] || continue
    adaptador "${archivo##*/}" >/dev/null || exit 1
    printf '%s\n' "${archivo##*/}"
  done
  exit 0
fi
validar_id() {
  [[ "$1" =~ ^[A-Za-z0-9_][A-Za-z0-9_-]*$ ]] || { echo "Id de copia no válido: $1" >&2; exit 1; }
}

id_copia() {
  validar_id "$1"
  if [[ "$1" =~ ^([Ff]-)?0*([1-9][0-9]*|0)$ ]]; then
    printf '%s\n' "${BASH_REMATCH[2]}"
  else
    printf '%s\n' "$1"
  fi
}

comprobar_copia() {
  local dir="$1" rama="$2"
  if [[ ! -f "$dir/.git" || "$(git -C "$dir" rev-parse --show-toplevel 2>/dev/null)" != "$dir" || "$(git -C "$dir" branch --show-current 2>/dev/null)" != "$rama" ]]; then
    echo "$dir no es una copia en $rama. Revisa esa carpeta." >&2
    return 1
  fi
}

# Entrada privada de la terminal recién creada. Solo recibe identificadores;
# la tarea no atraviesa las comillas de Windows, WSL ni bash.
if [[ "$id" == --sesion ]]; then
  copia="$(pwd -P)"
  [[ $# == 4 && "$2" =~ ^tarea-[[:alnum:]]{6}$ && -f "$copia/.git" ]] || exit 2
  iniciar="$(adaptador "$3")"
  validar_id "$4"
  comprobar_copia "$copia" "feat/$4"
  [[ "$(git -C "$copia" rev-parse --path-format=absolute --git-common-dir)" == "$(git -C "$home" rev-parse --path-format=absolute --git-common-dir)" ]] || exit 2
  "$iniciar" --check || { echo "Faltan requisitos de $3 en $copia." >&2; exit 1; }
  exec 8>.claude/state/sesion.lock
  flock -n 8 || { echo "Esta copia ya tiene un agente en ejecución." >&2; exit 1; }
  tarea=".claude/state/$2"
  prompt="$(cat "$tarea")"
  mv -- "$tarea" .claude/state/task.md
  touch ".claude/state/uso-$3"
  exec "$iniciar" --run "$4" "$prompt"
fi

# Herdr en Windows identifica el cwd por su ruta UNC; Herdr nativo usa la ruta Unix.
winpath() {
  if command -v cygpath >/dev/null 2>&1; then cygpath -w "$1"
  elif command -v wslpath >/dev/null 2>&1; then wslpath -w "$1"
  else echo "$1"; fi
}
terminales() {
  "$hc" ls | python3 -c '
import json, sys
def ruta(p):
    return p.replace(chr(92), "/").rstrip("/")
destinos = {ruta(p) for p in sys.argv[1:]}
for t in json.load(sys.stdin)["terminals"]:
    if t.get("state") != "exited" and ruta(t.get("cwd") or "") in destinos:
        print(t["address"])
' "$1" "$(winpath "$1")"
}

# ── Proyecto ─────────────────────────────────────────────
# Las carpetas de código se leen de CODE_DIRS, en init.sh. Las que tienen su
# propio .git son repositorios aparte: la copia lleva un worktree de cada una.
# Las demás son parte del home y viajan con su copia.
lista="$(python3 - "$home/init.sh" <<'PYTHON'
from pathlib import Path
import re, shlex, sys
line = next((line for line in Path(sys.argv[1]).read_text().splitlines() if line.startswith("CODE_DIRS=(")), "")
match = re.fullmatch(r"CODE_DIRS=\((.*)\)\s*(?:#.*)?", line)
if not match:
    sys.exit("Falta la lista CODE_DIRS en init.sh.")
for directory in shlex.split(match[1]):
    path = Path(directory)
    if path.is_absolute() or path == Path(".") or ".." in path.parts:
        sys.exit("Cada carpeta de CODE_DIRS debe estar dentro del home.")
    print(path)
PYTHON
)"
CODE_DIRS=()
if [[ -n "$lista" ]]; then mapfile -t CODE_DIRS <<< "$lista"; fi
repos=()
for d in ${CODE_DIRS[@]+"${CODE_DIRS[@]}"}; do
  if [ -e "$home/$d/.git" ]; then repos+=("$d"); fi
done
# Config local que no se versiona y la copia necesita (por ejemplo, web/.env).
# Nunca .claude/settings.local.json: puede guardar secretos.
local_files=()
# Lo que hay que instalar en la copia antes de trabajar; $1 es la copia. Por
# ejemplo: setup() { npm ci --prefix "$1/web"; }
setup() { :; }
copies="$(dirname "$home")/$(basename "$home")_worktrees"
max_copies=2
# ─────────────────────────────────────────────────────────

# Pasos y tokens de cada sesión y subagente de una copia, leídos de sus
# transcripciones: una sesión cuesta sus pasos por su tamaño. Los imprime y
# añade a progress/pasos.md del home los que no estén, para ajustar con datos
# lo que se le pide a cada agente.
pasos() {
  local uso
  for uso in "$1"/.claude/state/uso-*; do
    [[ -f "$uso" && "${uso##*/}" != uso-claude ]] || continue
    echo "${uso##*/uso-} trabajó en $2. Pasos y tokens sin medición comparable."
  done
  if [[ -f "$uso" && ! -f "$1/.claude/state/uso-claude" && ! -f "$1/.claude/state/launch.sh" ]]; then return 0; fi
  python3 - "$1" "$2" "$home/progress/pasos.md" <<'PY'
import glob, json, os, re, sys, time
dest, fid, out = sys.argv[1:4]
proj = os.path.join(os.path.expanduser("~/.claude/projects"), re.sub(r"[^A-Za-z0-9]", "-", dest))
files = glob.glob(proj + "/*.jsonl") + glob.glob(proj + "/*/subagents/*.jsonl")
rows = []
for f in sorted(files, key=os.path.getmtime):
    seen, modelo = {}, ""
    with open(f, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                m = json.loads(line).get("message") or {}
            except Exception:
                continue
            u = m.get("usage")
            if not isinstance(u, dict) or not m.get("id"):
                continue
            n = (u.get("input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0)
            seen[m["id"]] = max(seen.get(m["id"], 0), n)
            if str(m.get("model") or "").startswith("claude-"):
                modelo = m["model"][7:]
    if not seen:
        continue
    quien = "leader"
    if os.sep + "subagents" + os.sep in f:
        try:
            quien = json.load(open(f[:-6] + ".meta.json", encoding="utf-8")).get("agentType") or "subagente"
        except Exception:
            quien = "subagente"
    sid = os.path.basename(f)[:-6].replace("agent-", "")[:8]
    rows.append("| %s | %s | %s | %s | %d | %.1f | %d | %s |" % (time.strftime("%Y-%m-%d", time.localtime(os.path.getmtime(f))), fid, quien, modelo or "?", len(seen), sum(seen.values()) / 1e6, max(seen.values()) // 1000, sid))
head = "# Pasos por feature\n\n> Lo escribe `./herdr-feature.sh --pasos <id>` (y `--cerrar`), desde las\n> transcripciones de cada copia. Releído: la suma de lo que cada paso reenvió.\n\n| Fecha | Id | Quién | Modelo | Pasos | Releído (M de tokens) | Máximo (miles) | Sesión |\n|---|---|---|---|---|---|---|---|\n"
if not rows:
    print("Sin transcripciones de la copia %s en %s." % (fid, proj))
    sys.exit(0)
print(head.split("\n\n")[-1] + "\n".join(rows))
try:
    old = open(out, encoding="utf-8").read()
except Exception:
    old = head
# Una sesión que siguió creciendo sustituye a su fila anterior.
sids = tuple("| %s |" % r.split("|")[-2].strip() for r in rows)
keep = [l for l in old.rstrip("\n").split("\n") if not l.endswith(sids)]
with open(out, "w", encoding="utf-8", newline="\n") as fh:
    fh.write("\n".join(keep + rows) + "\n")
PY
}
if [ "$id" = "--pasos" ]; then
  id="${2:?Uso: ./herdr-feature.sh --pasos <id>}"
  id="$(id_copia "$id")"
  pasos "$copies/$id" "$id"
  exit 0
fi

if [ -f "$home/.git" ]; then echo "Las copias se gestionan desde el home." >&2; exit 1; fi
mkdir -p "$home/.claude/state"
exec 9>"$home/.claude/state/copias.lock"
flock -n 9 || { echo "El home ya está creando o cerrando una copia." >&2; exit 1; }
hc="$(command -v hc || command -v hc.exe || true)"


# Cerrar la sesión de una copia que entregó (skill construir › Verificar y
# entregar). Se niega si lo que necesita la sesión siguiente no está escrito y
# en un commit, porque al cerrar se pierde lo que solo estaba en la
# conversación, y si cambió código sin ./init.sh en verde (control (d)). Si la
# rama ya está integrada en main en los repos, además borra la copia.
if [ "$id" = "--cerrar" ]; then
  [ -n "$hc" ] || { echo "No encuentro hc para comprobar y cerrar las terminales." >&2; exit 1; }
  id="${2:?Uso: ./herdr-feature.sh --cerrar <id>}"
  id="$(id_copia "$id")"
  dest="$copies/$id"
  cur="$dest/progress/current.md"
  if [ ! -f "$cur" ]; then echo "No existe la copia $dest." >&2; exit 1; fi
  # Con current.md en su plantilla (feature ya cerrada, o una acción) no queda nada que traspasar.
  if ! grep -q '^- \*\*Feature:\*\* _ninguna_' "$cur"; then
    body="$(awk '/^## Para quien siga[[:space:]]*$/{f=1;next} /^## /{f=0} f' "$cur" | grep -v '^[[:space:]]*$' || true)"
    if [ -z "$body" ]; then
      echo "No se cierra $id: a $cur le falta la sección «## Para quien siga» (o está vacía)." >&2
      echo "Pídesela a la copia mientras su sesión sigue viva (hc.exe send <t> \"…\"): la skill construir › Verificar y entregar dice qué lleva." >&2
      exit 1
    fi
  fi
  for r in "$dest" ${repos[@]+"${repos[@]/#/$dest/}"}; do
    comprobar_copia "$r" "feat/$id"
    estado="$(git -C "$r" status --porcelain)"
    if [ -n "$estado" ]; then
      echo "No se cierra $id: hay cambios sin commitear en $r. Pide a la copia que haga commit." >&2
      exit 1
    fi
  done
  integrada=1
  cambio_codigo=0
  for r in "$dest" ${repos[@]+"${repos[@]/#/$dest/}"}; do
    git -C "$r" merge-base --is-ancestor HEAD main 2>/dev/null || integrada=0
  done
  for d in ${CODE_DIRS[@]+"${CODE_DIRS[@]}"}; do
    if [ -e "$dest/$d/.git" ]; then
      git -C "$dest/$d" diff --quiet main...HEAD 2>/dev/null || cambio_codigo=1
    else
      git -C "$dest" diff --quiet main...HEAD -- "$d" 2>/dev/null || cambio_codigo=1
    fi
  done
  if [ "$cambio_codigo" = 1 ] && ! (cd "$dest" && bash init.sh --status 2>/dev/null | grep 'Verificación completa: en verde' >/dev/null); then
    echo "No se cierra $id: cambió código y ./init.sh no está en verde para el código actual de la copia (control (d)). Pídele a la copia que lo ejecute." >&2
    exit 1
  fi
  pasos "$dest" "$id" || true
  ts="$(terminales "$dest")"
  if [ -z "$ts" ]; then echo "La copia $id no tiene ninguna sesión abierta."; fi
  for t in $ts; do
    "$hc" kill "$t" >/dev/null || { echo "No se pudo cerrar $t. La copia se conserva." >&2; exit 1; }
    echo "Sesión $t de la copia $id, cerrada."
  done
  ts="$(terminales "$dest")"
  if [ -n "$ts" ]; then echo "Aún hay una terminal en la copia: $ts." >&2; exit 1; fi
  mkdir -p "$dest/.claude/state"
  exec 8>"$dest/.claude/state/sesion.lock"
  flock -n 8 || { echo "El agente de $id sigue en ejecución." >&2; exit 1; }
  for r in "$dest" ${repos[@]+"${repos[@]/#/$dest/}"}; do
    estado="$(git -C "$r" status --porcelain)"
    [ -z "$estado" ] || { echo "Hay cambios nuevos en $r. La copia se conserva." >&2; exit 1; }
    git -C "$r" merge-base --is-ancestor HEAD main || integrada=0
  done
  if [ "$integrada" = 1 ]; then
    # branch -d compara con HEAD, y el home puede no estar en main (una rama del arnés): se comprueba que
    # main contiene la rama y se borra con -D.
    borrar_rama() { git -C "$1" merge-base --is-ancestor "feat/$id" main && git -C "$1" branch -D "feat/$id" >/dev/null; }
    # Primero los repos de código, que cuelgan de la copia del home.
    for r in ${repos[@]+"${repos[@]}"}; do
      git -C "$home/$r" worktree remove --force "$dest/$r" && borrar_rama "$home/$r"
    done
    git -C "$home" worktree remove --force "$dest" && borrar_rama "$home"
    echo "La copia $id estaba integrada en main: copia y ramas feat/$id, borradas."
  else
    echo "La copia $id sigue en disco (no está integrada). Lo que siga: ./herdr-feature.sh $id \"<tarea>\""
  fi
  exit 0
fi

id="$(id_copia "$id")"
dest="$copies/$id"
branch="feat/$id"
task="${2:-Construye $id con la skill construir.} Estás en una copia: sigue la skill construir. Tu sesión se cierra al entregar: antes de avisar, deja escrita y en un commit la sección «## Para quien siga» de progress/current.md (al integrar, después de ./init.sh --close, debajo de la plantilla)."

ha="$(command -v herdr-app || command -v herdr-app.exe || true)"

iniciar="$(adaptador "$agent")"
(cd "$home" && "$iniciar" --check) || { echo "Faltan requisitos del adaptador $agent en el home." >&2; exit 1; }
if [[ -d "$dest" && -n "$hc" ]]; then
  ts="$(terminales "$dest")"
  if [ -n "$ts" ]; then
    echo "La copia $id tiene una terminal abierta ($ts). Entrega o detén esa sesión antes del relevo." >&2
    exit 1
  fi
fi

if [ "$agent" = claude ]; then
# La cuota de uso de Claude, solo informativa: por encima del 90 % de la
# ventana de 5 horas, el leader no abre trabajo nuevo (skill lanzar).
python3 - "${CLAUDE_JSON:-$HOME/.claude.json}" <<'PY' || true
import json, sys, time
from datetime import datetime
try:
    cu = json.load(open(sys.argv[1], encoding="utf-8")).get("cachedUsageUtilization") or {}
    ut = cu.get("utilization") or {}
    edad = (time.time() * 1000 - cu["fetchedAtMs"]) / 60000
except Exception:
    print("Cuota: no la encuentro.")
    sys.exit(0)
def ventana(k):
    w = ut.get(k) or {}
    uso = float(w.get("utilization_precise") or w.get("utilization") or 0)
    try:
        reset = datetime.fromisoformat(str(w["resets_at"]).replace("Z", "+00:00"))
    except Exception:
        return uso, "?"
    if reset.timestamp() <= time.time():
        return 0.0, "ya renovada"
    return uso, reset.astimezone().strftime("%d/%m %H:%M")
(h5, r5), (d7, r7) = ventana("five_hour"), ventana("seven_day")
viejo = f" (dato de hace {edad:.0f} min)" if edad > 20 else ""
print(f"Cuota: 5 horas {h5:.0f} % (se renueva {r5}), semana {d7:.0f} % (se renueva {r7}){viejo}.")
if h5 >= 90:
    print("Aviso: la ventana de 5 horas pasa del 90 %: no abras trabajo nuevo (skill lanzar).")
PY

fi

# El plan actual del home gobierna tanto el primer lanzamiento como el relevo.
if [[ "$id" =~ ^[0-9]+$ ]]; then
  python3 - "$id" "$home" <<'PY'
import json, os, re, sys
fid, home = sys.argv[1:3]
try:
    feats = json.load(open(os.path.join(home, "feature_list.json"), encoding="utf-8"))["features"]
except (OSError, ValueError, KeyError) as exc:
    sys.exit(f"No se pudo comprobar la cola de features: {exc}")
f = next((x for x in feats if str(x.get("id")) == fid), None)
if f is None:
    sys.exit(f"F-{fid} no existe en la cola de features.")
base = os.path.join(home, "specs", str(f.get("name")))
todo = ""
for n in ("plan.md", "spec.md"):
    try:
        todo += open(os.path.join(base, n), encoding="utf-8").read() + "\n"
    except OSError:
        pass
explicita = re.search(r"^\s*-\s*\**Sensible\**:\**\s*(sí|si|no)\b", todo, re.M | re.I)
sensible = bool(explicita) and explicita.group(1).lower() != "no"
if sensible and not re.search(r"Aprobado por el humano(:| el)\s*\d{4}-\d{2}-\d{2}", todo, re.I):
    print(f"No se lanza F-{fid}: es sensible y su plan (specs/{f.get('name')}/) no tiene la línea «Aprobado por el humano: AAAA-MM-DD» (control (e), skill acordar). Añádela con la fecha de su aprobado, haz commit y vuelve a lanzar.", file=sys.stderr)
    sys.exit(1)
PY
fi
if [ ! -d "$dest" ]; then
  running="$(git -C "$home" worktree list --porcelain | grep -c '^branch refs/heads/feat/' || true)"
  if [ "$running" -ge "$max_copies" ]; then
    echo "Ya hay $running copias (como mucho $max_copies): integra una antes, o lánzala cuando termine." >&2
    exit 1
  fi
fi

# La copia sale de main: lo que necesita tiene que estar en un commit. Lo demás
# (otra sesión a medias) no entra en la copia y no la frena. Solo al crearla:
# relanzar una que ya existe no trae nada del home.
need=(specs arnes .claude .agents .codex codex-home.sh AGENTS.md CLAUDE.md docs/herdr.md docs/verification.md init.sh lint.sh herdr-feature.sh)
case "$id" in *[!0-9]*) ;; *) need+=(feature_list.json);; esac
dirty="$(git -C "$home" status --porcelain -- "${need[@]}")"
if [ ! -d "$dest" ] && [ -n "$dirty" ]; then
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
    git -C "$1" worktree add -b "$branch" "$2" "${3:-main}"
  fi
}
home_base="$(git -C "$home" branch --show-current)"
home_base="${home_base:-main}"

if [ ! -d "$dest" ]; then
  mkdir -p "$copies"
  add_wt "$home" "$dest" "$home_base"
  [ "$home_base" = main ] || echo "Aviso: la copia del home sale de $home_base, no de main."
  mkdir -p "$dest/.claude/state"
  touch "$dest/.claude/state/preparando"
fi

# Si Git o la preparación del proyecto se interrumpieron, completa solo la preparación que quedó marcada.
# Una carpeta antigua incompleta o perteneciente a otra rama requiere inspección.
pendiente="$dest/.claude/state/preparando"
for r in "$dest" ${repos[@]+"${repos[@]/#/$dest/}"}; do
  if [[ -f "$pendiente" && "$r" != "$dest" && ! -e "$r" ]]; then
    mkdir -p "$(dirname "$r")"
    add_wt "$home/${r#"$dest"/}" "$r"
  fi
  comprobar_copia "$r" "$branch"
done
if [ ! -f "$dest/init.sh" ]; then
  echo "No se lanza $id: a $dest le falta init.sh." >&2
  exit 1
fi
if [ -f "$pendiente" ]; then
  for f in ${local_files[@]+"${local_files[@]}"}; do
    if [[ -f "$home/$f" && ! -e "$dest/$f" ]]; then
      mkdir -p "$(dirname "$dest/$f")"
      cp -p -- "$home/$f" "$dest/.claude/state/.env.aprovisionando"
      mv -- "$dest/.claude/state/.env.aprovisionando" "$dest/$f"
    fi
  done
  setup "$dest"
  rm "$pendiente"
fi

(cd "$dest" && "$iniciar" --check) || { echo "Faltan requisitos de $agent en la copia $id." >&2; exit 1; }

# El terminal de esta sesión, a donde avisa la copia. Si la variable no llegó
# (WSL), lo dice hc: es el padre de cualquier terminal que se lance desde aquí.
me="${HC_TERMINAL_ID:-}"
if [[ -z "$me" && -n "$hc" ]]; then
  me="$("$hc" run --json --bg --rm --no-notify cmd.exe /c exit | sed -n 's/.*"parent":"\([^"]*\)".*/\1/p' || true)"
fi
task="$task Si aparece una acción sensible fuera del alcance ya aprobado, detente antes de ejecutarla. Describe la acción y su efecto al home y espera el aprobado directo del humano. La copia entrega sus commits al home."
if [[ -n "$me" && -n "$hc" ]]; then
  task="$task Si te bloqueas, usa $(basename "$hc") send $me para enviar la pregunta concreta al home. Al terminar, avisa con: $(basename "$hc") send $me \"$id lista -> $dest/progress/current.md\""
else
  task="$task Si necesitas una decisión, déjala en progress/current.md y pregunta al humano en esta terminal. Al terminar, deja allí la entrega."
fi

# Una tarea por arranque evita que un relevo sustituya el primer mensaje de otro proceso.
state="$dest/.claude/state"
mkdir -p "$state"
tarea="$(mktemp "$state/tarea-XXXXXX")"
printf '%s\n' "$task" > "$tarea"
entry=(bash -li "$home/herdr-feature.sh" --sesion "${tarea##*/}" "$agent" "$id")
if [[ -z "$ha" || -z "$hc" ]]; then
  printf 'Copia preparada. Para abrirla desde una terminal local:\n  cd %q && ' "$dest"
  printf '%q ' "${entry[@]}"
  printf '\n'
  exit 1
fi
if command -v wslpath >/dev/null 2>&1; then entry=(wsl.exe --cd "$dest" -e "${entry[@]}"); fi
argv="$(python3 -c 'import json, sys; print(json.dumps(sys.argv[1:]))' "${entry[@]}")"
"$ha" do space.new --name "$id" --folder "$(winpath "$dest")" --argv "$argv" --focus false 9>&-
