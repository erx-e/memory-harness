#!/usr/bin/env python3
"""Servidor MCP stdio de una copia. Su única herramienta ejecuta dentro de Bubblewrap."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "hooks"))
import aislar

TOOL = {"name": "shell", "description": "Lee, edita y prueba los archivos de la copia bajo /workspace. Bash sin red.",
        "inputSchema": {"type": "object", "properties": {"command": {"type": "string"}},
                        "required": ["command"], "additionalProperties": False}}


def politica_actual(root):
    # Las decisiones de aprobación se vuelven a leer en cada llamada, aunque
    # el servidor permanezca abierto mientras el coordinador actualiza su plan.
    spec = importlib.util.spec_from_file_location("politica", HERE.parent / "hooks/politica.py")
    reglas = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reglas)
    principal = HERE.parents[1]

    def git(repo, *args):
        # El shell aportado por el modelo nunca selecciona un Git del host.
        # La información necesaria procede de la copia registrada y su home.
        if Path(repo).resolve() not in (root, principal) or args[0] not in ("show", "rev-parse", "branch"):
            raise ValueError("El coordinador realiza las operaciones de Git.")
        env = {"PATH": "/usr/bin:/bin", "HOME": "/nonexistent", "GIT_CONFIG_NOSYSTEM": "1",
               "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_NO_REPLACE_OBJECTS": "1"}
        return subprocess.check_output(["/usr/bin/git", "--no-pager", "-c", "core.fsmonitor=false",
                                        "-C", repo, *args], env=env, text=True).rstrip("\n")
    reglas.git = git
    return reglas


def ejecutar(root, command):
    if not isinstance(command, str) or not command.strip() or len(command) > 131072:
        raise ValueError("Comando inválido.")
    politica = politica_actual(root)
    decision, motivo, *_ = politica.shell(root, root, command)
    if decision:
        raise ValueError(motivo)
    sensibles = () if politica.aprobacion_sensible(root) else politica.rutas_sensibles(root)
    with tempfile.TemporaryFile() as log:
        rc = aislar.ejecutar(root, sensibles, ["/bin/bash", "--noprofile", "--norc", "-c", command], log)
        fin = log.tell()
        log.seek(max(0, fin - 60000))
        salida = log.read().decode(errors="replace")
    return {"content": [{"type": "text", "text": f"Código de salida {rc}\n{salida}"}], "isError": bool(rc)}


def main(root):
    # El proceso de control necesita los ejecutables indicados, no la
    # autenticación, variables de Git ni sockets que heredó el cliente.
    utilidades = {k: os.environ[k] for k in ("ARNES_NODE_BIN", "ARNES_RG_BIN") if k in os.environ}
    os.environ.clear()
    os.environ.update(PATH="/usr/bin:/bin", HOME="/nonexistent", GIT_CONFIG_NOSYSTEM="1",
                      GIT_CONFIG_GLOBAL="/dev/null", GIT_NO_REPLACE_OBJECTS="1", **utilidades)
    for line in sys.stdin:
        msg = json.loads(line)
        if "id" not in msg:
            continue
        method = msg.get("method")
        response = {"jsonrpc": "2.0", "id": msg["id"]}
        if method == "initialize":
            response["result"] = {"protocolVersion": msg["params"]["protocolVersion"],
                                  "capabilities": {"tools": {}},
                                  "serverInfo": {"name": "copia", "version": "1"}}
        elif method == "ping":
            response["result"] = {}
        elif method == "tools/list":
            response["result"] = {"tools": [TOOL]}
        elif method == "tools/call" and msg.get("params", {}).get("name") == "shell":
            try:
                response["result"] = ejecutar(root, msg["params"]["arguments"]["command"])
            except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
                response["result"] = {"content": [{"type": "text", "text": str(exc)}], "isError": True}
        else:
            response["error"] = {"code": -32601, "message": "Método desconocido"}
        print(json.dumps(response), flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(strict=True))
