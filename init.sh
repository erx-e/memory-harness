#!/usr/bin/env bash
# init.sh — Verificación del arnés
#
# Comprueba el entorno, la cola de features y el código (lint.sh y los tests),
# e imprime el estado real del trabajo, que manda sobre lo escrito a mano en
# progress/. Si falla, nada se da por terminado (control (d), AGENTS.md).
#
# Uso:
#   ./init.sh             verificación completa: una vez por feature, la ejecuta
#                         quien implementa al terminar. Cada carpeta de código
#                         (CODE_DIRS) es una parte: las partes corren a la vez,
#                         y se salta la que no cambió desde su última
#                         verificación en verde. En verde, deja anotado qué
#                         código comprobó
#   ./init.sh --todo      la verificación completa, sin saltar ninguna parte
#   ./init.sh --status    solo validaciones rápidas y el estado del trabajo, con
#                         si esa verificación sigue valiendo para el código
#                         actual: la usan el hook de inicio de sesión y quien
#                         recibe el trabajo de otro
#   ./init.sh --check     solo las validaciones rápidas, sin el estado del trabajo
#   ./init.sh --close <id>  cierra la feature tras la aprobación final del
#                         humano: done, su fecha y progress/current.md en su
#                         plantilla. No repite la verificación: exige que valga
#                         (control (d)) y, si la rama toca rutas sensibles, el
#                         APPROVED del reviewer (control (e))

set -u

# ── Proyecto ─────────────────────────────────────────────
# Lo rellena el leader al preparar el proyecto (docs/project-setup.md). Con
# todo vacío, init.sh solo valida la estructura del arnés.
#
# Las carpetas de código, desde la raíz del home. Una carpeta con su propio
# .git es un repositorio aparte, que el git del home ignora (.gitignore); sin
# .git, es parte de este repositorio. Esta línea es la única lista: lint.sh,
# herdr-feature.sh y las guardas de arnes/hooks/ la leen de aquí, así que va en
# una sola línea, por ejemplo CODE_DIRS=(api web).
CODE_DIRS=()
# Rutas sensibles (lo que AGENTS.md › El producto › Qué es sensible marca),
# desde la raíz del home: si la rama de la feature toca alguna, --close exige
# el APPROVED de progress/review_<name>.md (control (e)). Por ejemplo,
# SENSIBLES=(api/src/pagos/ api/migrations/).
SENSIBLES=()
# Las herramientas sin las que no corren los tests: sin ellas, ./init.sh
# falla y --status avisa. Por ejemplo, HERRAMIENTAS=(node npm).
HERRAMIENTAS=()
# pruebas <carpeta>: compila y pasa los tests de esa carpeta, después de su
# lint.sh. Cada comando va en un «bloque <qué es> <comando...>», que se lanza
# desde la raíz del home y anota su salida, su resultado y su tiempo. Una
# carpeta sin rama aquí solo pasa lint.sh. Los tests, en una pasada y nunca en
# modo vigilante, o ./init.sh no termina. Por ejemplo:
#   web) bloque "La web compila" bash -c 'cd web && npm run build'
#        bloque "Tests de la web" bash -c 'cd web && npm test' ;;
pruebas() {
  case "$1" in
    *) ;;
  esac
}
# ─────────────────────────────────────────────────────────

STATUS_ONLY=0
CHECK_ONLY=0
CLOSE_ID=""
TODO=0
case "${1:-}" in
  "") ;;
  --todo) TODO=1 ;;
  --status) STATUS_ONLY=1 ;;
  --check) STATUS_ONLY=1; CHECK_ONLY=1 ;;
  --close)
    STATUS_ONLY=1
    CHECK_ONLY=1
    CLOSE_ID="${2:-}"
    if [ -z "$CLOSE_ID" ]; then
      echo "Uso: ./init.sh --close <id>   (el número de la feature: 3 o F-3)"
      exit 1
    fi
    ;;
  *)
    echo "Uso: ./init.sh [--todo | --status | --check | --close <id>]"
    exit 1
    ;;
esac
export CODE_DIRS_LIST="${CODE_DIRS[*]-}"
export SENSIBLES_LIST="${SENSIBLES[*]-}"

# La última verificación en verde de cada parte se anota en $STAMP con la
# huella del código que comprobó. ./init.sh salta la parte cuya huella no
# cambió; --status y --close dan la verificación por buena solo si las huellas
# de todas las partes son las del código actual: lo saltado lo avala una
# verificación en verde de ese mismo código. Cada parte cubre su carpeta de
# código y, todas, init.sh y lint.sh. Los cambios sin commit cuentan: se mira
# el contenido de los archivos.
export STAMP=".claude/state/verified.json"

# stamp check  → una línea por parte, «<parte> <huella actual> <1 si su
#                verificación vale> <cuándo y qué pasó>»; 0 si valen todas (y
#                hay alguna)
# stamp save   → anota cada parte según lo que dejó en $TMPD: ok (con la
#                huella con la que empezó y su recuento), fail (la borra) o
#                salto (la deja); y la feature que está en curso
stamp() {
  python3 - "$@" <<'PY'
import hashlib, json, os, subprocess, sys, time

PARTES = os.environ.get("CODE_DIRS_LIST", "").split()
SCRIPTS = ["init.sh", "lint.sh"]

def git_files(args):
    r = subprocess.run(["git", *args], capture_output=True, timeout=30)
    if r.returncode != 0:
        raise OSError(" ".join(args))
    return [f for f in r.stdout.decode("utf-8", "surrogateescape").split("\0") if f]

def files(parte):
    # Los scripts, tal cual. De la carpeta de código, lo que no ignora su git
    # (el suyo propio o el del home); sin git, todo lo que hay.
    found = [s for s in SCRIPTS if os.path.isfile(s)]
    try:
        if os.path.exists(os.path.join(parte, ".git")):
            found += [parte + "/" + f for f in git_files(["-C", parte, "ls-files", "-co", "--exclude-standard", "-z"])]
        else:
            found += git_files(["ls-files", "-co", "--exclude-standard", "-z", "--", parte])
    except Exception:
        for base, dirs, names in os.walk(parte):
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("node_modules", "__pycache__")]
            found += [os.path.join(base, n) for n in names]
    return sorted(found)

def state(parte):
    h = hashlib.sha256()
    for f in files(parte):
        h.update(os.fsencode(f))
        try:
            with open(f, "rb") as fh:
                h.update(hashlib.sha256(fh.read()).digest())
        except OSError:
            h.update(b"ausente")
    return h.hexdigest()

def leer(path):
    try:
        return open(path, encoding="utf-8").read().strip()
    except OSError:
        return ""

stamp = os.environ["STAMP"]
try:
    partes = json.load(open(stamp, encoding="utf-8")).get("partes") or {}
except (OSError, ValueError, AttributeError):
    partes = {}
if sys.argv[1] == "save":
    for p in PARTES:
        base = os.path.join(os.environ["TMPD"], p.replace("/", "_"))
        res, code = leer(base + ".res"), leer(base + ".hash")
        if res == "ok" and code:
            partes[p] = {"code": code, "tests": leer(base + ".tests") or "sin recuento", "at": time.strftime("%Y-%m-%d %H:%M")}
        elif res != "salto":
            partes.pop(p, None)
    feats = json.load(open("feature_list.json", encoding="utf-8"))["features"]
    current = next((f.get("id") for f in feats if f.get("status") == "in_progress"), None)
    os.makedirs(os.path.dirname(stamp), exist_ok=True)
    with open(stamp, "w", encoding="utf-8") as fh:
        json.dump({"partes": {p: partes[p] for p in PARTES if p in partes}, "feature": current}, fh, ensure_ascii=False)
else:
    todas = bool(PARTES)
    for p in PARTES:
        h, prev = state(p), partes.get(p) or {}
        vale = prev.get("code") == h
        todas = todas and vale
        print(p, h, int(vale), f"{prev.get('at')} ({prev.get('tests')})")
    sys.exit(0 if todas else 1)
PY
}
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
NC='\033[0m'

ok()    { printf "${GREEN}[OK]${NC}    %s\n" "$1"; }
warn()  { printf "${YELLOW}[WARN]${NC}  %s\n" "$1"; }
fail()  { printf "${RED}[FAIL]${NC}  %s\n" "$1"; }

EXIT_CODE=0

echo "── 1. Verificando entorno ─────────────────────────────"

# Python disponible: lo usan este script y los hooks, no el proyecto
if ! command -v python3 >/dev/null 2>&1; then
  fail "python3 no está instalado"
  exit 1
fi
ok "python3 -> $(python3 --version)"

# Versión mínima 3.9 (str.removeprefix y el operador :=)
PY_VERSION_OK=$(python3 -c 'import sys; print(int(sys.version_info >= (3, 9)))')
if [ "$PY_VERSION_OK" != "1" ]; then
  fail "Se requiere Python >= 3.9"
  exit 1
fi
ok "Versión de Python compatible"

# Las herramientas del proyecto. Solo se mira que estén: su versión la fija
# el proyecto.
for h in ${HERRAMIENTAS[@]+"${HERRAMIENTAS[@]}"}; do
  if command -v "$h" >/dev/null 2>&1; then
    ok "$h disponible"
  elif [ "$STATUS_ONLY" -eq 0 ]; then
    fail "$h no está instalado: sin él no hay tests (HERRAMIENTAS, en init.sh)"
    exit 1
  else
    warn "$h no está instalado: la verificación completa (./init.sh) no podrá ejecutarse"
  fi
done

# Las carpetas de código existen: una que falta deja su parte sin verificar.
for d in ${CODE_DIRS[@]+"${CODE_DIRS[@]}"}; do
  if [ -d "$d" ]; then
    ok "Carpeta de código $d/"
  else
    fail "Falta la carpeta de código $d/ (CODE_DIRS, en init.sh): clona o crea ahí su código"
    EXIT_CODE=1
  fi
done

echo ""
echo "── 2. Verificando archivos base del arnés ──────────────"

for f in AGENTS.md lint.sh feature_list.json progress/current.md progress/pending.md docs/architecture.md docs/conventions.md docs/verification.md docs/lessons.md; do
  if [ ! -f "$f" ]; then
    fail "Falta archivo base: $f"
    EXIT_CODE=1
  else
    ok "Existe $f"
  fi
done

if ! python3 arnes/hooks/registro.py --check; then
  fail "Los registros de hooks deben coincidir con arnes/hooks/registro.py"
  exit 1
fi

# Cierre de una feature (skill construir › Integrar). Va antes de validar la
# cola, para que las secciones 3 y 5 comprueben y enseñen el estado ya
# cerrado. Si algo no cuadra, no toca nada.
if [ -n "$CLOSE_ID" ]; then
  echo ""
  echo "── Cierre de la feature ───────────────────────────────"
  VERIFIED=0
  stamp check >/dev/null && VERIFIED=1
  VERIFIED=$VERIFIED python3 - "$CLOSE_ID" <<'PY'
import json, os, re, subprocess, sys, time

TEMPLATE = """# Feature en curso

> Se vacía, dejando esta plantilla, al cerrar o abandonar la feature; no al
> cerrar la sesión.

- **Feature:** _ninguna_
- **Tamaño:** _—_
- **Estado:** _—_ (qué falta y quién lo tiene: el humano, el implementer…)

<!-- Debajo, cuando existen: «Cambios pedidos por el usuario». Las decisiones,
el plan y el diseño de la feature viven en specs/<name>/plan.md
(skill acordar). -->
"""

def stop(msg):
    print(f"[FAIL]  {msg}")
    sys.exit(1)

wanted = sys.argv[1].upper().removeprefix("F-")
try:
    data = json.load(open("feature_list.json", encoding="utf-8"))
except Exception as e:
    stop(f"feature_list.json inválido: {e}")
feat = next((f for f in data["features"] if str(f.get("id")) == wanted), None)
if feat is None:
    stop(f"No hay ninguna feature F-{wanted} en feature_list.json")
tag = f"F-{feat['id']} ({feat.get('name')})"
if feat.get("status") != "in_progress":
    stop(f"{tag} está en «{feat.get('status')}»: solo se cierra una feature in_progress")
if os.environ.get("VERIFIED") != "1":
    stop(
        f"{tag} no se cierra: el código cambió desde la última verificación completa en verde, "
        "o no hay ninguna (sin carpetas de código en CODE_DIRS de init.sh, tampoco). Ejecuta ./init.sh y vuelve a cerrar"
    )
# Control (e): si la rama toca rutas sensibles, el reviewer tiene que haber
# dado APPROVED. El adversary y el ui_reviewer son guía (skill construir).
def tocados(repo, prefijo):
    try:
        out = subprocess.run(["git", "-C", repo, "diff", "--name-only", "main...HEAD"], capture_output=True, text=True, timeout=20).stdout
    except Exception:
        out = ""
    return [prefijo + f for f in out.split()]
cambiados = tocados(".", "")
for d in os.environ.get("CODE_DIRS_LIST", "").split():
    if os.path.exists(os.path.join(d, ".git")):
        cambiados += tocados(d, d.rstrip("/") + "/")
rutas = tuple(os.environ.get("SENSIBLES_LIST", "").split())
sensibles = [f for f in cambiados if rutas and f.startswith(rutas)]
if sensibles:
    try:
        review = open(os.path.join("progress", f"review_{feat.get('name')}.md"), encoding="utf-8").read()
    except OSError:
        review = None
    m = re.search(r"^\*\*Veredicto:\*\*\s*([A-Z_]+)", review or "", re.M)
    if not m or m.group(1) != "APPROVED":
        donde = sensibles[0] + (f" y {len(sensibles) - 1} más" if len(sensibles) > 1 else "")
        falta = "falta progress/review_" + str(feat.get("name")) + ".md" if review is None else "el reviewer no dio APPROVED (dice «" + (m.group(1) if m else "sin veredicto") + "»)"
        stop(f"{tag} no se cierra: toca rutas sensibles ({donde}) y {falta}. Lo sensible lleva reviewer (control (e))")
feat["status"] = "done"
feat["closed"] = time.strftime("%Y-%m-%d")
with open("feature_list.json", "w", encoding="utf-8", newline="\n") as fh:
    fh.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
with open("progress/current.md", "w", encoding="utf-8", newline="\n") as fh:
    fh.write(TEMPLATE)
print(f"[OK]    {tag} cerrada el {feat['closed']}; progress/current.md, en su plantilla")
PY
  if [ $? -ne 0 ]; then
    fail "La feature no se cerró: no se ha cambiado nada"
    exit 1
  fi
fi

echo ""
echo "── 3. Validando la cola de features y los specs ───────"

python3 - <<'PY'
import glob, json, os, re, shutil, sys

def read_text(path, strip_code=False):
    try:
        text = open(path, encoding="utf-8").read()
    except OSError:
        return None
    return re.sub(r"^```.*?^```", "", text, flags=re.M | re.S) if strip_code else text

try:
    data = json.load(open("feature_list.json", encoding="utf-8"))
    features = data["features"]
    VALID = {"pending", "spec_ready", "ready", "in_progress", "done", "blocked"}
    SIZES = ("small", "medium", "large")
    # El spec de una feature large es corto (skill acordar). Se mira también en
    # pending, para que el leader lo vea antes de enseñarlo.
    SPEC_MAX = 150
    errors = []
    ids = [f.get("id") for f in features]
    for i in sorted({i for i in ids if ids.count(i) > 1}, key=str):
        errors.append(f"Id de feature repetido en feature_list.json: F-{i}")
    # Dos sesiones que numeran a la vez repiten un id: git solo da conflicto
    # si las dos entradas caen en el mismo sitio.
    for path, pat in (("progress/pending.md", r"^#{3,4} ([QD]\d+)\b"), ("docs/lessons.md", r"^- \*\*((?:CS|Bug|ADR)-\d+)\b")):
        found = re.findall(pat, read_text(path, strip_code=True) or "", flags=re.M)
        for i in sorted({i for i in found if found.count(i) > 1}):
            errors.append(f"Id repetido en {path}: {i}. Renumera la entrada más nueva con el siguiente id libre y corrige a quien la cite")
    if sum(1 for f in features if f.get("status") == "in_progress") > 1:
        errors.append("Hay más de una feature en in_progress (máximo 1)")
    for f in features:
        tag = f"F-{f.get('id')} ({f.get('name')})"
        st, size = f.get("status"), f.get("size")
        if st not in VALID:
            errors.append(f"{tag}: estado «{st}» inválido (vale {', '.join(sorted(VALID))})")
            continue
        if size == "trivial":
            errors.append(f"{tag}: un cambio trivial no es una feature: sácalo de feature_list.json (.claude/agents/leader.md › Tamaño y riesgo)")
        elif size is not None and size not in SIZES:
            errors.append(f"{tag}: size «{size}» inválido: vale {', '.join(SIZES)} (docs/verification.md)")
        if st in ("spec_ready", "ready", "in_progress") and size is None:
            errors.append(f"{tag} está en {st} sin «size»: lo pone el leader al confirmar la entrevista")
        if st == "done" and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(f.get("closed", ""))):
            errors.append(
                f"{tag} está done sin su fecha «closed» (AAAA-MM-DD), que se pone con la aprobación final del humano"
            )
        if size == "large" and st != "done":
            spec_path = os.path.join("specs", str(f.get("name")), "spec.md")
            spec = read_text(spec_path)
            if spec is None:
                if st in ("spec_ready", "ready", "in_progress"):
                    errors.append(f"{tag} es large y está en {st} sin {spec_path}")
            else:
                used = sum(1 for line in spec.splitlines() if line.strip())
                if used > SPEC_MAX:
                    errors.append(
                        f"{spec_path} tiene {used} líneas con texto (máximo {SPEC_MAX}): recórtalo a frases "
                        "cortas (skill acordar)"
                    )
        # El plan aprobado de una small o una medium vive en specs/, versionado:
        # una copia de la feature (docs/herdr.md) sale del último commit.
        if size in ("small", "medium") and st in ("ready", "in_progress"):
            plan_path = os.path.join("specs", str(f.get("name")), "plan.md")
            if read_text(plan_path) is None:
                errors.append(f"{tag} está en {st} sin {plan_path}: su plan aprobado va ahí (skill acordar)")
    # En el home no se construye: la feature en curso vive en su copia.
    if os.path.isdir(".git") and (shutil.which("herdr-app") or shutil.which("herdr-app.exe")):
        for f in features:
            if f.get("status") == "in_progress":
                errors.append(
                    f"F-{f.get('id')} está in_progress en el home: ponla ready, haz commit de su plan y lánzala con "
                    f"./herdr-feature.sh {f.get('id')} (skill lanzar)"
                )
    # progress/current.md describe la feature en curso o está en su plantilla:
    # si conserva una ya cerrada, el siguiente agente leería decisiones ajenas.
    current = read_text(os.path.join("progress", "current.md"), strip_code=True) or ""
    current = re.sub(r"<!--.*?-->", "", current, flags=re.S)
    closed = {str(f.get("id")): f.get("name") for f in features if f.get("status") == "done"}
    cited = re.findall(r"\*\*Feature:\*\*[ \t]*F-(\d+)", current)
    cited += re.findall(r"^## (?:Decisiones|Plan|Diseño) — F-(\d+)", current, flags=re.M)
    for fid in sorted(set(cited) & set(closed), key=int):
        errors.append(
            f"progress/current.md conserva F-{fid} ({closed[fid]}), ya cerrada: déjalo en su plantilla "
            "(./init.sh --close lo hace al cerrar)"
        )
    if errors:
        for e in errors:
            print(f"[FAIL]  {e}")
        sys.exit(1)
    # Ninguna feature avanza con los docs del proyecto sin rellenar: un hueco
    # `<...>` en docs/ deja a los agentes sin regla propia. Solo cuenta el
    # texto corrido: lo que va entre comillas invertidas o en un bloque de
    # código puede usar `<así>` como notación (`test_<módulo>`).
    html_tags = {
        "a", "b", "br", "code", "details", "div", "em", "hr", "i", "img", "kbd",
        "li", "ol", "p", "pre", "span", "strong", "sub", "summary", "sup",
        "table", "tbody", "td", "th", "thead", "tr", "u", "ul",
    }
    harness_tokens = {"n", "name", "id", "feature"}
    def holes(path):
        text = read_text(path, strip_code=True)
        if text is None:
            return []
        text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
        text = re.sub(r"`[^`\n]*`", "", text)
        found = []
        for h in re.findall(r"<(\.\.\.|[^\W\d_][^<>]{0,400})>", text):
            first = re.split(r"[\s/]", h, maxsplit=1)[0].lower()
            if first in html_tags or h in harness_tokens:
                continue
            found.append("<" + " ".join(h.split()) + ">")
        return found
    gated = ("docs/architecture.md", "docs/conventions.md", "docs/verification.md")
    started = [f for f in features if f.get("status") != "pending"]
    unfilled = {p: h for p in gated if (h := holes(p))}
    # lint.sh lleva SIN_CONFIGURAR hasta que el leader escribe el análisis
    # estático del proyecto: es un hueco más de los docs.
    if re.search(r"^SIN_CONFIGURAR=1\b", read_text("lint.sh") or "", flags=re.M):
        unfilled["lint.sh"] = ["SIN_CONFIGURAR"]
    if unfilled and started:
        s = started[0]
        for p, h in unfilled.items():
            print(
                f"[FAIL]  {p} tiene {len(h)} hueco(s) sin rellenar "
                f"(p. ej. {h[0][:60]}) y la feature F-{s['id']} ({s['name']}) ya está en {s['status']}"
            )
        print("[FAIL]  Rellénalos con el humano antes de avanzar (docs/project-setup.md); lo no decidido se escribe como «Sin decidir», no se deja el hueco")
        sys.exit(1)
    for p, h in (unfilled.items() if features else ()):
        print(f"[WARN]  {p} tiene {len(h)} hueco(s): rellénalo antes de que la primera feature salga de pending (docs/project-setup.md)")
    print(f"[OK]    feature_list.json válido ({len(features)} features)")
    if features and not unfilled:
        print("[OK]    Docs del proyecto sin huecos")
    print("[OK]    Specs de las features large presentes y cortos")
    # Un agente cuyo frontmatter no se lee da «Agent type not found». Con
    # PyYAML se lee como YAML; sin él, se mira que estén name y description.
    try:
        import yaml
    except ImportError:
        yaml = None
    agent_errors = []
    for path in sorted(glob.glob(".claude/agents/*.md")):
        text = read_text(path) or ""
        fm = re.match(r"---\n(.*?)\n---\n", text, re.S)
        why = "le falta name o description" if fm else "falta el bloque --- del principio"
        if fm and yaml:
            try:
                meta = yaml.safe_load(fm.group(1))
            except yaml.YAMLError as e:
                meta, why = None, str(e).splitlines()[0]
        elif fm:
            meta = dict(re.findall(r"^(name|description):\s*(\S.*)$", fm.group(1), re.M))
        else:
            meta = None
        if not isinstance(meta, dict) or not meta.get("name") or not meta.get("description"):
            agent_errors.append(f"{path}: su frontmatter no se lee como YAML con name y description ({why})")
    for e in agent_errors:
        print(f"[FAIL]  {e}: corrígelo; sin eso da «Agent type not found», y el agente solo se carga al abrir otra sesión")
    if agent_errors:
        sys.exit(1)
    print("[OK]    Agentes de .claude/agents legibles")
    # Cada skill del proyecto se mantiene en el repositorio que conoce su materia.
    # Los dos clientes apuntan al mismo fichero, también en las copias de Git.
    from pathlib import Path
    scopes = [Path("."), *(Path(d) for d in os.environ.get("CODE_DIRS_LIST", "").split())]
    for scope in scopes:
        claude = scope / ".claude/skills"
        codex = scope / ".agents/skills"
        for directory in (claude, codex):
            for entry in directory.glob("*"):
                if entry.is_symlink() and not (entry / "SKILL.md").is_file():
                    sys.exit(f"[FAIL]  Enlace de skill roto: {entry}")
        for source in sorted(claude.glob("*/SKILL.md")):
            peer = codex / source.parent.name / "SKILL.md"
            if not peer.is_file() or not source.samefile(peer):
                sys.exit(f"[FAIL]  Expón {source} en {peer} con un enlace relativo al original")
            front = re.match(r"---\n(.*?)\n---", source.read_text(encoding="utf-8"), re.S)
            if front and re.search(r"^disable-model-invocation:\s*true\s*$", front[1], re.M):
                policy_file = peer.parent / "agents/openai.yaml"
                policy_text = read_text(str(policy_file)) or ""
                if yaml:
                    explicit = ((yaml.safe_load(policy_text) or {}).get("policy") or {}).get("allow_implicit_invocation") is False
                else:
                    explicit = bool(re.search(r"^policy:\s*\n[ \t]+allow_implicit_invocation:\s*false\s*$", policy_text, re.M))
                if not explicit:
                    sys.exit(f"[FAIL]  {policy_file} debe exigir invocación explícita")
    print("[OK]    Skills de Claude y Codex y activación explícita")
    print("[OK]    progress/current.md sin restos de features cerradas")
except SystemExit:
    raise
except Exception as e:
    print(f"[FAIL]  feature_list.json inválido: {e}")
    sys.exit(1)
PY

if [ $? -ne 0 ]; then EXIT_CODE=1; fi

if [ "$STATUS_ONLY" -eq 0 ]; then

echo ""
echo "── 4. Análisis estático y tests ───────────────────────"

if ! python3 tests/hooks.py; then
  fail "Fallaron las pruebas de los hooks del arnés"
  exit 1
fi
ok "Hooks de Claude y Codex verificados"

# Una parte por carpeta de código, todas a la vez: lint.sh de esa carpeta y
# sus pruebas (bloque «Proyecto», arriba). Cada bloque deja en $TMPD su
# salida, su código de salida y cuánto tardó, y al final se informa en el
# orden de CODE_DIRS: en verde, una línea con su tiempo; en rojo, el final de
# su salida, que dice dónde y qué hacer. Una parte cuya huella no cambió
# desde su última verificación en verde no se repite (salvo con --todo).
TMPD=$(mktemp -d)
export TMPD
PIDS=""
# matar <pid>: el proceso y lo que cuelga de él. Las partes van en segundo
# plano, donde bash no les pasa Ctrl-C: sin esto, sus tests seguirían.
matar() { local h; for h in $(ps -o pid= --ppid "$1" 2>/dev/null); do matar "$h"; done; kill "$1" 2>/dev/null; }
trap 'rm -rf "$TMPD"' EXIT
trap 'for p in $PIDS; do matar "$p"; done; exit 130' INT TERM
# bloque <qué es> <comando...>: lo ejecuta y deja en $TMPD/<parte>.<n>.* qué
# es, su salida, su código de salida y sus segundos.
bloque() {
  local que=$1 base t0 t1
  shift
  N=$((N + 1))
  base="$TMPD/$P.$N"
  printf '%s\n' "$que" >"$base.que"
  printf -v t0 '%(%s)T' -1
  "$@" >"$base.out" 2>&1
  echo $? >"$base.rc"
  printf -v t1 '%(%s)T' -1
  echo $((t1 - t0)) >"$base.s"
}
# parte <carpeta>: lint.sh y las pruebas de la carpeta; va en su propio proceso.
parte() {
  P=${1//\//_} N=0
  bloque "análisis estático (./lint.sh $1)" bash lint.sh "$1"
  pruebas "$1"
}
# El recuento de tests, si la salida lo dice de una forma conocida («Ran 12
# tests», «12 passed», «Passed: 12»); si no, nada.
recuento() {
  grep -oE 'Ran [0-9]+ tests?|[0-9]+ passed|Passed: *[0-9]+' "$1" 2>/dev/null | tail -1 | grep -oE '[0-9]+'
}

if [ ${#CODE_DIRS[@]} -eq 0 ]; then
  warn "Sin carpetas de código (CODE_DIRS, en init.sh): falta configurar el análisis estático y los tests del producto (docs/project-setup.md)"
else
  while read -r d hash vale info; do
    base="$TMPD/${d//\//_}"
    printf '%s\n' "$hash" >"$base.hash"
    printf '%s\n' "$info" >"$base.info"
    if [ "$TODO" -eq 0 ] && [ "$vale" = 1 ]; then echo salto >"$base.res"; else echo ok >"$base.res"; fi
  done < <(stamp check)
  printf -v T0 '%(%s)T' -1
  for d in "${CODE_DIRS[@]}"; do
    if [ "$(cat "$TMPD/${d//\//_}.res")" != salto ] && [ -d "$d" ]; then parte "$d" & PIDS="$PIDS $!"; fi
  done
  wait
  printf -v T1 '%(%s)T' -1

  for d in "${CODE_DIRS[@]}"; do
    base="$TMPD/${d//\//_}"
    if [ "$(cat "$base.res")" = salto ]; then
      ok "$d/ no cambió desde su verificación en verde del $(cat "$base.info"): no se repite (./init.sh --todo la fuerza)"
      continue
    fi
    if [ ! -d "$d" ]; then
      fail "$d/ no existe: no se verificó"
      echo fail >"$base.res"
      EXIT_CODE=1
      continue
    fi
    tests=0 n=1
    while [ -f "$base.$n.rc" ]; do
      que=$(cat "$base.$n.que") s=$(cat "$base.$n.s")
      if [ "$(cat "$base.$n.rc")" = 0 ]; then
        c=$(recuento "$base.$n.out")
        [ -n "$c" ] && tests=$((tests + c))
        ok "$d/: $que${c:+ ($c tests)} · $s s"
      else
        lines=$(wc -l <"$base.$n.out")
        [ "$lines" -gt 60 ] && echo "(últimas 60 de $lines líneas)"
        tail -60 "$base.$n.out"
        fail "$d/: $que, en rojo · $s s"
        echo fail >"$base.res"
      fi
      n=$((n + 1))
    done
    [ "$tests" -gt 0 ] && echo "$tests tests" >"$base.tests"
    [ "$(cat "$base.res")" = fail ] && EXIT_CODE=1
  done
  echo "        Análisis estático y tests en $((T1 - T0)) s, con las partes a la vez"

  # Se anota qué código comprobó cada parte en verde: el siguiente ./init.sh
  # salta lo que no cambió, y --status y --close miran esa huella en vez de
  # repetir la verificación.
  stamp save
fi

fi  # STATUS_ONLY

if [ "$CHECK_ONLY" -eq 0 ]; then

VERIFIED=0
STAMP_OUT=$(stamp check) && VERIFIED=1
PENDIENTES=$(printf '%s\n' "$STAMP_OUT" | awk 'NF && $3 != 1 {print $1}' | xargs)
export VERIFIED PENDIENTES

echo ""
echo "── 5. Estado del trabajo ───────────────────────────────"

# Informativo: nunca cambia EXIT_CODE. Es el estado REAL, derivado de los
# archivos en este momento. Manda sobre cualquier estado escrito a mano.
python3 - <<'PY'
import json, os, re, subprocess

def read(path):
    try:
        return open(path, encoding="utf-8").read()
    except OSError:
        return ""

def prose(text):
    """El texto sin bloques de código: lo que hay en ellos es plantilla, no contenido."""
    return re.sub(r"^```.*?^```", "", text, flags=re.M | re.S)

try:
    feats = json.load(open("feature_list.json", encoding="utf-8"))["features"]
except Exception as e:
    print(f"[WARN]  No se pudo leer feature_list.json: {e}")
    raise SystemExit(0)

verified = os.environ.get("VERIFIED") == "1"
code_dirs = os.environ.get("CODE_DIRS_LIST", "").split()
try:
    stamp = json.load(open(os.environ["STAMP"], encoding="utf-8"))
except (OSError, ValueError, KeyError):
    stamp = {}

order = ["in_progress", "ready", "spec_ready", "blocked", "pending", "done"]
def counts(fs):
    return ", ".join(f"{n} {s}" for s in order if (n := sum(1 for f in fs if f.get("status") == s))) or "ninguna"

print(f"  Features del proyecto: {counts(feats)}")

approved = re.compile(r"^\*\*Veredicto:\*\*\s*APPROVED\s*$", re.M)
changes = re.compile(r"^\*\*Veredicto:\*\*\s*CHANGES_REQUESTED\s*$", re.M)
broken = re.compile(r"^\*\*Veredicto:\*\*\s*BROKEN\s*$", re.M)
not_broken = re.compile(r"^\*\*Veredicto:\*\*\s*NOT_BROKEN\s*$", re.M)
for f in feats:
    name, st, size = f.get("name"), f.get("status"), f.get("size")
    tag = f"F-{f.get('id')} {name}"
    review_path = os.path.join("progress", f"review_{name}.md")
    implemented = os.path.isfile(os.path.join("progress", f"impl_{name}.md"))
    adversary_path = os.path.join("progress", f"adversary_{name}.md")
    # Una small la implementa el leader, sin informe: su señal es la
    # verificación completa en verde hecha con ella en curso.
    small_done = size == "small" and verified and stamp.get("feature") == f.get("id")
    plan_path = os.path.join("specs", str(name), "plan.md")
    if st == "pending" and re.search(r"^## Plan\b", read(plan_path), flags=re.M):
        print(f"  ESPERA AL USUARIO:     {tag} tiene su plan en {plan_path}; falta su «sí» (o su «aprobado», si es sensible)")
    elif st == "ready":
        source = "spec.md" if size == "large" else "plan.md"
        print(f"  Lista para construir:  {tag} ({size}); en specs/{name}/{source}")
    elif st == "spec_ready":
        print(f"  ESPERA AL USUARIO:     {tag} tiene su spec en specs/{name}/spec.md; falta que lo apruebe")
    elif st == "in_progress":
        review = read(review_path)
        # El adversary va después de implementar y antes del reviewer: deja sus
        # tests en rojo (BROKEN) o nada (NOT_BROKEN) (skill construir).
        adversary = read(adversary_path)
        attacked = broken.search(adversary) or not_broken.search(adversary)
        if approved.search(review):
            print(f"  ESPERA AL USUARIO:     {tag} está revisada (APPROVED); falta su aprobación final")
        elif changes.search(review):
            print(f"  En curso:              {tag}; el reviewer pidió cambios ({review_path})")
        elif broken.search(adversary) and not verified:
            print(f"  En curso:              {tag}; el adversary la rompió ({adversary_path}) y no hay verificación en verde del código actual: si el arreglo ya está, basta ./init.sh; si no, falta el arreglo")
        elif (small_done or implemented) and not attacked:
            print(f"  En curso:              {tag}; implementada, falta el adversary")
        elif small_done:
            print(f"  ESPERA AL USUARIO:     {tag} está implementada y verificada; falta su aprobación final")
        elif implemented and size != "large":
            print(f"  ESPERA AL USUARIO:     {tag} está implementada; falta su aprobación final")
        elif implemented:
            print(f"  En curso:              {tag}; implementada, falta la revisión")
        else:
            print(f"  En curso:              {tag}; en implementación")
    elif st == "blocked":
        print(f"  Bloqueada:             {tag}; ver progress/current.md")

# Las copias en marcha (docs/herdr.md): una ready con copia ya está lanzada.
try:
    wt = subprocess.run(["git", "worktree", "list", "--porcelain"], capture_output=True, text=True, timeout=10).stdout
    copies = [m[1] for b in wt.split("\n\n")[1:] if (m := re.search(r"^branch refs/heads/feat/(\S+)$", b, flags=re.M))]
    print(f"  Copias:                {', '.join(copies) if copies else 'ninguna'} (como mucho 2 a la vez)")
except Exception:
    pass
pending = [f for f in feats if f.get("status") == "pending"]
if pending:
    print(f"  Siguiente pendiente:   F-{pending[0].get('id')} {pending[0].get('name')}")
used = [f.get("id") for f in feats if isinstance(f.get("id"), int)]
print(f"  Siguiente id libre:    F-{max(used, default=0) + 1}")
# Una línea por parte: cada una la avala su última verificación en verde.
partes = stamp.get("partes") or {}
if not code_dirs:
    print("  Verificación completa: sin carpetas de código (CODE_DIRS, en init.sh): solo se valida el arnés")
elif verified:
    detalle = "; ".join(f"{p}: {v.get('tests')}, {v.get('at')}" for p, v in partes.items())
    print(f"  Verificación completa: en verde para el código actual ({detalle}): no la repitas")
else:
    pend = ", ".join(os.environ.get("PENDIENTES", "").split()) or ", ".join(code_dirs)
    print(f"  Verificación completa: falta la de {pend}: su código cambió desde la última en verde, o no la hay. ./init.sh solo repite eso")

reg = prose(read(os.path.join("progress", "pending.md")))
q = len(re.findall(r"^#{3,4} Q\d+", reg, flags=re.M))
d = len(re.findall(r"^#{3,4} D\d+", reg, flags=re.M))
print(f"  Fuera de las features: {q} decisión(es) pendiente(s) del usuario, {d} deuda(s) (progress/pending.md)")

# Las deudas que esperan algo (su línea «Revisar cuando» en progress/pending.md)
# salen en cada arranque para que no se olviden. «N features cerradas desde el
# AAAA-MM-DD» se cuenta con la cola; «exista `ruta`», con el archivo.
for m in re.finditer(r"^#{3,4} (D\d+) · (.+?)\n(.*?)(?=^#{2,4} |\Z)", reg, flags=re.M | re.S):
    cuando = re.search(r"^- \*\*Revisar cuando:\*\* (.+)$", m.group(3), flags=re.M)
    if not cuando:
        continue
    texto, estado = cuando.group(1).strip(), ""
    if (n := re.search(r"(\d+) features?(?: cerradas)? desde el (\d{4}-\d{2}-\d{2})", texto)):
        hechas = sum(1 for f in feats if f.get("status") == "done" and str(f.get("closed", "")) >= n.group(2))
        estado = f"TOCA: van {hechas} de {n.group(1)}" if hechas >= int(n.group(1)) else f"van {hechas} de {n.group(1)}"
    elif (r := re.search(r"exista `([^`]+)`", texto)):
        estado = "TOCA: ya existe" if os.path.exists(r.group(1)) else "aún no"
    print(f"  Revisar deuda:         {m.group(1)} ({m.group(2)}): {texto}" + (f" [{estado}]" if estado else ""))

# El producto vive en AGENTS.md: lo trae cada agente sin leer más.
product = re.search(r"^## El producto\n(.*?)(?=^## |\Z)", read("AGENTS.md"), flags=re.M | re.S)
brief = re.sub(r"`[^`\n]*`", "", prose(product.group(1))) if product else ""
if feats and re.search(r"<[^<>\n]{3,}>", re.sub(r"<!--.*?-->", "", brief, flags=re.S)):
    print("[WARN]  AGENTS.md › El producto tiene huecos sin rellenar y ya hay features: rellénalo preguntando al humano (docs/project-setup.md)")

# El home, con el arnés, y dentro cada repositorio de código con su propio git.
def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, timeout=10)
for repo in ["."] + [c for c in code_dirs if os.path.exists(os.path.join(c, ".git"))]:
    label = f"Git ({'home' if repo == '.' else repo}):"
    try:
        if not os.path.exists(os.path.join(repo, ".git")):
            print(f"  {label:<22} no es un repositorio git")
            continue
        branch = git(repo, "branch", "--show-current").stdout.strip() or "?"
        dirty = len([l for l in git(repo, "status", "--porcelain").stdout.splitlines() if l.strip()])
        print(f"  {label:<22} rama {branch}, {dirty} archivo(s) con cambios sin commitear")
    except Exception:
        print(f"  {label:<22} no se pudo consultar")
PY

fi  # CHECK_ONLY

echo ""
echo "── 6. Resumen ──────────────────────────────────────────"

if [ "$STATUS_ONLY" -eq 1 ]; then
  if [ $EXIT_CODE -eq 0 ]; then
    ok "Validaciones rápidas en verde. Análisis estático y tests NO ejecutados: usa ./init.sh"
  else
    fail "Hay validaciones en rojo. Ejecuta ./init.sh y resuélvelas antes de avanzar."
  fi
  exit $EXIT_CODE
fi

if [ $EXIT_CODE -eq 0 ]; then
  ok "Entorno listo. Puedes empezar a trabajar."
else
  fail "Entorno NO está listo. Resuelve los errores antes de avanzar."
fi

exit $EXIT_CODE
