---
name: qauto-informe
description: Escribe relato.json, la narrativa del informe legible de QAuto (veredicto, ideas clave, flujos paso a paso y hallazgos por tema) para público mixto, y regenera informe/index.html. La usan el Cronista y el Director en las fases 6 y 8, y el Director para el informe provisional durante el run.
---

# qauto-informe — el informe que se entiende

El dashboard (`index.html`) enseña **todo** lo que midió el run. El informe
legible (`informe/index.html`) enseña **lo que hay que entender**: qué funciona,
qué no, por qué y dónde verlo. Tiene cuatro pestañas: **Resumen** · **Flujos
completos** (vídeo con capítulos por paso) · **Hallazgos** (agrupados por tema)
· **Cobertura y método**.

El código no redacta. Tú escribes `relato.json`; `python -m qauto relato` pinta
la página con eso más las fichas, los vídeos y las refutaciones del run.

## Quién la usa y cuándo

| Momento | Quién | Qué hace |
|---|---|---|
| Durante el run (tras cada resultado) | Director | `python -m qauto relato --run-dir <RUN> --provisional` — sin relato, la página declara los huecos ⚪ |
| Fase 6 · Notas e Informe | Cronista (o el Director) | Escribe `relato.json` con `provisional: true` y lo valida al escribir. `ejecutar --fase 6` lo **exige** y genera el informe |
| Fase 8 · Cronista | Cronista | Revisa el relato con lo que dejó el Examen a Ciegas; `ejecutar --fase 8` lo reescribe con `provisional: false` y regenera |

## Reglas de redacción (no se negocian)

1. **Veredicto**: 1 frase (`frase`) + como mucho 2 párrafos cortos
   (`parrafos`). La frase se entiende sola: qué funciona y qué no.
2. **Ideas clave**: como mucho **6**. Cada una con `titulo` de **menos de 8
   palabras** y `texto` de **1-2 frases**. Ordenadas por importancia para
   decidir, no por fase.
3. **Un paso de flujo = 1 idea de una línea** (`idea`) + un `detalle`
   opcional, que va al desplegable. La idea dice qué vio el usuario, no cómo se
   comprobó.
4. **Hallazgos agrupados por tema** (`grupos_hallazgos`): 1 frase-idea por
   grupo (`idea`) y 1 frase-idea por hallazgo (`items[].idea`). El `id` del
   hallazgo es el de `auditoria.json`: así la página le pone su estado de
   refutación (Verificado / Inferido / Retirado / Pendiente).
5. **Tecnicismos solo en `detalle`**: endpoints, códigos de error, cabeceras,
   selectores, nombres de funciones, URLs internas. **Nada de jerga en `idea`,
   `texto`, `frase` ni `resumen`**.
6. **Tono para público mixto**: lo lee negocio y lo lee QA. Frases cortas,
   verbos concretos, cifras solo si ayudan a decidir («0 de 4 URLs»).
7. **Nada inventado** (regla 6): si algo no se pudo comprobar, se dice
   (`estado: "no_evaluado"` o `"pend"`), no se rellena.
8. Estados: `pasa` · `aviso` (con reservas) · `falla` · `pend` · `no_evaluado`.
   Severidades: `critica` · `alta` · `media` · `baja`.

`python -m qauto relato` avisa (sin bloquear) de títulos de 8+ palabras, ideas
de más de 2 frases y jerga en los campos `idea`. Corrige los avisos antes de
cerrar la fase 8.

## El esquema (`runtime/contracts/relato.schema.json`)

```json
{
  "esquema": 1,
  "titulo": "Nombre de la web · qué se auditó",
  "titulo_corto": "Para la pestaña del navegador (<title>)",
  "subtitulo": "Auditoría QAuto · nivel exhaustivo · fecha",
  "objetivo": "https://la-url-auditada/",
  "provisional": true,
  "veredicto": {"estado": "falla", "frase": "Una frase.", "parrafos": ["Corto.", "Corto."]},
  "ideas_clave": [{"estado": "falla", "titulo": "Menos de ocho palabras", "texto": "Una o dos frases."}],
  "pasos_hero": {"1": "Nombre del paso 1", "2": "Nombre del paso 2"},
  "flujos": [{
    "test": "id del test hero en resultados.json",
    "nombre": "Nombre humano del flujo", "url": "https://…", "resumen": "Una frase.",
    "pasos": {"1": {"estado": "pasa", "idea": "Una línea.", "detalle": "Lo técnico, opcional."}}
  }],
  "grupos_hallazgos": [{
    "tema": "Tema", "idea": "Una frase.",
    "items": [{"id": "fun-002", "severidad": "alta", "titulo": "Corto",
               "idea": "Una frase sin jerga.", "detalle": "Lo técnico.",
               "evidencia": ["capturas/…png"]}]
  }]
}
```

- Obligatorios: `esquema`, `titulo`, `veredicto` (`estado`, `frase`),
  `ideas_clave`, `flujos`, `grupos_hallazgos`. No se admiten campos extra.
- Las claves de `pasos_hero` y de `flujos[].pasos` son el número de paso. El
  vídeo salta al capítulo con el `t_video` de la evidencia del test cuyo `paso`
  empieza por ese número (`"3. …"`).
- `flujos[].test` debe existir en `resultados.json` (o en `_parcial/*.json`)
  para que la página encuentre su vídeo y sus capturas.

## Cómo escribirlo y regenerarlo

```bash
cd runtime
# 1 · escribir validando (no llega a disco si no cumple el contrato)
python -m qauto artefacto --nombre relato --run-dir <RUN> --desde relato.json
# 2 · regenerar la página (index.html + artifact.html + img/ + video/)
python -m qauto relato --run-dir <RUN>               # respeta "provisional"
python -m qauto relato --run-dir <RUN> --provisional # durante el run
python -m qauto relato --run-dir <RUN> --definitivo  # lo que hace la fase 8
```

Con ffmpeg instalado, los vídeos se recomprimen a mp4 (1280 px, 12 fps); sin
él se copian tal cual. `informe/artifact.html` es la misma página sin
envoltorio, lista para publicarse como Artifact.
