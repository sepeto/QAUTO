"""vista/mapa.py — pantalla 04 del deck: las pantallas que encontró el Cartógrafo.

Por cada una: nombre, URL, si está tras login, su captura y a qué otras lleva.

Hay un detalle que NO se puede dejar para la pantalla de alcance: cuando el
universo del sitio se declaró a mano en vez de salir del sitemap o del rastreo,
eso condiciona cómo se lee todo el mapa. El aviso va aquí, junto al dato que
afecta, y no solo en «Alcance y límites».
"""
from __future__ import annotations

from . import (Contexto, asset, encabezado, esc, hueco, motivo_de_espera,
               vacia)

# Lo que esta seccion NECESITA para tener sentido, y lo que solo APROVECHA si el
# run lo escribio. La prueba de compatibilidad comprueba que sin lo segundo la
# pantalla sigue rindiendo: asi una vista sobrevive a un run que no lo tenia.
REQUIERE = ("estados", "estados[].id")
APROVECHA = ("universo_estimado", "fuente_del_universo", "objetivo",
             "estados[].nombre", "estados[].url", "estados[].tras_login",
             "estados[].captura", "estados[].transiciones")


def _aviso_de_cobertura(datos: dict, ctx: Contexto) -> str:
    """El aviso que explica de dónde salió el universo de pantallas."""
    fuente = datos.get("fuente_del_universo")
    universo = datos.get("universo_estimado")
    hallados = len(datos.get("estados") or [])

    if fuente is None and universo is None:
        return ('<div class="aviso">Este análisis <b>no declaró un universo de '
                "pantallas</b>, así que no se puede decir qué porcentaje del sitio "
                "cubre este mapa.</div>")

    texto = {
        "sitemap": "salió del <b>sitemap</b> del sitio",
        "rastreo": "salió de <b>rastrear</b> el sitio",
        "declarado": "lo <b>declaró el Cartógrafo a mano</b>",
    }.get(fuente, f"tiene fuente «{esc(fuente)}»")

    extra = ""
    if fuente == "declarado":
        extra = (" Conviene leerlo con cuidado: un universo declarado suele "
                 "significar que el sitio genera muchas páginas con la misma "
                 "plantilla, y que lo mapeado son <b>tipos</b> de pantalla, no "
                 "cada instancia. Los fallos de plantilla se repiten entre "
                 "páginas del mismo tipo; las no muestreadas no se pueden dar "
                 "por buenas.")

    # las degradaciones del run que hablen del mapa, en su texto original
    lineas = ""
    from . import leer_artefacto
    aud = leer_artefacto(ctx.run_dir, "auditoria.json") if ctx.run_dir else None
    if aud:
        relevantes = [d for d in (aud.get("degradaciones") or [])
                      if "mapa" in d.lower() or "cobertura" in d.lower()]
        if relevantes:
            lineas = "".join(
                f'<p style="margin:9px 0 0;font-size:12.5px;color:var(--tinta-3);'
                f'line-height:1.55">{esc(d)}</p>' for d in relevantes)

    return (f'<div class="aviso">Se mapearon <b>{hallados}</b> pantallas de un '
            f"universo de <b>{universo if universo is not None else '—'}</b>, que "
            f"{texto}.{extra}{lineas}</div>")


def seccion(datos, ctx: Contexto) -> str:
    """Contrato de sección: `datos` es mapa.json ya validado, o None."""
    if datos is None:
        return vacia("Mapa del sitio", "Todavía no hay mapa del sitio",
                     motivo_de_espera("mapa", ctx),
                     "El mapa es lo primero que se construye: sin él no hay "
                     "recorridos ni pruebas.")

    estados = datos.get("estados") or []
    if not estados:
        return vacia("Mapa del sitio", "El mapa está vacío",
                     "«mapa.json» existe pero no declara ninguna pantalla.")

    # el índice de nombres, para que las transiciones se lean
    nombres = {e.get("id"): e.get("nombre") or e.get("id") for e in estados}
    privadas = sum(1 for e in estados if e.get("tras_login"))

    tarjetas = []
    for e in estados:
        # la rejilla del mapa es lo que mas pesa: aqui si interesa la ligera
        src = asset(ctx, e.get("captura") or "", mini=True)
        if src:
            mini = (f'<img class="mini" loading="lazy" src="{esc(src)}" '
                    f'alt="Captura de {esc(e.get("nombre"))}">')
        else:
            falta = e.get("captura")
            mini = ('<div class="sinmini">' +
                    (f"falta la captura<br>{esc(falta)}" if falta
                     else "sin captura") + "</div>")

        destinos = [t for t in (e.get("transiciones") or []) if t]
        enlaces = "".join(
            f'<span class="enl">{esc(nombres.get(t, t))}</span>'
            for t in destinos[:4])
        if len(destinos) > 4:
            enlaces += f'<span class="enl">+{len(destinos) - 4}</span>'

        candado = ('<span class="candado">zona privada</span>'
                   if e.get("tras_login") else "")

        tarjetas.append(f"""
<article class="pant">
  {mini}
  <div class="cpo">
    <div class="nm">{esc(e.get('nombre') or e.get('id'))}</div>
    <div class="ur">{esc(e.get('url') or '—')}</div>
    <div class="pie">{candado}{enlaces}</div>
  </div>
</article>""")

    return (encabezado(
        "Mapa del sitio",
        f"{len(estados)} pantallas encontradas"
        + (f" · {privadas} tras login" if privadas else "")
        + (f" · {esc(datos.get('objetivo'))}" if datos.get("objetivo") else ""),
        "«mapa.json» — lo que encontró el Cartógrafo, con la captura de cada "
        "pantalla y a qué otras lleva.")
        + _aviso_de_cobertura(datos, ctx)
        + f'<div class="pantallas">{"".join(tarjetas)}</div>')
