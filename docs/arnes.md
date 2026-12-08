# El arnés del proyecto

El home coordina el trabajo. Guarda los acuerdos, la cola, los roles y las
pruebas de entrega. Cada feature se construye en una copia. El cliente de IA
se elige al lanzar o retomar la tarea en Herdr.

## Dónde vive cada instrucción

| Encargo | Qué abrir |
|---|---|
| Planificar, coordinar o integrar | El `AGENTS.md` del home, la definición del rol y la skill de la etapa. |
| Trabajar en la API de un proyecto | El `AGENTS.md` del repositorio de la API y sus skills de desarrollo o verificación. |
| Trabajar en la web | El `AGENTS.md` de la web y sus skills. Para diseño se consulta también su `DESIGN.md`, cuando exista. |
| Cambiar un contrato entre servicios | Las guías de cada área afectada y el plan común en el home. |

La lista `CODE_DIRS` de `init.sh` identifica las carpetas reales. Un proyecto
puede tener cero, una o más. Las carpetas con Git propio mantienen instrucciones
y skills en su historial. Las carpetas del mismo Git pueden definir también
una guía de área. La sesión se abre en la raíz del home o de la copia.

Los clientes comparten las skills, el plan, los controles de `./init.sh` y
el [registro de hooks](hooks.md). Al cambiar una regla común, actualiza ese
registro y prueba el resultado con ambos clientes.

## Frontera del trabajo

Herdr prepara cada copia desde Git y lanza el cliente elegido. Codex usa su sandbox nativo y Claude usa una shell aislada en Bubblewrap. El código y el relevo quedan en el worktree. Desde el home, el coordinador verifica una instantánea de esos archivos, revisa el diff y hace los commits en la rama de la tarea. El humano conserva la decisión de integrar y publicar. [Permisos del coordinador y de las copias](permisos-codex.md)

## Registrar un cliente

El registro está en `arnes/agentes/`. Cada entrada es un archivo regular
ejecutable en un commit del home. Su nombre empieza con una letra minúscula y
admite letras minúsculas, cifras y guiones. `./herdr-feature.sh --listar-agentes`
muestra las entradas. Codex es la opción predeterminada.

1. Crea el adaptador. Con `--check` verifica el ejecutable y las dependencias
   en el directorio de trabajo actual; si falta algo, termina con error. Con
   `--run <id-copia> <tarea>` abre el cliente en primer plano desde esa copia.
   El texto completo de la tarea llega como un solo argumento. Los adaptadores
   de Codex y Claude son ejemplos ejecutables.
2. Configura en el cliente el rol, el acceso a los archivos, los permisos de
   Git y la aprobación humana que se definen en el `AGENTS.md` del home.
   Prueba los cinco controles con archivos ficticios antes de usar datos del
   proyecto. Conecta los eventos de inicio y de uso de herramientas que admita el cliente al registro
   común de `arnes/hooks/`. Para un cliente con un ejecutor aislado, aplica las guardas en ese ejecutor. El adaptador traduce la entrada y la denegación
   al formato del cliente. Comprueba con un archivo ficticio que el cliente
   detiene la operación antes de escribirlo.
3. Prepara un commit y prueba `./herdr-feature.sh --agent <nombre> <id> "<tarea>"`.
   Verifica en la copia las instrucciones de su repo y la entrega al relevo
   en `progress/current.md`. Si el cliente carece de catálogo nativo de skills,
   abre su `SKILL.md` por ruta. `bash tests/herdr-copias.sh` ejercita el
   contrato con un adaptador de prueba y repositorios temporales.

El coordinador y las copias pueden usar clientes diferentes. Las instrucciones
para una sesión que se queda sin cuota están en [Herdr](herdr.md).
