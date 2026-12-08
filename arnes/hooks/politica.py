"""Decisiones comunes sobre herramientas locales. Se evalúan antes del efecto."""
import json
import os
import re
import shlex
import subprocess
from functools import lru_cache
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from privados import despliegue_privado

SELLO = Path(".claude/state")
AVISO_PUSH = "(c) La copia entrega al home. El push se hace en el home."
AVISO_HOME = "(c) El código se construye en una copia. Usa la skill lanzar en el home."
AVISO_SENSIBLE = "(e) La ruta es sensible. Pide al home el aprobado del humano en el plan de esta feature."


def git(root, *args):
    proceso = subprocess.run(["git", "-C", root, *args], capture_output=True, text=True, check=True)
    return proceso.stdout.rstrip("\n")


@lru_cache(maxsize=None)
def home(root):
    common = Path(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    return common.parent


@lru_cache(maxsize=None)
def carpetas_configuradas(root, clave):
    base = home(root)
    script = git(base, "show", "HEAD:init.sh")
    linea = re.search(rf"^{clave}=\(([^\n]*)\)\s*(?:#.*)?$", script, re.M)
    if not linea:
        raise ValueError(f"Falta {clave}=(...) en init.sh del home.")
    rutas = shlex.split(linea[1], comments=True)
    if any(Path(r).is_absolute() or ".." in Path(r).parts or Path(r) == Path(".") for r in rutas):
        raise ValueError(f"{clave} requiere rutas relativas al home.")
    return tuple(rutas)


def rutas_sensibles(root):
    return carpetas_configuradas(root, "SENSIBLES")


@lru_cache(maxsize=None)
def aprobacion_sensible(root):
    if not (root / ".git").is_file():
        return False
    rama = git(root, "branch", "--show-current")
    match = re.fullmatch(r"feat/([A-Za-z0-9_-]+)", rama)
    if not match or match[1] != root.name:
        return False
    base = home(root)
    # Usa un solo commit del home para la cola y el aprobado.
    revision = git(base, "rev-parse", "HEAD")
    nombre = match[1]
    es_feature = nombre.isdigit()
    if es_feature:
        cola = json.loads(git(base, "show", f"{revision}:feature_list.json"))["features"]
        nombre = next((f["name"] for f in cola if str(f["id"]) == match[1]), "")
        if not re.fullmatch(r"[\w-]+", nombre):
            return False
    indicador = re.compile(r"^\s*(?:-\s*)?\**Sensible\**:\**\s*(sí|si|no)\b", re.M | re.I)
    fecha = re.compile(r"^\s*(?:-\s*)?\**Aprobado por el humano\**(?::| el)\**\s*\d{4}-\d{2}-\d{2}\b",
                       re.M | re.I)
    textos = []
    for doc in ("plan.md", "spec.md"):
        proceso = subprocess.run(["git", "-C", base, "show", f"{revision}:specs/{nombre}/{doc}"],
                                 capture_output=True, text=True)
        if proceso.returncode == 0:
            textos.append(proceso.stdout)
    # Una declaración explícita del plan vigente prevalece sobre la spec.
    # Las acciones se autorizan por su id exacto, con alcance y fecha juntos.
    for texto in textos:
        marca = indicador.search(texto)
        if marca:
            if marca[1].lower() == "no":
                return False
            if not es_feature:
                return bool(fecha.search(texto))
            break
    return es_feature and any(fecha.search(texto) for texto in textos)


def ruta_archivo(valor, cwd):
    return (cwd / Path(os.path.expanduser(valor))).resolve()


def secreto(path):
    if despliegue_privado(path):
        return True
    nombre = path.name.lower()
    return (nombre == ".env" or nombre.startswith(".env.")
            or path.suffix.lower() in (".key", ".pem", ".p12", ".pfx")
            or path.parts[-2:] == (".claude", "settings.local.json"))


def comprobar_ruta(root, path, escribe):
    if secreto(path):
        return "(a) Archivo privado del proyecto."
    if not escribe:
        return ""
    if path.is_relative_to(root / SELLO):
        return "(d) Solo los scripts del arnés escriben el estado de verificación."
    if path.is_relative_to(root):
        rel = path.relative_to(root)
        codigo = any(rel.is_relative_to(p) for p in carpetas_configuradas(root, "CODE_DIRS"))
        if codigo and not (root / ".git").is_file():
            return AVISO_HOME
        if any(rel.is_relative_to(p) for p in rutas_sensibles(root)) and not aprobacion_sensible(root):
            return AVISO_SENSIBLE
    elif (root / ".git").is_file():
        base = home(root)
        if path.is_relative_to(base):
            rel = path.relative_to(base)
            if rel.parts and rel.parts[0] in (".git", "arnes", ".agents", ".codex", ".claude",
                                              "specs", "feature_list.json", "init.sh", "lint.sh",
                                              "codex-home.sh", "herdr-feature.sh"):
                return "(c) El arnés y los aprobados del home los cambia el coordinador."
        if any(path.is_relative_to(base / repo) for repo in carpetas_configuradas(root, "CODE_DIRS")):
            return AVISO_HOME
    return ""


def segmentos(command):
    lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|<>()\n")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    # El salto de línea es un separador de órdenes, excepto dentro de comillas.
    palabras = []
    for palabra in lexer:
        if re.fullmatch(r"[;&|()\n]+", palabra):
            if palabras:
                yield palabras
                palabras = []
        else:
            palabras.append(palabra)
    if palabras:
        yield palabras


def git_orden(args, cwd):
    i = 1
    while i < len(args):
        arg = args[i]
        if arg == "-C" and i + 1 < len(args):
            cwd = (cwd / args[i + 1]).resolve()
            i += 2
        elif arg in ("-c", "--git-dir", "--work-tree", "--config-env"):
            i += 2
        elif arg.startswith("-"):
            i += 1
        else:
            return arg, cwd, args[i + 1:]
    return "", cwd, []


def shell(root, cwd, command):
    for args in segmentos(command):
        for i, arg in enumerate(args[:-1]):
            if arg in (">", ">>", ">|", "&>", "<"):
                motivo = comprobar_ruta(root, ruta_archivo(args[i + 1], cwd), arg != "<")
                if motivo:
                    return "deny", motivo
        while args and (args[0] in ("command", "exec", "env") or re.match(r"^\w+=", args[0])):
            args.pop(0)
        if not args:
            continue
        nombre = Path(args[0]).name
        if nombre in ("bash", "sh") and len(args) >= 3 and args[1].startswith("-") and "c" in args[1]:
            accion, motivo = shell(root, cwd, args[2])
            if accion:
                return accion, motivo
        if nombre == "cd" and len(args) >= 2:
            cwd = ruta_archivo(args[-1], cwd)
        copia = (root / ".git").is_file()
        if copia and any(Path(a).name == "integrar-repo.py" for a in args[:2]):
            return "deny", "(b) El adaptador de integración solo se invoca desde una sesión del home."
        if nombre == "git":
            op, repo, parametros = git_orden(args, cwd)
            if copia and op == "update-ref" and "refs/heads/main" in parametros:
                return "deny", "(b) La copia no actualiza main."
            if copia and op in ("commit", "merge", "rebase", "reset", "update-ref", "switch", "checkout"):
                if not repo.is_relative_to(root) and repo.is_relative_to(home(root)):
                    return "deny", "(c) Los cambios de Git del home los realiza su coordinador."
            if op == "push":
                return ("deny", AVISO_PUSH) if copia else ("ask", "(b) El push requiere el aprobado del humano.")
            if op == "merge" and not copia:
                return "ask", "(b) La integración en main requiere el aprobado del humano."
            if op == "commit" and copia:
                destino = Path(git(repo, "rev-parse", "--show-toplevel"))
                if destino == root or any(destino == root / d for d in carpetas_configuradas(root, "CODE_DIRS")):
                    staged = git(destino, "diff", "--cached", "--name-only", "-z")
                    for archivo in filter(None, staged.split("\0")):
                        motivo = comprobar_ruta(root, destino / archivo, True)
                        if motivo:
                            return "deny", motivo
        candidatos = [a for a in args[1:] if a and not a.startswith("-") and a not in (">", ">>", "<")]
        for i, valor in enumerate(candidatos):
            modifica = (nombre in ("rm", "mv", "touch", "tee", "mkdir", "rmdir", "truncate") or
                        (nombre in ("cp", "install") and i == len(candidatos) - 1) or
                        (nombre == "sed" and any(a.startswith("-i") for a in args[1:]) and i > 0))
            # En git el mensaje de commit y en echo/printf el texto no son rutas.
            if nombre in ("git", "echo", "printf", "cd", "bash", "sh") or "\n" in valor or len(valor) > 4096:
                continue
            motivo = comprobar_ruta(root, ruta_archivo(valor, cwd), modifica)
            if motivo:
                return "deny", motivo
    return "", ""
