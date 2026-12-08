#!/usr/bin/env python3
"""Pruebas de ambos clientes con un home y una copia descartables."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1]


def git(root, *args):
    subprocess.run(["git", "-C", str(root), "-c", "user.name=Prueba",
                    "-c", "user.email=prueba@example.invalid", *args],
                   check=True, capture_output=True)


class TestHooks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.home = base / "equipo"
        self.copy = base / "equipo_worktrees/7"
        self.home.mkdir()
        git(self.home, "init", "-q", "-b", "main")
        for path in ("arnes/hooks", ".codex", ".claude", "servicio/privado", "specs/pedidos"):
            (self.home / path).mkdir(parents=True, exist_ok=True)
        shutil.copytree(SOURCE / "arnes/hooks", self.home / "arnes/hooks", dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__"))
        for path in (".codex/project.py", ".codex/hooks.json", ".claude/settings.json"):
            shutil.copy2(SOURCE / path, self.home / path)
        (self.home / "init.sh").write_text(
            "#!/bin/bash\nCODE_DIRS=(servicio)\nSENSIBLES=(servicio/privado/)\n"
            'test "$1" = "--status" && echo "ESTADO DE PRUEBA"\n')
        (self.home / "init.sh").chmod(0o755)
        (self.home / "lint.sh").write_text("#!/bin/bash\n")
        plan = self.home / "specs/pedidos/plan.md"
        plan.write_text("- **Sensible:** sí\n")
        (self.home / "feature_list.json").write_text(json.dumps({
            "features": [{"id": 7, "name": "pedidos", "status": "ready"}]}))
        (self.home / "servicio/privado/base").touch()
        git(self.home, "add", ".")
        git(self.home, "commit", "-qm", "prueba")
        git(self.home, "worktree", "add", "-qb", "feat/7", str(self.copy))
        for root in (self.home, self.copy):
            (root / ".claude/state").mkdir(parents=True, exist_ok=True)

    def event(self, root, client, name, tool="", arguments=None, cwd=None):
        record = root / (".codex/hooks.json" if client == "codex" else ".claude/settings.json")
        definition = json.loads(record.read_text())["hooks"][name][0]["hooks"][0]
        cwd = cwd or root
        payload = {"cwd": str(cwd), "hook_event_name": name, "tool_name": tool,
                   "tool_input": arguments or {}, "source": "startup"}
        env = dict(os.environ, CLAUDE_PROJECT_DIR=str(root), CODEX_PROJECT_DIR=str(root))
        return subprocess.run(["bash", "-c", definition["command"]], cwd=cwd, env=env,
                              input=json.dumps(payload), capture_output=True, text=True)

    def edit(self, root, client, name):
        if client == "claude":
            return self.event(root, client, "PreToolUse", "Write",
                              {"file_path": str(root / name), "content": "prueba"})
        patch = f"*** Begin Patch\n*** Add File: {name}\n+prueba\n*** End Patch"
        return self.event(root, client, "PreToolUse", "apply_patch", {"command": patch})

    def test_claude_reanuda_con_manifiesto_vigente(self):
        fuente = self.home / "arnes/agentes/claude"
        fuente.parent.mkdir(exist_ok=True)
        shutil.copy2(SOURCE / "arnes/agentes/claude", fuente)
        shutil.copytree(SOURCE / "arnes/claude", self.home / "arnes/claude",
                        ignore=shutil.ignore_patterns("__pycache__"))
        with tempfile.TemporaryDirectory() as tmp:
            cliente = Path(tmp) / "claude"
            cliente.write_text('#!/bin/sh\nif [ "$1" = --help ]; then echo "--restricted --strict-mcp-config --disable-slash-commands --permission-mode"; else echo "CLIENTE-INICIADO"; fi\n')
            cliente.chmod(0o755)
            env = {**os.environ, "PATH": tmp + ":" + os.environ["PATH"]}
            cmd = [str(fuente), "--run", "7", "prueba"]
            self.assertIn("CLIENTE-INICIADO", subprocess.check_output(cmd, cwd=self.copy, env=env, text=True))
            (self.copy / ".claude/settings.json").write_text('{"hooks":{}}')
            rechazo = subprocess.run(cmd, cwd=self.copy, env=env, capture_output=True, text=True)
            self.assertNotEqual(rechazo.returncode, 0)
            self.assertIn("La copia necesita", rechazo.stderr)
            self.assertNotIn("CLIENTE-INICIADO", rechazo.stdout)

    def test_copia_no_integra_en_el_home(self):
        for client in ("claude", "codex"):
            for orden in (f'git -C "{self.home}" merge feat/prueba',
                          f'cd "{self.home}" && .codex/integrar-repo.py push . prueba',
                          'git update-ref refs/heads/main HEAD'):
                resultado = self.event(self.copy, client, "PreToolUse", "Bash", {"command": orden})
                self.assertEqual(resultado.returncode, 2, (orden, resultado.stderr))

    def test_inicio(self):
        for client in ("claude", "codex"):
            output = self.event(self.copy, client, "SessionStart")
            self.assertEqual(output.returncode, 0, output.stderr)
            self.assertIn("Copia protegida" if client == "codex" else "ESTADO DE PRUEBA", output.stdout)

    def test_inicio_en_repo_hijo(self):
        # El Git del hijo y las modificaciones pendientes de la copia no
        # cambian el programa que ejecuta el hook del home.
        hijo = self.copy / "servicio"
        git(hijo, "init", "-q")
        (self.copy / "arnes/hooks/politica.py").write_text('raise Exception("copia")')
        for client in ("claude", "codex"):
            result = self.event(self.copy, client, "SessionStart", cwd=hijo)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Copia protegida" if client == "codex" else "ESTADO DE PRUEBA", result.stdout)
        (self.copy / "init.sh").write_text("echo ESTADO-EDITADO")
        result = self.event(self.copy, "codex", "SessionStart", cwd=hijo)
        self.assertIn("Copia protegida", result.stdout)
        self.assertNotIn("ESTADO-EDITADO", result.stdout)

    def test_guardas(self):
        for client in ("claude", "codex"):
            for root, name, expected in ((self.home, "servicio/producto", 2),
                                         (self.copy, ".claude/state/verified.json", 2),
                                         (self.copy, "servicio/producto", 0)):
                with self.subTest(client=client, name=name, root=root):
                    result = self.edit(root, client, name)
                    self.assertEqual(result.returncode, expected, result.stderr)
            refusal = self.event(self.copy, client, "PreToolUse", "Bash",
                                 {"command": "git -C servicio push origin HEAD"})
            self.assertEqual(refusal.returncode, 2, refusal.stderr)
            merge = self.event(self.home, client, "PreToolUse", "Bash",
                               {"command": "git merge feat/7"})
            if client == "claude":
                self.assertEqual(json.loads(merge.stdout)["hookSpecificOutput"]["permissionDecision"], "ask")
            else:
                self.assertEqual(merge.returncode, 2, merge.stderr)

    def test_protege_el_home_desde_la_copia(self):
        for client in ("claude", "codex"):
            for name in ("arnes/hooks/politica.py", "specs/pedidos/plan.md", ".git/config",
                         "servicio/producto", ".codex/hooks.json"):
                with self.subTest(client=client, name=name):
                    refusal = self.edit(self.copy, client, str(self.home / name))
                    self.assertEqual(refusal.returncode, 2, refusal.stderr)

    def test_commit_sensible(self):
        # La carpeta forma parte del Git del home. Un commit desde aquí debe
        # reconocer una ruta staged del monorepo por su nombre completo.
        (self.copy / "servicio/privado/cambio").write_text("prueba")
        git(self.copy, "add", "servicio/privado/cambio")
        for client in ("claude", "codex"):
            refusal = self.event(self.copy, client, "PreToolUse", "Bash",
                                 {"command": "git -C servicio commit -m prueba"})
            self.assertEqual(refusal.returncode, 2, refusal.stderr)

    def test_secretos(self):
        for client in ("claude", "codex"):
            with self.subTest(client=client):
                denial = self.event(self.copy, client, "PreToolUse", "Bash",
                                    {"command": "cat servicio/.env.local"})
                self.assertEqual(denial.returncode, 2, denial.stderr)
                self.assertEqual(self.edit(self.copy, client, "servicio/certificado.key").returncode, 2)

    def test_sensibles(self):
        for client in ("claude", "codex"):
            with self.subTest(client=client):
                self.assertEqual(self.edit(self.copy, client, "servicio/privado/nuevo").returncode, 2)
        approval = "- Aprobado por el humano: 2026-01-15\n"
        rel = "specs/pedidos/plan.md"
        (self.copy / rel).write_text("- **Sensible:** sí\n" + approval)
        self.assertEqual(self.edit(self.copy, "claude", "servicio/privado/nuevo").returncode, 2)
        (self.home / rel).write_text("- **Sensible:** sí\n" + approval)
        git(self.home, "add", rel)
        git(self.home, "commit", "-qm", "aprobado")
        for client in ("claude", "codex"):
            result = self.edit(self.copy, client, "servicio/privado/nuevo")
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_alcance_vigente_y_accion_autorizada(self):
        fecha = "- Aprobado por el humano: 2026-01-15\n"
        plan = self.home / "specs/pedidos/plan.md"
        plan.write_text("- Sensible: no\n" + fecha)
        plan.with_name("spec.md").write_text("- Sensible: sí\n" + fecha)
        git(self.home, "add", "specs")
        git(self.home, "commit", "-qm", "alcance vigente")
        ruta = "servicio/privado/nuevo"
        for client in ("claude", "codex"):
            self.assertEqual(self.edit(self.copy, client, ruta).returncode, 2)
        accion = self.copy.with_name("arreglo")
        git(self.home, "worktree", "add", "-qb", "feat/arreglo", str(accion))
        plan = self.home / "specs/arreglo/plan.md"
        plan.parent.mkdir()
        plan.write_text("- Sensible: sí\n")
        plan.with_name("spec.md").write_text(fecha)
        git(self.home, "add", "specs")
        git(self.home, "commit", "-qm", "acción pendiente")
        for client in ("claude", "codex"):
            self.assertEqual(self.edit(accion, client, ruta).returncode, 2)
        plan.write_text("- Sensible: sí\n" + fecha)
        git(self.home, "commit", "-qam", "aprobación de la acción")
        for client in ("claude", "codex"):
            self.assertEqual(self.edit(accion, client, ruta).returncode, 0)

    def test_modalidades_de_init(self):
        shutil.copy2(SOURCE / "init.sh", self.home / "init.sh")
        (self.home / "tests").mkdir()
        (self.home / "tests/hooks.py").write_text(
            'from pathlib import Path\nPath("suite-ejecutada").touch()\nraise SystemExit(19)\n')
        (self.home / "arnes/verificar.py").write_text(
            'from pathlib import Path\nPath("solicitud-verificador").touch()\nraise SystemExit(27)\n')
        # Las dos vistas tienen el mismo checkout de prueba. Solo el proceso
        # que representa al verificador recibe su marcador de solo lectura.
        marca = self.home.parent / "marca-verificador"
        marca.touch()
        sandbox = ["bwrap", "--unshare-all", "--new-session", "--die-with-parent",
                   "--clearenv", "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin",
                   "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
                   "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp", "--dir", "/run/arnes",
                   "--bind", str(self.home), "/caso", "--chdir", "/caso",
                   "--setenv", "HOME", "/tmp", "--setenv", "PATH", "/usr/bin:/bin"]

        def run(*args, interior=False):
            flags = ["--ro-bind", str(marca), "/run/arnes/verificador"] if interior else []
            return subprocess.run([*sandbox, *flags, "--", "bash", "init.sh", *args],
                                  capture_output=True, text=True)

        for modo in ("--status", "--check"):
            run(modo)
            self.assertFalse((self.home / "suite-ejecutada").exists())
            self.assertFalse((self.home / "solicitud-verificador").exists())
        for args in ((), ("--todo",)):
            externo = run(*args)
            self.assertEqual(externo.returncode, 27, externo.stderr)
            self.assertTrue((self.home / "solicitud-verificador").is_file())
            (self.home / "solicitud-verificador").unlink()
            interior = run(*args, interior=True)
            self.assertNotEqual(interior.returncode, 0)
            self.assertTrue((self.home / "suite-ejecutada").is_file(), interior.stdout + interior.stderr)
            (self.home / "suite-ejecutada").unlink()
        (self.home / ".codex/hooks.json").write_text('{"hooks":{}}')
        solicitado = run("--close", "7")
        self.assertEqual(solicitado.returncode, 27)
        self.assertTrue((self.home / "solicitud-verificador").is_file())
        (self.home / "solicitud-verificador").unlink()
        cierre = run("--close", "7", interior=True)
        self.assertNotEqual(cierre.returncode, 0)
        self.assertIn("Desactualizado", cierre.stdout + cierre.stderr)

    def test_registro(self):
        record = self.home / ".codex/hooks.json"
        data = json.loads(record.read_text())
        self.assertEqual(set(data["hooks"]), {"SessionStart", "PreToolUse"})
        tercero = {"matcher": "lint", "hooks": [{"type": "command", "command": "echo proyecto"}]}
        data["hooks"]["Stop"] = [tercero]
        data["hooks"].pop("SessionStart")
        record.write_text(json.dumps(data))
        checker = [sys.executable, "arnes/hooks/registro.py"]
        self.assertNotEqual(subprocess.run([*checker, "--check"], cwd=self.home,
                                           capture_output=True).returncode, 0)
        subprocess.run([*checker, "--write"], cwd=self.home, check=True, capture_output=True)
        self.assertEqual(json.loads(record.read_text())["hooks"]["Stop"], [tercero])
        subprocess.run([*checker, "--check"], cwd=self.home, check=True, capture_output=True)


if __name__ == "__main__":
    unittest.main()
