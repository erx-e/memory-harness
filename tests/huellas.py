#!/usr/bin/env python3
"""Comprueba las entradas que pueden cambiar entre un checkout y su instantánea."""
import os
import runpy
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "arnes"))
from huellas import entrada, firma, leer_sello


def git(root, *args):
    subprocess.run(["git", "-C", root, *args], check=True, capture_output=True)


class Huellas(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.app = self.root / "producto"
        self.app.mkdir()
        git(self.root, "init", "-q")
        (self.app / "ejemplo").write_text("prueba")
        git(self.root, "add", "producto")
        (self.app / "enlace").symlink_to("ejemplo")

    def test_borrado_modo_y_enlace(self):
        p = self.app / "ejemplo"
        anterior = firma(self.root, "producto")
        p.chmod(0o755)
        self.assertNotEqual(firma(self.root, "producto"), anterior)
        p.unlink()
        borrado = firma(self.root, "producto")
        git(self.root, "rm", "--cached", "producto/ejemplo")
        self.assertEqual(firma(self.root, "producto"), borrado)
        (self.app / "enlace").unlink()
        (self.app / "enlace").symlink_to("otro")
        self.assertNotEqual(firma(self.root, "producto"), borrado)

    def test_estado_local_de_despliegue(self):
        comprobar = runpy.run_path(str(Path(__file__).resolve().parents[1] / "arnes/comprobar-copia.py"))["comprobar"]
        origen = firma(self.root, "producto")
        for name in (".dev.vars", ".dev.vars.qa", ".wrangler/state/local", ".vercel/project.json"):
            with self.subTest(name=name):
                archivo = self.app / name
                archivo.parent.mkdir(parents=True, exist_ok=True)
                archivo.write_text("SOLO-FICTICIO")
                self.assertIsNone(entrada(self.root, archivo.relative_to(self.root)))
                self.assertEqual(firma(self.root, "producto"), origen)
                with self.assertRaises(ValueError):
                    comprobar(self.root)
                archivo.unlink()
                for parent in archivo.parents:
                    if parent == self.app:
                        break
                    parent.rmdir()
        (self.app / "wrangler.jsonc").write_text("{}")
        comprobar(self.root)
        self.assertNotEqual(firma(self.root, "producto"), origen)

    def test_privados_y_sello(self):
        (self.app / ".env").write_text("dato sintético")
        os.link(self.app / ".env", self.app / "duplicado")
        self.assertIsNone(entrada(self.root, Path("producto/.env")))
        with self.assertRaises(ValueError):
            entrada(self.root, Path("producto/duplicado"))
        folder = self.root / ".claude/state"
        folder.mkdir(parents=True)
        (folder / "verified.json").symlink_to(self.app / ".env")
        with self.assertRaises(OSError):
            leer_sello(self.root)


if __name__ == "__main__":
    unittest.main()
