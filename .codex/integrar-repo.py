#!/usr/bin/env python3
"""Integra la entrega identificada por el humano desde la raíz del home."""
import os
import re
import sys
from pathlib import Path

from project import code_dirs, git


def main():
    home = Path(__file__).resolve().parents[1]
    if Path.cwd() != home or not (home / ".git").is_dir():
        sys.exit("Integra desde la raíz del home.")
    if len(sys.argv) != 4:
        sys.exit("Uso: .codex/integrar-repo.py <merge|push> <repo|.> <id>")
    action, repo, fid = sys.argv[1:]
    if repo != "." and repo not in {str(d) for d in code_dirs(home) if (home / d / ".git").is_dir()}:
        sys.exit("El repositorio debe ser el home o un Git de CODE_DIRS.")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", fid) or git(home / repo, "branch", "--show-current") != "main":
        sys.exit("La integración requiere main y el identificador de la entrega.")
    cmd = ["git", "-C", str(home / repo)]
    if action == "merge":
        cmd += ["merge", "--ff-only", f"refs/heads/feat/{fid}"]
    elif action == "push":
        if git(home / repo, "rev-parse", "HEAD") != git(home / repo, "rev-parse", "--verify", f"refs/heads/feat/{fid}"):
            sys.exit("main debe apuntar exactamente al commit aprobado.")
        cmd += ["push", "origin", "refs/heads/main:refs/heads/main"]
    else:
        sys.exit("La operación debe ser merge o push.")
    os.execvp(cmd[0], cmd)


if __name__ == "__main__":
    main()
