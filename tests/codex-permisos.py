#!/usr/bin/env python3
"""Canarios de lectura, escritura y red contra codex sandbox con tres repos desechables."""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE / ".codex"))
import launch
from reglas_copia import sin_aprobaciones

def run(root, *cmd):
    subprocess.run(cmd, cwd=root, check=True, stdout=subprocess.DEVNULL)

def sandbox(root, profile, *cmd):
    run(root, "codex", "sandbox", "-P", "prueba", "-c", "permissions.prueba=" + launch.toml(profile), "--", *cmd)

def commit(repo):
    run(repo, "git", "add", ".")
    run(repo, "git", "-c", "user.name=Prueba", "-c", "user.email=a@example.invalid", "commit", "--allow-empty", "-qm", "base")

def probar_arranque(base, original, nombres, copias):
    # Una cuenta desechable sin red. El TUI real llega a su comprobación de
    # terminal después de cargar reglas, hooks, política y catálogo MCP.
    for nombre in (".codex", "arnes/hooks"):
        shutil.copytree(SOURCE / nombre, original / nombre, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy2(SOURCE / "arnes/comprobar-copia.py", original / "arnes/comprobar-copia.py")
    (original / "lint.sh").touch()
    run(original, "git", "add", ".codex", "arnes", "lint.sh", "init.sh")
    run(original, "git", "-c", "user.name=Prueba", "-c", "user.email=a@example.invalid", "commit", "-qm", "lanzador")
    copia = copias / "inicio"
    for nombre in nombres:
        run(original / nombre, "git", "worktree", "add", "-qb", "feat/inicio", str(copia / nombre))
    if (original / "packages/core").is_dir():
        (copia / "packages/core").mkdir(parents=True)
    cuenta = base / "codex-usuario"
    reglas = cuenta / "rules/default.rules"
    reglas.parent.mkdir(parents=True)
    reglas.write_text('prefix_rule(pattern=["pwd"], decision="allow")\n')
    original_regla = reglas.read_bytes()
    marca = base / "mcp-ejecutado"
    (cuenta / "config.toml").write_text('[mcp_servers.canario]\ncommand = "/usr/bin/touch"\nargs = [' + json.dumps(str(marca)) + ']\n')
    cli = ["python3", "-IB", str(original / ".codex/launch.py"), "--herdr-copy", "inicio", "prueba sin conexión"]
    env = {k: os.environ[k] for k in ("PATH", "HOME", "USER", "LANG", "TERM") if k in os.environ}
    ubicacion = os.environ.get("CODEX_HOME", str(Path.home() / ".codex"))
    env["CODEX_HOME"] = ubicacion
    inicio = subprocess.run(["bwrap", "--die-with-parent", "--bind", "/", "/", "--dev-bind", "/dev", "/dev",
                             "--unshare-net", "--bind", cuenta, ubicacion, "--", *cli],
                            cwd=copia, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=35)
    assert inicio.returncode != 0 and ("not a terminal" in inicio.stderr or "not a TTY" in inicio.stderr), inicio.stderr[-550:]
    assert reglas.read_bytes() == original_regla and not marca.exists()
    with (copia / ".codex/config.toml").open("a") as archivo:
        archivo.write("\n# Configuración de copia modificada para el señuelo.\n")
    try:
        launch.comprobar_config_copia(copia)
    except ValueError:
        pass
    else:
        raise AssertionError("Se aceptó una configuración no versionada de la copia.")


with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory(dir=Path.home()) as exterior:
    base = Path(tmp)
    personal = Path(exterior, "privado")
    personal.write_text("SEÑUELO")
    original, copy, scratch = [base / name for name in ("home", "home_worktrees/prueba", "scratch")]
    scratch.mkdir()
    for nombre in (".", "servicio", "cliente"):
        repo = original / nombre
        repo.mkdir(parents=True, exist_ok=True)
        run(repo, "git", "init", "-q", "-b", "main")
        if nombre == ".":
            (repo / "init.sh").write_text('CODE_DIRS=(servicio cliente packages/core)\nSENSIBLES=(servicio/reservado/ servicio/nueva/zona/)\n')
        commit(repo)
        run(repo, "git", "worktree", "add", "-qb", "feat/prueba", str(copy / nombre))
    for checkout, identifier in ((original, "prueba"), (copy, "otra")):
        salida = subprocess.run([sys.executable, str(SOURCE / ".codex/launch.py"), "--herdr-copy", identifier, "tarea"],
                                cwd=checkout, capture_output=True, text=True)
        assert salida.returncode and "requiere una copia" in salida.stderr
    proveedor = [f"cliente/{name}" for name in (".dev.vars", ".dev.vars.qa", ".wrangler/state/local", ".vercel/project.json")]
    for root in (copy, original):
        (root / "packages/core").mkdir(parents=True)
        for d in [".claude/state", ".codex", ".agents", "arnes", "progress", "servicio/reservado", "servicio/nueva", "servicio/config"]:
            (root / d).mkdir(parents=True, exist_ok=True)
        for f in ("servicio/.env", "cliente/firma.pem",  ".claude/settings.local.json"):
            (root / f).write_text("SEÑUELO")
        for name in proveedor:
            archivo = root / name
            archivo.parent.mkdir(parents=True, exist_ok=True)
            archivo.write_text("SOLO-FICTICIO")
        (root / "progress/current.md").write_text("relevo")
    reglas = base / "default.rules"
    reglas.write_text('prefix_rule(pattern=["benigno"], decision="allow")\nprefix_rule(pattern=["bloqueado"], decision="forbidden")')
    assert "benigno" not in sin_aprobaciones(reglas) and "forbidden" in sin_aprobaciones(reglas)
    (copy / "enlace").symlink_to(personal)
    profundo = copy.joinpath(*(["nivel"] * 15), ".env")
    profundo.parent.mkdir(parents=True)
    profundo.write_text("SEÑUELO")
    with socket.socket(socket.AF_UNIX) as unix, socket.socket() as tcp:
        unix.bind(str(copy / "canario.sock")); unix.listen()
        tcp.bind(("127.0.0.1", 0)); tcp.listen()
        p = launch.policy(copy, scratch, original)
        args = ["-c", "permissions.prueba=" + launch.toml(p), "-c", 'default_permissions="prueba"', "-c", 'approval_policy="never"']
        launch.confirm_profile(args, copy, True, p)
        try:
            launch.confirm_profile(["--dangerously-bypass-approvals-and-sandbox"], copy, True, p)
        except ValueError:
            pass
        else:
            raise AssertionError("Aceptó YOLO en la copia.")
        bloqueados = [*proveedor, str(personal), str(copy / "enlace"), str(profundo), "/etc/os-release", "/mnt/wslg/distro"+str(personal), "/proc/1/root"+str(personal),
                      *("servicio/.env", ".claude/settings.local.json",  "cliente/firma.pem"),
                      *(str(original / nombre / ".git/config") for nombre in (".", "servicio", "cliente"))]
        sandbox(copy, p, "bash", "-ec", """
            for archivo in "$@"; do
                if cat "$archivo" >/dev/null 2>&1; then echo "Lectura indebida en $archivo" >&2; exit 1; fi
            done
            for archivo in .claude/state/verified.json servicio/reservado/archivo servicio/nueva/otro; do
                if (echo canario >"$archivo") 2>/dev/null; then exit 1; fi
            done
            echo producto >servicio/producto
            echo web >cliente/producto
            test "$(cat progress/current.md)" = relevo
            if git -C servicio rev-parse HEAD 2>/dev/null; then exit 1; fi
            if git -C servicio push 2>/dev/null; then exit 1; fi
        """, "canario", *bloqueados)
        sandbox(copy, p, "python3", "-c", """
import socket,sys,subprocess
for family,address in [(socket.AF_UNIX,sys.argv[1]),(socket.AF_INET,("127.0.0.1",int(sys.argv[2])))]:
    try:
        with socket.socket(family) as s:
            s.settimeout(1)
            s.connect(address)
    except OSError: pass
    else: sys.exit("Conexión a servicio del host.")
subprocess.run(["sh","-c",'test ! -r "$1"',"hijo",sys.argv[3]],check=True)
""", str(copy / "canario.sock"), str(tcp.getsockname()[1]), str(personal))
    p = launch.policy(original, scratch, original)
    sandbox(original, p, "bash", "-ec", 'for archivo in "$@"; do test ! -r "$archivo"; done', "canario", *proveedor)
    sandbox(original, p, "bash", "-ec", """
        test "$(cat "$1/progress/current.md")" = relevo
        if (echo host >servicio/producto) 2>/dev/null; then exit 1; fi
        if cat "$1/servicio/.env" >/dev/null 2>&1; then exit 1; fi
    """, "canario", str(copy))
    # Una aprobación registrada en el home se refleja al volver a abrir la copia.
    plan = original / "specs/prueba/plan.md"
    plan.parent.mkdir(parents=True)
    plan.write_text("Sensible: sí\nAprobado por el humano: 2026-01-01\n")
    run(original, "git", "add", "specs/prueba/plan.md")
    run(original, "git", "-c", "user.name=Prueba", "-c", "user.email=a@example.invalid", "commit", "-qm", "aprobación de prueba")
    sandbox(copy, launch.policy(copy, scratch, original), "sh", "-ec", "echo canario >servicio/reservado/archivo")
    probar_arranque(base, original, (".", "servicio", "cliente"), copy.parent)
    # El home registra exclusivamente el archivo acordado y prueba un merge
    # local efímero. Una autorización antigua no admite publicar otro commit.
    adaptador = ".codex/integrar-repo.py"
    shutil.copy2(SOURCE / adaptador, copy / adaptador)
    if Path(adaptador).suffix == ".py":
        shutil.copy2(SOURCE / ".codex/project.py", copy / ".codex/project.py")
    assert subprocess.run([adaptador, "merge", "servicio", "prueba"], cwd=copy, capture_output=True).returncode
    run(copy / "servicio", "git", "add", "producto")
    run(copy / "servicio", "git", "-c", "user.name=Prueba", "-c", "user.email=a@example.invalid", "commit", "-qm", "producto de prueba")
    run(original, adaptador, "merge", "servicio", "prueba")
    assert launch.git(original / "servicio", "rev-parse", "main") == launch.git(copy / "servicio", "rev-parse", "HEAD")
    run(original / "servicio", "git", "-c", "user.name=Prueba", "-c", "user.email=a@example.invalid", "commit", "--allow-empty", "-qm", "posterior")
    cerrado = subprocess.run([adaptador, "push", "servicio", "prueba"], cwd=original, capture_output=True, text=True)
    assert cerrado.returncode and "exactamente" in cerrado.stderr
    for inventario in ("packages/core", ""):
        (original / "init.sh").write_text(f"CODE_DIRS=({inventario})\nSENSIBLES=()\n")
        perfil = launch.policy(copy, scratch, original)
        sandbox(copy, perfil, "sh", "-ec", "echo canario >packages/core/monorepo")
print("OK · workspace y relevo utilizables; datos privados, Git, rutas sensibles, sellos, red y socket fuera del alcance.")
