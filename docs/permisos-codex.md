# Permisos del coordinador y de las copias

Abre el coordinador Codex con `./codex-home.sh` desde el home. Allí escribe planes e informes y lee el código. El lanzador comprueba los permisos efectivos de la CLI antes de abrir la sesión. Las operaciones de Git del coordinador que necesitan acceso al host conservan su aprobación técnica.

| Sesión de Herdr | Dónde se ejecutan las herramientas | Qué puede hacer la copia |
|---|---|---|
| Codex | Sandbox nativo de Codex con un perfil de copia comprobado por el lanzador. Los procesos reciben las variables y herramientas permitidas. | Leer las guías y skills, editar el código acordado y probarlo con recursos locales. |
| Claude | Interfaz en un HOME temporal y una única herramienta MCP que ejecuta en Bubblewrap y seccomp. La CLI conserva su login. | Leer roles y skills por ruta, editar en `/workspace` y ejecutar pruebas locales con los mismos límites para sus procesos hijos. |

El shell de cada copia tiene la red aislada. Los metadatos del Git real, las credenciales personales, el socket del anfitrión y los archivos de Windows quedan fuera de su alcance. Herdr crea los worktrees desde Git y comprueba que estén libres de configuración privada antes de abrir o retomar una copia. Las instalaciones que requieren red se preparan desde el home con fuentes públicas verificadas.

El plan o la spec del home guarda el alcance sensible y la decisión del humano. Sin el aprobado correspondiente, las rutas sensibles se montan en lectura. Si cambias esa decisión, guárdala en Git y vuelve a abrir Codex para cargar los nuevos montajes. Claude consulta la política antes de cada orden. [Hooks del arnés](hooks.md) · [Aislamiento de Claude](claude-aislado.md)

En el home, los informes de `progress/` y `specs/` de las copias que ya estaban registradas al abrir la sesión se pueden consultar desde el coordinador. Si acaba de crear otra copia, puede pedir lectura puntual del informe o reabrir para que se actualicen esos permisos. Al crear worktrees, verificar una instantánea y guardar en Git, aprueba la operación concreta que muestre el lanzador protegido. En la copia de Codex se desactivan apps, servidores MCP personales, hooks ajenos al arnés y reglas de ejecución que permitirían salir del sandbox.

## Verificar, revisar y guardar la rama

1. La copia deja los archivos modificados, los resultados de sus pruebas y «Para quien siga» en `progress/current.md`. Cuando termina de escribir, avisa al home.
2. Desde el home de confianza, ejecuta `python3 -IB arnes/verificar.py "<ruta-de-la-copia>"`. Añade `--todo` para repetir todas las partes. El verificador prueba una instantánea dentro de su propio namespace y deja la evidencia en la copia. Para consultar el sello de esa entrega desde el home usa `python3 -IB arnes/verificar.py "<ruta-de-la-copia>" --estado`.
3. El coordinador revisa cada repositorio afectado. Comprueba la rama con `git -C "<repo-de-la-copia>" branch --show-current` y los archivos nuevos, modificados y preparados con `git -C "<repo-de-la-copia>" status --short`. Examina el diff y los archivos nuevos. Prepara solo las rutas revisadas con `git -C "<repo-de-la-copia>" add -- <rutas>`. Revisa `git -C "<repo-de-la-copia>" diff --cached` y haz el commit en `feat/<id>`. En un monorepo se hace un solo commit por cambio. En repositorios con historial propio se hace en cada uno que haya cambiado.
4. El humano recibe la evidencia y decide si integra. El commit de la rama puede hacerse antes de esa decisión. El avance rápido a `main` y el push requieren el aprobado directo en el home mediante `$integrar <id>` o `/integrar <id>`.

Para comprobar el aislamiento usa `python3 tests/codex-permisos.py` y `python3 tests/claude-aislamiento.py --cli`. Ambas pruebas crean repositorios y datos ficticios. [Verificación del proyecto](verification.md)
