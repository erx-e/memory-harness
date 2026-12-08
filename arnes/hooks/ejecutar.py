#!/usr/bin/env python3
"""Punto de entrada desde los registros de ambos clientes."""
import json
import re
import subprocess
import sys
from pathlib import Path

DIRECTORIO = Path(__file__).resolve().parent
sys.path.insert(0, str(DIRECTORIO))  # El cliente usa python3 -I para aislar el import.
import politica


def inicio(root):
    # SessionStart ejecuta hooks del cliente. Nunca autoejecutar una versión
    # editada de los scripts de verificación de la feature desde ese proceso.
    base = politica.home(root)
    for archivo in ("init.sh", "lint.sh", "arnes/hooks/registro.py"):
        esperado = politica.git(base, "rev-parse", f"HEAD:{archivo}")
        actual = politica.git(root, "hash-object", "--", archivo)
        if actual != esperado:
            print(f"El arnés de la copia cambió ({archivo}). Ejecuta ./init.sh --status desde la sesión para ver el estado.")
            return
    info = subprocess.run(["bash", "init.sh", "--status"], cwd=root, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True, timeout=40)
    print(re.sub(r"\x1b\[[0-9;]*m", "", "\n".join(info.stdout.splitlines()[-60:])))
    if info.returncode:
        print("La comprobación inicial requiere atención.")


def rutas_parche(texto):
    if not isinstance(texto, str):
        raise ValueError("Parche sin texto.")
    rutas = re.findall(r"^\*\*\* (?:Update File|Add File|Delete File|Move to): (.+)$", texto, re.M)
    if not rutas:
        raise ValueError("Parche sin rutas reconocibles.")
    return rutas


def previo(evento, root):
    nombre = evento["tool_name"]
    datos = evento["tool_input"]
    workdir = datos.get("workdir") if isinstance(datos, dict) else None
    cwd = Path(workdir or evento.get("cwd") or root).resolve()
    if nombre in ("Bash", "exec_command"):
        comando = datos.get("command") or datos.get("cmd") or ""
        decision = politica.shell(root, cwd, comando)
        if decision[0] or not re.search(r"(?:^|[;\n&|])\s*apply_patch\b", comando):
            return decision
        rutas = rutas_parche(comando)
    elif nombre == "apply_patch":
        texto = (datos.get("command") or datos.get("input")) if isinstance(datos, dict) else datos
        rutas = rutas_parche(texto)
    else:
        path = datos.get("file_path") or datos.get("notebook_path") or datos.get("path")
        rutas = [path] if path else []
    for ruta in rutas:
        motivo = politica.comprobar_ruta(root, politica.ruta_archivo(ruta, cwd), nombre not in ("Read", "view_image"))
        if motivo:
            return "deny", motivo
    return "", ""


def main():
    cliente, raiz = sys.argv[1:]
    root = Path(raiz).resolve()
    evento = json.load(sys.stdin)
    if evento["hook_event_name"] == "SessionStart":
        if cliente == "codex" and (root / ".git").is_file():
            print("Copia protegida. Consulta progress/current.md. El home coordina la verificación y los commits.")
        else:
            inicio(root)
        return 0
    decision, motivo = previo(evento, root)
    if decision == "ask" and cliente == "claude":
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
              "permissionDecision": "ask", "permissionDecisionReason": motivo}}))
        return 0
    if decision:
        if decision == "ask":
            motivo += " Inicia $integrar <id> desde el home y usa el adaptador de integración."
        print("[arnés] " + motivo, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as e:
        print(f"[arnés] No pude comprobar la operación ({type(e).__name__}).", file=sys.stderr)
        sys.exit(2)
