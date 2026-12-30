---
name: qauto
description: Audita una web autorizada y entrega un informe que dice qué funciona, qué falla y cuánto te puedes fiar de cada resultado. Un Director determinista conduce ocho fases y los especialistas aportan el criterio. Usar cuando se pida auditar o hacer QA de una web.
---

# QAuto — auditoría con credibilidad

El **Director** (código) conduce; los **especialistas** (agentes) resuelven lo que
exige criterio. La conducción, paso a paso, está en `.claude/commands/qauto-run.md`.

## Las reglas de la casa (no se negocian)

1. **Una sola numeración**: fases 1–8 (con 4.1 y 4.2).
2. **Un solo Director**: `python -m qauto ejecutar --fase N` abre y cierra. Ningún agente lo hace.
3. **Determinista → runtime; criterio → agente.**
4. **Todo artefacto se valida al escribir**: `python -m qauto artefacto ...`.
5. **Ninguna fase se declara hecha sin su artefacto real.**
6. **Lo que falta se declara, nunca se estima.**
7. **Credenciales por referencia** (`QAUTO_SECRETO`), nunca en claro.

## Las fases

| Fase | Quién | Qué deja |
|---|---|---|
| 1 · Preparativos | runtime | `estado.json`, `conocimiento/calibracion.json` |
| 2 · Mapa | `qauto-cartografo` | `mapa.json`, capturas |
| 3 · Recorridos | `qauto-explorador` | `journeys.json` |
| 4.1 · Pruebas | `qauto-probador` | `resultados.json`, `tests/`, vídeos |
| 4.2 · Medidas | `qauto-auditor` | `conocimiento/_bruto/` |
| 5 · Refutación | `qauto-abogado-del-diablo` | el debate, en cada hallazgo |
| 6 · Notas e informe | `qauto-juez`, `qauto-evaluador`, `qauto-cronista` | `auditoria.json`, `evaluacion.json`, `relato.json`, `informe/index.html` |
| 7 · Examen a ciegas | `qauto-respondedor-ciego`, `qauto-juez` | `_ciego/`, `examen.md` |
| 8 · Cierre | `qauto-cronista` | `retrospectiva.md` |

## El navegador

Todo se hace con **Playwright desde Python**, con un navegador limpio en cada script.
No uses un navegador con sesiones de la persona. Si la web pide entrar, la sesión se
guarda en `<RUN>/tests/state.json`: el informe nunca la enseña.

## Credibilidad

Cada prueba lleva tres métricas fijas (`credibilidad`, `impacto`, `claridad`) y las
del tipo de web **que le apliquen**. El juez cita literalmente la banda de
`conocimiento/calibracion.json`; `python -m qauto juicio` pondera.

## Repetir una auditoría

`python -m qauto anterior --run-dir <RUN>` da lo que hay que repetir.
`python -m qauto comparar --run-dir <RUN>` dice qué cambió. Un hallazgo solo consta como
arreglado si la prueba que lo demostraba se repitió y ahora pasa.
