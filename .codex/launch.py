"""Permisos de la CLI local del arnés. Se ejecuta en la raíz del home o de la copia."""
import json
import os
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hook_trust import hook_args
from reglas_copia import vista_reglas
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "arnes/hooks"))
from privados import despliegue_privado

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10 en la distribución WSL del proyecto.
    import site
    sys.path.append(str(Path(site.getusersitepackages()) / "pip/_vendor"))
    import tomli as tomllib


from project import code_dirs, git


def toml(value):
    # Los paths con espacios, puntos o barras se pasan en una única tabla TOML.
    if isinstance(value, dict):
        return "{" + ",".join(f"{json.dumps(k, ensure_ascii=False)}={toml(v)}" for k, v in value.items()) + "}"
    if isinstance(value, list):
        return "[" + ",".join(toml(item) for item in value) + "]"
    return json.dumps(value, ensure_ascii=False)


def perfiles():
    with Path(__file__).with_name("config.toml").open("rb") as file:
        return tomllib.load(file)["permissions"]


def ocultar_privados(root, workspace, copia=False):
    # El kernel protege rutas exactas aunque una copia antigua conserve config.
    # Los patrones cubren además archivos que aparezcan entre herramientas.
    for carpeta, dirs, archivos in os.walk(root, followlinks=False):
        for nombre in [*dirs, *archivos]:
            path = Path(carpeta, nombre)
            if despliegue_privado(Path(nombre)) or (copia and (nombre == ".env" or nombre.startswith(".env.") or
                nombre.lower().endswith((".pem", ".p12", ".pfx")) or path.is_socket() or path.is_fifo())):
                if path.is_symlink():
                    raise ValueError("Hay un enlace en una ubicación privada de la sesión; debe revisarlo el operador.")
                workspace[str(path.relative_to(root))] = "deny"
        # Nunca recorrer metadatos Git ni archivos privados de grabación.
        dirs[:] = [d for d in dirs if d not in (".git", ".playwright-cli") and not despliegue_privado(Path(d))]


def perfil_copia(root, tmpdir, perfil, dirs):
    fs = perfil["filesystem"]
    fs[str(tmpdir)] = "write"
    # La sandbox de Codex vuelve a ejecutar su binario nativo dentro del namespace.
    # Se monta el ejecutable exacto; los datos y las cachés de la cuenta quedan fuera.
    cli = Path(shutil.which("codex") or "").resolve(strict=True)
    if cli.suffix == ".js":
        binarios = list((cli.parent.parent / "node_modules/@openai").glob("codex-*/vendor/*/bin/codex"))
        if len(binarios) != 1:
            raise ValueError("No se pudo identificar el binario nativo de esta instalación de Codex.")
        cli = binarios[0].resolve(strict=True)
    fs[str(cli)] = "read"
    nodo = shutil.which("node")
    if nodo:
        fs[str(Path(nodo).resolve())] = "read"
    npm = shutil.which("npm")
    if npm:
        programa = Path(npm).resolve()
        if programa.name == "npm-cli.js":
            fs[str(programa.parents[1])] = "read"
    for path in map(Path, ("/etc", "/usr/local", "/mnt/c", "/mnt/wslg/distro", "/run/WSL")):
        if path.exists():
            fs[str(path)] = "deny"

    workspace = fs[":workspace_roots"]
    rama = git(root, "branch", "--show-current")
    if not re.fullmatch(r"feat/[A-Za-z0-9_-]+", rama):
        raise ValueError("El perfil de copia requiere una rama de feature.")
    principal = Path(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")).parent
    for repo in [root, *(root / d for d in dirs if (principal / d / ".git").exists())]:
        workspace[str(repo.relative_to(root) / ".git")] = "deny"
        if repo.resolve() != repo:
            raise ValueError("El directorio de código de la copia debe ser una carpeta real.")
        admin, common = git(repo, "rev-parse", "--path-format=absolute", "--git-dir", "--git-common-dir").splitlines()
        base = principal / repo.relative_to(root)
        if (admin == common or git(repo, "branch", "--show-current") != rama or
            common != git(base, "rev-parse", "--path-format=absolute", "--git-common-dir")):
            raise ValueError("Los repositorios deben ser worktrees de la misma feature.")
    politica = runpy.run_path(str(Path(__file__).resolve().parents[1] / "arnes/hooks/politica.py"))
    if not politica["aprobacion_sensible"](root):
        for nombre in politica["rutas_sensibles"](root):
            ruta = root / nombre
            if ruta.resolve() != ruta or not ruta.is_relative_to(root):
                raise ValueError("Ruta sensible fuera de la copia.")
            while not ruta.exists() and ruta != root:
                ruta = ruta.parent
            workspace[str(ruta.relative_to(root))] = "read"
    for script in ("codex-home.sh", "herdr-feature.sh", "init.sh", "lint.sh"):
        if (root / script).is_file():
            workspace[script] = "read"
    ocultar_privados(root, workspace, copia=True)
    for privado in (".claude/settings.local.json", ".playwright-cli"):
        if (root / privado).exists():
            workspace[privado] = "deny"
    return perfil


def policy(root, tmpdir, home=None):
    with Path(__file__).with_name("config.toml").open("rb") as file:
        profile = tomllib.load(file)["permissions"]["arnes"]
    fs = profile["filesystem"]
    fs[str(tmpdir)] = "write"
    # El runtime y los skills pueden estar fuera del árbol del repo.
    # La CLI añade su lanzador temporal. En WSL, NVM aporta el ejecutable real.
    workspace = fs[":workspace_roots"]
    home = home or Path(__file__).resolve().parents[1]
    if git(root, "rev-parse", "--show-toplevel") != str(root):
        raise ValueError("Abre el agente desde la raíz del home o de la copia.")
    dirs = code_dirs(home)
    workspace["."] = "write"
    if (root / "arnes").is_dir():
        workspace["arnes"] = "read"
    is_copy = (root / ".git").is_file()
    if root != home and (not is_copy or git(root, "rev-parse", "--path-format=absolute", "--git-common-dir") !=
                         git(home, "rev-parse", "--path-format=absolute", "--git-common-dir")):
        raise ValueError("La copia no pertenece al repositorio del lanzador.")
    for d in dirs:
        path = root / d
        if path.resolve() != path or not path.is_dir():
            raise ValueError(f"Carpeta de código inválida en la copia: {d}")
        workspace[str(d)] = "write" if is_copy else "read"
        nested = (home / d / ".git").exists()
        if nested != (path / ".git").exists():
            raise ValueError(f"Falta el worktree correspondiente a {d}.")
    if is_copy:
        return perfil_copia(root, tmpdir, perfiles()["arnes-copia"], dirs)
    for script in ("init.sh", "lint.sh", "herdr-feature.sh", "codex-home.sh"):
        if (root / script).is_file():
            workspace[script] = "read"
    ocultar_privados(root, workspace)
    # Solo comparte el relevo de worktrees registrados en el mismo git.
    # Mantiene el resto del árbol (incluida la configuración de la copia) fuera.
    copies = root.parent / (root.name + "_worktrees")
    records = git(root, "worktree", "list", "--porcelain").split("\n\n")
    for record in records:
        lines = record.splitlines()
        checkout = next((Path(line[9:]) for line in lines if line.startswith("worktree ")), None)
        if checkout is None or checkout.parent != copies:
            continue
        if f"branch refs/heads/feat/{checkout.name}" not in lines:
            continue
        for name in ("progress", "specs"):
            shared = checkout / name
            if shared.is_dir() and shared.resolve() == shared:
                fs[str(shared)] = {".": "read", **{
                    pattern: "deny" for pattern in workspace if pattern.startswith("**/")
                }}
    return profile


def comprobar_config_copia(root):
    # Codex carga su configuración del worktree antes de crear el sandbox. Solo
    # aceptamos los ajustes TOML del home y definiciones de roles versionadas.
    base = Path(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")).parent
    dot = root / ".codex"
    if dot.resolve() != dot or not dot.is_dir():
        raise ValueError("La copia requiere una configuración .codex regular.")
    rutas = set(git(base, "ls-tree", "-r", "--name-only", "HEAD", "--", ".codex/config.toml", ".codex/agents").splitlines())
    actuales = {str(p.relative_to(root)) for p in (dot / "agents").rglob("*") if p.is_file() or p.is_symlink()}
    if ".codex/config.toml" not in rutas or actuales != rutas - {".codex/config.toml"}:
        raise ValueError("La configuración y los roles de la copia deben corresponder al home.")
    for nombre in rutas:
        path = root / nombre
        if (path.resolve() != path or not path.is_file() or path.stat().st_nlink != 1 or
                git(base, "rev-parse", "HEAD:" + nombre) != git(root, "hash-object", "--no-filters", "--", nombre)):
            raise ValueError("Revisa desde el home el archivo de configuración " + nombre)
    for rel in (".agents", ".claude/skills"):
        carpeta = root / rel
        if carpeta.resolve() != carpeta:
            raise ValueError("Se requiere un catálogo de skills dentro de la copia.")
        for path in carpeta.rglob("*"):
            if path.is_symlink() and not path.resolve().is_relative_to(root):
                raise ValueError("Se requiere un catálogo de skills dentro de la copia.")


def confirm_profile(args, root, herdr_copy=False, policy_expected=None):
    # Una configuración antigua puede ganar a default_permissions. Comprueba
    # el contexto efectivo de la CLI sin enviar el prompt a un modelo.
    data = subprocess.check_output(["codex", *args, "debug", "prompt-input", "perfil"], text=True, cwd=root)
    textos = [c.get("text", "") for m in json.loads(data) for c in m.get("content", [])]
    if herdr_copy and not any(t.startswith("<permissions instructions>") and
                              "Approval policy is currently never." in t and
                              "Network access is restricted." in t for t in textos):
        raise ValueError("La copia requiere red cerrada y aprobación never.")
    for texto in textos:
        if not texto.startswith("<environment_context>"):
            continue
        match = re.search(r"<permission_profile\b.*?</permission_profile>", texto, re.S)
        if not match:
            continue
        profile = ET.fromstring(match.group())
        fs = profile.find("file_system")
        if profile.get("type") != "managed" or fs is None or fs.get("type") != "restricted":
            break
        entries = {(e.findtext("path"), e.get("access")) for e in fs.findall("entry")}
        required = {(str(root / ".claude"), "read")}
        if herdr_copy:
            if policy_expected is None:
                break
            required |= {(str(root / rel), "deny") for rel in policy_expected["filesystem"][":workspace_roots"] if Path(rel).name == ".git"}
            allowed = {str(root), *(str(root / key) for key in policy_expected["filesystem"][":workspace_roots"]
                                     if key != "."), *policy_expected["filesystem"]}
            runtime = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "tmp/arg0-linux"
            for e in fs.findall("entry"):
                if e.get("access") == "deny":
                    continue
                path = e.findtext("path")
                if path and path in allowed:
                    continue
                if path and Path(path).parent == runtime and Path(path).name.startswith("codex-arg0") and e.get("access") == "read":
                    continue
                if e.findtext("special") == ":minimal" and e.get("access") == "read":
                    continue
                raise ValueError("La CLI añadió un acceso fuera del perfil de copia.")
        if required <= entries and "**/.env" in match.group():
            return
    raise ValueError("Codex no aplicó el perfil restringido del arnés. Revisa sandbox_mode.")


def main():
    root = Path.cwd()
    prompt = sys.argv[1:]
    herdr_copy = len(prompt) == 3 and prompt[0] == "--herdr-copy"
    if herdr_copy:
        _, identifier, task = prompt
        if not (root / ".git").is_file() or git(root, "branch", "--show-current") != "feat/" + identifier:
            raise ValueError("Herdr requiere una copia en la rama de la tarea.")
        prompt = [task]
    elif len(prompt) > 1:
        sys.exit('Uso: ./codex-home.sh ["tarea"]')
    copia = (root / ".git").is_file()
    if copia:
        base = Path(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")).parent
        if base != Path(__file__).resolve().parents[1]:
            raise ValueError("Inicia la copia con el lanzador de su home principal.")
        comprobar = Path(__file__).resolve().parents[1] / "arnes/comprobar-copia.py"
        runpy.run_path(str(comprobar))["comprobar"](root)
        comprobar_config_copia(root)
    with tempfile.TemporaryDirectory(prefix="arnes-codex-") as scratch, tempfile.TemporaryDirectory(prefix="codex-reglas-") as reglas:
        tmpdir = Path(scratch)
        profile = policy(root, tmpdir)
        shell_env = {"TMPDIR": scratch, "DOTNET_CLI_HOME": scratch, "NPM_CONFIG_CACHE": scratch}
        for field in (() if copia else ("name", "email")):
            value = subprocess.run(["git", "config", "--get", "user." + field],
                                   capture_output=True, text=True).stdout.strip()
            if value:
                for role in ("AUTHOR", "COMMITTER"):
                    shell_env[f"GIT_{role}_{field.upper()}"] = value
        env_policy = {"inherit": "core", "ignore_default_excludes": False, "set": shell_env,
                      "include_only": ["PATH", "HOME", "USER", "LANG", "LC_*", "TERM", *shell_env]}
        if copia:
            bin_dir = tmpdir / "bin"
            bin_dir.mkdir()
            npm = shutil.which("npm")
            if npm:
                (bin_dir / "npm").symlink_to(Path(npm).resolve())
            shell_env["PATH"] = str(bin_dir) + ":" + os.environ.get("PATH", os.defpath)
        args = ["-c", "permissions.arnes-sesion=" + toml(profile),
                "-c", 'default_permissions="arnes-sesion"', "-c", 'approvals_reviewer="user"',
                "-c", 'approval_policy="never"' if copia else 'approval_policy="on-request"']
        if copia:
            args += ["-c", 'web_search="disabled"', "-c", "features.browser_use=false",
                     "-c", "features.browser_use_external=false", "-c", "features.computer_use=false",
                     "-c", "features.in_app_browser=false", "-c", "features.shell_snapshot=false",
                     "-c", "allow_login_shell=false"]
        args += ["-c", "features.apps=false",
                "-c", "features.plugins=false", "-c", "project_doc_max_bytes=131072",
                "-c", "shell_environment_policy=" + toml(env_policy)]
        # Los MCP configurados por el usuario se ejecutan fuera del sandbox.
        # Solo interesan los nombres, que devuelve el catálogo de la propia CLI.
        principal = Path(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")).parent
        confianza = "projects={" + json.dumps(str(principal)) + '={trust_level="trusted"}}'
        servers = json.loads(subprocess.check_output(["codex", *args, "-c", confianza, "mcp", "list", "--json"], text=True))
        for server in servers:
            if not re.fullmatch(r"[A-Za-z0-9_-]+", server["name"]):
                raise ValueError("Nombre MCP no admitido para desactivar el servidor.")
            args += ["-c", f"mcp_servers.{server['name']}.enabled=false"]
        args += hook_args(root, args, aislar=copia)
        if copia:
            efectivos = json.loads(subprocess.check_output(["codex", *args, "mcp", "list", "--json"], text=True))
            if any(s.get("enabled", True) for s in efectivos):
                raise ValueError("Queda un MCP habilitado en la copia.")
        confirm_profile(args, root, copia, profile)
        # El hijo debe seguir en primer plano para Herdr; al salir se limpia su TMPDIR.
        hook_env = {**os.environ, "ARNES_HOOK_FS": toml(profile),
                    "ARNES_HOOK_TMP": scratch, "ARNES_COPIA_PROTEGIDA": "1" if copia else ""}
        prefijo = vista_reglas(root, args, Path(reglas)) if copia else []
        return subprocess.call([*prefijo, "codex", "--strict-config", "--no-daemon", *args, "--", *prompt],
                               env=hook_env)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except subprocess.CalledProcessError as e:
        sys.exit(f"Codex no pudo preparar la sesión segura (salida {e.returncode}).")
    except (OSError, ValueError) as e:
        sys.exit(f"No se inicia Codex con los permisos del arnés: {e}")
