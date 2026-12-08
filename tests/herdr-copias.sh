#!/usr/bin/env bash
# Prueba el protocolo del lanzador sin credenciales, modelos ni terminales reales.
set -euo pipefail
origen="$(cd "$(dirname "$0")/.." && pwd)"
tmp="$(mktemp -d -t 'arnes herdr.XXXXXX')"
trap 'rm -rf -- "$tmp"' EXIT
raiz="$tmp/home"
dest="$tmp/home_worktrees"
mkdir -p "$raiz"/{.claude,progress,specs/sensible,api,web} "$tmp/bin"
export PATH="$tmp/bin:/usr/bin:/bin" HC_TERMINAL_ID=t1 CLAUDE_JSON="$tmp/cuota-ficticia"
export HERDR_LISTA="$tmp/lista" HERDR_ORDEN="$tmp/orden" CAPTURA="$tmp/captura"
printf '{"terminals":[]}\n' > "$HERDR_LISTA"
printf '#!/bin/bash\ncase "$1" in ls) cat "$HERDR_LISTA";; kill) exit 12;; *) exit 1;; esac\n' > "$tmp/bin/hc"
cat > "$tmp/bin/herdr-app" <<'STUB'
#!/bin/bash
while [[ "$1" != --argv ]]; do shift; done
printf '%s\n' "$2" > "$HERDR_ORDEN"
STUB
printf '#!/bin/sh\nexit 0\n' > "$tmp/bin/npm"
printf '#!/bin/sh\nexit 97\n' > "$tmp/bin/claude"
cp "$tmp/bin/claude" "$tmp/bin/codex"
printf '#!/bin/sh\nprintf "//wsl.localhost/Ubuntu%%s\\n" "$2"\n' > "$tmp/bin/wslpath"
chmod +x "$tmp/bin/"*
cp "$origen/herdr-feature.sh" "$raiz/"
cp -r "$origen/arnes" "$raiz/"
mkdir -p "$raiz/arnes/hooks"
touch "$raiz/arnes/hooks/ejecutar.py"
cat > "$raiz/arnes/agentes/tercero" <<'ADAPTADOR'
#!/bin/bash
case "$1" in
  --check) exit 0;;
  --run) printf '%s' "$3" > "$CAPTURA";;
  *) exit 2;;
esac
ADAPTADOR
chmod +x "$raiz/arnes/agentes/tercero"
printf '#!/bin/bash\ntest "$1" = --herdr-copy && test "$2" = prueba && printf "%%s" "$3" > "$CAPTURA"\n' > "$raiz/codex-home.sh"
chmod +x "$raiz/codex-home.sh"
printf '{}\n' > "$raiz/.claude/settings.json"
printf 'CODE_DIRS=(api web comun)\n' > "$raiz/init.sh"
mkdir "$raiz/comun"
touch "$raiz/api/README" "$raiz/web/README" "$raiz/comun/README"
printf '/api\n/web\n.claude/state/\n' > "$raiz/.gitignore"
printf '%s\n' '- **Feature:** _ninguna_' > "$raiz/progress/current.md"
printf '{"features":[{"id":7,"name":"sensible"}]}\n' > "$raiz/feature_list.json"
printf '%s\n' '## Decisiones' '- **Sensible:** sí' > "$raiz/specs/sensible/plan.md"
for repo in "$raiz/api" "$raiz/web" "$raiz"; do
  git -C "$repo" init -q -b main
  git -C "$repo" add .
  git -C "$repo" -c user.name=Prueba -c user.email=prueba@localhost commit -qm inicial
done

rechaza() {
  if "$raiz/herdr-feature.sh" "$@" > "$tmp/salida" 2>&1; then
    echo "El lanzador debía rechazar: $*" >&2; exit 1
  fi
}
# El home sí tiene configuración privada ficticia. La copia se crea sin ella.
printf 'solo-fixture\n' > "$raiz/.env"

for id in 7 F-7 007; do rechaza "$id"; done
test ! -d "$dest"
# También un relevo vuelve a consultar el plan sensible del home.
mkdir -p "$dest/7"
rechaza 7
grep -q 'Aprobado por el humano' "$tmp/salida"
rmdir "$dest/7" "$dest"


test "$("$raiz/herdr-feature.sh" --listar-agentes)" = "$(printf 'claude\ncodex\ntercero')"
# Un adaptador cambiado solo en el disco o enlazado queda fuera.
printf '\n# local\n' >> "$raiz/arnes/agentes/tercero"
rechaza --agent tercero intento
git -C "$raiz" restore -- arnes/agentes/tercero
ln -s tercero "$raiz/arnes/agentes/alias"
rechaza --agent alias intento
rm "$raiz/arnes/agentes/alias"
rechaza --agent ../tercero intento
rechaza --agent desconocido intento
test ! -d "$dest"
"$raiz/herdr-feature.sh" --agent tercero relevo 'Tarea del tercer agente' > "$tmp/salida"
test -f "$dest/relevo/api/.git" && test -f "$dest/relevo/web/.git"
test -f "$dest/relevo/comun/README" && test ! -e "$dest/relevo/comun/.git"
python3 - "$dest/relevo" <<'PROBAR'
import json, os, subprocess, sys
from pathlib import Path
argv = json.loads(Path(os.environ['HERDR_ORDEN']).read_text())
subprocess.run(['bash', *argv[6:]], cwd=sys.argv[1], check=True)
assert Path(os.environ['CAPTURA']).read_text().startswith('Tarea del tercer agente')
PROBAR
test ! -e "$dest/relevo/.env"
touch "$dest/relevo/.env"
rechaza --agent tercero relevo
grep -q 'archivo privado' "$tmp/salida"
rm -- "$dest/relevo/.env"
tarea=$'Revisa "x", $(literal)\ny el relevo.'
"$raiz/herdr-feature.sh" prueba "$tarea" > "$tmp/salida" 2>&1
python3 - "$dest/prueba" "$tarea" <<'PY'
import json, os, subprocess, sys
from pathlib import Path
dest, tarea = sys.argv[1:]
argv = json.loads(Path(os.environ["HERDR_ORDEN"]).read_text())
assert argv[:4] == ["wsl.exe", "--cd", dest, "-e"]
assert argv[-2:] == ["codex", "prueba"]
# Se prueba el comando de WSL con el PATH simulado sin cargar el perfil del usuario.
subprocess.run(["bash", *argv[6:]], cwd=dest, check=True)
assert Path(os.environ["CAPTURA"]).read_text().startswith(tarea)
Path(os.environ["HERDR_LISTA"]).write_text(json.dumps({"terminals": [
    {"cwd": "//wsl.localhost/Ubuntu" + dest, "address": "t7", "state": "live"}
]}))
PY
rechaza --agent claude prueba
rechaza --cerrar prueba
for repo in "$dest/prueba" "$dest/prueba/api" "$dest/prueba/web"; do
  test "$(git -C "$repo" branch --show-current)" = feat/prueba
done
printf 'OK · aprobación, sesión única, prompt literal y cierre tras fallo de Herdr\n'

for areas in vacio unico; do
  otra="$tmp/$areas"
  git clone -q --local "$raiz" "$otra"
  if [[ "$areas" = vacio ]]; then
    echo 'CODE_DIRS=()' > "$otra/init.sh"
  else
    git clone -q --local "$raiz/api" "$otra/api"
    echo 'CODE_DIRS=(api)' > "$otra/init.sh"
  fi
  git -C "$otra" add init.sh
  git -C "$otra" -c user.name=Prueba -c user.email=prueba@localhost commit -qm areas
  "$otra/herdr-feature.sh" --agent tercero accion "Prueba $areas" > "$tmp/salida"
  test -f "$tmp/${areas}_worktrees/accion/.git"
  if [[ "$areas" = unico ]]; then test -f "$tmp/unico_worktrees/accion/api/.git"; fi
done
echo 'OK · plantilla sin repos, con uno y con varios más una carpeta del mismo Git'
