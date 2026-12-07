#!/usr/bin/env python3
"""Compatibilidad con sesiones de Claude que cargaron el registro anterior."""
import os
from pathlib import Path
import subprocess
import sys

raiz = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path(__file__).resolve().parents[2])
git_dir = subprocess.check_output(
    ["git", "-C", raiz, "rev-parse", "--path-format=absolute", "--git-common-dir"], text=True
).strip()
ejecutor = Path(git_dir).parent / "arnes/hooks/ejecutar.py"
os.execv(sys.executable, [sys.executable, "-IB", str(ejecutor), "claude", str(raiz)])
