"""vista/evolucion.py — pantalla 11 del deck: cómo cambia una web entre análisis.

Sale entera de `indice.json`, que ya se construyó en la primera fase del plan.
Es la pantalla más barata de todo el proyecto: su dato llevaba seis fases
esperando a que alguien lo enseñara.

Con un solo análisis no hay evolución que enseñar, y eso se dice — en vez de
pintar un gráfico de un punto, que sugiere una tendencia que no existe.
"""
from __future__ import annotations

from . import Contexto, encabezado, esc, hueco, nota, vacia

REQUIERE = ("webs",)
APROVECHA = ("webs[].objetivo", "generado")

_SEV = ("critica", "alta", "media", "baja")


def _delta(actual, anterior) -> str:
    """La diferencia entre dos notas, con su signo y su color."""
    if actual is None or anterior is None:
        return '<span class="delta plano">—</span>'
    d = actual - anterior
    if abs(d) < 0.5:
        return '<span class="delta plano">igual</span>'
    clase = "mejor" if d > 0 else "peor"
    return f'<span class="delta {clase}">{"+" if d > 0 else ""}{d:.0f}</span>'


def _barra(hallazgos: dict) -> str:
    """Los hallazgos de un análisis, por severidad, a escala."""
    total = sum((hallazgos or {}).get(s, 0) for s in _SEV)
    if not total:
        return '<div class="bar"><i class="nada"></i></div>'
    trozos = "".join(
        f'<i class="{s}" style="width:{100 * hallazgos[s] / total}%" '
        f'title="{hallazgos[s]} {s}"></i>'
        for s in _SEV if hallazgos.get(s))
    return f'<div class="bar">{trozos}</div>'


def seccion(datos, ctx: Contexto) -> str:
    """Contrato de sección: `datos` es indice.json, o None."""
    if datos is None:
        return vacia("Evolución", "No se ha podido leer el índice",
                     "«indice.json» no existe o no es legible.",
                     "Se reconstruye con: python -m qauto indice "
                     "--base-dir qauto-pruebas")

    web = next((w for w in (datos.get("webs") or [])
                if w.get("slug") == ctx.slug), None)
    if web is None:
        return vacia("Evolución", "Esta web no está en el índice",
                     f"No hay ninguna entrada para «{ctx.slug}».")

    analisis = web.get("analisis") or []
    if len(analisis) < 2:
        return (encabezado(
            "Evolución", f"{len(analisis)} análisis de {esc(ctx.slug)}",
            "«indice.json» — el agregado de los análisis que hay en disco.")
            + hueco(
                "Hace falta un segundo análisis para comparar",
                f"De {esc(ctx.slug)} solo hay {len(analisis)} análisis. La "
                "evolución necesita al menos dos.",
                "Un gráfico de un solo punto sugiere una tendencia que todavía "
                "no existe, así que aquí no se pinta ninguno."))

    # del más antiguo al más reciente: es como se lee una evolución
    orden = list(reversed(analisis))
    filas = []
    for i, a in enumerate(orden):
        anterior = orden[i - 1] if i else None
        h = a.get("hallazgos") or {}
        total = sum(h.get(s, 0) for s in _SEV)
        graves = h.get("critica", 0) + h.get("alta", 0)
        filas.append(f"""
<div class="fila">
  <div class="fe"><a href="/run/{esc(ctx.slug)}/{esc(a['run'])}/"
      style="color:var(--tinta-2);text-decoration:none">{esc(a.get('fecha') or a['run'])}</a>
    <div style="font-size:10px">{esc(a.get('profundidad') or '')}</div></div>
  <div class="nt{'' if a.get('nota') is not None else ' sin'}">
    {('%.0f' % a['nota']) if a.get('nota') is not None else 'sin nota'}</div>
  <div>{_barra(h)}
    <div style="font-size:11px;color:var(--tinta-3);margin-top:5px">
      {total} hallazgos · {graves} graves ·
      {a.get('sin_refutar') if a.get('sin_refutar') is not None else '—'} sin refutar
      {'· ' + _delta(a.get('nota'), anterior.get('nota')) if anterior else ''}</div>
  </div>
</div>""")

    primero, ultimo = orden[0], orden[-1]
    d_nota = _delta(ultimo.get("nota"), primero.get("nota"))
    g0 = sum((primero.get("hallazgos") or {}).get(s, 0) for s in ("critica", "alta"))
    g1 = sum((ultimo.get("hallazgos") or {}).get(s, 0) for s in ("critica", "alta"))

    lectura = ""
    if ultimo.get("nota") is None or primero.get("nota") is None:
        lectura = ('<div class="aviso">Alguno de los análisis <b>no tiene nota</b>, '
                   "así que la comparación de notas no se puede completar. Los "
                   "hallazgos sí se pueden comparar.</div>")

    return (encabezado(
        "Evolución",
        f"{len(analisis)} análisis de {esc(ctx.slug)} · nota {d_nota} · "
        f"graves {g0} → {g1}",
        "«indice.json» — el agregado de los análisis que hay en disco. Ninguna "
        "cifra se calcula aquí: se leen del artefacto de cada run.")
        + lectura
        + f'<div class="evo">{"".join(filas)}</div>'
        + '<div class="fuente" style="margin-top:16px">Del más antiguo arriba al '
          "más reciente abajo. La barra reparte los hallazgos por severidad; "
          "un análisis sin hallazgos deja la barra vacía.</div>")
