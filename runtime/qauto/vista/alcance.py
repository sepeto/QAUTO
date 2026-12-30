"""vista/alcance.py — pantalla 10 del deck: qué NO se miró, y por qué.

Es la pantalla que sostiene el discurso entero de QAuto, así que merece más
cuidado que las demás. Un informe que solo cuenta lo que encontró no está
diciendo lo más importante.

Junta cinco fuentes, todas ya escritas por el run:

  · las degradaciones declaradas en `auditoria.json`
  · las degradaciones vivas de `estado.json`
  · el motivo de cada fase omitida o fallida
  · la cobertura del mapa: pantallas encontradas frente a universo declarado
  · los ejes que quedaron sin medir, con su motivo

Reglas de esta pantalla: las degradaciones se muestran **enteras**, sin
recortar —resumir una degradación la vuelve inútil— y el coste dice «sin
instrumentar», nunca «0 €».
"""
from __future__ import annotations

from . import (Contexto, encabezado, esc, hueco, leer_artefacto,
               motivo_de_espera, vacia)
from ..estado import NOMBRES

REQUIERE = ()
APROVECHA = ("degradaciones", "ejes", "coste_eur", "no_me_los_creeria")

# Cuánto pesa cada tipo de límite, para poder ordenarlos por lo que más duele.
_DURO = ("no se comprob", "no evaluado", "no_evaluado", "sin autorizaci",
         "falló", "fallo", "no está disponible", "no disponible")


def _gravedad(texto: str) -> str:
    t = (texto or "").lower()
    if any(x in t for x in _DURO):
        return "duro"
    if "sin instrumentar" in t or "no se pudo medir" in t:
        return "blando"
    return ""


def _cobertura(ctx: Contexto) -> str:
    """Pantallas mapeadas frente a universo declarado."""
    mapa = leer_artefacto(ctx.run_dir, "mapa.json") if ctx.run_dir else None
    if not mapa:
        return ""
    hallados = len(mapa.get("estados") or [])
    universo = mapa.get("universo_estimado")
    fuente = mapa.get("fuente_del_universo")

    if universo is None:
        return ('<div class="cobertura"><div class="par">'
                "<span>Cobertura del mapa</span><b>sin declarar</b></div>"
                '<div class="pie">Este análisis no declaró un universo de pantallas, '
                "así que <b>no se puede afirmar qué porcentaje del sitio cubre</b>. "
                "Es un límite, no un detalle.</div></div>")

    pct = min(100, round(100 * hallados / universo)) if universo else 0
    coletilla = ""
    if fuente == "declarado":
        coletilla = (" El universo lo declaró el Cartógrafo a mano, así que este "
                     "porcentaje mide <b>tipos de pantalla</b>, no cada página "
                     "individual del sitio.")
    return f"""
<div class="cobertura">
  <div class="par"><span>Cobertura del mapa</span>
    <b>{hallados} de {universo}</b></div>
  <div class="riel"><i style="width:{pct}%"></i></div>
  <div class="pie">{pct} % de lo declarado.{coletilla}</div>
</div>"""


def _limite(que: str, texto: str, clase: str = "") -> str:
    return (f'<article class="limite {clase}"><div class="qu">{esc(que)}</div>'
            f'<div class="tx">{esc(texto)}</div></article>')


def seccion(datos, ctx: Contexto) -> str:
    """Contrato de sección: `datos` es auditoria.json ya validado, o None."""
    estado = ctx.estado
    if datos is None and not estado:
        return vacia("Alcance y límites",
                     "Todavía no se puede declarar el alcance",
                     motivo_de_espera("alcance", ctx),
                     "El alcance se cierra al final: hasta que no terminan las "
                     "mediciones no se sabe qué quedó fuera.")

    datos = datos or {}
    limites = []

    # 1 · las degradaciones de la auditoría, enteras
    for d in (datos.get("degradaciones") or []):
        limites.append(_limite("degradación declarada", d, _gravedad(d)))

    # 2 · las degradaciones vivas del estado del run
    for d in ((estado or {}).get("degradaciones_vivas") or []):
        limites.append(_limite("degradación del run", str(d), _gravedad(str(d))))

    # 3 · fases omitidas o fallidas, con su motivo
    for fid, f in ((estado or {}).get("fases") or {}).items():
        if f.get("estado") in ("omitida", "fallida"):
            nombre = NOMBRES.get(fid, fid)
            motivo = f.get("motivo") or "sin motivo escrito"
            limites.append(_limite(
                f"fase {fid} · {nombre} — {f['estado']}", motivo, "duro"))

    # 4 · ejes que no se midieron
    for e in (datos.get("ejes") or []):
        if e.get("estado") != "medido":
            limites.append(_limite(
                f"aspecto «{e.get('eje')}» — {e.get('estado')}",
                e.get("motivo") or "sin motivo escrito", "duro"))

    # 5 · el coste: null NUNCA es cero
    coste = datos.get("coste_eur", "ausente")
    if coste is None:
        limites.append(_limite(
            "coste del análisis",
            "Sin instrumentar. El harness no expone de forma fiable el consumo "
            "de tokens, así que el campo vale null en vez de 0. No se lee como "
            "«este análisis fue gratis», se lee como «no se pudo medir».",
            "blando"))

    # los duros primero: es lo que más condiciona leer el informe
    orden = {"duro": 0, "": 1, "blando": 2}
    limites.sort(key=lambda h: orden.get(
        "duro" if "duro" in h[:60] else ("blando" if "blando" in h[:60] else ""), 1))

    no_creo = datos.get("no_me_los_creeria") or []
    bloque_no_creo = ""
    if no_creo:
        bloque_no_creo = (
            f'<div class="aviso"><b>{len(no_creo)} prueba(s) pasan pero su '
            "evidencia no da para afirmarlo con seguridad.</b> Están detalladas "
            "en «Hallazgos».</div>")

    if not limites:
        cuerpo = hueco(
            "Este análisis no declaró ningún límite",
            "Ni degradaciones, ni fases omitidas, ni aspectos sin medir.",
            "Conviene desconfiar: un análisis sin ningún límite declarado suele "
            "significar que nadie los buscó, no que no los haya.")
    else:
        cuerpo = f'<div class="limites">{"".join(limites)}</div>'

    duros = sum(1 for h in limites if "duro" in h[:60])
    resumen = f"{len(limites)} límite(s) declarados"
    if duros:
        resumen += f" · {duros} condicionan lo que se puede afirmar"

    return (encabezado(
        "Alcance y límites", esc(resumen),
        "lo que el propio análisis declaró, no una lectura posterior. Los "
        "textos van enteros, sin recortar.")
        + f"""
{_cobertura(ctx)}
{bloque_no_creo}
{cuerpo}
""")
