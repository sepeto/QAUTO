"""vista/plan.py — pantalla 06 del deck: qué se va a probar, y de dónde salió.

Esta sección estrena un patrón que el resto puede reutilizar: **una sección
puede tener más de una fuente, en orden de preferencia, y siempre declara de
cuál está tirando.**

Vino de un hecho medido: los runs comparten un 98 % de su estructura, pero un
artefacto entero puede faltar. Exigir `plan.json` dejaría la pantalla en blanco
para todos los análisis anteriores al contrato — cuando la información sí está,
repartida entre los recorridos y los resultados.

  1ª fuente · `plan.json`      — el plan tal y como se declaró. Sirve durante el
                                 run y distingue lo planificado de lo ejecutado.
  2ª fuente · derivada         — se reconstruye leyendo `journeys.json` y
                                 `resultados.json`. No inventa nada: son datos
                                 escritos, leídos de otro sitio. Se declara.

Lo que NO se hace: parsear `plan.md`. Sacar estructura de prosa es frágil y
rompería la regla 4 (todo artefacto se valida al escribir).
"""
from __future__ import annotations

from . import (Contexto, encabezado, esc, hueco, leer_artefacto,
               motivo_de_espera, vacia)

REQUIERE = ("pruebas", "pruebas[].id", "pruebas[].recorrido")
APROVECHA = ("objetivo", "profundidad", "pruebas[].titulo", "pruebas[].hero",
             "pruebas[].variaciones", "pruebas[].casos_limite",
             "pruebas[].origen", "pruebas[].estado", "pruebas[].motivo")

_ESTADO = {
    "planificada": ("e-gris", "planificada"),
    "en_curso":    ("e-aviso", "en curso"),
    "ejecutada":   ("e-bien", "ejecutada"),
    "descartada":  ("e-serio", "descartada"),
}

_ORIGEN = {
    "explorador":  ("e-gris", "del explorador"),
    "peticion":    ("e-critico", "pedida en caliente"),
    "calibracion": ("e-gris", "de la calibración"),
    "manual":      ("e-gris", "manual"),
}


def _derivar(ctx: Contexto) -> tuple[dict | None, str]:
    """Reconstruye el plan leyendo los recorridos y lo que se ejecutó."""
    recorridos = leer_artefacto(ctx.run_dir, "journeys.json") if ctx.run_dir else None
    resultados = leer_artefacto(ctx.run_dir, "resultados.json") if ctx.run_dir else None
    if not recorridos and not resultados:
        return None, ""

    ejecutados = {r.get("test"): r for r in ((resultados or {}).get("resultados") or [])}
    pruebas = []
    for j in ((recorridos or {}).get("journeys") or []):
        rid = j.get("id")
        eje = ejecutados.pop(rid, None)
        pruebas.append({
            "id": rid, "recorrido": rid,
            "titulo": j.get("titulo"),
            "hero": bool(j.get("hero")),
            "variaciones": len(j.get("pasos_bdd") or []) or None,
            "casos_limite": False,
            "origen": "explorador",
            "estado": "ejecutada" if eje else "planificada",
        })
    # lo que se ejecutó sin estar entre los recorridos: también es plan
    for rid, eje in ejecutados.items():
        pruebas.append({
            "id": rid, "recorrido": rid, "titulo": eje.get("titulo"),
            "hero": bool(eje.get("hero")), "variaciones": None,
            "casos_limite": False, "origen": "manual", "estado": "ejecutada",
        })
    if not pruebas:
        return None, ""
    return {"esquema": 1, "pruebas": pruebas}, (
        "reconstruido a partir de los recorridos y de lo que se ejecutó, "
        "porque este análisis es anterior al artefacto «plan.json»")


def seccion(datos, ctx: Contexto) -> str:
    """Contrato de sección: `datos` es plan.json ya validado, o None."""
    derivado = ""
    if datos is None:
        datos, derivado = _derivar(ctx)

    if datos is None:
        return vacia("Plan de pruebas", "Todavía no hay plan de pruebas",
                     motivo_de_espera("plan", ctx),
                     "Tampoco hay recorridos ni resultados de los que "
                     "reconstruirlo.")

    pruebas = datos.get("pruebas") or []
    if not pruebas:
        return vacia("Plan de pruebas", "El plan está vacío",
                     "«plan.json» existe pero no declara ninguna prueba.")


    filas = []
    for p in pruebas:
        est_clase, est_texto = _ESTADO.get(p.get("estado"), ("e-gris", p.get("estado") or "—"))
        ori = _ORIGEN.get(p.get("origen"))
        chip_origen = f'<span class="p {ori[0]}">{esc(ori[1])}</span>' if ori else ""
        motivo = p.get("motivo")
        nota = (f'<span class="co">{esc(motivo)}</span>' if motivo else "")
        var = p.get("variaciones")
        filas.append(f"""
<tr>
  <td><span class="qu">{esc(p.get('titulo') or p.get('recorrido'))}</span>
      <span class="co">{esc(p.get('id'))}</span>{nota}</td>
  <td>{'<span class="p e-critico">crítico</span>' if p.get('hero') else ''}</td>
  <td class="mini2">{var if var is not None else '—'}</td>
  <td class="mini2">{'sí' if p.get('casos_limite') else '—'}</td>
  <td>{chip_origen}</td>
  <td><span class="p {est_clase}">{esc(est_texto)}</span></td>
</tr>""")

    n_criticos = sum(1 for p in pruebas if p.get("hero"))
    n_peticion = sum(1 for p in pruebas if p.get("origen") == "peticion")
    n_descartadas = sum(1 for p in pruebas if p.get("estado") == "descartada")

    resumen = f"{len(pruebas)} pruebas"
    if n_criticos:
        resumen += f" · {n_criticos} sobre recorridos críticos"
    if n_peticion:
        resumen += f" · {n_peticion} pedidas en caliente"
    if n_descartadas:
        resumen += f" · {n_descartadas} descartadas"

    aviso = ""
    if n_descartadas:
        aviso = ('<div class="aviso">Hay pruebas <b>descartadas</b>. Siguen en la '
                 "lista, con su motivo: una prueba que se cae del plan es "
                 "información, no un hueco que tapar.</div>")

    return (encabezado(
        "Plan de pruebas", esc(resumen),
        esc(derivado) if derivado else
        "«plan.json», el plan tal y como lo declaró el Probador.",
        derivada=bool(derivado))
        + f"""
{aviso}
<div class="rueda"><table class="plan">
  <thead><tr><th>Prueba</th><th></th><th>Pasos</th><th>Casos límite</th>
    <th>Origen</th><th>Estado</th></tr></thead>
  <tbody>{''.join(filas)}</tbody>
</table></div>
""")
