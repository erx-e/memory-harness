#!/usr/bin/env python3
"""Arranca el cliente de Claude con una única herramienta local y aislada."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import aislar

GUIA = """Eres el leader de una copia del arnés. Tu herramienta mcp__copia__shell
trabaja en /workspace, la copia de la tarea. Lee AGENTS.md, .claude/agents/leader.md,
.claude/skills/construir/SKILL.md y los AGENTS.md de las áreas que toques. Abre por
ruta los demás roles y skills que necesites. Usa esa herramienta para editar, compilar
y probar. El coordinador revisa el diff, la verificación completa y los commits en Git."""


def git(root, *args):
    return subprocess.check_output(["/usr/bin/git", "-C", root, *args], text=True,
                                   env={"PATH": "/usr/bin:/bin", "GIT_CONFIG_NOSYSTEM": "1"}).strip()


def comprobar(claude):
    cmd = [claude, "--help"]
    # Consultar flags sin cargar personalizaciones ni abrir el checkout del usuario.
    with tempfile.TemporaryDirectory() as tmp:
        helptext = subprocess.check_output(cmd, cwd=tmp, env={"HOME": tmp, "PATH": "/usr/bin:/bin"},
                                           text=True, timeout=15)
        for flag in ("--restricted", "--strict-mcp-config", "--disable-slash-commands", "--permission-mode"):
            if flag not in helptext:
                raise ValueError(f"La CLI instalada requiere {flag}.")
        rc = aislar.ejecutar(Path(tmp), (), ["/bin/true"], subprocess.DEVNULL, tiempo=15)
        if rc:
            raise ValueError("WSL/Linux no pudo aplicar namespaces y seccomp.")


def cliente(claude, root, ident, tarea):
    with tempfile.TemporaryDirectory(prefix="claude-copia-") as tmp:
        private = Path(tmp)
        cwd, usuario = private / "interfaz", private / "usuario"
        config = usuario / ".claude"
        cwd.mkdir()
        config.mkdir(parents=True)
        # El binario oficial gestiona su autenticación Linux. Únicamente este
        # enlace, fuera de la copia y del namespace de comandos, llega a su HOME.
        config_real = Path(os.environ.get("CLAUDE_CONFIG_DIR", str(Path.home() / ".claude")))
        (config / ".credentials.json").symlink_to(config_real / ".credentials.json")
        (usuario / ".claude.json").write_text(json.dumps({"hasCompletedOnboarding": True,
                    "projects": {str(cwd): {"hasTrustDialogAccepted": True}}}))
        env = {"HOME": str(usuario), "CLAUDE_CONFIG_DIR": str(config), "PATH": "/usr/bin:/bin",
               "TERM": os.environ.get("TERM", "xterm-256color"), "LANG": "C.UTF-8",
               "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1", "CLAUDE_CODE_AUTO_CONNECT_IDE": "0",
               "CLAUDE_CODE_DISABLE_OFFICIAL_MARKETPLACE_AUTOINSTALL": "1", "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1",
               "DISABLE_AUTOUPDATER": "1"}
        for key in ("CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY"):
            if os.environ.get(key):
                env[key] = os.environ[key]
        # El servidor usa el ejecutable y código del home. El entorno de las
        # órdenes se construye de cero en aislar.py.
        server = {"command": "/usr/bin/python3", "args": ["-IB", str(HERE / "herramienta.py"), str(root)]}
        server["env"] = {key: str(Path(value).resolve()) for key, tool in
                         (("ARNES_NODE_BIN", "node"), ("ARNES_RG_BIN", "rg"))
                         if (value := shutil.which(tool))}
        config_mcp = {"mcpServers": {"copia": server}}
        flags = ["--restricted", "--tools", "", "--strict-mcp-config", "--mcp-config", json.dumps(config_mcp),
                 "--setting-sources", "", "--disable-slash-commands", "--no-chrome",
                 "--settings", '{"disableAllHooks":true}', "--permission-mode", "dontAsk",
                 "--allowedTools", "mcp__copia__shell", "--append-system-prompt", GUIA,
                 "-n", "copia-" + ident, "--", tarea]
        return subprocess.call([claude, *flags], cwd=cwd, env=env)


def main():
    claude = shutil.which("claude")
    if not claude:
        raise ValueError("Falta el ejecutable de Claude.")
    comprobar(claude)
    if sys.argv[1:] == ["--check"]:
        return 0
    modo, ident, tarea = sys.argv[1:]
    root = Path.cwd()
    home = HERE.parents[1]
    if (modo != "--run" or not re.fullmatch(r"[a-zA-Z0-9_-]+", ident) or not (root / ".git").is_file()
            or git(root, "branch", "--show-current") != "feat/" + ident
            or git(root, "rev-parse", "--path-format=absolute", "--git-common-dir") != str(home / ".git")):
        raise ValueError("Se requiere una copia del home en la rama de la tarea.")
    return cliente(claude, root, ident, tarea)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        sys.exit(f"Claude no inició la copia aislada: {exc}")
