# Hooks del arnés

El home y sus copias ejecutan las mismas guardas cuando el cliente entrega un evento. La plantilla trae dos eventos.

| Evento | Qué ocurre |
|---|---|
| `SessionStart` | En el home muestra el estado. En una copia indica dónde consultar el relevo y cómo solicita la verificación el coordinador. |
| `PreToolUse` | Comprueba las lecturas y ediciones reconocidas y las órdenes de shell. Atiende `Read`, `Edit`, `Write`, `NotebookEdit` y `Bash` en Claude, y `apply_patch`, `view_image` y `Bash` en Codex. |

Las carpetas de código se configuran en `CODE_DIRS` y las rutas sensibles en `SENSIBLES`, al principio de `init.sh`. En el home se acuerda el cambio. El código se edita en una copia. Para editar una ruta sensible, una copia de feature necesita el aprobado registrado en el plan o la spec del home e incluido en un commit. Si el plan vigente indica «Sensible: no», su fecha y una spec anterior con más alcance dejan las rutas sensibles bloqueadas. Para una acción con id no numérico, registra «Sensible: sí» y «Aprobado por el humano: AAAA-MM-DD» en el mismo documento de `specs/<id>/` del home. El plan tiene prioridad sobre la spec cuando declara el alcance.

Las guardas reservan `.claude/state/` a los scripts de verificación. Una copia entrega su rama al home, donde el humano inicia la integración.

## Cambiar una guarda

Modifica la política en `arnes/hooks/politica.py`. Los manifiestos nativos llaman a `arnes/hooks/ejecutar.py`. En Herdr, la única herramienta habilitada en Claude llama directamente a la política de Bash antes de ejecutar la orden dentro de Bubblewrap. Si cambia un evento, su filtro o el comando que lo atiende, actualiza `arnes/hooks/registro.py` y ejecuta estos comandos desde la raíz del home o de la copia.

```sh
python3 arnes/hooks/registro.py --write
python3 tests/hooks.py
./init.sh --check
```

El generador mantiene los hooks en `.claude/settings.json` y `.codex/hooks.json`. Conserva los demás hooks de cada archivo. `./init.sh --check` detecta cuando una declaración instalada ha dejado de coincidir con el registro.

## Confianza en Codex

Abre Codex con `./codex-home.sh` o usa el adaptador de Herdr para abrir una copia. El lanzador coteja con el commit del home los archivos de política y comprueba el origen y la definición de los hooks del arnés y da confianza a sus hashes para esa sesión. El perfil de copia excluye los hooks ajenos al arnés para esa sesión. El coordinador conserva su configuración personal. Desde la interfaz de Codex, `/hooks` muestra los hooks descubiertos, su origen y su estado. Si abres la CLI directamente, revisa allí las definiciones nuevas o modificadas.

Un hook es un programa que el cliente ejecuta con acceso local. Antes de confiar en él, revisa tanto el comando registrado como su script. La confianza de Codex se asocia a la definición registrada. Las restricciones de acceso a archivos y red de la sesión se describen en la guía de permisos. [Hooks de Codex](https://developers.openai.com/codex/hooks) · [Hooks de Claude Code](https://code.claude.com/docs/en/hooks) · [Permisos del proyecto](permisos-codex.md)
