"""Namespace Linux para comandos de la copia. No monta el home ni los metadatos Git."""
import ctypes
import errno
import os
import sys
from pathlib import Path
import shutil
import stat
import subprocess
import sysconfig
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hooks"))
from privados import despliegue_privado

BWRAP = "/usr/bin/bwrap"
SISTEMA = ("/usr/bin", "/usr/lib64", "/usr/lib/" + sysconfig.get_config_var("MULTIARCH"),
           "/usr/lib/python3", sysconfig.get_path("stdlib"), "/usr/lib/dotnet", "/usr/share/dotnet",
           "/usr/lib/git-core", "/usr/lib/gcc", "/usr/share/locale", "/usr/share/zoneinfo",
           "/usr/share/terminfo", "/usr/share/nodejs", "/usr/share/perl", "/usr/share/perl5")
PRIVADOS = {".git", ".git-credentials", ".npmrc", ".netrc", ".env", ".ssh", ".gnupg", ".aws",
            ".kube", ".docker", ".railway", ".playwright-cli", ".claude.json", "settings.local.json",
            ".gitconfig", ".gitcookies", ".pypirc", "nuget.config"}
CONTROL = (".claude", ".agents", ".codex", "arnes", "init.sh", "lint.sh",
           "herdr-feature.sh", "codex-home.sh")


def filtro(fd):
    # La red está separada también por namespace. Impedir sockets y keyrings
    # evita usar sockets del host presentes accidentalmente bajo el workspace.
    lib = ctypes.CDLL("libseccomp.so.2")
    ptr = ctypes.c_void_p
    lib.seccomp_init.argtypes = [ctypes.c_uint32]
    lib.seccomp_init.restype = ptr
    lib.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    lib.seccomp_rule_add.argtypes = [ptr, ctypes.c_uint32, ctypes.c_int, ctypes.c_uint]
    lib.seccomp_export_bpf.argtypes = [ptr, ctypes.c_int]
    lib.seccomp_release.argtypes = [ptr]
    ctx = lib.seccomp_init(0x7fff0000)  # SCMP_ACT_ALLOW
    if not ctx:
        raise OSError("libseccomp no pudo crear el filtro")
    try:
        for name in ("socket", "socketcall", "io_uring_setup", "keyctl", "add_key", "request_key",
                     "unshare", "setns", "mount", "ptrace", "process_vm_readv", "process_vm_writev"):
            number = lib.seccomp_syscall_resolve_name(name.encode())
            if number >= 0 and lib.seccomp_rule_add(ctx, 0x50000 | errno.EPERM, number, 0):
                raise OSError("No se pudo denegar " + name)
        if lib.seccomp_export_bpf(ctx, fd):
            raise OSError("No se pudo instalar el filtro seccomp")
        os.lseek(fd, 0, os.SEEK_SET)
    finally:
        lib.seccomp_release(ctx)


def privado(path):
    name = path.name.lower()
    return (despliegue_privado(path) or name in PRIVADOS or (name.startswith(".env.") and name != ".env.example")
            or (name.startswith("appsettings") and name.endswith(".json") and name != "appsettings.example.json")
            or path.suffix.lower() in (".key", ".pem", ".p12", ".pfx"))


def montajes(root, oculto, sensible):
    mounts = []
    destino = Path("/workspace")
    # Los enlaces se resuelven dentro de la raíz vacía del namespace. No
    # recorrerlos desde el host. Denegar enlaces duros a datos externos.
    def error(exc):
        raise exc

    for parent, dirs, files in os.walk(root, followlinks=False, onerror=error):
        for name in [*dirs, *files]:
            path = Path(parent, name)
            info = path.lstat()
            if stat.S_ISLNK(info.st_mode):
                if privado(path):
                    raise ValueError("Ruta privada con enlace simbólico: " + str(path.relative_to(root)))
                continue
            hidden = privado(path) or (not stat.S_ISDIR(info.st_mode) and
                                       (not stat.S_ISREG(info.st_mode) or info.st_nlink > 1))
            if hidden:
                target = str(destino / path.relative_to(root))
                if stat.S_ISDIR(info.st_mode):
                    dirs.remove(name)
                    mounts += ["--ro-bind", str(oculto), target]
                else:
                    mounts += ["--ro-bind", "/dev/null", target]
    # Si la ruta sensible aún no existe, proteger el primer padre existente.
    # Los montajes de secretos van después para seguir ocultos en un padre RO.
    protegidos = set()
    for rel in (*CONTROL, *sensible):
        rel = Path(rel)
        if rel.is_absolute() or ".." in rel.parts:
            raise ValueError("Ruta protegida fuera de la copia")
        path = root / rel
        if rel in map(Path, CONTROL) and not path.exists():
            continue
        while not path.exists():
            path = path.parent
        if path != path.resolve():
            raise ValueError("La ruta protegida debe pertenecer a la copia")
        protegidos.add(path)
    readonly = []
    for path in sorted(protegidos, key=lambda p: len(p.parts)):
        readonly += ["--ro-bind", str(path), str(destino / path.relative_to(root))]
    return readonly + mounts


def ejecutar(root, sensible, orden, salida, tiempo=120):
    with tempfile.TemporaryDirectory(prefix="herramienta-claude-") as folder, tempfile.TemporaryFile() as bpf:
        scratch = Path(folder)
        vacio = scratch / "vacio"
        vacio.mkdir()
        filtro(bpf.fileno())
        args = [BWRAP, "--unshare-all", "--unshare-user", "--unshare-net", "--unshare-pid",
                "--new-session", "--die-with-parent", "--cap-drop", "ALL", "--clearenv"]
        for path in SISTEMA:
            if Path(path).is_dir():
                args += ["--ro-bind", path, path]
        for path in ("/bin", "/lib", "/lib64"):
            if Path(path).is_symlink():
                args += ["--symlink", os.readlink(path), path]
        # Herramientas instaladas por el usuario: solo sus ejecutables/runtime,
        # nunca su configuración ni el directorio que alberga las credenciales.
        node = os.environ.get("ARNES_NODE_BIN") or shutil.which("node")
        if node:
            node = Path(node).resolve()
            args += ["--ro-bind", str(node), "/tools/bin/node"]
            npm = node.parent.parent / "lib/node_modules/npm"
            if npm.is_dir():
                args += ["--ro-bind", str(npm), "/tools/npm",
                         "--symlink", "/tools/npm/bin/npm-cli.js", "/tools/bin/npm"]
                for archivo in ("npmrc", ".npmrc"):
                    if (npm / archivo).is_file():
                        args += ["--ro-bind", "/dev/null", "/tools/npm/" + archivo]
        rg = os.environ.get("ARNES_RG_BIN") or shutil.which("rg")
        if rg:
            args += ["--ro-bind", str(Path(rg).resolve()), "/tools/bin/rg"]
        args += ["--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp", "--dir", "/tmp/usuario",
                 "--bind", str(root), "/workspace", *montajes(root, vacio, sensible),
                 "--chdir", "/workspace", "--setenv", "PATH", "/tools/bin:/usr/bin:/bin",
                 "--setenv", "HOME", "/tmp/usuario", "--setenv", "TMPDIR", "/tmp",
                 "--setenv", "LANG", "C.UTF-8", "--setenv", "GIT_CONFIG_NOSYSTEM", "1",
                 "--setenv", "GIT_TERMINAL_PROMPT", "0", "--setenv", "DOTNET_CLI_TELEMETRY_OPTOUT", "1",
                 "--seccomp", str(bpf.fileno()), "--", *orden]
        return subprocess.run(args, stdin=subprocess.DEVNULL, stdout=salida, stderr=subprocess.STDOUT,
                              cwd="/", env={"PATH": "/usr/bin:/bin"}, pass_fds=(bpf.fileno(),),
                              timeout=tiempo).returncode
