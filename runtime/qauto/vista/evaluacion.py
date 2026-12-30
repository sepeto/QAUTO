"""vista/evaluacion.py — la opinión de conjunto: ¿se entiende esta web?

El resto de la consola mira árboles: esta pantalla mira el bosque. Un sitio
puede pasar las doce pruebas y aun así no entenderse, no dar confianza o no
servir para lo que existe. Eso no lo detecta ninguna aserción.

El Evaluador puntúa cuatro cosas de 0 a 100, **cada una con su porqué**, y
escribe una opinión en prosa. Las cuatro puntuaciones y la nota global ya se
escribían desde v4; lo que faltaba era enseñarlas: hasta ahora solo alimentaban
la cifra de «nota» en la lista de análisis, con los razonamientos enterrados en
el JSON.

Aquí importa una distinción que la pantalla hace explícita: **una puntuación sin
su porqué es una opinión disfrazada de dato.** Por eso el razonamiento va al
lado del número y no detrás de un clic.
"""
from __future__ import annotations

from . import Contexto, categoria, encabezado, esc, hueco, plegable, vacia

REQUIERE = ("scores", "opinion", "procedencia")
APROVECHA = ("por_que", "nota_global")

# El orden importa: primero lo que vive el visitante, luego lo que consigue el
# negocio. Cada eje lleva la pregunta que de verdad contesta.
EJES = [
    ("ux", "Usabilidad", "¿Se maneja bien?",
     "Si un visitante llega y consigue hacer lo que venía a hacer, sin pelearse."),
    ("claridad", "Claridad", "¿Se entiende qué hace?",
     "Si en una sola visita queda claro qué es esto y cómo funciona, sin jerga."),
    ("confianza", "Confianza", "¿Transmite fiabilidad?",
     "Si el visitante se cree lo que lee y se atreve a dejar sus datos."),
    ("adecuacion_negocio", "Adecuación", "¿Sirve para lo que existe?",
     "Si la web cumple el propósito de su sector y su modelo de negocio."),
]


def _banda(n) -> tuple[str, str]:
    """La franja de una puntuación. Sin inventar precisión que no hay."""
    if n is None:
        return "e-gris", "sin puntuar"
    if n >= 80:
        return "e-bien", "sólido"
    if n >= 65:
        return "e-aviso", "aceptable"
    if n >= 45:
        return "e-serio", "flojo"
    return "e-critico", "problemático"


def seccion(datos, ctx: Contexto) -> str:
    """Contrato de sección: `datos` es evaluacion.json ya validado, o None."""
    if datos is None:
        return vacia(
            "Opinión de conjunto",
            "Este análisis no tiene opinión de conjunto",
            "No existe «evaluacion.json» en la carpeta del run.",
            "La escribe el Evaluador en la fase 6. Sin ella el análisis dice qué "
            "falla, pero no si la web se entiende — que es una pregunta distinta "
            "y que ninguna prueba automática contesta.")

    scores = datos.get("scores") or {}
    porque = datos.get("por_que") or {}
    global_ = datos.get("nota_global")

    # ── las cuatro puntuaciones, cada una con su razonamiento al lado ───────
    tarjetas = []
    for clave, titulo, pregunta, que_mide in EJES:
        n = scores.get(clave)
        clase, banda = _banda(n)
        razon = porque.get(clave)
        tarjetas.append(f"""
<article class="ev">
  <div class="evc">
    <div class="evn {clase.replace('e-', 'n-')}">{n if n is not None else '—'}</div>
    <div class="evt">
      <div class="evh">{esc(titulo)}</div>
      <div class="evp">{esc(pregunta)}</div>
      <span class="p {clase}" title="{esc(que_mide)}">{esc(banda)}</span>
    </div>
  </div>
  {'<div class="evr">' + esc(razon) + '</div>' if razon else
   '<div class="evr sin">El Evaluador puntuó pero no dejó escrito su porqué. '
   'Una puntuación sin razonamiento no se puede discutir ni verificar: léala '
   'con esa reserva.</div>'}
</article>""")

    # ── la nota global, y de dónde sale ─────────────────────────────────────
    validas = [scores.get(k) for k, *_ in EJES if scores.get(k) is not None]
    media = round(sum(validas) / len(validas), 1) if validas else None
    cabecera = ""
    if global_ is not None:
        cuadra = media is not None and abs(global_ - media) < 0.6
        nota_pie = (
            "Coincide con la media de los cuatro ejes."
            if cuadra else
            (f"La media simple de los cuatro ejes sería {media}. La nota global "
             "no es esa media: el Juez la pondera con el peso que cada eje tiene "
             "para este tipo de web." if media is not None else ""))
        clase, banda = _banda(global_)
        cabecera = f"""
<div class="cobertura">
  <div class="par"><span>Nota global de la web</span>
    <b>{global_:.0f}<span style="font-size:13px;font-weight:600;color:var(--tinta-3)">
      /100</span></b></div>
  <div class="riel"><i style="width:{min(100, max(0, global_))}%"></i></div>
  <div class="pie"><span class="p {clase}">{esc(banda)}</span> {esc(nota_pie)}</div>
</div>"""

    # ── la opinión en prosa ─────────────────────────────────────────────────
    opinion = datos.get("opinion") or ""
    bloque_opinion = ""
    if opinion:
        bloque_opinion = (
            categoria("La opinión, en prosa", 1,
                      "Lo que un evaluador diría si le preguntaras por esta web "
                      "en una frase larga, en vez de en cuatro números.")
            + f'<div class="opin">{esc(opinion)}</div>')

    ficha = plegable(
        '<span class="ti">Qué mide cada eje, y qué no</span>'
        '<span class="p e-gris">ficha explicativa</span>',
        '<div class="gg">'
        + "".join(f'<div class="gt"><div class="gk">{esc(t)}</div>'
                  f'<div class="gv"><b>{esc(p)}</b> {esc(q)}</div></div>'
                  for _c, t, p, q in EJES)
        + '<div class="gt"><div class="gk">qué NO es</div><div class="gv">'
        "<b>No es una medición.</b> Es un juicio, y por eso cada número lleva su "
        "razonamiento al lado: para que se pueda discutir. Los ejes técnicos "
        "medidos con motores están en Hallazgos, y ahí sí hay cifras "
        "reproducibles.</div></div></div>")

    return (encabezado(
        "Opinión de conjunto",
        (f"Nota global {global_:.0f}" if global_ is not None else "sin nota global")
        + " · cuatro ejes puntuados de 0 a 100",
        "«evaluacion.json» — " + esc(datos.get("procedencia") or "el Evaluador"))
        + ficha + cabecera
        + categoria("Los cuatro ejes", len(EJES),
                    "Cada puntuación va con su porqué: un número sin "
                    "razonamiento es una opinión disfrazada de dato.")
        + f'<div class="evs">{"".join(tarjetas)}</div>'
        + bloque_opinion)
