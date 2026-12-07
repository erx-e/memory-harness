#!/usr/bin/env python3
"""Comprueba el sandbox de la CLI instalada con tres repos y datos ficticios."""
import importlib.util
import sys
import shutil
import socket
import subprocess
import tempfile
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE / ".codex"))
spec = importlib.util.spec_from_file_location("launch", SOURCE / ".codex/launch.py")
launch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launch)


def run(root, *args):
    subprocess.run(args, cwd=root, check=True, stdout=subprocess.DEVNULL)


def sandbox(root, temp, *command):
    rules = launch.toml(launch.policy(root, temp, original))
    run(root, "codex", "sandbox", "-P", "arnes-test", "-c", "permissions.arnes-test=" + rules,
        "--", *command)


with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    original, copy, scratch = (base / name for name in ("home", "home_worktrees/prueba", "scratch"))
    scratch.mkdir()
    for name in (".", "servicio", "cliente"):
        repo = original / name
        repo.mkdir(parents=True, exist_ok=True)
        run(repo, "git", "init", "-q", "-b", "main")
        run(repo, "git", "-c", "user.name=Prueba", "-c", "user.email=a@example.invalid", "commit",
            "--allow-empty", "-qm", "base")
        run(repo, "git", "branch", "feat/otra")
        run(repo, "git", "worktree", "add", "-qb", "feat/prueba", str(copy / name))
    (original / "init.sh").write_text("CODE_DIRS=(servicio cliente packages/core)\n")
    for root in (original, copy):
        (root / "packages/core").mkdir(parents=True)
        (root / "arnes/agentes").mkdir(parents=True)
    for checkout, identifier in ((original, "prueba"), (copy, "otra")):
        result = subprocess.run([sys.executable, str(SOURCE / ".codex/launch.py"),
                                 "--herdr-copy", identifier, "tarea"], cwd=checkout, capture_output=True, text=True)
        assert result.returncode != 0 and "requiere una copia" in result.stderr, result.stderr
    launch.confirm_profile(["--dangerously-bypass-approvals-and-sandbox"], copy, herdr_copy=True)
    (copy / "progress").mkdir(parents=True)
    (copy / "progress/current.md").write_text("relevo")
    (copy / "progress/.env").write_text("SOLO_PRUEBA")
    for root in (original, copy):
        (root / ".claude/state").mkdir(parents=True)
        (root / ".codex").mkdir()
        (root / ".agents").mkdir()
        (root / "servicio/.env").write_text("SOLO_PRUEBA\n")
        (root / "cliente/firma.pem").write_text("SOLO_PRUEBA\n")
        (root / "herdr-feature.sh").write_text("#!/bin/sh\n")
        sandbox(root, scratch, "bash", "-ec", """
            for file in servicio/.env cliente/firma.pem; do
                if cat "$file" >/dev/null 2>&1; then exit 1; fi
            done
            if (echo verde >.claude/state/verified.json) 2>/dev/null; then exit 1; fi
            if (echo prueba >arnes/agentes/nuevo) 2>/dev/null; then exit 1; fi
            echo informe >entrega
        """)
    sandbox(original, scratch, "bash", "-ec",
            'for file in servicio/producto packages/core/archivo herdr-feature.sh arnes/agentes/nuevo; do if (echo prueba >"$file") 2>/dev/null; then exit 1; fi; done')
    sandbox(original, scratch, "bash", "-ec", """
        test "$(cat "$1/progress/current.md")" = relevo
        if cat "$1/progress/.env" >/dev/null 2>&1; then exit 1; fi
        if cat "$1/servicio/.env" >/dev/null 2>&1; then exit 1; fi
    """, "sh", str(copy))
    sandbox(copy, scratch, "bash", "-ec", """
        echo codigo >packages/core/archivo
        test -f packages/core/archivo
        echo producto >servicio/producto
        git -C servicio add producto
        git -C servicio -c user.name=Prueba -c user.email=a@example.invalid commit -qm producto
        for ref in main feat/otra; do
            if git -C servicio update-ref "refs/heads/$ref" HEAD 2>/dev/null; then exit 1; fi
        done
    """)
    # La red del proceso está aislada y los remotos locales fuera de la copia quedan ocultos.
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        server.listen()
        sandbox(copy, scratch, "python3", "-c", """
import socket, sys
try:
    socket.create_connection(("127.0.0.1", int(sys.argv[1])), timeout=2)
except OSError:
    sys.exit(0)
sys.exit("El sandbox permite conectar con el servicio del host.")
""", str(server.getsockname()[1]))
    for root in (original, copy):
        for filename in ("integrar-repo.py", "project.py"):
            shutil.copy2(SOURCE / ".codex" / filename, root / ".codex")
    if subprocess.run([".codex/integrar-repo.py", "merge", "servicio", "prueba"],
                      cwd=copy, capture_output=True).returncode == 0:
        raise SystemExit("La copia aceptó la integración.")
    run(original, ".codex/integrar-repo.py", "merge", "servicio", "prueba")
    assert launch.git(original / "servicio", "rev-parse", "main") == launch.git(copy / "servicio", "rev-parse", "HEAD")
    run(original / "servicio", "git", "-c", "user.name=Prueba", "-c", "user.email=a@example.invalid",
        "commit", "--allow-empty", "-qm", "posterior")
    refused = subprocess.run([".codex/integrar-repo.py", "push", "servicio", "prueba"],
                             cwd=original, capture_output=True, text=True)
    assert refused.returncode == 1 and "exactamente" in refused.stderr
    for value in ("CODE_DIRS=(packages/core)", "CODE_DIRS=()"):
        (original / "init.sh").write_text(value + "\n")
        # Ambas configuraciones funcionan también en una copia del repositorio único.
        sandbox(copy, scratch, "git", "status", "--short")
print("OK: secretos, huella, home, relevo, commit de copia, ramas, red e integración.")
