"""vista/evidencia.py — pantalla 07 del deck: lo que se probó, con su prueba.

Cada prueba se abre para ver su detalle: el criterio de aceptación, los pasos,
las capturas paso a paso y el vídeo. Se pliega con `<details>` de HTML y no con
JavaScript, a propósito: así el detalle también se abre en el informe
autocontenido que el cliente recibe por correo, y al imprimirlo.

La pieza que convierte una lista de fotos en una prueba auditable es `t_video`:
cuando un paso lleva su segundo exacto, el enlace **salta ahí**.

Y si una captura referenciada no está en disco, se deja el hueco **con el nombre
del fichero que falta**. Saltársela en silencio sería fingir que la evidencia
está completa.
"""
from __future__ import annotations

from . import (Contexto, asset, categoria, datos_sueltos, encabezado, esc,
               hueco, motivo_de_espera, pasos_bdd, plegable, vacia)
from . import glosario as g

REQUIERE = ("resultados", "resultados[].test", "resultados[].veredicto")
APROVECHA = ("resultados[].titulo", "resultados[].hero", "resultados[].tipo",
             "resultados[].estado_breve", "resultados[].evidencia",
             "resultados[].video", "resultados[].clasificacion_fallo",
             "resultados[].criterio_aceptacion", "resultados[].pasos_bdd",
             "resultados[].seccion", "resultados[].juicio")

_VEREDICTO = {"pasa": ("e-bien", "pasa"),
              "falla": ("e-critico", "falla"),
              "no_evaluado": ("e-gris", "no evaluado")}

_DE_QUIEN = {"producto": "el fallo es del producto",
             "arnes": "el fallo es del arnés, no de la web",
             "entorno": "el fallo es del entorno, no de la web"}


def _reloj(segundos) -> str:
    try:
        s = int(float(segundos))
    except (TypeError, ValueError):
        return ""
    return f"{s // 60}:{s % 60:02d}"


def _tira(r, ctx: Contexto, faltan: list) -> str:
    """Las capturas paso a paso, con el salto al vídeo cuando lo hay."""
    tarjetas = []
    for ev in (r.get("evidencia") or []):
        rel = ev.get("captura") or ""
        src = asset(ctx, rel, mini=True)          # la tira, en ligero
        t = ev.get("t_video")
        salto, destino = "", ""
        if t is not None and r.get("video"):
            vid = asset(ctx, r["video"])
            if vid:
                destino = f"{vid}#t={int(float(t))}"
                salto = f'<span class="salto">vídeo {_reloj(t)}</span>'
        if src:
            tarjetas.append(
                f'<a class="paso" href="{esc(destino or asset(ctx, rel) or src)}" target="_blank" '
                f'rel="noopener"><img loading="lazy" src="{esc(src)}" '
                f'alt="{esc(ev.get("paso") or "paso")}">'
                f'<div class="pie-txt">{esc(ev.get("paso") or "")}</div>{salto}</a>')
        else:
            faltan.append(rel)
            tarjetas.append('<div class="faltafoto">falta la captura<br>'
                            f'{esc(rel) or "sin ruta"}</div>')
    return f'<div class="tira">{"".join(tarjetas)}</div>' if tarjetas else ""


def _detalle(r, ctx: Contexto, faltan: list) -> str:
    """Lo que se ve al abrir una prueba."""
    partes = []

    pares = [("identificador", f'<code>{esc(r.get("test"))}</code>'),
             ("tipo de prueba", esc(r.get("tipo")) if r.get("tipo") else None),
             ("pantalla", esc(r.get("seccion")) if r.get("seccion") else None)]
    culpa = _DE_QUIEN.get(r.get("clasificacion_fallo"))
    if culpa:
        pares.append(("de quién es el fallo", esc(culpa)))
    juicio = r.get("juicio") or {}
    if juicio.get("nota") is not None:
        pares.append(("nota del juez", f'{juicio["nota"]}'))
    partes.append(datos_sueltos(pares))

    if r.get("criterio_aceptacion"):
        partes.append('<div class="subt">qué se considera que pasa</div>'
                      f'<p class="cri">{esc(r["criterio_aceptacion"])}</p>')

    pasos = pasos_bdd(r.get("pasos_bdd"))
    if pasos:
        partes.append('<div class="subt">los pasos</div>' + pasos)

    tira = _tira(r, ctx, faltan)
    if tira:
        n = len(r.get("evidencia") or [])
        partes.append(f'<div class="subt">{n} captura(s) paso a paso</div>' + tira)

    vid = asset(ctx, r.get("video") or "")
    if vid:
        partes.append('<div class="subt">vídeo del recorrido</div>'
                      f'<div class="cine"><video controls preload="metadata" '
                      f'src="{esc(vid)}"></video></div>')

    if juicio.get("avisos"):
        avisos = "".join(f"<li>{esc(a)}</li>" for a in juicio["avisos"])
        partes.append('<div class="subt">avisos del juez</div>'
                      f'<ul class="bdd">{avisos}</ul>')
    return "".join(partes)


def seccion(datos, ctx: Contexto) -> str:
    """Contrato de sección: `datos` es resultados.json ya validado, o None."""
    if datos is None:
        return vacia("Evidencia", "Todavía no hay evidencia",
                     motivo_de_espera("evidencia", ctx),
                     "La evidencia se genera al ejecutar las pruebas: cada paso "
                     "deja su captura y, si hay vídeo, su marca de tiempo.")

    resultados = datos.get("resultados") or []
    if not resultados:
        return vacia("Evidencia", "No se ejecutó ninguna prueba",
                     "«resultados.json» existe pero no contiene ningún resultado.")

    fallan = sum(1 for r in resultados if r.get("veredicto") == "falla")
    sin_ev = sum(1 for r in resultados if r.get("veredicto") == "no_evaluado")
    n_cap = sum(len(r.get("evidencia") or []) for r in resultados)
    n_vid = sum(1 for r in resultados if r.get("video"))
    faltan = []

    # lo que falla primero: es lo que hay que mirar
    orden = {"falla": 0, "no_evaluado": 1, "pasa": 2}
    ordenados = sorted(resultados,
                       key=lambda r: (orden.get(r.get("veredicto"), 3),
                                      not r.get("hero"), r.get("test") or ""))

    # Agrupadas por tipo de pantalla: a un formulario no se le aplica el
    # mismo criterio que a un listado, y verlas mezcladas lo esconde.
    grupos: dict[str, list] = {}
    for r in ordenados:
        grupos.setdefault(r.get("tipo_seccion") or "otro", []).append(r)
    # los grupos con algun fallo, primero
    orden_grupos = sorted(
        grupos, key=lambda k: (not any(x.get("veredicto") == "falla" for x in grupos[k]),
                               -len(grupos[k]), k))

    bloques = []
    for _tipo in orden_grupos:
      if len(grupos) > 1:
        fallan_aqui = sum(1 for x in grupos[_tipo] if x.get("veredicto") == "falla")
        bloques.append(categoria(
            g.etiqueta("tipo_seccion", _tipo).capitalize(),
            len(grupos[_tipo]),
            (f"{fallan_aqui} fallan · " if fallan_aqui else "")
            + g.pista("tipo_seccion", _tipo)))
      for r in grupos[_tipo]:
        cl_v, tx_v = _VEREDICTO.get(r.get("veredicto"), ("e-gris", r.get("veredicto")))
        insignias = [f'<span class="p {cl_v}" '
                     f'title="{esc(g.pista("veredicto", r.get("veredicto")))}">'
                     f"{esc(tx_v)}</span>"]
        if r.get("hero"):
            insignias.append('<span class="p e-critico" title="Este recorrido es '
                             'crítico para el negocio del sitio">crítico</span>')
        n_ev = len(r.get("evidencia") or [])
        if n_ev:
            insignias.append(f'<span class="p e-gris">{n_ev} captura'
                             f'{"s" if n_ev != 1 else ""}</span>')
        if r.get("video"):
            insignias.append('<span class="p e-gris">con vídeo</span>')
        culpa_ins = _DE_QUIEN.get(r.get("clasificacion_fallo"))
        if culpa_ins:
            insignias.append(
                f'<span class="p e-aviso" '
                f'title="{esc(g.pista("culpa", r.get("clasificacion_fallo")))}">'
                f'{esc(g.etiqueta("culpa", r.get("clasificacion_fallo")))}</span>')

        breve = r.get("estado_breve") or r.get("criterio_aceptacion") or ""
        resumen = (f'<span class="ti">{esc(r.get("titulo") or r.get("test"))}</span>'
                   + "".join(insignias)
                   + (f'<span class="co">{esc(breve[:150])}</span>' if breve else ""))

        clase = " cae" if r.get("veredicto") == "falla" else (
            " clave" if r.get("hero") else "")
        bloques.append(plegable(resumen, _detalle(r, ctx, faltan),
                                abierto=(r.get("veredicto") == "falla"),
                                ancla=str(r.get("test") or "")).replace(
                                    '<details class="fold"',
                                    f'<details class="fold{clase}"', 1))

    avisos = []
    if faltan:
        avisos.append(
            f'<div class="aviso"><b>{len(faltan)} captura(s) referenciadas no están '
            "en disco.</b> Aparecen como hueco con el nombre del fichero: saltárselas "
            "en silencio daría a entender que la evidencia está completa.</div>")
    if not fallan and not sin_ev:
        avisos.append(
            '<div class="aviso">Todas las pruebas pasan. Eso <b>no significa que la '
            "web esté bien</b>: significa que no falló nada de lo que se probó. Lo "
            'que no se probó está en <a href="' + ctx.url("alcance") +
            '">Alcance y límites</a>.</div>')

    resumen = f"{len(resultados)} pruebas"
    if fallan:
        resumen += f" · <b>{fallan} fallan</b>"
    if sin_ev:
        resumen += f" · {sin_ev} sin evaluar"
    resumen += f" · {n_cap} capturas"
    if n_vid:
        resumen += f" · {n_vid} vídeos"

    usados_v = sorted({r.get("veredicto") for r in resultados if r.get("veredicto")})
    usados_c = sorted({r.get("clasificacion_fallo") for r in resultados
                       if r.get("clasificacion_fallo")})
    usados_t = sorted(grupos)
    ficha = g.ficha("Evidencia", [("veredicto", usados_v), ("culpa", usados_c),
                                  ("tipo_seccion", usados_t)])

    return (encabezado(
        "Evidencia", resumen,
        "«resultados.json» — lo que ejecutó el Probador, con sus capturas y "
        "vídeos en disco. Pulse una prueba para ver su detalle.")
        + ficha + "".join(avisos) + "".join(bloques))
