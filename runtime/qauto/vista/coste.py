"""vista/coste.py — cuánto costó el análisis, fase a fase.

Esta pantalla existe pegada a una regla incómoda: **el harness no sabe cuánto
gastó de verdad**. `coste_eur` y `tokens` valen `null` en todos los artefactos y
la regla 6 prohíbe rellenar ese hueco con una cifra inventada.

La salida es separar dos cosas que suelen ir mezcladas:

  · **lo medido** — segundos, bytes leídos de la red, bytes de artefacto
    escritos, peticiones HTTP. Todo eso es real y se puede comprobar.
  · **lo estimado** — los tokens, y por tanto el dinero.

Y hacer visible el método, para que la estimación se pueda rehacer con otros
supuestos en vez de tener que creérsela. Una estimación cuyo método no se ve es
indistinguible de un número inventado, que es justo lo que la regla 6 persigue.
"""
from __future__ import annotations

from . import Contexto, encabezado, esc, hueco, vacia
from . import glosario as g

REQUIERE = ("es_estimacion", "metodo", "fases")
APROVECHA = ("tarifa", "supuestos", "total_estimado_usd", "aviso",
             "fases[].medido", "fases[].estimado", "fases[].confianza",
             "fases[].nota")

_NATURALEZA = {
    "determinista": ("e-bien", "código",
                     "lo hace Python: no pasa nada por el modelo"),
    "orquestacion": ("e-serio", "criterio",
                     "todo pasa por el modelo: es donde está el gasto"),
    "mixta":        ("e-aviso", "mixta",
                     "el trabajo pesado lo hace el código; el modelo decide"),
    "no_ejecutada": ("e-gris", "no ejecutada", "no se llegó a correr"),
}

_CONFIANZA = {
    "alta":    ("e-bien", "confianza alta"),
    "media":   ("e-aviso", "confianza media"),
    "baja":    ("e-serio", "confianza baja"),
    "ninguna": ("e-gris", "sin estimar"),
}


def _dinero(v) -> str:
    if v is None:
        return '<span style="color:var(--tinta-3)">—</span>'
    if v == 0:
        return '<b style="color:var(--estado-bien)">0</b>'
    return f"<b>${v:.3f}</b>"


def _cifra(v, sufijo="") -> str:
    if v is None:
        return '<span style="color:var(--tinta-3)">—</span>'
    if isinstance(v, int) and v >= 1000:
        return f"{v:,}".replace(",", ".") + sufijo
    return f"{v}{sufijo}"


def seccion(datos, ctx: Contexto) -> str:
    """Contrato de sección: `datos` es coste.json ya validado, o None."""
    if datos is None:
        return vacia(
            "Coste del análisis",
            "Este análisis no trae estimación de coste",
            "No existe «coste.json» en la carpeta del run.",
            "El coste real sigue sin instrumentar en todos los análisis: el "
            "harness no expone de forma fiable el consumo de tokens, así que "
            "«coste_eur» vale null en vez de 0. Que no haya estimación no "
            "significa que el análisis fuera gratis, significa que nadie la hizo.")

    fases = datos.get("fases") or []
    tarifa = datos.get("tarifa") or {}
    total = datos.get("total_estimado_usd")

    # ── el aviso, arriba del todo y sin escapatoria ─────────────────────────
    cabecera = (
        '<div class="aviso" style="border-left:3px solid var(--estado-aviso)">'
        "<b>Esto es una estimación, no una medición.</b> "
        + esc(datos.get("aviso") or "") + "</div>")

    # ── el total y de dónde sale ────────────────────────────────────────────
    ejecutadas = [f for f in fases if f.get("naturaleza") != "no_ejecutada"]
    pendientes = [f for f in fases if f.get("naturaleza") == "no_ejecutada"]
    deterministas = [f for f in ejecutadas if f.get("naturaleza") == "determinista"]

    seg = sum((f.get("medido") or {}).get("segundos") or 0 for f in fases)
    peticiones = sum((f.get("medido") or {}).get("peticiones_http") or 0 for f in fases)
    leidos = sum((f.get("medido") or {}).get("bytes_leidos") or 0 for f in fases)
    t_in = sum((f.get("estimado") or {}).get("tokens_entrada") or 0 for f in fases)
    t_out = sum((f.get("estimado") or {}).get("tokens_salida") or 0 for f in fases)

    resumen = f"""
<div class="rej" style="grid-template-columns:repeat(auto-fill,minmax(178px,1fr))">
  <div class="tj" style="cursor:default"><div class="cf">
    <span class="v">{('$%.2f' % total) if total is not None else '—'}</span>
    <div class="k">coste estimado</div></div></div>
  <div class="tj" style="cursor:default"><div class="cf">
    <span class="v">{_cifra(round(seg, 1))} s</span>
    <div class="k">tiempo de reloj · medido</div></div></div>
  <div class="tj" style="cursor:default"><div class="cf">
    <span class="v">{_cifra(peticiones)}</span>
    <div class="k">peticiones http · medido</div></div></div>
  <div class="tj" style="cursor:default"><div class="cf">
    <span class="v">{round(leidos / 1024)} KB</span>
    <div class="k">leídos de la web · medido</div></div></div>
</div>"""

    # ── la tabla por fases ──────────────────────────────────────────────────
    filas = []
    for f in fases:
        med = f.get("medido") or {}
        est = f.get("estimado") or {}
        nat_clase, nat_txt, _ = _NATURALEZA.get(
            f.get("naturaleza"), ("e-gris", f.get("naturaleza") or "—", ""))
        conf_clase, conf_txt = _CONFIANZA.get(
            f.get("confianza"), ("e-gris", f.get("confianza") or "—"))
        nota = f.get("nota")
        filas.append(f"""
<tr>
  <td><span class="qu">{esc(f.get('fase'))} · {esc(f.get('nombre'))}</span>
      {f'<span class="co">{esc(nota)}</span>' if nota else ''}</td>
  <td><span class="p {nat_clase}" title="{esc(g.pista('naturaleza',
       f.get('naturaleza')))}">{esc(nat_txt)}</span></td>
  <td class="mini2">{_cifra(med.get('segundos'), ' s')}</td>
  <td class="mini2">{_cifra(med.get('peticiones_http'))}</td>
  <td class="mini2">{_cifra(est.get('tokens_entrada'))}</td>
  <td class="mini2">{_cifra(est.get('tokens_salida'))}</td>
  <td class="mini2">{_dinero(est.get('usd'))}</td>
  <td><span class="p {conf_clase}">{esc(conf_txt)}</span></td>
</tr>""")

    # ── dónde se va el dinero ───────────────────────────────────────────────
    con_coste = [f for f in ejecutadas if (f.get("estimado") or {}).get("usd")]
    barras = ""
    if con_coste and total:
        maximo = max((f["estimado"]["usd"] for f in con_coste), default=0) or 1
        trozos = []
        for f in sorted(con_coste, key=lambda x: -x["estimado"]["usd"]):
            u = f["estimado"]["usd"]
            trozos.append(
                f'<div class="par"><span>{esc(f["fase"])} · {esc(f["nombre"])}</span>'
                f"<b>${u:.3f}</b></div>"
                f'<div class="riel" style="margin-bottom:11px">'
                f'<i style="width:{max(3, round(100 * u / maximo))}%"></i></div>')
        barras = ('<h2>Dónde se va el dinero</h2>'
                  f'<div class="cobertura">{"".join(trozos)}'
                  '<div class="pie">Las fases de <b>criterio</b> son las caras. '
                  'Las de <b>código</b> cuestan cero en tokens, por mucho que '
                  'descarguen: un cartógrafo que baja 400 KB y los procesa en '
                  'Python no gasta 400 KB de contexto.</div></div>')

    # ── el método, entero ───────────────────────────────────────────────────
    sup = "".join(f'<article class="limite blando"><div class="tx">{esc(s)}</div></article>'
                  for s in (datos.get("supuestos") or []))
    metodo = f"""
<h2>Cómo se calculó</h2>
<div class="limites">
  <article class="limite"><div class="qu">método</div>
    <div class="tx">{esc(datos.get('metodo') or '')}</div></article>
  {sup}
</div>"""

    tarifa_txt = ""
    if tarifa:
        tarifa_txt = (
            f'<div class="fuente derivada"><b>Tarifa:</b> '
            f'{esc(tarifa.get("modelo"))} · '
            f'${tarifa.get("entrada_usd_mtok")}/M entrada · '
            f'${tarifa.get("salida_usd_mtok")}/M salida · '
            f'{esc(tarifa.get("fuente"))}'
            + (f', del {esc(tarifa.get("fecha_tarifa"))}'
               if tarifa.get("fecha_tarifa") else "") + "</div>")

    pie_pendientes = ""
    if pendientes:
        nombres = ", ".join(f"{p['fase']} · {p['nombre']}" for p in pendientes)
        pie_pendientes = (
            f'<div class="aviso"><b>{len(pendientes)} fase(s) sin ejecutar</b> '
            f"({esc(nombres)}) no llevan coste estimado. Un análisis completo "
            "costaría más que este total.</div>")

    det = ""
    if deterministas:
        det = (f'<div class="fuente"><b>{len(deterministas)} de {len(ejecutadas)} '
               "fases ejecutadas cuestan 0 en tokens</b> porque son código, no "
               "modelo. Eso no es una estimación: es un hecho.</div>")

    ficha = g.ficha("Coste", [
        ("naturaleza", [n for n in ("determinista", "orquestacion", "mixta",
                                    "no_ejecutada")
                        if any(f.get("naturaleza") == n for f in fases)]),
    ])

    return (encabezado(
        "Coste del análisis",
        f"Estimado ${total if total is not None else '—'} · "
        f"{len(ejecutadas)} fases ejecutadas · ~{_cifra(t_in)} tokens de "
        f"entrada y ~{_cifra(t_out)} de salida",
        "«coste.json» — una estimación con su método a la vista, aparte de los "
        "artefactos del run. El coste real sigue sin instrumentar.")
        + ficha
        + f"""
{cabecera}
{resumen}
{tarifa_txt}
{det}
{pie_pendientes}
<h2>Fase a fase</h2>
<div class="rueda"><table class="plan">
  <thead><tr><th>Fase</th><th>Naturaleza</th><th>Tiempo</th><th>HTTP</th>
    <th>Tok. ent.</th><th>Tok. sal.</th><th>Coste est.</th><th></th></tr></thead>
  <tbody>{''.join(filas)}</tbody>
</table></div>
{barras}
{metodo}
""")
