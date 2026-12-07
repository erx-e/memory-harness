"""Inventario de código configurado por el proyecto, común al perfil y a la integración."""
from pathlib import Path
import re
import shlex
import subprocess


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()


def code_dirs(home):
    line = re.search(r"^CODE_DIRS=\(([^\n]*)\)\s*(?:#.*)?$", (home / "init.sh").read_text(), re.M)
    if not line:
        raise ValueError("Falta CODE_DIRS=(...) en una línea de init.sh.")
    result = []
    for name in shlex.split(line[1], comments=True):
        path = Path(name)
        if path.is_absolute() or path == Path(".") or ".." in path.parts or (home / path).resolve() != home / path:
            raise ValueError(f"Carpeta de código fuera del home: {name}")
        if not (home / path).is_dir():
            raise ValueError(f"Falta la carpeta de código {name}.")
        result.append(path)
    return result
