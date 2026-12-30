---
name: qauto-informe
description: Cómo se redacta relato.json, el texto del informe de QAuto (veredicto, ideas clave, recorridos, hallazgos por tema y qué se hizo en cada fase), para que lo entienda cualquiera. La usan el Cronista y el Director en las fases 6 y 8.
---

# El texto del informe

`informe/index.html` se construye solo con los ficheros del run: pruebas, capturas,
vídeos, notas, debate y fases. Tú escribes lo que el código no puede: **qué significa**.

## Reglas de redacción

1. **Veredicto**: una `frase` que se entienda sola y, como mucho, 2 `parrafos` cortos.
2. **Ideas clave**: entre 3 y 6. `titulo` de menos de 8 palabras y `texto` de 1 o 2
   frases. Ordenadas por lo que más importa para decidir.
3. **Recorridos** (`flujos`): uno por prueba. `nombre` como lo diría quien usa la web y
   `resumen` de una línea.
4. **Hallazgos por tema** (`grupos_hallazgos`): una frase por tema y una por hallazgo.
   El `id` es el de `auditoria.json`.
5. **Fases** (`fases`): qué se hizo en **esta** auditoría, de 1 a 3 frases por fase,
   con hechos y cifras de este run. La página ya explica en qué consiste cada una.
6. **Correcciones** (`correcciones_jueces`): qué cambió en el informe gracias al
   abogado, al juez o al examen. Si no cambió nada, lista vacía.
7. **Palabras normales.** Los tecnicismos (códigos, selectores, rutas internas) solo en
   `detalle`. Frases cortas, sin adornos.
8. **Nada inventado.** Lo que no se comprobó se dice (`no_evaluado`).

Estados: `pasa`, `aviso`, `falla`, `pend`, `no_evaluado`.
Severidades: `critica`, `alta`, `media`, `baja`.

## El fichero

```json
{
  "esquema": 1,
  "titulo": "Nombre de la web · qué es",
  "provisional": true,
  "veredicto": {"estado": "aviso", "frase": "Una frase.", "parrafos": ["Corto."]},
  "ideas_clave": [{"estado": "falla", "titulo": "Menos de ocho palabras", "texto": "Una o dos frases."}],
  "flujos": [{"test": "id de la prueba", "nombre": "Comprar un producto", "resumen": "Una frase.", "pasos": {}}],
  "grupos_hallazgos": [{"tema": "Tema", "idea": "Una frase.", "items": [
    {"id": "H1", "severidad": "alta", "titulo": "Corto", "idea": "Una frase sin jerga.", "detalle": "Lo técnico."}]}],
  "fases": {"2": "Se encontraron 9 pantallas; ninguna pedía permisos especiales."},
  "correcciones_jueces": ["El examen vio que el contador era de 7 y no de 6. Se corrigió."]
}
```

El contrato completo es `runtime/contracts/relato.schema.json`. No admite campos extra.

```bash
cd runtime
python -m qauto artefacto --nombre relato --run-dir <RUN> --desde relato.json  # valida y escribe
python -m qauto relato --run-dir <RUN>                                          # genera la página y avisa de la jerga
```

Corrige los avisos antes de cerrar la fase 8.
