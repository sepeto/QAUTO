---
name: qauto
description: Audita una web y entrega un informe con credibilidad — verde, rojo y cuánto te lo puedes creer — más un informe legible para público mixto. Un Director determinista conduce ocho fases, con solapes explícitos para no esperar; los especialistas aportan criterio. Usar cuando se pida auditar/QA de una web autorizada.
---

# QAuto — auditoría con credibilidad, sin esperas

Un equipo de especialistas audita una web y, en vez de decir solo «bien o mal»,
dice **cuánto te lo puedes creer**. El **Director** (runtime determinista) conduce;
los **especialistas** (agentes) resuelven lo que exige criterio. El
**informe legible** es parte del pipeline y el run se **conduce en paralelo**.

## Las reglas de la casa (no se negocian)

1. **Una sola numeración**: fases-de-run 1–8 (con 4.1/4.2). Nunca otra serie.
2. **Un solo Director**: `python -m qauto ejecutar --fase N` abre/cierra. Ningún agente abre o cierra fases. Los solapes también los abre él (`--solapar`) y quedan en el journal.
3. **Determinista → runtime; criterio → agente.**
4. **Todo artefacto se valida al escribir**: `python -m qauto artefacto ...` o no se escribe.
5. **Ninguna fase se declara hecha sin su artefacto real.**
6. **Degradación declarada, nunca estimada**: sin motor → ⚪ con motivo.
7. **Credenciales por referencia** (variable de entorno), nunca en claro.

## Antes de arrancar

```bash
cd runtime               # el paquete qauto vive aquí
python -m qauto doctor --json        # semáforo de entorno
python -m qauto plan --run-dir <RUN> # fase → agente → artefacto → puerta → solape
```

El run vive en `qauto-pruebas/<slug>/<fecha>/`. Crea el estado:
`python -m qauto estado crear --run-dir <RUN> --objetivo <URL> --preset <clase> --profundidad <nivel>`.

## El pipeline

- **Fase 1 · Preparativos** — `doctor`, idioma, permisos, credenciales por
  referencia → `python -m qauto ejecutar --fase 1 --run-dir <RUN>`. Arranca ya el
  informe vivo: `python -m qauto relato --run-dir <RUN> --provisional`.
- **Minuto 0, en paralelo**: Cartógrafo (2) + Auditor (4.2, abierto con
  `python -m qauto ejecutar --fase 4.2 --solapar --run-dir <RUN>`) + avanzadilla
  del hero (un Probador, `_parcial/hero.json`).
- **Fase 2 · Cartógrafo** (`qauto-cartografo`) → `artefacto --nombre mapa` → `ejecutar --fase 2`.
- **Fase 3 · Explorador** (`qauto-explorador`) — se le dice **antes** el umbral
  de la puerta (profundo/exhaustivo: journeys ≥ 50 % de los estados del mapa) →
  `artefacto --nombre journeys` → `ejecutar --fase 3`.
- **Fase 4.1 · Probadores por lotes** (`qauto-probador`) — brief común en
  `<RUN>/_brief/probadores.md`; cada lote escribe `_parcial/<lote>.json`;
  `python -m qauto fusionar --run-dir <RUN>` los une validados y sin ids
  duplicados → `ejecutar --fase 4.1`.
- **Fase 4.2 · Auditoría** (`qauto-auditor`) — solapada desde el minuto 0:
  `python -m qauto medida --eje {seguridad,seo,carga}`; axe desde el driver →
  `ejecutar --fase 4.2` (cierra sin esperar a 2, 3 ni 4.1).
- **Fase 5 · Abogado del Diablo** (`qauto-abogado-del-diablo`) — en cuanto hay
  un hallazgo grave: `ejecutar --fase 5 --solapar`; por hallazgo, 4 lentes en
  paralelo. Cierra (`ejecutar --fase 5`) cuando 4.1 y 4.2 están cerradas.
- **Fase 6 · Notas e Informe** — jueces por lote según llegan los parciales;
  `python -m qauto juicio` pondera; Evaluador; `artefacto --nombre auditoria`;
  el Cronista escribe `relato.json` con la skill **`qauto-informe`**
  (`artefacto --nombre relato`); `python -m qauto dashboard` → `ejecutar --fase 6`
  (exige el relato y genera `informe/index.html`).
- **Fase 7 · Examen a Ciegas** (`qauto-respondedor-ciego` + `qauto-juez`) → `ejecutar --fase 7`.
- **Fase 8 · Cronista** (`qauto-cronista`) — retrospectiva; coste real si el
  harness lo expone, «sin instrumentar» si no → `ejecutar --fase 8` (deja el
  relato `provisional: false` y regenera el informe legible). Luego
  `python -m qauto estado cerrar-run --run-dir <RUN>`.

El detalle de la conducción en paralelo está en `.claude/commands/qauto-run.md`.

## Credibilidad

Cada test sale con **cinco métricas ancladas**: `credibilidad`, `impacto`,
`claridad` (fijas) + dos del preset. El juez pone las métricas citando el anclaje
**literal** de su banda; `python -m qauto juicio` pondera. Un verde con
credibilidad baja abre el informe en «Pasan, pero no me los creería».

## Cierre y seguridad

- `python -m qauto validar --todo --run-dir <RUN>` antes de publicar.
- `python -m qauto secretos --run-dir <RUN>` (con `QAUTO_SECRETO`) debe dar cero.
- `python verificar.py` comprueba que el sistema no miente sobre sí mismo.

La consola (ventana al motor) es opcional y no cambia nada de lo anterior: si
cae, el run termina igual.
