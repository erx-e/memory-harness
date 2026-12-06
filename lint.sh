#!/usr/bin/env bash
# lint.sh — Análisis estático del código
#
# Comprueba sin juicio las reglas del código que lo permiten, para que nadie
# tenga que revisarlas leyendo (.claude/agents/leader.md › «Lo que se corrige
# dos veces»). Se lanza desde la raíz del home: ./lint.sh comprueba todas las
# carpetas de código (CODE_DIRS, al principio de init.sh); ./lint.sh <carpeta>,
# solo esa. ./init.sh, en su sección 4, lanza cada carpeta antes de sus
# tests, todas a la vez.
#
# En verde imprime una línea de resumen. En rojo, una línea por fallo, con
# dónde está, qué hacer y qué doc fija la regla, y sale con código 1. El
# mensaje es la instrucción: lo que se comprueba aquí no se repite en los
# docs, que solo dicen «(lo comprueba lint.sh)».
#
# Tiene dos bloques:
#   Común     los TODO sin cita, en toda carpeta de código.
#   Proyecto  el análisis estático del stack. Lo escribe el leader al preparar
#             el proyecto (docs/project-setup.md).

set -u
cd "$(dirname "$0")" || exit 1
# La lista de carpetas de código vive en init.sh: se lee de ahí.
CODE_DIRS=()
eval "$(grep -m1 '^CODE_DIRS=(' init.sh 2>/dev/null)"
PARTE="${1:-}"
if [ -n "$PARTE" ]; then
  case " ${CODE_DIRS[*]-} " in
    *" $PARTE "*) DIRS=("$PARTE") ;;
    *) echo "Uso: ./lint.sh [carpeta]   (una de CODE_DIRS, en init.sh: ${CODE_DIRS[*]:-ninguna})"; exit 1 ;;
  esac
else
  DIRS=(${CODE_DIRS[@]+"${CODE_DIRS[@]}"})
fi
STATUS=0
SUMMARY=""
summary() { SUMMARY="${SUMMARY:+$SUMMARY · }$1"; }

# ── Proyecto ─────────────────────────────────────────────
# reglas <carpeta>: el análisis estático de esa carpeta, lanzado desde la raíz
# del home. Un comando por línea, cada uno terminado en «|| rc=1» y sin salida
# en verde: el formateador y el linter del stack con las reglas de
# docs/conventions.md, y chequeos propios solo para lo que ninguna
# herramienta cubre, como la dirección de dependencias de
# docs/architecture.md › Principios. Cada fallo da su ruta desde la raíz del
# home, qué hacer y qué doc fija la regla. Por ejemplo:
#   web) (cd web && npm run lint) || rc=1 ;;
# Al escribirlo, borra la línea SIN_CONFIGURAR: ./init.sh la trata como un
# hueco de los docs del proyecto. Si el humano decide no tener análisis
# estático, borra igualmente la línea y anota aquí su decisión.
SIN_CONFIGURAR=1
reglas() {
  local rc=0
  case "$1" in
    *) ;;
  esac
  return $rc
}

# ── Común ────────────────────────────────────────────────
# Un TODO, FIXME, XXX o HACK cita la feature, la deuda o la decisión que lo
# resuelve (AGENTS.md › Cómo se trabaja). Se mira lo que git no ignora de la
# carpeta (su propio git o el del home); sin git, todo lo que hay.
todos() {
  python3 - "$1" <<'PY'
import os, re, subprocess, sys

d = sys.argv[1].rstrip("/")
TODO = re.compile(r"\b(TODO|FIXME|XXX|HACK)\b")
CITED = re.compile(r"\b(F-\d+|D\d+|Q\d+)\b")

def listar():
    if os.path.exists(os.path.join(d, ".git")):
        args, pre = ["git", "-C", d, "ls-files", "-co", "--exclude-standard", "-z"], d + "/"
    else:
        args, pre = ["git", "ls-files", "-co", "--exclude-standard", "-z", "--", d], ""
    try:
        r = subprocess.run(args, capture_output=True, timeout=30)
        if r.returncode == 0:
            return sorted(pre + f for f in r.stdout.decode("utf-8", "surrogateescape").split("\0") if f)
    except Exception:
        pass
    found = []
    for base, dirs, names in os.walk(d):
        dirs[:] = [x for x in dirs if not x.startswith(".") and x not in ("node_modules", "__pycache__")]
        found += [os.path.join(base, n).replace(os.sep, "/") for n in names]
    return sorted(found)

failures = []
for path in listar():
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
    except OSError:
        continue
    if b"\0" in raw[:8192]:
        continue
    for n, line in enumerate(raw.decode("utf-8", "replace").splitlines(), 1):
        word = TODO.search(line)
        if word and not CITED.search(line):
            failures.append(
                f"[FAIL]  {path}:{n} — {word.group(1)} sin contexto: cita la feature, la deuda o la decisión "
                "que lo resuelve (F-<id>, D<n> o Q<n>), o quítalo (AGENTS.md › Cómo se trabaja)"
            )
if failures:
    print("\n".join(failures))
    sys.exit(1)
PY
}

revisa() {
  local rc=0
  if [ ! -d "$1" ]; then
    echo "[FAIL]  Falta la carpeta de código $1/ (CODE_DIRS, en init.sh)"
    return 1
  fi
  todos "$1" || rc=1
  if [ "${SIN_CONFIGURAR:-0}" != 1 ]; then reglas "$1" || rc=1; fi
  return $rc
}

for d in ${DIRS[@]+"${DIRS[@]}"}; do
  if OUT=$(revisa "$d" 2>&1); then
    if [ "${SIN_CONFIGURAR:-0}" = 1 ]; then
      summary "$d en verde (TODOs; el análisis del proyecto, sin configurar)"
    else
      summary "$d en verde"
    fi
  else
    printf '%s\n' "$OUT"
    STATUS=1
  fi
done
[ ${#DIRS[@]} -eq 0 ] && summary "sin carpetas de código (CODE_DIRS, en init.sh): nada que comprobar"

[ "$STATUS" -eq 0 ] && echo "$SUMMARY"
exit "$STATUS"
