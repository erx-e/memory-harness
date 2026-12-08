"""Vista privada de las reglas de la CLI. Un allow explícito puede saltarse el sandbox."""
import ast
from pathlib import Path

from hook_trust import consulta


def sin_aprobaciones(archivo):
    if archivo.resolve() != archivo or not archivo.is_file():
        raise ValueError("Se requiere un archivo regular de reglas de Codex.")
    fuente = archivo.read_text()
    try:
        nodos = ast.parse(fuente).body
    except SyntaxError:
        raise ValueError("No se pudo verificar la política de reglas de Codex.") from None
    seguras = []
    for nodo in nodos:
        llamada = nodo.value if isinstance(nodo, ast.Expr) else None
        if not isinstance(llamada, ast.Call) or not isinstance(llamada.func, ast.Name) or llamada.func.id != "prefix_rule" or llamada.args:
            raise ValueError("La copia requiere reglas prefix_rule declarativas.")
        try:
            opciones = {arg.arg: ast.literal_eval(arg.value) for arg in llamada.keywords}
        except (ValueError, TypeError, SyntaxError):
            raise ValueError("La copia requiere valores literales en las reglas de ejecución.") from None
        decision = opciones.get("decision", "allow")
        if decision in ("prompt", "forbidden"):
            seguras.append(ast.get_source_segment(fuente, nodo))
        elif decision != "allow":
            raise ValueError("Decisión de una regla de ejecución desconocida.")
    return "\n".join(seguras) + "\n"


def vista_reglas(root, opciones, temporal):
    # config/read informa de las capas activas, incluidos destinos Team Config.
    capas = consulta(root, opciones, "config/read", {"includeLayers": True, "cwd": str(root)})["layers"]
    montajes = []
    for capa in capas:
        nombre = capa["name"]
        tipo = nombre["type"]
        if tipo == "sessionFlags":
            continue
        if tipo == "project":
            carpeta = Path(nombre["dotCodexFolder"])
        elif tipo in ("user", "system"):
            carpeta = Path(nombre["file"]).parent
        else:
            raise ValueError("La copia no puede comprobar las reglas de una capa administrada de Codex.")
        reglas = carpeta / "rules"
        if not reglas.exists():
            continue
        if reglas.resolve() != reglas or not reglas.is_dir():
            raise ValueError("La carpeta de reglas debe ser un directorio regular.")
        destino = temporal / str(len(montajes))
        destino.mkdir()
        for archivo in reglas.glob("*.rules"):
            (destino / archivo.name).write_text(sin_aprobaciones(archivo))
        montajes += ["--ro-bind", str(destino), str(reglas)]
    return ["bwrap", "--die-with-parent", "--bind", "/", "/", "--dev-bind", "/dev", "/dev", *montajes, "--"] if montajes else []
