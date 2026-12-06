# Lecciones

> Trampas, callejones sin salida y decisiones que no se deducen del código.
> Léelo antes de «arreglar» algo que parece raro: puede que ya se intentó, o
> que esté así a propósito. Lo escribe el leader al cerrar una feature, solo
> si enseña algo que sirve más allá de ella, en una entrada de una o dos
> líneas. Los ids no se reutilizan, porque otros docs y el código los citan.

## Callejones sin salida

_Ninguno todavía._

## Trampas

_Ninguna todavía._

## Decisiones que no se reabren sin motivo

_Ninguna todavía._

## Lo que el agente no logró

> Lo que un agente intentó y no consiguió, para saber dónde no fiarse de él.
> Lo anota la skill `integrar`.

`- <fecha> · <tarea> · <modelo> · <la prueba que falló>`

## Formato

`- **CS-<n>** · <qué no hacer, por qué falla y qué hacer en su lugar> (F-<id>)`,
y lo mismo con `Bug-<n>` para una trampa y `ADR-<n>` para una decisión. Una o
dos líneas por entrada. Un `Bug-<n>` nuevo acaba con «Debió pillarlo:
<adversary | reviewer | ui_reviewer | init.sh | lint.sh>».
