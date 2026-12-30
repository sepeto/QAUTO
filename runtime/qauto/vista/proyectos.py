"""vista/proyectos.py — la pantalla 01 del deck: las webs y sus análisis.

Tres vistas, las tres sobre `indice.json`, que solo agrega lo que ya está en
disco. Ninguna calcula nada: si un run no tiene nota, aquí pone «sin nota».
"""
from __future__ import annotations

from . import (SECCIONES, Contexto, encabezado, esc, estado_de_seccion,
               fases_del_run, hueco, nota, pastillas_severidad)

_ESTADO_RUN = {
    "cerrado":    ("e-bien",  "cerrado"),
    "en_curso":   ("e-aviso", "en curso"),
    "incompleto": ("e-serio", "incompleto"),
    "sin_estado": ("e-gris",  "sin estado"),
}


def _conductor(a: dict) -> str:
    """Quién condujo el run y cuánto consumió.

    Dos análisis de la misma web no son comparables si los condujo alguien
    distinto. Sin este dato a la vista, poner dos runs uno al lado del otro
    engaña. Si no consta, se dice — no se deja la celda muda.
    """
    modelo = a.get("conducido_por")
    if not modelo:
        return '<span style="color:var(--tinta-3)">sin declarar</span>'
    tok = a.get("tokens")
    corto = esc(modelo.replace("claude-", ""))
    if tok:
        return (f'{corto}<div style="font-size:11px;color:var(--tinta-3)">'
                f'{tok:,} tokens</div>'.replace(",", "."))
    return corto


def _pastilla_estado(estado: str) -> str:
    clase, texto = _ESTADO_RUN.get(estado, ("e-gris", estado))
    return f'<span class="p {clase}">{esc(texto)}</span>'


# ─────────────────────────────────────────────────────────────── lista de webs

def lista_webs(indice, ctx: Contexto | None = None) -> str:
    """Todas las webs analizadas, con sus cifras. Contrato: indice o None."""
    if indice is None:
        return hueco("Todavía no hay índice",
                     "No se ha podido leer «indice.json».",
                     "Se reconstruye con: python -m qauto indice --base-dir qauto-pruebas")

    webs = indice.get("webs") or []
    if not webs:
        return ('<div class="vacio"><h2>Aún no hay ningún análisis</h2>'
                "<p>Cuando lances el primero, aparecerá aquí con su mapa, sus "
                "recorridos y sus hallazgos.</p></div>")

    tarjetas = []
    for w in webs:
        analisis = w.get("analisis") or []
        ultimo = analisis[0] if analisis else {}
        abiertos = ultimo.get("sin_refutar")
        tarjetas.append(f"""
<a class="tj" href="/web/{esc(w['slug'])}">
  <div class="tit">{esc(w['slug'])}</div>
  <div class="u">{esc(w.get('objetivo') or '—')}</div>
  <div class="cifras">
    <div class="cf">{nota(ultimo.get('nota'))}<div class="k">última nota</div></div>
    <div class="cf"><span class="v">{len(analisis)}</span><div class="k">análisis</div></div>
    <div class="cf">{'<span class="v">%d</span>' % abiertos if abiertos is not None
                     else '<span class="v nulo">—</span>'}
      <div class="k">sin refutar</div></div>
  </div>
  {pastillas_severidad(ultimo.get('hallazgos') or {})}
</a>""")

    total = sum(len(w.get("analisis") or []) for w in webs)
    return (f'<h1>Sus webs</h1><p class="baja">{len(webs)} web(s) · {total} '
            f'análisis en total</p><div class="rej">{"".join(tarjetas)}</div>')


# ────────────────────────────────────────────────────── los análisis de una web

def analisis_de_web(web, ctx: Contexto | None = None) -> str:
    """La ficha de una web: todos sus análisis, del más reciente al más antiguo."""
    if web is None:
        return hueco("Esa web no está en el índice",
                     "No hay ninguna carpeta de análisis con ese nombre.",
                     "Comprueba el nombre, o regenera el índice si acabas de lanzar un run.")

    analisis = web.get("analisis") or []
    if not analisis:
        return hueco("Esta web todavía no tiene análisis",
                     "La carpeta existe pero no hay ningún run con «estado.json».")

    filas = []
    for a in analisis:
        h = a.get("hallazgos") or {}
        total_h = sum(h.values())
        deg = a.get("degradaciones")
        filas.append(f"""
<tr>
  <td><a href="/run/{esc(web['slug'])}/{esc(a['run'])}/">{esc(a.get('fecha') or a['run'])}</a>
      <div style="font-size:11px;color:var(--tinta-3)">{esc(a['run'])}</div></td>
  <td>{esc(a.get('profundidad') or '—')}</td>
  <td>{_conductor(a)}</td>
  <td>{_pastilla_estado(a.get('estado', 'sin_estado'))}</td>
  <td class="cifra">{'%.0f' % a['nota'] if a.get('nota') is not None
                   else '<span style="color:var(--tinta-3)">sin nota</span>'}</td>
  <td class="cifra">{total_h}</td>
  <td class="cifra">{a.get('sin_refutar') if a.get('sin_refutar') is not None else '—'}</td>
  <td class="cifra">{deg if deg is not None else '—'}</td>
</tr>""")

    aviso = ""
    if any(a.get("nota") is None for a in analisis):
        aviso = ('<div class="aviso">Algún análisis aparece <b>sin nota</b>: es que no '
                 "escribió «evaluacion.json». No se rellena con un cero, porque un cero "
                 "ahí sería un dato inventado.</div>")

    return f"""
<h1>{esc(web['slug'])}</h1>
<p class="baja">{esc(web.get('objetivo') or '—')} · {len(analisis)} análisis</p>
{aviso}
<div class="rueda"><table class="ct">
  <thead><tr><th>Análisis</th><th>Profundidad</th><th>Conducido por</th><th>Estado</th><th>Nota</th>
    <th>Hallazgos</th><th>Sin refutar</th><th>Degradaciones</th></tr></thead>
  <tbody>{''.join(filas)}</tbody>
</table></div>"""


# ────────────────────────────────────────────────────── el resumen de un análisis

def resumen_run(resumen, ctx: Contexto) -> str:
    """La portada de un análisis: sus fases, sus cifras y qué secciones ya tienen dato."""
    if resumen is None:
        return hueco("Este análisis no está en el índice",
                     "No se encontró la carpeta del run.")

    fases = fases_del_run(ctx.estado)
    if fases:
        nodos = []
        for f in fases:
            clase = {"completada": "e-bien", "en_curso": "e-aviso",
                     "fallida": "e-critico", "omitida": "e-gris"}.get(f["estado"], "e-gris")
            nodos.append(
                f'<span class="p {clase}" title="{esc(f["motivo"] or "")}">'
                f'{esc(f["id"])} · {esc(f["nombre"])}</span>'
            )
        bloque_fases = ('<h2>Las ocho fases</h2><div class="sev" '
                        f'style="gap:6px">{"".join(nodos)}</div>')
    else:
        bloque_fases = hueco("Sin estado del run",
                             "No se ha podido leer «estado.json» de esta carpeta.")

    h = resumen.get("hallazgos") or {}
    disponibles, pendientes = [], []
    for clave, titulo, _art, _fase in SECCIONES:
        if clave in ("resumen", "evolucion"):
            continue
        est, pista = estado_de_seccion(clave, ctx)
        destino = disponibles if est == "con_dato" else pendientes
        etiqueta = titulo if est == "con_dato" else f"{titulo} — {pista or 'esperando'}"
        destino.append((clave, etiqueta))

    lista_ok = "".join(
        f'<a class="p e-bien" style="text-decoration:none;margin:0 6px 6px 0"'
        f' href="{ctx.url(c)}">{esc(t)}</a>' for c, t in disponibles)
    lista_no = "".join(
        f'<span class="p e-gris" style="margin:0 6px 6px 0">{esc(t)}</span>'
        for _c, t in pendientes)

    return (encabezado(
        esc(resumen.get("fecha") or resumen["run"]),
        f"{esc(ctx.slug)} · {esc(resumen.get('profundidad') or '—')} · "
        f"{esc(resumen.get('run'))}",
        "«estado.json» e «indice.json» — el estado de las fases y las cifras "
        "agregadas de este análisis.")
        + f"""

<div class="rej" style="grid-template-columns:repeat(auto-fill,minmax(190px,1fr))">
  <div class="tj" style="cursor:default">
    <div class="cf">{nota(resumen.get('nota'))}<div class="k">nota global</div></div></div>
  <div class="tj" style="cursor:default">
    <div class="cf"><span class="v">{sum(h.values())}</span>
      <div class="k">hallazgos</div></div>
    {pastillas_severidad(h)}</div>
  <div class="tj" style="cursor:default">
    <div class="cf"><span class="v">{resumen.get('sin_refutar')
        if resumen.get('sin_refutar') is not None else '—'}</span>
      <div class="k">sin refutar</div></div></div>
  <div class="tj" style="cursor:default">
    <div class="cf"><span class="v">{resumen.get('degradaciones')
        if resumen.get('degradaciones') is not None else '—'}</span>
      <div class="k">degradaciones declaradas</div></div></div>
</div>

{bloque_fases}

<h2>Secciones con datos</h2>
<div class="sev" style="gap:0">{lista_ok or '<span class="p e-gris">ninguna todavía</span>'}</div>

{'<h2>Todavía sin datos</h2><div class="sev" style="gap:0">' + lista_no + '</div>'
 if lista_no else ''}
""")


# ──────────────────────────────────────────── todos los análisis, de todas las webs

def tabla_de_analisis(filas, ctx: Contexto | None = None) -> str:
    """La vista plana: cada análisis de cada web, del más reciente al más antiguo."""
    if not filas:
        return hueco("Todavía no hay ningún análisis",
                     "Ninguna carpeta de «qauto-pruebas» contiene un run con estado.")

    cuerpos = []
    for _fecha, slug, a in filas:
        h = a.get("hallazgos") or {}
        cuerpos.append(f"""
<tr>
  <td><a href="/run/{esc(slug)}/{esc(a['run'])}/">{esc(a.get('fecha') or a['run'])}</a>
      <span class="co">{esc(a['run'])}</span></td>
  <td><a href="/web/{esc(slug)}">{esc(slug)}</a></td>
  <td>{esc(a.get('profundidad') or '—')}</td>
  <td>{_conductor(a)}</td>
  <td>{_pastilla_estado(a.get('estado', 'sin_estado'))}</td>
  <td class="cifra">{'%.0f' % a['nota'] if a.get('nota') is not None
                     else '<span style="color:var(--tinta-3)">sin nota</span>'}</td>
  <td class="cifra">{sum(h.values())}</td>
  <td>{pastillas_severidad(h)}</td>
</tr>""")

    return (encabezado(
        "Todos los análisis", f"{len(filas)} análisis en total",
        "«indice.json» — el agregado de lo que hay en disco, del más reciente "
        "al más antiguo.")
        + '<div class="rueda"><table class="plan">'
          "<thead><tr><th>Análisis</th><th>Web</th><th>Profundidad</th>"
          "<th>Estado</th><th>Nota</th><th>Hallazgos</th><th></th></tr></thead>"
          f'<tbody>{"".join(cuerpos)}</tbody></table></div>')
