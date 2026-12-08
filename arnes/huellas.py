"""Inventario de archivos de Git y lectura sin seguir enlaces desde el host."""
from contextlib import contextmanager
import hashlib
import os
import sys
from pathlib import Path
import stat
import subprocess

sys.path.insert(0, str(Path(__file__).resolve().parent / "hooks"))
from privados import despliegue_privado

CONTROLES = ("init.sh", "lint.sh", "arnes/huellas.py", "arnes/hooks/privados.py", "arnes/verificar.py")


def git(root, *args):
    return subprocess.check_output(["/usr/bin/git", "--no-optional-locks", "-c", "core.fsmonitor=false",
                                    "-C", root, *args], env={"PATH": "/usr/bin:/bin", "HOME": "/nonexistent",
                                    "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"})


def privado(path):
    name = path.name.lower()
    return (despliegue_privado(path) or name in {".npmrc", ".netrc", ".git-credentials", "settings.local.json", ".claude.json", ".gitconfig", ".gitcookies", ".pypirc", "nuget.config"} or
            name == ".env" or (name.startswith(".env.") and name != ".env.example") or
            (name.startswith("appsettings") and name.endswith(".json") and name != "appsettings.example.json") or
            name.endswith((".p12", ".pfx", ".pem", ".key")) or
            any(part.lower() in {".git", ".railway", ".ssh", ".aws", ".gnupg", ".kube", ".docker", ".playwright-cli"} for part in path.parts))


@contextmanager
def directorio(path, crear=False):
    """Camina por descriptores de directorios, anclados a /."""
    if not path.is_absolute() or ".." in path.parts:
        raise ValueError("Ruta de directorio inválida.")
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY
    fd = os.open("/", flags)
    try:
        for parte in path.parts[1:]:
            try:
                nxt = os.open(parte, flags, dir_fd=fd)
            except FileNotFoundError:
                if not crear:
                    raise
                os.mkdir(parte, mode=0o700, dir_fd=fd)
                nxt = os.open(parte, flags, dir_fd=fd)
            os.close(fd)
            fd = nxt
        yield fd
    finally:
        os.close(fd)


def listar(root, *rutas):
    return {Path(os.fsdecode(p)) for p in git(root, "ls-files", "-zco", "--exclude-standard", "--", *rutas).split(b"\0") if p}


def entrada(root, rel, target=None):
    if rel.is_absolute() or ".." in rel.parts or privado(rel):
        return None
    try:
        with directorio((root / rel).parent) as padre:
            info = os.stat(rel.name, dir_fd=padre, follow_symlinks=False)
            if target:
                target.parent.mkdir(parents=True, exist_ok=True)
            if stat.S_ISLNK(info.st_mode):
                link = os.readlink(rel.name, dir_fd=padre)
                if target:
                    target.symlink_to(link)
                return b"L" + os.fsencode(link)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise ValueError(f"Entrada especial o enlace duro: {rel}")
            fd = os.open(rel.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=padre)
            with os.fdopen(fd, "rb") as fh:
                antes = os.fstat(fd)
                if (info.st_dev, info.st_ino) != (antes.st_dev, antes.st_ino) or antes.st_nlink != 1:
                    raise ValueError(f"El archivo cambió al abrirlo: {rel}")
                digest = hashlib.sha256()
                out = target.open("xb") if target else None
                try:
                    for bloque in iter(lambda: fh.read(262144), b""):
                        digest.update(bloque)
                        if out:
                            out.write(bloque)
                finally:
                    if out:
                        out.close()
                despues = os.fstat(fd)
                if (antes.st_ctime_ns, antes.st_size) != (despues.st_ctime_ns, despues.st_size):
                    raise ValueError(f"El archivo cambió durante la lectura: {rel}")
                if target:
                    target.chmod(antes.st_mode & 0o755)
                return (b"X" if antes.st_mode & 0o111 else b"F") + digest.digest()
    except FileNotFoundError:
        return None


def firma(root, parte, extras=()):
    if (root / parte).resolve() != root / parte or not (root / parte).is_dir():
        raise ValueError(f"Carpeta de código no válida: {parte}")
    if os.path.lexists(root / parte / ".git"):
        rutas = {Path(parte) / p for p in listar(root / parte)}
    else:
        rutas = listar(root, parte)
    rutas.update(Path(p) for p in (*CONTROLES, *extras))
    h = hashlib.sha256()
    for rel in sorted(rutas, key=os.fsencode):
        dato = entrada(root, rel)
        if dato is not None:
            for campo in (os.fsencode(rel), dato):
                h.update(len(campo).to_bytes(8, "big"))
                h.update(campo)
    return h.hexdigest()


def leer_sello(root):
    try:
        return leer_regular(root / ".claude/state/verified.json", 65536)
    except FileNotFoundError:
        return None


def leer_regular(path, limite):
    with directorio(path.parent) as d:
        fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=d)
        with os.fdopen(fd, "rb") as fp:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > limite:
                raise ValueError(f"Archivo no válido: {path.name}")
            value = fp.read(limite + 1)
            if len(value) > limite:
                raise ValueError(f"Archivo demasiado grande: {path.name}")
            return value
