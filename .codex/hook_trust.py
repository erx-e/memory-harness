"""Confianza por invocación para los hooks versionados del checkout principal."""
import json
import re
import runpy
import subprocess
import threading
from collections import Counter
from pathlib import Path


def consulta(root, opciones, metodo, parametros):
    proceso = subprocess.Popen(
        ["codex", *opciones, "app-server"], cwd=root,
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
    )
    limite = threading.Timer(15, proceso.kill)
    limite.start()
    try:
        def enviar(mensaje):
            proceso.stdin.write(json.dumps(mensaje) + "\n")
            proceso.stdin.flush()

        def pedir(numero, metodo, parametros):
            enviar({"id": numero, "method": metodo, "params": parametros})
            for linea in proceso.stdout:
                respuesta = json.loads(linea)
                if respuesta.get("id") == numero:
                    if "error" in respuesta:
                        raise ValueError(f"Codex rechazó {metodo}.")
                    return respuesta["result"]
            raise ValueError(f"Codex no respondió a {metodo}.")

        pedir(1, "initialize", {"clientInfo": {"name": "arnes-hooks", "version": "1"},
                                "capabilities": {"experimentalApi": True}})
        enviar({"method": "initialized"})
        return pedir(2, metodo, parametros)
    finally:
        limite.cancel()
        proceso.kill()
        proceso.communicate()


def catalogo(root, opciones):
    fila, = consulta(root, opciones, "hooks/list", {"cwds": [str(root)]})["data"]
    if fila["errors"] or fila["cwd"] != str(root):
        raise ValueError("No se pudo obtener el catálogo de hooks del proyecto.")
    return fila["hooks"]


def registro_aprobado(principal):
    carpeta = Path("arnes/hooks")
    nombres = subprocess.check_output(
        ["git", "-C", principal, "ls-tree", "-rz", "--name-only", "HEAD", "--", carpeta],
        text=True,
    )
    versionados = {Path(n) for n in nombres.split("\0") if n}
    presentes = {p.relative_to(principal) for p in (principal / carpeta).rglob("*")
                 if "__pycache__" not in p.parts and (p.is_symlink() or not p.is_dir())}
    if presentes != versionados:
        raise ValueError("Los archivos de arnes/hooks del home deben coincidir con su commit.")
    fuente = Path(".codex/hooks.json")
    for nombre in sorted(versionados | {fuente, Path("init.sh"), Path("lint.sh")}):
        archivo = principal / nombre
        version = subprocess.check_output(["git", "-C", principal, "show", f"HEAD:{nombre}"])
        if archivo.resolve() != archivo or archivo.read_bytes() != version:
            raise ValueError(f"El archivo de hooks {nombre} del home debe coincidir con su commit.")
    generados = runpy.run_path(str(principal / carpeta / "registro.py"))["hooks"]("codex")
    publicados = json.loads((principal / fuente).read_text())["hooks"]
    return generados, publicados


def entradas(registro):
    for evento, grupos in registro.items():
        for i, grupo in enumerate(grupos):
            opciones = {k: v for k, v in grupo.items() if k != "hooks"}
            for j, handler in enumerate(grupo["hooks"]):
                # Identidad completa del handler; la clave de la CLI añade la
                # posición concreta en el archivo que descubrió.
                firma = json.dumps([evento, opciones, handler], sort_keys=True)
                yield evento, i, j, grupo.get("matcher"), handler, firma


def hook_args(root: Path, cli_args: list[str], aislar=False) -> list[str]:
    git_dir = subprocess.check_output(
        ["git", "-C", root, "rev-parse", "--path-format=absolute", "--git-common-dir"], text=True,
    ).strip()
    principal = Path(git_dir).parent
    ruta = Path(".codex/hooks.json")
    fuente = principal / ruta
    generados, publicados = registro_aprobado(principal)
    # El valor es una tabla completa: las rutas de proyecto y las claves del catálogo
    # contienen puntos que la sintaxis dotted de -c tomaría como más niveles.
    confianza = "projects={" + json.dumps(str(principal)) + '={trust_level="trusted"}}'
    opciones = ["-c", confianza]
    hooks = catalogo(root, cli_args + opciones)
    locales = {h["key"]: h for h in hooks if h["source"] == "project" and h["sourcePath"] == str(fuente)}
    pendientes = Counter(firma for *_, firma in entradas(generados))
    hashes = {}
    for evento, i, j, matcher, handler, firma in entradas(publicados):
        if not pendientes[firma]:
            continue  # Hook adicional del propietario, conserva su propia confianza.
        evento_cli = re.sub(r"(?<!^)(?=[A-Z])", "_", evento).lower()
        clave = f"{fuente}:{evento_cli}:{i}:{j}"
        h = locales.get(clave)
        if (not h or not h["enabled"] or h["eventName"] != evento[:1].lower() + evento[1:]
                or h["matcher"] != matcher or h["pluginId"]
                or not re.fullmatch(r"sha256:[0-9a-f]{64}", h["currentHash"])):
            raise ValueError(f"Codex no descubrió el hook aprobado y habilitado {clave}.")
        for campo, api in (("command", "command"), ("server", "server"), ("tool", "tool"),
                           ("timeout", "timeoutSec"), ("async", "async"), ("statusMessage", "statusMessage"),
                           ("additionalContextLimit", "additionalContextLimit")):
            if campo in handler and h.get(api) != handler[campo]:
                raise ValueError(f"El hook {clave} de Codex difiere del registro aprobado ({campo}).")
        pendientes[firma] -= 1
        hashes[clave] = h["currentHash"]
    if any(pendientes.values()) or not hashes:
        raise ValueError("La CLI debe descubrir el registro completo de hooks del home.")
    tabla = ",".join(json.dumps(k) + "={trusted_hash=" + json.dumps(v) + "}" for k, v in hashes.items())
    if aislar:
        for h in hooks:
            if h["key"] not in hashes:
                tabla += "," + json.dumps(h["key"]) + "={enabled=false}"
    opciones.extend(["-c", "hooks.state={" + tabla + "}"])
    despues = catalogo(root, cli_args + opciones)
    confianza_final = {h["key"]: (h["enabled"], h["trustStatus"], h["currentHash"]) for h in despues}
    for h in hooks:
        if aislar and h["key"] not in hashes:
            estado = confianza_final.get(h["key"])
            if estado is None or estado[0] or estado[2] != h["currentHash"]:
                raise ValueError("Codex no pudo desactivar un hook externo en la copia.")
            continue
        aprobado = "trusted" if h["key"] in hashes else h["trustStatus"]
        if confianza_final.get(h["key"]) != (h["enabled"], aprobado, h["currentHash"]):
            raise ValueError("Codex cambió la selección, la definición o la confianza de los hooks.")
    if len(confianza_final) != len(hooks):
        raise ValueError("Cambió el catálogo de hooks al preparar la sesión.")
    return opciones
