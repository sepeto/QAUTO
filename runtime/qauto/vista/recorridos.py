"""vista/recorridos.py — pantalla 05 del deck: los recorridos del Explorador.

Un recorrido es un camino que hace un cliente de principio a fin. Los marcados
como `hero` son los críticos para el negocio y van destacados.

Cada uno enseña su criterio de aceptación —qué se considera que pasa— y sus
pasos en lenguaje natural. Los estados implicados enlazan con el mapa.
"""
from __future__ import annotations

from . import (Contexto, datos_sueltos, encabezado, esc, hueco,
               leer_artefacto, motivo_de_espera, pasos_bdd, plegable,
               vacia)
from . import glosario as g

REQUIERE = ("journeys", "journeys[].id")
APROVECHA = ("journeys[].titulo", "journeys[].hero", "journeys[].tipo_seccion",
             "journeys[].criterio_aceptacion", "journeys[].pasos_bdd",
             "journeys[].estados_implicados")

# los prefijos BDD que el Explorador escribe al principio de cada paso
_GUIAS = ("Dado que", "Dado", "Cuando", "Entonces", "Y", "Pero",
          "Given", "When", "Then", "And", "But")


def _partir_paso(paso: str) -> tuple[str, str]:
    """Separa la palabra guía del resto: («Cuando», «pulsa enviar»)."""
    limpio = (paso or "").strip()
    for g in sorted(_GUIAS, key=len, reverse=True):
        if limpio.lower().startswith(g.lower() + " "):
            return g, limpio[len(g):].strip()
    return "", limpio


def seccion(datos, ctx: Contexto) -> str:
    """Contrato de sección: `datos` es journeys.json ya validado, o None."""
    if datos is None:
        return vacia("Recorridos", "Todavía no hay recorridos",
                     motivo_de_espera("recorridos", ctx),
                     "Los recorridos salen del mapa: sin mapa cerrado, el "
                     "Explorador no tiene de dónde sacarlos.")

    recorridos = datos.get("journeys") or []
    if not recorridos:
        return vacia("Recorridos", "No se definió ningún recorrido",
                     "«journeys.json» existe pero está vacío.")

    # los nombres del mapa, para que los estados implicados se lean
    mapa = leer_artefacto(ctx.run_dir, "mapa.json") if ctx.run_dir else None
    nombres = {}
    if mapa:
        nombres = {e.get("id"): e.get("nombre") or e.get("id")
                   for e in (mapa.get("estados") or [])}

    # primero los críticos: es el orden en que hay que leerlos
    ordenados = sorted(recorridos, key=lambda j: (not j.get("hero"), j.get("id") or ""))
    criticos = sum(1 for j in recorridos if j.get("hero"))

    tarjetas = []
    for j in ordenados:
        pasos = pasos_bdd(j.get("pasos_bdd"))

        implicados = [e for e in (j.get("estados_implicados") or []) if e]
        chips = ""
        if implicados:
            trozos = "".join(
                f'<span class="enl">{esc(nombres.get(e, e))}</span>'
                for e in implicados)
            chips = (f'<div class="chips"><span class="rot">pantallas</span>'
                     f"{trozos}</div>")

        insignia = ('<span class="p e-critico">crítico para el negocio</span>'
                    if j.get("hero") else "")
        tipo = j.get("tipo_seccion")
        tipo_chip = (f'<span class="p e-gris" '
                     f'title="{esc(g.pista("tipo_seccion", tipo))}">'
                     f'{esc(g.etiqueta("tipo_seccion", tipo))}</span>'
                     if tipo and tipo != "otro" else "")

        criterio = j.get("criterio_aceptacion")
        bloque_criterio = (f'<p class="cri">{esc(criterio)}</p>'
                           if criterio else "")

        cuerpo = (
            datos_sueltos([
                ("identificador", f"<code>{esc(j.get('id'))}</code>"),
                ("tipo de pantalla", esc(tipo) if tipo else None),
                ("crítico para el negocio", "sí" if j.get("hero") else None),
            ])
            + (f'<div class="subt">qué se considera que pasa</div>{bloque_criterio}'
               if bloque_criterio else "")
            + (f'<div class="subt">los pasos</div>{pasos}' if pasos else "")
            + (f'<div class="subt">pantallas implicadas</div>{chips}'
               if chips else ""))

        n_pasos = len([p for p in (j.get("pasos_bdd") or []) if p])
        resumen = (f'<span class="ti">{esc(j.get("titulo") or j.get("id"))}</span>'
                   + insignia + tipo_chip
                   + (f'<span class="p e-gris">{n_pasos} pasos</span>'
                      if n_pasos else ""))

        tarjetas.append(
            plegable(resumen, cuerpo, abierto=bool(j.get("hero")),
                     ancla=str(j.get("id") or "")).replace(
                '<details class="fold"',
                '<details class="fold clave"' if j.get("hero")
                else '<details class="fold"', 1))

    aviso = ""
    if not criticos:
        aviso = ('<div class="aviso">Ningún recorrido está marcado como '
                 "<b>crítico para el negocio</b>. Sin esa marca, todos los "
                 "hallazgos pesan igual y la priorización del informe pierde "
                 "buena parte de su sentido.</div>")

    return (encabezado(
        "Recorridos",
        f"{len(recorridos)} recorridos"
        + (f" · {criticos} críticos para el negocio" if criticos else ""),
        "«journeys.json» — los caminos que el Explorador sacó del mapa. Pulse "
        "uno para ver su criterio de aceptación y sus pasos.")
        + g.ficha("Recorridos", [
            ("tipo_seccion", sorted({x.get("tipo_seccion") for x in recorridos
                                     if x.get("tipo_seccion")}))])
        + aviso + "".join(tarjetas))
