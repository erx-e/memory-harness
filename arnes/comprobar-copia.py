"""Detiene copias heredadas con configuración privada, sin abrir los archivos."""
import os
import sys
from pathlib import Path
import stat

sys.path.insert(0, str(Path(__file__).resolve().parent / "hooks"))
from privados import despliegue_privado


def comprobar(root):
    def inaccesible(error):
        raise error

    for base, dirs, files in os.walk(root, followlinks=False, onerror=inaccesible):
        if any(despliegue_privado(Path(d)) or d.lower() in {".railway", ".ssh", ".aws", ".gnupg", ".kube", ".docker", ".playwright-cli"} for d in dirs):
            raise ValueError(f"Hay un directorio de credenciales bajo {Path(base).relative_to(root)}.")
        dirs[:] = [d for d in dirs if d != ".git"]
        for name in files:
            low = name.lower()
            path = Path(base, name)
            info = path.lstat()
            if (despliegue_privado(Path(name)) or (stat.S_ISREG(info.st_mode) and info.st_nlink > 1) or low == ".env" or (low.startswith(".env.") and low != ".env.example")
                    or (low.startswith("appsettings") and low.endswith(".json") and low != "appsettings.example.json")
                    or low in {".npmrc", ".netrc", ".git-credentials", "settings.local.json", ".claude.json", ".gitconfig", ".gitcookies", ".pypirc", "nuget.config"}
                    or low.endswith((".p12", ".pem", ".pfx", ".key")) or stat.S_ISSOCK(info.st_mode)):
                raise ValueError(f"Hay un archivo privado, un enlace duro o un socket en {path.relative_to(root)}. "
                                 "Retíralo desde el home antes de abrir la copia.")


if __name__ == "__main__":
    try:
        comprobar(Path(sys.argv[1]))
    except (OSError, ValueError) as error:
        sys.exit(str(error))
