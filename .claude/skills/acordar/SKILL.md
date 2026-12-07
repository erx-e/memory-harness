---
name: acordar
description: Acordar con el humano lo que pide (una feature, un cambio trivial, cambios a algo ya hecho o una investigación) antes de construirlo, y dejarlo escrito en specs/<name>/plan.md, con su spec si es large. Úsala en el home en cuanto el humano pida algo nuevo o cambie algo acordado, y para enseñarle un spec.
---

# Acordar

Una sola parada antes de construir: el humano confirma lo entendido y lo
decidido; con su «sí» se escribe y se lanza, y no se le vuelve a preguntar
hasta el resultado. Lo sensible (lo que marca `AGENTS.md` › El producto ›
Qué es sensible) espera además su aprobado del plan o del spec.

## 1. Con tus palabras

Abre con dos a cuatro frases: qué quiere conseguir y qué problema le resuelve,
no qué archivos cambian. Lo que supones, márcalo («supongo que…»). Si admite
dos lecturas que llevan a planes distintos, escribe las dos y para ahí. Él
puede pedirlo cuando quiera con `/in-your-own-words`.

## 2. Averigua tú lo que se puede

En el código y en los docs, y en lo que dependa de una norma o de un servicio
de fuera, en sus fuentes oficiales: se investiga antes de preguntar y lo no
oficial se marca como tal. Para una búsqueda ancha usa un agente de exploración del cliente.

Si él dice «más profundo», contesta tú antes de devolverle nada: (1) qué haría
el mejor profesional del oficio que él no pide (lo que hace, no cómo habla);
(2) de qué material crudo partiría; (3) con qué métodos y herramientas; (4) qué,
aparte de ti o de él, demostrará que está bien. Enséñaselo en cuatro líneas
llanas, sin jerga, tras «Con tus palabras». Más profunda, no más grande: lo que
agranda el qué es una `P<n>` con tu recomendación, nunca una decisión tuya.

## 3. Pregunta solo lo que decide él

Alcance, casos límite, textos que leerá el usuario, qué queda
fuera, el tamaño y si es sensible. Numeradas (`P1`, `P2`…), cada una con tu
recomendación y su razón (`.claude/agents/leader.md` › Con el humano). Las
rondas que hagan falta, todas antes de construir. Para apretar un plan,
`grilling`.

- **Alcance:** lo que pide el `acceptance`, entero. Lo futuro va a «Fuera de
  alcance» o a una `D<n>`. No lo partas por miedo al contexto: una copia con
  sus pruebas puede con una feature entera.
- **Si algo parece grande,** pregúntate qué haría falta para tenerlo mañana y
  apunta lo que estorba: casi siempre es una prueba que falta, y esa va primero.

## 4. Con su «sí», escríbelo

Pon el `size` en la feature y escribe `specs/<name>/plan.md`:

```markdown
# Plan — F-<id> (<name>)

## Decisiones, confirmadas AAAA-MM-DD
- Objetivo: <qué se quiere conseguir y qué problema resuelve>
- Sensible: <sí | no>
- <lo decidido>
- Fuera de alcance: <…>

## Plan
- Cambios: <archivo> → <qué cambia>
- Tests: <qué regla y qué borde cubre cada uno; la propiedad si vale para toda entrada>
- Interfaz pública: <antes → después, si cambia>
- Paralelo: esquema <sí | no>; zonas <carpetas>; depende de <F-… | nada>
```

**medium:** añade «Diseño», con lo que ya averiguaste y nada más: `Leído`
(`archivo:línea` → qué importa), `Solución` (firmas, nombres, tipos, la consulta),
`Por qué así`, `Descartado` y `Trampas`; lo que dejes abierto, «a criterio del
implementer».

**large:** escribe tú `specs/<name>/spec.md` (como mucho 150 líneas): Objetivo;
Requisitos (`R1 — comportamiento verificable → test`); Diseño (lo mismo que en
medium, más los archivos por requisito y los contratos nuevos con sus tipos);
Tareas (`T1 — paso (R<n>)`). Escribe según decides, no al final.

**Sensible:** cuando él diga «aprobado» al plan o al spec, añade
`Aprobado por el humano: AAAA-MM-DD` en las decisiones. Sin esa línea,
`herdr-feature.sh` no lo lanza.

## 5. Enseñarle un spec

En el chat, entero y en lenguaje llano, nunca solo la ruta ni un resumen; sin
nombres de tests. En este orden: qué significa aprobarlo y qué deja fuera; qué
entrega; los requisitos por tema, cada uno con su regla, sus bordes y los
textos literales; qué cambia en la interfaz y en los datos; el diseño y lo
descartado, con su porqué; cómo se verifica, de qué depende y qué queda fuera;
al final, las preguntas. Si cambia por lo que pidió, se le envía otra vez
entero, diciendo antes qué cambió.

## 6. Listo

Pon la feature `ready`, haz commit en el home del plan (y del spec) y de la
cola, y sigue con la skill `lanzar`. Un cambio trivial no entra en la cola: se
lanza con su descripción. Una investigación se lanza con su plan.
