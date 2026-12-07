#!/usr/bin/env python3
"""Publica las suscripciones de los clientes a los hooks del arnés."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVENTOS = {
    "PreToolUse": {"matcher": "Bash|Read|Edit|Write|NotebookEdit|apply_patch|view_image", "timeout": 90},
    "SessionStart": {"timeout": 45},
}
ARCHIVOS = {"claude": ".claude/settings.json", "codex": ".codex/hooks.json"}


def hooks(cliente):
    # El cliente ejecuta el hook desde el directorio de sesión, que puede ser
    # un repo hijo. CLAUDE_PROJECT_DIR identifica la raíz original en Claude.
    origen = '${CLAUDE_PROJECT_DIR:-$PWD}' if cliente == "claude" else '$PWD'
    comando = (
        f'd="{origen}"; base=; raiz=; while :; do '
        'if [ -e "$d/.git" ]; then g="$(git -C "$d" rev-parse --path-format=absolute --git-common-dir)" || exit 2; '
        'h="${g%/.git}"; if [ -f "$h/arnes/hooks/ejecutar.py" ] && [ -f "$h/init.sh" ]; then '
        'base="$h"; raiz="$d"; fi; fi; [ "$d" != / ] || break; d="$(dirname -- "$d")"; done; '
        '[ -n "$base" ] || { echo "No encuentro el arnés del checkout principal." >&2; exit 2; }; '
        f'exec python3 -IB "$base/arnes/hooks/ejecutar.py" {cliente} "$raiz"'
    )
    return {evento: [{**({"matcher": datos["matcher"]} if "matcher" in datos else {}),
                      "hooks": [{"type": "command", "command": comando, "timeout": datos["timeout"]}]}]
            for evento, datos in EVENTOS.items()}


def del_arnes(manejador):
    comando = manejador.get("command", "")
    return ("arnes/hooks/ejecutar.py" in comando
            or comando == 'python3 "${CLAUDE_PROJECT_DIR:-.}/.claude/hooks/guardas.py"'
            or (comando.startswith("bash -c 'cd ") and '&& [ -f init.sh ] && bash init.sh --status 2>&1 | sed ' in comando
                and comando.endswith(" | tail -n 60 || true'")))


def combinar(cliente, existentes):
    # Se reemplazan solo las suscripciones de la plantilla. Cada hook del
    # proyecto mantiene su evento, su filtro y sus opciones de ejecución.
    resultado = hooks(cliente)
    for evento, grupos in existentes.items():
        for grupo in grupos:
            propios = [h for h in grupo["hooks"] if not del_arnes(h)]
            if propios:
                resultado.setdefault(evento, []).append({**grupo, "hooks": propios})
    return resultado


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modo = parser.add_mutually_exclusive_group(required=True)
    modo.add_argument("--write", action="store_true")
    modo.add_argument("--check", action="store_true")
    parser.add_argument("--cliente", choices=ARCHIVOS, help="Comprueba el manifiesto de este cliente.")
    parser.add_argument("--raiz", type=Path, help="Comprueba los manifiestos de otra copia con este registro.")
    args = parser.parse_args()
    if args.write and (args.cliente or args.raiz):
        parser.error("--cliente y --raiz se usan con --check")
    clientes = (args.cliente,) if args.cliente else ARCHIVOS
    for cliente in clientes:
        nombre = ARCHIVOS[cliente]
        path = (args.raiz or ROOT) / nombre
        doc = json.loads(path.read_text()) if path.exists() else {}
        combinados = combinar(cliente, doc.get("hooks", {}))
        if doc.get("hooks") == combinados:
            continue
        if args.check:
            raise SystemExit(f"Desactualizado {nombre}. Ejecuta python3 arnes/hooks/registro.py --write.")
        doc["hooks"] = combinados
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n")
    if args.check:
        print(f"Hooks vigentes ({', '.join(clientes)}).")


if __name__ == "__main__":
    main()
