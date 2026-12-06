#!/usr/bin/env bash
# Uso: ./herdr-feature.sh <id> ["tarea"]
#      ./herdr-feature.sh --cerrar <id>   cierra la sesión de una copia que ya entregó
#      ./herdr-feature.sh --pasos <id>    pasos y tokens de cada sesión y subagente de una copia
# Crea una copia aislada del home y de cada repositorio de código en la rama
# feat/<id>, dentro de ../<carpeta del home>_worktrees/<id>, y abre ahí un
# espacio de Herdr con su propio Claude. <id> es el de una feature (12) o el
# de una acción (D43). La copia del home sale de la rama actual del home
# (normalmente main); la del código, de main. Ver docs/herdr.md y las skills
# lanzar, construir e integrar.
set -euo pipefail
id="${1:?Uso: ./herdr-feature.sh <id> [tarea]}"
case "$id" in *[!A-Za-z0-9_-]*) echo "El id solo lleva letras, números, - y _: $id" >&2; exit 1;; esac
home="$(cd "$(dirname "$0")" && pwd)"

# ── Proyecto ─────────────────────────────────────────────
# Las carpetas de código se leen de CODE_DIRS, en init.sh. Las que tienen su
# propio .git son repositorios aparte: la copia lleva un worktree de cada una.
# Las demás son parte del home y viajan con su copia.
CODE_DIRS=()
eval "$(grep -m1 '^CODE_DIRS=(' "$home/init.sh" 2>/dev/null)"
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
  case "$id" in *[!A-Za-z0-9_-]*) echo "El id solo lleva letras, números, - y _: $id" >&2; exit 1;; esac
  pasos "$copies/$id" "$id"
  exit 0
fi

# Cerrar la sesión de una copia que entregó (skill construir › Verificar y
# entregar). Se niega si lo que necesita la sesión siguiente no está escrito y
# en un commit, porque al cerrar se pierde lo que solo estaba en la
# conversación, y si cambió código sin ./init.sh en verde (control (d)). Si la
# rama ya está integrada en main en todos los repos, además borra la copia.
if [ "$id" = "--cerrar" ]; then
  id="${2:?Uso: ./herdr-feature.sh --cerrar <id>}"
  case "$id" in *[!A-Za-z0-9_-]*) echo "El id solo lleva letras, números, - y _: $id" >&2; exit 1;; esac
  if [ -f "$home/.git" ]; then echo "Una copia no cierra copias: lo hace el home." >&2; exit 1; fi
  dest="$copies/$id"
  cur="$dest/progress/current.md"
  if [ ! -f "$cur" ]; then echo "No existe la copia $dest." >&2; exit 1; fi
  # Con current.md en su plantilla (feature ya cerrada, o una acción) no queda nada que traspasar.
  if ! grep -q '^- \*\*Feature:\*\* _ninguna_' "$cur"; then
    body="$(awk '/^## Para quien siga[[:space:]]*$/{f=1;next} /^## /{f=0} f' "$cur" | grep -v '^[[:space:]]*$' || true)"
    if [ -z "$body" ]; then
      echo "No se cierra $id: a $cur le falta la sección «## Para quien siga» (o está vacía)." >&2
      echo "Pídesela a la copia mientras su sesión sigue viva (hc send <t> \"…\"): la skill construir › Verificar y entregar dice qué lleva." >&2
      exit 1
    fi
  fi
  for r in "$dest" ${repos[@]+"${repos[@]/#/$dest/}"}; do
    if [ -n "$(git -C "$r" status --porcelain)" ]; then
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
  if [ "$cambio_codigo" = 1 ] && ! (cd "$dest" && bash init.sh --status 2>/dev/null | grep -q 'Verificación completa: en verde'); then
    echo "No se cierra $id: cambió código y ./init.sh no está en verde para el código actual de la copia (control (d)). Pídele a la copia que lo ejecute." >&2
    exit 1
  fi
  pasos "$dest" "$id" || true
  hc="$(command -v hc || command -v hc.exe || true)"
  if [ -z "$hc" ]; then echo "No encuentro hc para cerrar la sesión." >&2; exit 1; fi
  ts="$("$hc" ls | python3 -c '
import json, sys
suffix = "/" + sys.argv[1] + "/" + sys.argv[2]
for t in json.load(sys.stdin).get("terminals", []):
    if (t.get("cwd") or "").replace("\\", "/").rstrip("/").endswith(suffix):
        print(t["address"])
' "$(basename "$copies")" "$id")"
  if [ -z "$ts" ]; then echo "La copia $id no tiene ninguna sesión abierta."; fi
  for t in $ts; do "$hc" kill "$t" >/dev/null && echo "Sesión $t de la copia $id, cerrada."; done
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

dest="$copies/$id"
branch="feat/$id"
task="${2:-Construye $id con la skill construir.} Estás en una copia: sigue la skill construir. Tu sesión se cierra al entregar: antes de avisar, deja escrita y en un commit la sección «## Para quien siga» de progress/current.md (al integrar, después de ./init.sh --close, debajo de la plantilla)."

if [ -f "$home/.git" ]; then echo "Ya estás en una copia: lanza las features desde el home." >&2; exit 1; fi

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

# Control (e): una feature sensible (AGENTS.md › El producto › Qué es
# sensible) no se lanza sin el aprobado del humano escrito en su plan o su
# spec. Solo al crear la copia: relanzar una que ya existe (cambios pedidos,
# integrar) no lo repite.
if [ ! -d "$dest" ] && [[ "$id" =~ ^[0-9]+$ ]]; then
  python3 - "$id" "$home" <<'PY'
import json, os, re, sys
fid, home = sys.argv[1:3]
try:
    feats = json.load(open(os.path.join(home, "feature_list.json"), encoding="utf-8"))["features"]
except Exception:
    feats = []
f = next((x for x in feats if str(x.get("id")) == fid), None)
if f is None:
    sys.exit(0)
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

# La copia sale de un commit: lo que necesita tiene que estar en uno. Lo demás
# (otra sesión a medias) no entra en la copia y no la frena.
need=(specs .claude AGENTS.md CLAUDE.md docs/herdr.md docs/verification.md init.sh lint.sh herdr-feature.sh)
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

# Una carpeta que existe pero no es una copia (un resto de otra retirada a
# medias) abriría una sesión sin hooks ni agentes, y nada lo avisaría.
if [ -d "$dest" ]; then
  for r in "$dest" ${repos[@]+"${repos[@]/#/$dest/}"}; do
    if [ "$(git -C "$r" branch --show-current 2>/dev/null)" != "$branch" ]; then
      echo "No se lanza $id: $r existe pero no es una copia en $branch. Revisa esa carpeta (o bórrala) y vuelve a lanzar." >&2
      exit 1
    fi
  done
  if [ ! -f "$dest/.claude/settings.json" ] || [ ! -f "$dest/init.sh" ]; then
    echo "No se lanza $id: a $dest le falta el arnés (.claude/settings.json o init.sh)." >&2
    exit 1
  fi
fi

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

# -n copia-<id>: el nombre de la sesión, para encontrarla y hablarle.
# --permission-mode auto: la copia trabaja sin preguntar; los controles duros
# siguen (los deny y .claude/hooks/guardas.py valen en todos los modos).
# --strict-mcp-config: la copia arranca sin conectores (MCP). Con ellos, cada
# paso reenvía todas sus herramientas: en un proyecto real, 268 000 tokens
# antes de hacer nada, contra 33 000 sin ellos. El navegador se usa por sus
# CLI (docs/ui-review.md), no por MCP.
# Code Mode (experimental, https://code.claude.com/docs/en/code-mode): la
# sesión y sus subagentes agrupan varias operaciones en un paso. Para no
# usarlo, quita CLAUDE_CODE_EXPERIMENTAL_CODE_MODE=1.
# La tarea va en un archivo y la lanza un script: así no hay comillas que
# atraviesen Herdr, Windows y bash.
mkdir -p "$dest/.claude/state"
printf '%s\n' "$task" > "$dest/.claude/state/task.md"
printf '%s\n' "exec env CLAUDE_CODE_EXPERIMENTAL_CODE_MODE=1 claude -n copia-$id --permission-mode auto --strict-mcp-config \"\$(cat .claude/state/task.md)\"" > "$dest/.claude/state/launch.sh"
if command -v wslpath >/dev/null 2>&1; then
  argv="[\"wsl.exe\",\"--cd\",\"$dest\",\"-e\",\"bash\",\"-li\",\".claude/state/launch.sh\"]"
else
  argv='["bash","-li",".claude/state/launch.sh"]'
fi
"$ha" do space.new --name "$id" --folder "$(winpath "$dest")" --argv "$argv" --focus false
