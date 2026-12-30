"""vista/hallazgos.py — pantalla 08 del deck: lo que se encontró, y cuánto aguanta.

Lo que hace distinta a esta pantalla, y lo que NO se negocia: un hallazgo
`retirado` **sigue apareciendo**, tachado y con el motivo de la retirada. Y los
`inferido` se marcan como inferidos, no se cuelan entre los verificados.

Que el sistema tumbe sus propios hallazgos es el argumento de venta de QAuto.
Esconder los tumbados lo destruiría: quedaría un informe idéntico al de
cualquier otra herramienta.
"""
from __future__ import annotations

from . import (Contexto, categoria, datos_sueltos, encabezado, esc, hueco,
               motivo_de_espera, plegable, vacia)
from . import glosario as g

REQUIERE = ("hallazgos", "hallazgos[].id", "hallazgos[].titulo")
APROVECHA = ("ejes", "no_me_los_creeria", "hallazgos[].eje",
             "hallazgos[].severidad", "hallazgos[].descripcion",
             "hallazgos[].clase", "hallazgos[].evidencia",
             "hallazgos[].refutacion")

_ORDEN_SEVERIDAD = {"critica": 0, "alta": 1, "media": 2, "baja": 3}

_SEVERIDAD = {"critica": "e-critico", "alta": "e-serio",
              "media": "e-aviso", "baja": "e-gris"}

# Los cuatro estados posibles después de que el Abogado del Diablo ataque.
_REFUTACION = {
    "verificado":  ("e-bien", "verificado",
                    "aguantó el ataque y está comprobado en vivo"),
    "inferido":    ("e-aviso", "inferido",
                    "se sostiene por deducción, no por comprobación directa"),
    "sin_refutar": ("e-gris", "sin refutar",
                    "nadie lo ha atacado todavía"),
    "retirado":    ("e-bien", "retirado",
                    "el propio sistema lo tumbó y no se publica como hallazgo"),
}

_CLASE = {"producto": "del producto", "arnes": "del arnés de pruebas",
          "entorno": "del entorno"}

_ESTADO_EJE = {"medido": "e-bien", "degradado": "e-aviso", "no_evaluado": "e-gris"}


def _g_pista(eje):
    return g.pista("eje", eje)


def _g_etiqueta(eje):
    return g.etiqueta("eje", eje)


def _panel_de_ejes(ejes: list) -> str:
    """Los ejes técnicos con su nota. Un eje sin evaluar se declara, no se oculta."""
    if not ejes:
        return ""
    tarjetas = []
    for e in ejes:
        nota = e.get("nota")
        if nota is None:
            valor = '<div class="vl sin">no evaluado</div>'
        else:
            valor = f'<div class="vl">{nota:.0f}</div>'
        pie = e.get("motivo") or (f"medido con {e['motor']}" if e.get("motor") else "")
        estado = _ESTADO_EJE.get(e.get("estado"), "e-gris")
        tarjetas.append(
            f'<div class="eje" title="{esc(_g_pista(e.get("eje")))}">'
            f'<div class="nb">{esc(_g_etiqueta(e.get("eje")))}</div>{valor}'
            f'<div class="mt"><span class="p {estado}">{esc(e.get("estado"))}</span></div>'
            + (f'<div class="mt">{esc(pie[:190])}</div>' if pie else "")
            + "</div>")
    return f'<h2>Aspectos técnicos</h2><div class="ejes">{"".join(tarjetas)}</div>'


def _bloque_refutacion(ref: dict) -> str:
    """Quién atacó el hallazgo, con qué lente y qué argumentó."""
    if not ref:
        return ""
    estado = ref.get("estado")
    partes = []

    if estado == "retirado":
        motivo = ref.get("motivo_de_retirada") or "sin motivo escrito"
        partes.append(
            f'<div class="retirado"><b>Retirado por el propio control de calidad.</b> '
            f"{esc(motivo)}</div>")

    refutadores = ref.get("refutadores") or []
    if refutadores:
        lineas = []
        for r in refutadores:
            veredicto = ("REFUTA" if r.get("refuta") else "sostiene")
            clase = "si" if r.get("refuta") else "no"
            lineas.append(
                f'<div class="lente"><span class="nm" '
                f'title="{esc(g.pista("lente", r.get("lente")))}">'
                f'{esc(r.get("lente"))}</span>'
                f'<span class="vd {clase}">{veredicto}</span>'
                f'<span>{esc(r.get("argumento") or "")}</span></div>')
        partes.append(f'<div class="lentes">{"".join(lineas)}</div>')
    return "".join(partes)


def seccion(datos, ctx: Contexto) -> str:
    """Contrato de sección: `datos` es auditoria.json ya validado, o None."""
    if datos is None:
        return vacia("Hallazgos", "Todavía no hay hallazgos",
                     motivo_de_espera("hallazgos", ctx),
                     "Los hallazgos salen de la auditoría técnica y de las pruebas, "
                     "y solo se publican después de que el Abogado del Diablo "
                     "intente tumbarlos.")

    hallazgos = datos.get("hallazgos") or []
    ejes = datos.get("ejes") or []

    if not hallazgos:
        return (_panel_de_ejes(ejes) +
                hueco("Ningún hallazgo publicado",
                      "La auditoría cerró sin hallazgos que publicar.",
                      "No es lo mismo que «la web está bien»: mira «Alcance y "
                      "límites» para ver qué se llegó a mirar."))

    ordenados = sorted(
        hallazgos,
        key=lambda h: (
            (h.get("refutacion") or {}).get("estado") == "retirado",  # retirados al final
            _ORDEN_SEVERIDAD.get(h.get("severidad"), 9),
            h.get("id") or "",
        ))

    # Agrupados por severidad: leer 10 hallazgos seguidos esconde que 1 es
    # critico y 3 son cosmeticos. Los retirados van aparte, al final.
    grupos: dict[str, list] = {}
    for h in ordenados:
        if (h.get("refutacion") or {}).get("estado") == "retirado":
            grupos.setdefault("retirados", []).append(h)
        else:
            grupos.setdefault(h.get("severidad") or "baja", []).append(h)
    orden_g = ([s for s in ("critica", "alta", "media", "baja") if s in grupos]
               + (["retirados"] if "retirados" in grupos else []))

    tarjetas = []
    for _g in orden_g:
      if _g == "retirados":
        tarjetas.append(categoria(
            "Retirados", len(grupos[_g]),
            "Los tumbó el propio control de calidad. Se enseñan a propósito: "
            "un informe que solo suma hallazgos parece más completo y es menos fiable."))
      else:
        tarjetas.append(categoria(
            g.etiqueta("severidad", _g).capitalize(), len(grupos[_g]),
            g.pista("severidad", _g)))
      for h in grupos[_g]:
        ref = h.get("refutacion") or {}
        estado_ref = ref.get("estado")
        retirado = estado_ref == "retirado"

        insignias = []
        sev = h.get("severidad")
        if sev:
            insignias.append(
                f'<span class="p {_SEVERIDAD.get(sev, "e-gris")}" '
                f'title="{esc(g.pista("severidad", sev))}">{esc(sev)}</span>')
        if h.get("eje"):
            insignias.append(
                f'<span class="p e-gris" title="{esc(g.pista("eje", h["eje"]))}">'
                f'{esc(g.etiqueta("eje", h["eje"]))}</span>')
        if estado_ref:
            clase, texto, _pista = _REFUTACION.get(estado_ref, ("e-gris", estado_ref, ""))
            insignias.append(
                f'<span class="p {clase}" '
                f'title="{esc(g.pista("refutacion", estado_ref))}">{esc(texto)}</span>')
        clase_h = _CLASE.get(h.get("clase"))
        if clase_h:
            insignias.append(
                f'<span class="p e-gris" title="{esc(g.pista("culpa", h.get("clase")))}">'
                f'{esc(clase_h)}</span>')

        pruebas = "".join(
            f'<span class="enl">{esc(str(e)[:90])}</span>'
            for e in (h.get("evidencia") or [])[:6])
        bloque_pruebas = (f'<div class="pruebas-de">{pruebas}</div>' if pruebas else "")

        cuerpo = (
            datos_sueltos([
                ("identificador", f"<code>{esc(h.get('id'))}</code>"),
                ("eje", esc(h.get("eje")) if h.get("eje") else None),
                ("severidad", esc(sev) if sev else None),
                ("de quién es", esc(_CLASE.get(h.get("clase")) or "")
                 if h.get("clase") else None),
                ("estado tras el ataque",
                 esc(_REFUTACION.get(estado_ref, (None, estado_ref, ""))[2])
                 if estado_ref else None),
            ])
            + f'<div class="subt">qué se encontró</div>'
              f'<p class="de">{esc(h.get("descripcion") or "")}</p>'
            + _bloque_refutacion(ref)
            + (f'<div class="subt">en qué se apoya</div>{bloque_pruebas}'
               if bloque_pruebas else ""))

        resumen = (f'<span class="ti">{esc(h.get("titulo") or h.get("id"))}</span>'
                   + "".join(insignias)
                   + f'<span class="co">{esc(h.get("id"))}</span>')

        clase = f"sev-{esc(sev or 'baja')}" + (" fuera" if retirado else "")
        tarjetas.append(
            plegable(resumen, cuerpo,
                     abierto=(sev == "critica" and not retirado),
                     ancla=str(h.get("id") or "")).replace(
                '<details class="fold"', f'<details class="fold {clase}"', 1))

    # el recuento honesto: publicados frente a retirados
    retirados = sum(1 for h in hallazgos
                    if (h.get("refutacion") or {}).get("estado") == "retirado")
    por_estado = {}
    for h in hallazgos:
        e = (h.get("refutacion") or {}).get("estado") or "sin estado"
        por_estado[e] = por_estado.get(e, 0) + 1

    detalle = " · ".join(f"{n} {_REFUTACION.get(e, (None, e))[1]}"
                         for e, n in sorted(por_estado.items(),
                                            key=lambda kv: -kv[1]))

    aviso = ""
    if retirados:
        aviso = (f'<div class="aviso"><b>{retirados} hallazgo(s) aparecen tachados: '
                 "los tumbó el propio control de calidad.</b> Se enseñan a propósito. "
                 "Un informe que solo suma hallazgos siempre parece más completo; "
                 "también es menos fiable.</div>")

    no_creo = datos.get("no_me_los_creeria") or []
    bloque_no_creo = ""
    if no_creo:
        filas = "".join(
            f'<article class="hz sev-baja"><div class="cab"><div class="ti">'
            f'{esc(x.get("titulo") or x.get("test") or str(x)[:120])}</div>'
            f'<span class="p e-aviso">pasa, pero no me lo creería</span></div>'
            f'<p class="de">{esc(x.get("motivo") or x.get("descripcion") or "")}</p>'
            "</article>" for x in no_creo)
        bloque_no_creo = (
            '<h2>Pasan, pero no me los creería</h2>'
            '<p class="baja">Pruebas cuyo resultado es correcto pero cuya evidencia '
            'no da para afirmarlo con seguridad.</p>' + filas)

    ficha = g.ficha("Hallazgos", [
        ("severidad", [s for s in ("critica", "alta", "media", "baja")
                       if any(x.get("severidad") == s for x in hallazgos)]),
        ("refutacion", sorted({(x.get("refutacion") or {}).get("estado")
                               for x in hallazgos
                               if (x.get("refutacion") or {}).get("estado")})),
        ("lente", sorted({r.get("lente") for x in hallazgos
                          for r in ((x.get("refutacion") or {}).get("refutadores") or [])
                          if r.get("lente")})),
        ("eje", sorted({e.get("eje") for e in ejes if e.get("eje")})),
    ])

    return (encabezado(
        "Hallazgos", f"{len(hallazgos)} hallazgos · {esc(detalle)}",
        "«auditoria.json» — lo que se publica tras pasar por el Abogado del "
        "Diablo. Pulse un hallazgo para ver quién lo atacó y con qué argumento.")
        + ficha
        + f"""
{_panel_de_ejes(ejes)}
{aviso}
<h2>Los hallazgos</h2>
{''.join(tarjetas)}
{bloque_no_creo}
""")
