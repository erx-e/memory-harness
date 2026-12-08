# Claude en una copia de Herdr

Al lanzar `./herdr-feature.sh --agent claude <id> "<tarea>"`, la interfaz de Claude Code se abre en una carpeta temporal. Recibe una sola herramienta, `mcp__copia__shell`, para leer las instrucciones y skills del proyecto, editar en `/workspace` y ejecutar pruebas locales. El código que escribe está en la copia real. El relevo se guarda en los archivos de la copia. La interfaz elimina su historial temporal al salir.

El cliente se ejecuta con `--restricted` y una lista explícita de herramientas. Claude gestiona la conexión al modelo y su login. En Linux puede reutilizar el login de la cuenta mediante un enlace al archivo de autenticación desde su HOME temporal. También admite las variables de autenticación oficiales. El adaptador deja fuera las configuraciones personales de MCP, plugins, hooks e IDE. Lee las skills y los roles como instrucciones desde la copia.

## Qué puede hacer la herramienta

Cada orden empieza en un namespace nuevo de Bubblewrap. El proceso recibe su propia vista de procesos, red y archivos, un directorio temporal vacío y las herramientas Linux de lectura permitida. El filtro seccomp bloquea la creación de sockets y el acceso al llavero del sistema. El directorio personal, Windows bajo `/mnt/c`, las credenciales del modelo y los sockets del anfitrión quedan fuera del proceso. Los archivos privados conocidos de la copia se ocultan y el arnés se monta en lectura. Para añadir un nombre de archivo privado específico del proyecto, inclúyelo en `arnes/claude/aislar.py` además de la política común de los agentes.

Antes de cada orden, el servidor consulta las guardas del home. Cuando una ruta sensible carece del aprobado vigente, Bubblewrap monta esa ruta en lectura. Si todavía no existe, protege su primer directorio padre existente. Un programa que crea otro proceso sigue sujeto a ese montaje.

La copia puede ejecutar pruebas con las dependencias locales disponibles. Desde el home, el coordinador verifica la instantánea, revisa el diff y hace el commit en la rama. [Comandos de entrega](permisos-codex.md) Los metadatos de Git están ocultos a la herramienta. Las instalaciones que necesitan Internet, las pruebas que usan servicios locales y las acciones de integración pasan por el coordinador. El proceso de la herramienta no tiene acceso a la cuenta ni a la red de la interfaz.

## Comprobar la instalación

Ejecuta desde el repositorio en Linux o WSL2.

```sh
./arnes/agentes/claude --check
python3 tests/claude-aislamiento.py --cli
```

El primer comando comprueba las opciones de la CLI instalada y abre un namespace con seccomp. Requiere Python 3, `/usr/bin/bwrap`, la biblioteca del sistema `libseccomp.so.2` y namespaces de usuario habilitados. Si falta algún requisito, la copia de Claude se detiene.

La segunda prueba crea un home y una copia desechables. Usa credenciales ficticias y un proveedor de modelo local en loopback. Con el binario real de Claude comprueba el catálogo de herramientas y hace que una llamada MCP escriba en la copia. Los canarios prueban acceso a datos personales ficticios, sockets, archivos privados y rutas sensibles desde el comando y un proceso hijo. Sin `--cli` se prueba únicamente la frontera del sistema operativo, sin necesidad de Claude instalado. [Opciones oficiales de Claude Code](https://code.claude.com/docs/en/cli-reference) · [Alcance del sandbox de Bash de Claude](https://code.claude.com/docs/en/sandboxing)
