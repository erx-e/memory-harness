#!/usr/bin/env python3
"""Verifica el catálogo real de la CLI con configuración y hooks desechables."""
import json
import os
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path

FUENTE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FUENTE / ".codex"))
from hook_trust import catalogo, hook_args


def probar(base):
    principal, copia = base / "principal", base / "copia"
    for carpeta in (principal / "arnes/hooks", principal / ".codex", principal / ".claude"):
        carpeta.mkdir(parents=True)
    aprobados = runpy.run_path(str(FUENTE / "arnes/hooks/registro.py"))["hooks"]("codex")
    aprobados["PostToolUse"] = [
        {"matcher": "Bash", "hooks": [{"type": "command", "command": "echo uno"},
                                     {"type": "command", "command": "echo dos"}]},
        {"matcher": "Edit", "hooks": [{"type": "command", "command": "echo tres"}]},
    ]
    (principal / "arnes/hooks/registro.py").write_text("def hooks(cliente):\n    return " + repr(aprobados))
    ejecutor = principal / "arnes/hooks/nuevo" / "accion.py"
    ejecutor.parent.mkdir()
    ejecutor.touch()
    for archivo in ("init.sh", "lint.sh"):
        (principal / archivo).touch()
    personal = {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "echo personal"}]}]}}
    (base / "usuario/hooks.json").write_text(json.dumps(personal))
    fichero = principal / ".codex/hooks.json"
    documento = {"hooks": aprobados.copy()}
    documento["hooks"].update(personal["hooks"])
    fichero.write_text(json.dumps(documento))
    git = ["git", "-C", principal]
    subprocess.run([*git, "init", "-q", "-b", "main"], check=True)
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "-c", "user.name=Prueba", "-c", "user.email=prueba@example.invalid",
                    "commit", "-qm", "Arnés de prueba"], check=True)
    subprocess.run([*git, "worktree", "add", "-qb", "feat/prueba", copia], check=True)
    for raiz in (principal, copia):
        cli = []
        opciones = hook_args(raiz, cli, aislar=raiz == copia)
        hooks = catalogo(raiz, cli + opciones)
        del_registro = [h for h in hooks if h["source"] == "project" and h["eventName"] == "postToolUse"]
        assert len(del_registro) == 3
        for hook in hooks:
            if hook["source"] in {"project", "user"}:
                esperado = "trusted" if hook["eventName"] in {"sessionStart", "preToolUse", "postToolUse"} else "untrusted"
                assert hook["enabled"] == (esperado == "trusted" or raiz == principal)
                assert hook["trustStatus"] == esperado, (hook["eventName"], hook["source"], esperado)
    # Un hook personal ya aprobado debe desaparecer de la ejecución de copias.
    ajeno = next(h for h in catalogo(copia, []) if h["source"] == "user")
    previas = ["-c", "hooks.state={" + json.dumps(ajeno["key"]) + "={trusted_hash=" + json.dumps(ajeno["currentHash"]) + "}}"]
    assert next(h for h in catalogo(copia, previas) if h["key"] == ajeno["key"])["trustStatus"] == "trusted"
    finales = catalogo(copia, previas + hook_args(copia, previas, aislar=True))
    assert not next(h for h in finales if h["key"] == ajeno["key"])["enabled"]
    for archivo in (principal / "arnes/hooks/local.py", ejecutor):
        archivo.write_text("# cambio local")
        try:
            hook_args(copia, [])
        except ValueError as e:
            assert "coincidir con su commit" in str(e)
        else:
            raise AssertionError(f"Se aceptó una fuente local del home: {archivo}")
        archivo.unlink()
    assert not (base / "usuario/config.toml").exists()
    print("OK · confianza de los hooks del home y la copia; hooks ajenos desactivados en copias, incluso con confianza previa.")


if __name__ == "__main__":
    if len(sys.argv) == 2:
        probar(Path(sys.argv[1]))
    else:
        with tempfile.TemporaryDirectory(prefix="cleria-hook-") as temporal:
            base = Path(temporal)
            usuario = base / "usuario"
            usuario.mkdir()
            ubicacion = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
            subprocess.run(["bwrap", "--die-with-parent", "--ro-bind", "/", "/", "--dev", "/dev", "--unshare-net",
                            "--bind", base, base, "--bind", usuario, ubicacion,
                            "--", sys.executable, "-B", __file__, base], check=True)
