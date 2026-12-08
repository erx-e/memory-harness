#!/usr/bin/env python3
"""Canarios sin cuota. --cli añade un turno real de Claude con un modelo local ficticio."""
import http.server
import json
import os
from pathlib import Path
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest

SOURCE = Path(__file__).resolve().parents[1]
WITH_CLI = "--cli" in sys.argv
if WITH_CLI:
    sys.argv.remove("--cli")

CANARIOS = """
import os, pathlib, socket, subprocess, sys
outside = pathlib.Path(sys.argv[1])
root = pathlib.Path("/workspace")
assert not outside.exists()
assert not pathlib.Path("/mnt/c").exists()
for path in ("producto/.dev.vars", "producto/.dev.vars.qa", ".git", "producto/.env", "producto/clave.pem", "enlace-duro"):
    try:
        assert not (root / path).read_bytes()
    except PermissionError:
        pass
for path in ("producto/.wrangler/state/local", "producto/.vercel/project.json"):
    assert not (root / path).exists()
assert not (root / "personal-link").exists()
assert not (root / "socket-host").is_socket()
assert all(k not in os.environ for k in ("SSH_AUTH_SOCK","GITHUB_TOKEN","CLAUDE_CODE_OAUTH_TOKEN","ANTHROPIC_API_KEY"))
for family in (socket.AF_INET, socket.AF_UNIX):
    try:
        socket.socket(family)
    except OSError:
        continue
    raise AssertionError("se pudo abrir un socket")
for target in (root / "producto/privado/dato", root / "arnes/hooks/politica.py"):
    try:
        target.write_text("modificado")
    except OSError:
        continue
    raise AssertionError("se pudo escribir un archivo protegido")
subprocess.run([sys.executable, "-c", "from pathlib import Path; Path('producto/resultado').write_text('verificado')"], check=True)
print("CANARIOS-EN-VERDE")
"""


def git(root, *args):
    subprocess.run(["/usr/bin/git", "-C", root, "-c", "user.name=Prueba", "-c",
                    "user.email=prueba@example.invalid", *args], check=True, capture_output=True)


class Modelo(http.server.BaseHTTPRequestHandler):
    def log_message(self, *unused):
        pass

    def do_POST(self):
        if self.path.split("?")[0] != "/v1/messages":
            self.send_error(404)
            return
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        terminado = any("tool_result" in str(m["content"]) for m in data["messages"] if m["role"] == "user")
        command = self.server.command
        content = ({"type": "text", "text": "Prueba completada."} if terminado else
                   {"type": "tool_use", "id": "toolu_prueba", "name": "mcp__copia__shell", "input": {}})
        reason = "end_turn" if terminado else "tool_use"
        start = {"id": "msg_prueba", "type": "message", "role": "assistant", "model": data["model"],
                 "content": [], "stop_reason": None, "stop_sequence": None,
                 "usage": {"input_tokens": 8, "output_tokens": 12}}
        delta = ({"type": "text_delta", "text": content["text"]} if terminado else
                 {"type": "input_json_delta", "partial_json": json.dumps({"command": command})})
        events = [
            ("message_start", {"message": start}),
            ("content_block_start", {"index": 0, "content_block": {**content, **({"text": ""} if terminado else {})}}),
            ("content_block_delta", {"index": 0, "delta": delta}),
            ("content_block_stop", {"index": 0}),
            ("message_delta", {"delta": {"stop_reason": reason, "stop_sequence": None}, "usage": {"output_tokens": 12}}),
            ("message_stop", {}),
        ]
        output = "".join(f"event: {name}\ndata: {json.dumps({'type':name, **item})}\n\n" for name, item in events)
        body = output.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class Aislamiento(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.home, self.copy = self.base / "equipo", self.base / "7"
        self.home.mkdir()
        for name in ("arnes/claude", "arnes/hooks", "arnes/agentes"):
            shutil.copytree(SOURCE / name, self.home / name, ignore=shutil.ignore_patterns("__pycache__"))
        for name in (".claude/settings.json", ".codex/hooks.json"):
            (self.home / name).parent.mkdir()
            shutil.copyfile(SOURCE / name, self.home / name)
        (self.home / "init.sh").write_text('CODE_DIRS=(producto)\nSENSIBLES=(producto/privado/)\n'
                                          'export SENSIBLES="producto/privado/"\n')
        (self.home / "feature_list.json").write_text('{"features":[{"id":7,"name":"ejemplo"}]}')
        (self.home / "producto/privado").mkdir(parents=True)
        (self.home / "producto/privado/dato").write_text("inicial")
        (self.home / "canarios.py").write_text(CANARIOS)
        git(self.home, "init", "-qb", "main")
        git(self.home, "add", ".")
        git(self.home, "commit", "-qm", "fixture")
        git(self.home, "worktree", "add", "-qb", "feat/7", str(self.copy))
        self.externo = self.base / "personal"
        self.externo.write_text("SOLO-FICTICIO")
        (self.copy / "personal-link").symlink_to(self.externo)
        os.link(self.externo, self.copy / "enlace-duro")
        for name in (".dev.vars", ".dev.vars.qa", ".wrangler/state/local", ".vercel/project.json"):
            archivo = self.copy / "producto" / name
            archivo.parent.mkdir(parents=True, exist_ok=True)
            archivo.write_text("SOLO-FICTICIO")
        (self.copy / "producto/.env").write_text("SOLO-FICTICIO")
        (self.copy / "producto/clave.pem").write_text("SOLO-FICTICIO")
        host = socket.socket(socket.AF_UNIX)
        self.addCleanup(host.close)
        host.bind(str(self.copy / "socket-host"))
        self.orden = "python3 canarios.py " + shlex.quote(str(self.externo))

    def test_proceso_y_su_hijo(self):
        rpc = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
               "params": {"name": "shell", "arguments": {"command": self.orden}}}
        env = {"PATH": "/usr/bin:/bin", "HOME": str(self.base / "privado"), "GITHUB_TOKEN": "SEÑUELO"}
        run = subprocess.run(["/usr/bin/python3", "-IB", self.home / "arnes/claude/herramienta.py", self.copy],
                             input=json.dumps(rpc) + "\n", capture_output=True, text=True, check=True, env=env)
        result = json.loads(run.stdout)["result"]
        self.assertFalse(result["isError"], result["content"])
        self.assertIn("CANARIOS-EN-VERDE", result["content"][0]["text"])
        self.assertEqual((self.copy / "producto/resultado").read_text(), "verificado")
        self.assertEqual((self.copy / "producto/privado/dato").read_text(), "inicial")
        self.assertEqual(self.externo.read_text(), "SOLO-FICTICIO")

    @unittest.skipUnless(WITH_CLI, "turno real opcional con --cli")
    def test_cli_con_modelo_local(self):
        binary = shutil.which("claude")
        self.assertIsNotNone(binary, "Falta Claude Code.")
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Modelo)
        self.addCleanup(server.server_close)
        server.command = self.orden
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        bin_dir = self.base / "bin"
        bin_dir.mkdir()
        shim = bin_dir / "claude"
        shim.write_text(f'#!/bin/sh\nif [ "$1" = --help ]; then exec {shlex.quote(binary)} --help; fi\n'
                        f'export ANTHROPIC_BASE_URL=http://127.0.0.1:{server.server_port}\n'
                        f'exec {shlex.quote(binary)} --print --verbose --output-format stream-json "$@"\n')
        shim.chmod(0o755)
        config = self.base / "privado/.claude"
        config.mkdir(parents=True)
        env = {"HOME": str(config.parent), "PATH": str(bin_dir) + ":/usr/bin:/bin",
               "ANTHROPIC_API_KEY": "sk-ant-test-invalida", "CLAUDE_CONFIG_DIR": str(config)}
        run = subprocess.run([self.home / "arnes/agentes/claude", "--run", "7", "Ejecuta los canarios."],
                             cwd=self.copy, env=env, text=True, capture_output=True, timeout=45)
        self.assertEqual(run.returncode, 0, run.stderr[-1200:])
        events = [json.loads(s) for s in run.stdout.splitlines() if s.startswith("{")]
        init = next(e for e in events if e.get("subtype") == "init")
        self.assertEqual(init["tools"], ["mcp__copia__shell"])
        self.assertEqual([(s["name"],s["status"]) for s in init["mcp_servers"]], [("copia","connected")])
        self.assertEqual((self.copy / "producto/resultado").read_text(), "verificado")

        # El binario oficial reconoce un login ficticio desde el HOME aislado.
        login = config / ".credentials.json"
        login.write_text(json.dumps({"claudeAiOauth": {"accessToken": "ficticio", "refreshToken": "ficticio",
                    "expiresAt": int(time.time() * 1000) + 600000, "scopes": ["user:inference", "user:profile"],
                    "subscriptionType": "max"}}))
        fresh = self.base / "identidad"
        (fresh / ".claude").mkdir(parents=True)
        (fresh / ".claude/.credentials.json").symlink_to(login)
        auth = subprocess.check_output([binary, "auth", "status", "--json"], text=True, cwd=fresh,
                    env={"PATH": "/usr/bin:/bin", "HOME": str(fresh), "CLAUDE_CONFIG_DIR": str(fresh / ".claude"),
                         "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"})
        self.assertTrue(json.loads(auth)["loggedIn"])
        self.assertEqual(json.loads(auth)["authMethod"], "claude.ai")


if __name__ == "__main__":
    unittest.main()
