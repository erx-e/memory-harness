#!/usr/bin/env python3
"""Verifica una instantánea sin montar el home, las credenciales ni el socket de Docker."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import tempfile

ARNES = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ARNES / ".codex"))
from project import code_dirs


sys.path.insert(0, str(ARNES / "arnes"))
from huellas import directorio, entrada, firma, git, leer_regular, leer_sello, listar, privado


def instantanea(root, dest, rutas=()):
    dest.mkdir(parents=True, exist_ok=True)
    for rel in listar(root, *rutas):
        target = dest / rel
        if target.parent.resolve() != target.parent:
            raise ValueError(f"Directorio enlazado en la instantánea: {rel}")
        entrada(root, rel, target)


def firmas(root, dirs):
    return {repo: firma(root, repo) for repo in dirs}


def escribir(path, raw):
    with directorio(path.parent, crear=True) as d:
        name = ".arnes-" + secrets.token_hex(12)
        fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=d)
        try:
            with os.fdopen(fd, "wb") as fp:
                fp.write(raw)
            os.replace(name, path.name, src_dir_fd=d, dst_dir_fd=d)
        finally:
            try:
                os.unlink(name, dir_fd=d)
            except FileNotFoundError:
                pass


def cambios_cierre(root, dirs):
    rutas = []
    for repo in (".", *dirs):
        base = root / repo
        if repo != "." and not (base / ".git").exists():
            continue
        revision = git(base, "merge-base", "main", "HEAD").decode().strip()
        nombres = git(base, "diff", "--no-ext-diff", "--no-textconv", "--no-renames", "--name-only", "-z", revision, "--")
        nuevos = git(base, "ls-files", "-zo", "--exclude-standard")
        for item in sorted(set((nombres + nuevos).split(b"\0")) - {b""}):
            path = Path(os.fsdecode(item))
            if path.is_absolute() or ".." in path.parts or privado(path):
                raise ValueError("Ruta privada o inválida en los cambios de la feature.")
            rutas.append(str(Path(repo) / path))
    return {"rutas": rutas}


def verificar(root, todo=False, estado=False, cerrar=None):
    dirs = [str(path) for path in code_dirs(ARNES)]
    if git(root, "rev-parse", "--show-toplevel").decode().strip() != str(root):
        raise ValueError("Indica la raíz del home o de una copia.")
    with tempfile.TemporaryDirectory(prefix="arnes-verificacion-") as tmp:
        base = Path(tmp)
        work = base / "src"
        control = base / "control"
        control.mkdir()
        if git(root, "rev-parse", "--path-format=absolute", "--git-common-dir") != git(ARNES, "rev-parse", "--path-format=absolute", "--git-common-dir"):
            raise ValueError("La copia no pertenece a este home.")
        for d in dirs:
            src = root / d
            if src.resolve() != src or not src.is_dir():
                raise ValueError(f"Directorio de código no válido: {d}")
            if (src / ".git").exists() and git(src, "rev-parse", "--show-toplevel").decode().strip() != str(src):
                raise ValueError(f"Raíz Git no válida: {d}")
        actual = firmas(root, dirs)
        archivo = root / ".claude/state/verified.json"
        key = hashlib.sha256(os.fsencode(root)).hexdigest()
        recibo = Path.home() / ".cache" / "arnes-verificaciones" / (key + ".json")
        previo = leer_sello(root)
        try:
            autenticado = leer_regular(recibo, 65536)
        except FileNotFoundError:
            autenticado = None
        vigente = previo is not None and previo == autenticado
        if estado or cerrar:
            if not vigente or not actual:
                raise ValueError("Falta una verificación completa publicada para esta copia.")
            comprobar_sello(previo, actual)
            if estado:
                print("Verificación completa: en verde para el código actual de la copia.")
                return
        if cerrar and not re.fullmatch(r"(?:F-)?[0-9]+", cerrar, re.I):
            raise ValueError("El cierre requiere un id numérico de feature.")
        instantanea(root, work)
        for d in dirs:
            src, dest = root / d, work / d
            if dest.resolve() != dest:
                raise ValueError(f"Destino de código enlazado: {d}")
            if (src / ".git").exists():
                instantanea(src, dest)
        if vigente and not todo:
            escribir(work / ".claude/state/verified.json", previo)
        if cerrar:
            cierre_antes = {p: leer_regular(root / p, 4_000_000) for p in ("feature_list.json", "progress/current.md")}
            (control / "cambios.json").write_text(json.dumps(cambios_cierre(root, dirs)))
        (control / "verificador").touch()
        # No se monta la carpeta personal ni /etc completo. tmpfs, IPC, PID y red propios.
        cmd = ["bwrap", "--die-with-parent", "--new-session", "--unshare-all", "--clearenv",
               "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin", "--symlink", "usr/lib", "/lib",
               "--symlink", "usr/lib64", "/lib64", "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp",
               "--dir", "/home/verificador", "--dir", "/run", "--ro-bind", str(control), "/run/arnes",
               "--bind", str(work), "/workspace", "--chdir", "/workspace"]
        # getpwuid, herramientas de .NET y PostgreSQL necesitan una identidad local sin credenciales.
        (control / "passwd").write_text(f"verificador:x:{os.getuid()}:{os.getgid()}::/home/verificador:/bin/sh\n")
        (control / "group").write_text(f"verificador:x:{os.getgid()}:\n")
        # El verificador que el coordinador eligió gobierna la prueba. Ni el checkout
        # ni sus subprocesos pueden sustituir estos programas durante la ejecución.
        programas = ("init.sh", "lint.sh", "arnes", "tests")
        codigo_control = control / "programas"
        instantanea(ARNES, codigo_control, programas)
        for nombre in programas:
            cmd += ["--ro-bind", str(codigo_control / nombre), "/workspace/" + nombre]
        cmd += ["--ro-bind", str(control / "passwd"), "/etc/passwd",
                "--ro-bind", str(control / "group"), "/etc/group"]
        awk = Path("/usr/bin/awk")
        if awk.is_symlink() and Path(os.readlink(awk)).parent == Path("/etc/alternatives"):
            cmd += ["--ro-bind", str(awk.resolve(strict=True)), os.readlink(awk)]
        env = {"HOME": "/home/verificador", "PATH": "/usr/bin:/bin", "LANG": "C.UTF-8",
               "USER": "verificador", "DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_NOLOGO": "1",
               "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "Verificador", "GIT_COMMITTER_NAME": "Verificador",
               "GIT_AUTHOR_EMAIL": "prueba@example.invalid", "GIT_COMMITTER_EMAIL": "prueba@example.invalid"}
        node = shutil.which("node")
        if node:
            binario = Path(node).resolve()
            if not binario.is_relative_to("/usr"):
                npm_cli = binario.parent.parent / "lib/node_modules/npm"
                cmd += ["--ro-bind", str(binario), "/opt/node/bin/node", "--ro-bind", str(npm_cli), "/opt/npm",
                        "--symlink", "/opt/npm/bin/npm-cli.js", "/opt/node/bin/npm",
                        "--symlink", "/opt/npm/bin/npx-cli.js", "/opt/node/bin/npx"]
                for privado_npm in ("npmrc", ".npmrc"):
                    if (npm_cli / privado_npm).is_file():
                        cmd += ["--ro-bind", "/dev/null", "/opt/npm/" + privado_npm]
                env["PATH"] = "/opt/node/bin:" + env["PATH"]
        if cerrar:
            env["ARNES_CERRAR"] = cerrar
        for key, value in env.items():
            cmd += ["--setenv", key, value]
        # Git de prueba comparte solo los archivos visibles, sin historial, remotos ni hooks del host.
        repos = ["."] + [d for d in dirs if (root / d / ".git").exists()]
        for index, repo in enumerate(repos):
            # Reproduce también los archivos versionados que hoy ignora .gitignore.
            tracked = git(root / repo, "ls-files", "-z")
            (control / f"indice-{index}").write_bytes(b"".join(item + b"\0" for item in tracked.split(b"\0")
                if item and not privado(Path(os.fsdecode(item))) and os.path.lexists(work / repo / os.fsdecode(item))))
        run = ('set -eu\ni=0; for r in "$@"; do git -C "$r" init -qb main; '
               'git -C "$r" --literal-pathspecs add --force --pathspec-file-nul --pathspec-from-file="/run/arnes/indice-$i"; i=$((i+1)); '
               'git -C "$r" -c core.hooksPath=/dev/null commit -qm base --allow-empty; done\n'
               'exec bash ./init.sh' + (' --close "$ARNES_CERRAR"' if cerrar else ' --todo' if todo else ''))
        subprocess.run([*cmd, "--", "bash", "-c", run, "verificar", *repos], check=True)
        if firmas(root, dirs) != actual:
            raise ValueError("El código cambió durante la comprobación. Vuelve a verificarlo.")
        if cerrar:
            if any(leer_regular(root / p, 4_000_000) != anterior for p, anterior in cierre_antes.items()):
                raise ValueError("El plan cambió durante el cierre.")
            salidas = {p: leer_regular(work / p, 4_000_000) for p in cierre_antes}
            for p, valor in salidas.items():
                escribir(root / p, valor)
        elif dirs:
            raw = leer_sello(work)
            comprobar_sello(raw, actual)
            escribir(recibo, raw)
            escribir(archivo, raw)


def comprobar_sello(raw, actual):
    if not raw:
        raise ValueError("Falta la huella del código verificado.")
    partes = json.loads(raw).get("partes")
    if (not isinstance(partes, dict) or set(partes) != set(actual) or
            any(not isinstance(v, dict) or v.get("code") != actual[k] for k, v in partes.items())):
        raise ValueError("La huella del entorno de prueba difiere de los archivos del checkout.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raiz", type=Path, nargs="?", default=Path.cwd())
    modo = parser.add_mutually_exclusive_group()
    modo.add_argument("--todo", action="store_true")
    modo.add_argument("--estado", action="store_true")
    modo.add_argument("--close", metavar="ID")
    args = parser.parse_args()
    try:
        verificar(args.raiz.resolve(), args.todo, args.estado, args.close)
    except subprocess.CalledProcessError as exc:
        sys.exit(f"Falló la verificación aislada (salida {exc.returncode}).")
    except (OSError, ValueError) as exc:
        sys.exit(f"Falló la verificación aislada: {exc}")
