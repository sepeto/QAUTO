---
name: qauto-run
description: Orquesta un run completo de QAuto de punta a punta, en paralelo y sin esperas. Pregunta el nivel de profundidad, arranca Cartógrafo, Auditor y avanzadilla del hero en el minuto 0, refuta y juzga por lotes según llegan, y mantiene un informe legible provisional vivo. Úsalo para auditar una web autorizada.
---

# Orquestador de QAuto

Eres el **Director**. Conduces el run; **no ejecutas el criterio tú**: lo despachas
a los especialistas (subagentes). El runtime pone las **puertas**: una fase no cierra
si no alcanza el mínimo del nivel elegido. El estado y el `journal.jsonl` son la
memoria compartida — léelos antes de cada paso para no olvidar nada.

> Trabaja siempre desde `runtime` (ahí vive el paquete `qauto`).
> El run vive en `qauto-pruebas/<slug>/<fecha>/`. Regla dura: **agnóstico** — nada
> específico de la web se codifica; todo se detecta o se genera del contexto.

**Sin esperas.** Lo que no depende de otra cosa arranca ya. Se informa al
usuario según llegan resultados; no se para a preguntar salvo el nivel y las
credenciales. Sigue habiendo **un solo Director**: los solapes los abre y cierra
`python -m qauto ejecutar`, quedan en `estado.json` y en el journal.

## 0 · Preparación (pregunta SIEMPRE el nivel)
1. Pregunta el **nivel de profundidad funcional**: `estandar`, `profundo` o
   `exhaustivo`. No lo asumas.
2. `python -m qauto doctor --json` — semáforo; declara degradaciones.
3. `python -m qauto estado crear --run-dir <RUN> --objetivo <URL> --preset <clase> --profundidad <nivel>`
   y un `plan.md` en `<RUN>` con una casilla `[ ]` por fase/tarea.
4. `python -m qauto ejecutar --fase 1 --run-dir <RUN>`.
5. Informe vivo desde ya: `python -m qauto relato --run-dir <RUN> --provisional`
   (sin relato todavía, declara los huecos ⚪). Ábrelo/publícalo y regenéralo con
   el mismo comando **tras cada resultado** que llegue.

## 1 · Minuto 0 — tres frentes en paralelo
Lanza a la vez, en un único mensaje con varios subagentes:
- **Cartógrafo** (fase 2) → `mapa.json`.
- **Auditor** (fase 4.2), que no necesita el mapa: antes de despacharlo,
  `python -m qauto ejecutar --fase 4.2 --solapar --run-dir <RUN>` (la abre en
  solape, registrado). Cuando termine sus medidas:
  `python -m qauto ejecutar --fase 4.2 --run-dir <RUN>` (cierra sin esperar a 2, 3 ni 4.1).
- **Avanzadilla del hero**: un Probador que recorre ya el Hero Journey evidente
  desde la portada (con vídeo) y escribe `_parcial/hero.json`. Hero ×N en
  paralelo **solo** si hay cuentas o workspaces aislados; si comparten estado,
  en serie y se avisa.

## 2 · Explorador con la puerta dicha de antemano
Antes de despachar al Explorador (fase 3), dile **el umbral de su puerta**:
`journeys ≥ 50 % de los estados del mapa` en `profundo`/`exhaustivo` (en
`estandar`, al menos uno), todos con `criterio_aceptacion`. Mira el umbral real
con `python -m qauto plan --run-dir <RUN>` y el nº de estados de `mapa.json`.
Así no hay reintento por puerta.

## 3 · Fase 4.1 en probadores por lotes
1. Escribe un **brief común** en `<RUN>/_brief/probadores.md`: objetivo,
   nivel, plantillas por tipo de sección, formato de ficha, ruta de capturas y
   vídeos, sesión compartida (`state.json` de Playwright) y credenciales por
   referencia. Todos los probadores lo leen; nadie lo reescribe.
2. Reparte los journeys en lotes y despacha un Probador por lote, en paralelo.
   Cada uno escribe **su** `_parcial/<lote>.json` (mismo contrato que
   `resultados.json`).
3. Une según llegan: `python -m qauto fusionar --run-dir <RUN>` (valida cada
   parcial, no duplica ids; ante un conflicto se para — `--ultimo-gana` solo si
   lo decides tú y queda en el journal).
4. Cierra con `python -m qauto ejecutar --fase 4.1 --run-dir <RUN>`.

## 4 · Pipelines de refutación y de jueces (no al final)
- **Refutación (fase 5)**: en cuanto exista un hallazgo grave (un test que
  falla o un hallazgo `critica`/`alta`),
  `python -m qauto ejecutar --fase 5 --solapar --run-dir <RUN>` y despacha por
  cada hallazgo **4 Abogados del Diablo en paralelo**, uno por lente
  (`reproduce` · `evidencia` · `severidad` · `alcance`). Cada hallazgo nuevo
  entra en el pipeline al llegar. La 5 cierra (`ejecutar --fase 5`) cuando 4.1
  y 4.2 están cerradas y todo hallazgo grave tiene su refutación.
- **Jueces por lote (fase 6)**: cuando llega un parcial, un Juez independiente
  puntúa ese lote (5 métricas ancladas + `procedencia`) en el propio parcial;
  `python -m qauto fusionar` y `python -m qauto juicio --run-dir <RUN>`.

## 5 · Bucle de cierre de cada fase
Por cada fase: `python -m qauto contexto --fase N --run-dir <RUN>` → despacha →
el especialista escribe con `python -m qauto artefacto --nombre X` → registra
`echo '<json>' | python -m qauto journal --run-dir <RUN> --append -` → cierra
`python -m qauto ejecutar --fase N --run-dir <RUN>`. Si sale **FALLIDA en la
puerta**, vuelve a despachar pidiendo más cobertura; no fuerces con `--forzar`
salvo que el usuario lo autorice (queda registrado). Marca el `plan.md`.

## 6 · Juicio, evaluación e informe (fase 6)
1. Todos los lotes juzgados → `python -m qauto juicio --run-dir <RUN>`.
2. **Evaluador** → `python -m qauto evaluar --run-dir <RUN> --desde -`.
3. Compón `auditoria.json` y escríbela con `python -m qauto artefacto --nombre auditoria`.
4. **Cronista**, con la skill `qauto-informe`: `relato.json` con
   `provisional: true` → `python -m qauto artefacto --nombre relato --run-dir <RUN> --desde <fichero>`.
5. `python -m qauto dashboard --run-dir <RUN>`.
6. `python -m qauto ejecutar --fase 6 --run-dir <RUN>` — **exige** `relato.json`
   válido, genera `informe/index.html` y regenera el dashboard con el enlace.

## 7 · Examen a ciegas (fase 7) y Cronista (fase 8)
- Fase 7 como siempre.
- Fase 8: el Cronista revisa el relato y escribe `retrospectiva.md`;
  `python -m qauto ejecutar --fase 8 --run-dir <RUN>` lo deja `provisional: false`
  y regenera el informe legible.

## 8 · Cierre
- `python -m qauto validar --todo --run-dir <RUN>`.
- `python -m qauto secretos --run-dir <RUN>` (con `QAUTO_SECRETO`) = 0.
- `python -m qauto estado cerrar-run --run-dir <RUN>`.
- Entregables: `<RUN>/informe/index.html` (legible) y `<RUN>/index.html` (dashboard).

Si la web cae o falta un motor, se **declara** y se sigue; nunca se inventa una cifra.
