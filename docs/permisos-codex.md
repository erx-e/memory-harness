# Permisos de Codex

El coordinador se abre con `./codex-home.sh`. Usa el perfil protegido y pide
confirmación para las operaciones del host que la necesitan. Una sesión que
ya está abierta conserva sus permisos hasta que se vuelve a abrir.

## Copias de trabajo en Herdr

Herdr inicia Codex con `--dangerously-bypass-approvals-and-sandbox` y Claude
con `--dangerously-skip-permissions`. La copia puede instalar dependencias,
ejecutar la verificación completa y hacer commits sin pedirte permiso técnico.
El agente y sus procesos tienen los permisos de la cuenta del sistema. El
acceso total de Codex incluye la red y los archivos accesibles a esa cuenta.

Las reglas de operación siguen en `AGENTS.md`. Herdr comprueba el aprobado
del plan sensible al lanzar o retomar su feature. Si surge una operación
sensible fuera del plan, la copia consulta al home antes de ejecutarla. El
home recoge la decisión del humano. La integración y el push se hacen allí.
Los hooks interceptan las operaciones que reconoce el cliente. Un proceso con
acceso total puede ejecutar otros programas con los permisos del usuario.
El registro de hooks compartidos y sus pruebas están en [Hooks](hooks.md).

## Sesión abierta con el lanzador protegido

El home escribe la planificación y los informes. Sus carpetas de código se
leen de `CODE_DIRS` en `init.sh`, tanto si tienen un Git propio como si
pertenecen al Git del home. Se montan en lectura en el coordinador. En una
copia esas mismas carpetas admiten cambios y commits en la rama de la tarea.
Los metadatos de `main`, el registro de adaptadores y la huella de verificación
quedan protegidos. Las herramientas locales reciben una selección de variables
de entorno y un directorio temporal por sesión. La red del proceso está aislada.
Los conectores personales y los plugins quedan desactivados en ese arranque.

La skill `integrar` requiere invocación humana y usa un avance rápido. Las
operaciones del host que levantan servicios, instalan dependencias, actualizan
Git en el home o escriben el sello de `./init.sh` pueden pedir confirmación.
Comprueba el directorio, la tarea y los scripts de la copia antes de aprobar
la operación concreta. Una sesión nueva carga la configuración vigente.

Al preparar un proyecto, declara las rutas adicionales que contienen secretos
en `.codex/config.toml` y las reglas correspondientes del otro cliente.
La plantilla cubre archivos de entorno y extensiones comunes de claves y
certificados. Los globs de denegación en WSL se resuelven al iniciar cada
proceso. Las referencias de las demás features presentes se protegen al abrir
la sesión; Git necesita escribir el directorio compartido de las referencias
para sus commits. Si otra copia se creó después, abre una nueva sesión para
recoger sus protecciones y leer su relevo en `progress/` y `specs/`.

Comprueba el perfil con `python3 tests/codex-permisos.py` desde el home del
proyecto. Ejecuta en repositorios temporales con archivos señuelo.
