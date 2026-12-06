#!/usr/bin/env python3
"""Guardas del arnés: los controles duros que un permiso no puede expresar.

(c) En el home no se escribe código; una copia no hace push.
(b) En el home, el push y el merge piden confirmación al humano en pantalla.
(d) .claude/state/ (la huella de ./init.sh) solo la escriben los scripts.

Hook PreToolUse de Edit, Write, NotebookEdit y Bash. Una copia es un worktree:
su .git es un archivo; en el home, una carpeta. Las carpetas de código son las
de CODE_DIRS, al principio de init.sh: se leen de ahí.
"""
import json, os, re, shlex, sys

d = json.load(sys.stdin)
tool = d.get("tool_name") or ""
ti = d.get("tool_input") or {}
root = os.environ.get("CLAUDE_PROJECT_DIR") or d.get("cwd") or "."
copia = os.path.isfile(os.path.join(root, ".git"))


def carpetas_de_codigo():
    try:
        text = open(os.path.join(root, "init.sh"), encoding="utf-8").read()
    except OSError:
        return []
    m = re.search(r"^CODE_DIRS=\((.*)\)", text, re.M)
    try:
        return [c.strip("/") for c in shlex.split(m.group(1), comments=True)] if m else []
    except ValueError:
        return []


def bloquea(msg):
    print("[arnés] " + msg, file=sys.stderr)
    sys.exit(2)


def pregunta(msg):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "ask",
        "permissionDecisionReason": "[arnés] " + msg}}))
    sys.exit(0)


if tool in ("Edit", "Write", "NotebookEdit"):
    path = os.path.abspath(os.path.join(root, ti.get("file_path") or ti.get("notebook_path") or "."))
    rel = os.path.relpath(path, root).replace(os.sep, "/")
    if rel == ".claude/state" or rel.startswith(".claude/state/"):
        bloquea("(d) .claude/state/ lo escriben solo los scripts: guarda la huella de ./init.sh.")
    if not copia and any(rel == c or rel.startswith(c + "/") for c in carpetas_de_codigo()):
        bloquea("(c) En el home no se escribe código: se construye en una copia (skill lanzar).")
    sys.exit(0)

if tool == "Bash":
    cmd = re.sub(r"'[^']*'|\"[^\"]*\"", "''", ti.get("command") or "")  # lo citado es texto
    if re.search(r"\bgit\b[^|;&\n]*\spush\b", cmd):
        if copia:
            bloquea("(c) Una copia no hace push: entrega al home (skill construir, paso 4).")
        pregunta("(b) Push: solo con el aprobado del humano.")
    if not copia and re.search(r"\bgit\b[^|;&\n]*\smerge\b", cmd):
        pregunta("(b) Integrar en main: solo con el aprobado del humano.")
sys.exit(0)
