"""Rutas locales de despliegue que un agente no necesita para trabajar."""
from pathlib import Path


def despliegue_privado(path: Path):
    return any(parte.lower() in {".wrangler", ".vercel", ".dev.vars"} or
               parte.lower().startswith(".dev.vars.") for parte in path.parts)
