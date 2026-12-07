"""Permisos de la CLI del arnés. Se ejecuta en la raíz del home o de la copia."""
import json
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from hook_trust import hook_args

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10 en la distribución WSL del proyecto.
    from pip._vendor import tomli as tomllib


from project import code_dirs, git


def toml(value):
    # Los paths con espacios, puntos o barras se pasan en una única tabla TOML.
    if isinstance(value, dict):
        return "{" + ",".join(f"{json.dumps(k, ensure_ascii=False)}={toml(v)}" for k, v in value.items()) + "}"
    if isinstance(value, list):
        return "[" + ",".join(toml(item) for item in value) + "]"
    return json.dumps(value, ensure_ascii=False)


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
        for repo in [root] + [root / d for d in dirs if (home / d / ".git").exists()]:
            admin, common = git(repo, "rev-parse", "--path-format=absolute",
                                "--git-dir", "--git-common-dir").splitlines()
            base = home / repo.relative_to(root)
            if common != git(base, "rev-parse", "--path-format=absolute", "--git-common-dir"):
                raise ValueError(f"{repo} no pertenece al repositorio del home.")
            branch = git(repo, "branch", "--show-current")
            if admin == common or not re.fullmatch(r"feat/[A-Za-z0-9_-]+", branch) or branch != git(root, "branch", "--show-current"):
                raise ValueError(f"{repo} debe ser una copia en la misma rama feat/<id>.")
            # Git crea archivos temporales y los renombra en el directorio de la
            # referencia. main y la configuración quedan fuera de la zona de escritura.
            fs[common] = "read"
            for subdir in ("objects", "refs/heads/feat", "logs/refs/heads/feat"):
                path = Path(common, subdir)
                if path.is_dir():
                    fs[str(path)] = "write"
            for refs in ("refs/heads/feat", "logs/refs/heads/feat"):
                directory = Path(common, refs)
                if directory.is_dir():
                    for sibling in directory.iterdir():
                        if sibling.name != branch.removeprefix("feat/") and not sibling.name.endswith(".lock"):
                            fs[str(sibling)] = "read"
            fs[admin] = "write"
            if repo != root:
                workspace[str(repo.relative_to(root) / ".git")] = "read"
    else:
        for script in ("init.sh", "lint.sh", "herdr-feature.sh", "codex-home.sh"):
            if (root / script).is_file():
                workspace[script] = "read"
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


def confirm_profile(args, root, herdr_copy=False):
    # sandbox_mode en una capa antigua puede ganar a default_permissions. Se
    # comprueba la política que recibiría una sesión, sin invocar al modelo.
    data = subprocess.check_output(["codex", *args, "debug", "prompt-input", "perfil"], text=True)
    for message in json.loads(data):
        for item in message.get("content", []):
            match = re.search(r"<permission_profile\b.*?</permission_profile>",
                              item.get("text", ""), re.S)
            if not match:
                continue
            profile = ET.fromstring(match.group())
            if herdr_copy:
                if profile.get("type") == "disabled" and profile.find("file_system[@type='unrestricted']") is not None:
                    return
                raise ValueError("Codex no aplicó el acceso total de Herdr.")
            entries = {(entry.findtext("path"), entry.get("access"))
                       for entry in profile.findall("file_system/entry")}
            expected = {(str(root / ".claude"), "read")}
            if profile.get("type") == "managed" and expected <= entries and "**/.env" in match.group():
                return
    raise ValueError("Codex no aplicó el perfil del arnés. Revisa sandbox_mode en la configuración de Codex.")


def main():
    root = Path.cwd()
    prompt = sys.argv[1:]
    herdr_copy = len(prompt) == 3 and prompt[0] == "--herdr-copy"
    if herdr_copy:
        _, identifier, task = prompt
        if not (root / ".git").is_file() or git(root, "branch", "--show-current") != "feat/" + identifier:
            raise ValueError("El acceso total de Herdr requiere una copia en la rama de la tarea.")
        prompt = [task]
    elif len(prompt) > 1:
        sys.exit('Uso: ./codex-home.sh ["tarea"]')
    with tempfile.TemporaryDirectory(prefix="arnes-codex-") as scratch:
        tmpdir = Path(scratch)
        profile = policy(root, tmpdir)
        shell_env = {"TMPDIR": scratch, "DOTNET_CLI_HOME": scratch, "NPM_CONFIG_CACHE": scratch}
        for field in ("name", "email"):
            value = subprocess.run(["git", "config", "--get", "user." + field],
                                   capture_output=True, text=True).stdout.strip()
            if value:
                for role in ("AUTHOR", "COMMITTER"):
                    shell_env[f"GIT_{role}_{field.upper()}"] = value
        env_policy = {"inherit": "core", "ignore_default_excludes": False, "set": shell_env,
                      "include_only": ["PATH", "HOME", "USER", "LANG", "LC_*", "TERM", *shell_env]}
        if herdr_copy:
            args = ["--dangerously-bypass-approvals-and-sandbox"]
        else:
            args = ["-c", "permissions.arnes-sesion=" + toml(profile),
                    "-c", 'default_permissions="arnes-sesion"', "-c", 'approvals_reviewer="user"',
                    "-c", 'approval_policy="on-request"']
        args += ["-c", "features.apps=false",
                "-c", "features.plugins=false", "-c", "project_doc_max_bytes=131072",
                "-c", "shell_environment_policy=" + toml(env_policy)]
        # Los MCP configurados por el usuario se ejecutan fuera del sandbox.
        # Solo interesan los nombres, que devuelve el catálogo de la propia CLI.
        servers = json.loads(subprocess.check_output(["codex", "mcp", "list", "--json"], text=True))
        for server in servers:
            if not re.fullmatch(r"[A-Za-z0-9_-]+", server["name"]):
                raise ValueError("Nombre MCP no admitido para desactivar el servidor.")
            args += ["-c", f"mcp_servers.{server['name']}.enabled=false"]
        args += hook_args(root, args)
        confirm_profile(args, root, herdr_copy)
        # El hijo debe seguir en primer plano para Herdr; al salir se limpia su TMPDIR.
        return subprocess.call(["codex", "--strict-config", "--no-daemon", *args, "--", *prompt])


if __name__ == "__main__":
    try:
        sys.exit(main())
    except subprocess.CalledProcessError as e:
        sys.exit(f"Codex no pudo preparar la sesión segura (salida {e.returncode}).")
    except (OSError, ValueError) as e:
        sys.exit(f"No se inicia Codex con los permisos del arnés: {e}")
