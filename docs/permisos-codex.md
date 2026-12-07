# Permisos de Codex

En una terminal Linux o WSL, arranca `./codex-home.sh` en el home. Herdr usa ese
lanzador desde la copia cuando seleccionas Codex. El ejecutable y el perfil se
leen del home que lanza la copia. El cliente comprueba que la CLI aplicó el
perfil antes de abrir su sesión. Se necesita Python 3.11 o Python 3.10 con pip.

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
