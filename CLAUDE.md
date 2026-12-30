# QAuto — instrucciones para el agente que abre esta carpeta

QAuto audita una web y no dice solo «bien o mal»: dice **cuánto te lo puedes
creer**. Un Director determinista (código, no IA) conduce ocho fases;
especialistas (subagentes) aportan el criterio que el código no puede.

La carpeta es autocontenida: no necesitas contexto previo.

## Cómo arrancar un run

1. Sitúate en `runtime/`.
2. Comprueba el entorno: `python -m qauto doctor --json`. Si falta Chrome o
   Playwright, para y di cómo instalarlo (está en `README.md`).
3. Pregunta **la URL** y **el nivel**: `estandar`, `profundo` (recomendado si no
   hay preferencia) o `exhaustivo`. No asumas el nivel.
4. Confirma que el usuario tiene permiso para auditar esa web.
5. Conduce el run con `/qauto-run` (terminal) o `/qauto-web` (consola en
   `http://127.0.0.1:8765/`).

Los runs viven en `qauto-pruebas/<slug>/<fecha>/`, en la raíz de este proyecto.
Git los ignora: llevan datos de las webs auditadas.

## Las reglas de la casa (no se negocian)

1. **Una sola numeración**: fases-de-run 1–8 (con 4.1/4.2). Nunca otra serie.
2. **Un solo Director**: `python -m qauto ejecutar --fase N` abre y cierra cada
   fase. Ningún agente lo hace por su cuenta. Los solapes también los abre él,
   con `--solapar`, y quedan registrados.
3. **Determinista → runtime; criterio → agente.**
4. **Todo artefacto se valida al escribir**: `python -m qauto artefacto ...` o no
   se escribe.
5. **Ninguna fase se declara hecha sin su artefacto real.**
6. **Degradación declarada, nunca estimada.** Si falta un motor se marca ⚪ con el
   motivo; nunca se inventa una cifra.
7. **Credenciales por referencia, nunca en claro.** La contraseña llega en la
   variable `QAUTO_SECRETO`. Nunca la pidas por el chat ni la escribas en un
   fichero.

## La capa de vista

Toda pantalla de la consola vive en `runtime/qauto/vista/` y cumple:

```python
def seccion(datos, ctx) -> str
```

- `datos` es el artefacto ya validado **o `None`** si todavía no existe. `None` es
  un caso normal: la sección devuelve `vista.hueco(motivo)`.
- Cada módulo declara `REQUIERE` y `APROVECHA`: qué campos necesita y cuáles usa
  si están.
- Todo el CSS sale de `tema.py`.

## Informes

- `<RUN>/informe/index.html` — el legible: veredicto, ideas clave, flujos con
  vídeo y hallazgos por tema. Se redacta con la skill `qauto-informe`.
- `<RUN>/index.html` — el completo, con todas las pruebas.

Los dos **enlazan** capturas y vídeos: para compartirlos se envía la carpeta del
run, no el HTML suelto.

## Coste en tokens

`coste_eur` y `tokens` valen `null` cuando no se han podido medir. Se lee como
«no medido», nunca como «gratis».

## Cierre y verificación

- `python -m qauto validar --todo --run-dir <RUN>`
- `python -m qauto secretos --run-dir <RUN>` → cero coincidencias
- `python verificar.py`, desde la raíz, si has tocado código

## Dónde mirar

- `.claude/skills/qauto/SKILL.md` — el pipeline, fase por fase.
- `.claude/commands/qauto-run.md` — la conducción en paralelo.
- `.claude/skills/qauto-informe/SKILL.md` — cómo se redacta el informe legible.
- `.claude/agents/` — el criterio de cada especialista.
- `runtime/contracts/` — el esquema de cada artefacto.
