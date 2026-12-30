"""vista — la capa que enseña. Una función por sección, dos salidas.

El contrato que cumple TODA sección de este paquete:

    seccion(datos, ctx) -> str

- `datos` es el artefacto ya validado **o None** si todavía no existe.
- `ctx` es un `Contexto`: dice si los assets se sirven de disco (consola) o
  embebidos en base64 (informe), y dónde vive el run.

`datos=None` no es un error, es un caso normal: la sección devuelve
`hueco(motivo)`. Eso es lo que hace cumplir la regla 6 de la casa —degradación
declarada, nunca estimada— sin depender de que nadie se acuerde.

Y por eso la consola y el informe pueden compartir el mismo código: lo único
que cambia entre los dos es `ctx.modo_assets`.
"""
from __future__ import annotations

import html
import json
from dataclasses import dataclass, field
from pathlib import Path

from .. import tema
from ..estado import FASES, NOMBRES

# ─────────────────────────────────────────────────────────────────────────────
# El menú: las secciones del análisis y qué fase produce el dato de cada una
# ─────────────────────────────────────────────────────────────────────────────

# (clave, título, artefacto que la alimenta, fase que lo escribe)
SECCIONES = [
    ("resumen",    "Resumen",           None,                None),
    ("relato",     "Informe legible",   "relato.json",       "6"),
    ("vivo",       "En curso",          "estado.json",       "1"),
    ("chat",       "Pedir una prueba",  None,                None),
    ("mapa",       "Mapa del sitio",    "mapa.json",         "2"),
    ("recorridos", "Recorridos",        "journeys.json",     "3"),
    ("plan",       "Plan de pruebas",   "plan.json",         "4.1"),
    ("evidencia",  "Evidencia",         "resultados.json",   "4.1"),
    ("hallazgos",  "Hallazgos",         "auditoria.json",    "4.2"),
    ("evaluacion", "Opinión de conjunto", "evaluacion.json", "6"),
    ("alcance",    "Alcance y límites", "auditoria.json",    "6"),
    ("coste",      "Coste",             "coste.json",        "8"),
    ("evolucion",  "Evolución",         None,                None),
    ("informe",    "Informe",           "index.html",        "6"),
]


def esc(x) -> str:
    """Escapa para HTML. Todo lo que venga de un artefacto pasa por aquí."""
    return html.escape("" if x is None else str(x), quote=True)


@dataclass
class Contexto:
    """Lo que una sección necesita saber para pintarse."""

    run_dir: Path | None = None
    base_dir: Path | None = None
    slug: str | None = None
    run: str | None = None
    modo_assets: str = "disco"        # "disco" (consola) | "embebido" (informe)
    modo_tema: str = tema.MODO_POR_DEFECTO
    estado: dict | None = None        # estado.json del run, si lo hay
    extra: dict = field(default_factory=dict)

    def url(self, seccion: str = "") -> str:
        if not (self.slug and self.run):
            return "/"
        return f"/run/{self.slug}/{self.run}/{seccion}"


# ─────────────────────────────────────────────────────────────────────────────
# El hueco declarado — la pieza que hace cumplir la regla 6
# ─────────────────────────────────────────────────────────────────────────────

def hueco(titulo: str, motivo: str, detalle: str | None = None) -> str:
    """Lo que devuelve una sección cuando no tiene dato.

    Nunca una caja bonita vacía: siempre el porqué. Un análisis con huecos
    declarados es más creíble que uno sin huecos que no se puede verificar.
    """
    extra = f"<p>{esc(detalle)}</p>" if detalle else ""
    return (
        '<div class="hueco"><div class="ic"></div><div class="tx">'
        f"<h3>{esc(titulo)}</h3><p>{esc(motivo)}</p>{extra}"
        "</div></div>"
    )


def estado_de_seccion(clave: str, ctx: Contexto) -> tuple[str, str]:
    """(estado, pista) de una entrada del menú. Se LEE del run, no se deduce.

    estados: con_dato · esperando · no_evaluado · sin_fase
    """
    entrada = next((s for s in SECCIONES if s[0] == clave), None)
    if entrada is None:
        return "sin_fase", ""
    _, _, artefacto, fase = entrada
    if artefacto is None:
        return "con_dato", ""
    if ctx.run_dir and (ctx.run_dir / artefacto).exists():
        return "con_dato", ""
    if fase and ctx.estado:
        f = (ctx.estado.get("fases") or {}).get(fase, {})
        est = f.get("estado", "pendiente")
        if est == "omitida":
            return "no_evaluado", "omitida"
        if est == "fallida":
            return "no_evaluado", "falló"
        if est == "en_curso":
            return "esperando", "en curso"
        return "esperando", f"fase {fase}"
    return "esperando", ""


def motivo_de_espera(clave: str, ctx: Contexto) -> str:
    """La frase que explica por qué una sección todavía no tiene nada."""
    entrada = next((s for s in SECCIONES if s[0] == clave), None)
    if entrada is None:
        return "Esta sección no existe en este análisis."
    _, titulo, artefacto, fase = entrada
    if not fase:
        return f"«{titulo}» todavía no tiene datos."
    nombre = NOMBRES.get(fase, fase)
    if ctx.estado:
        est = (ctx.estado.get("fases") or {}).get(fase, {})
        situacion = est.get("estado", "pendiente")
        motivo = est.get("motivo")
        if situacion == "omitida":
            return (f"La fase {fase} · {nombre} se omitió en este análisis"
                    + (f": {motivo}" if motivo else "."))
        if situacion == "fallida":
            return (f"La fase {fase} · {nombre} falló"
                    + (f": {motivo}" if motivo else "."))
        if situacion == "en_curso":
            return (f"La fase {fase} · {nombre} está corriendo ahora mismo. "
                    f"En cuanto escriba «{artefacto}», esta sección se llena sola.")
    return (f"Todavía no existe «{artefacto}». Lo escribe la fase {fase} · {nombre}, "
            "que aún no ha cerrado.")


# ─────────────────────────────────────────────────────────────────────────────
# El armazón: lo que rodea a cualquier sección
# ─────────────────────────────────────────────────────────────────────────────

_MARCA = (
    '<div class="marca"><span class="mk">Q</span>QAuto</div>'
)


def _lateral_raiz(activo: str, indice: dict) -> str:
    n = sum(len(w["analisis"]) for w in indice.get("webs", []))
    filas = [
        f'<a href="/" class="{"on" if activo == "webs" else ""}">Webs'
        f'<span class="c">{len(indice.get("webs", []))}</span></a>',
        f'<a href="/analisis" class="{"on" if activo == "analisis" else ""}">Análisis'
        f'<span class="c">{n}</span></a>',
    ]
    return (f'<nav class="lat">{_MARCA}<div class="grp">Espacio de trabajo</div>'
            + "".join(filas) + "</nav>")


def _lateral_run(activo: str, ctx: Contexto, indice: dict) -> str:
    partes = [_MARCA,
              '<div class="grp">Espacio de trabajo</div>',
              '<a href="/">Webs</a>',
              f'<a href="/web/{esc(ctx.slug)}">{esc(ctx.slug)}</a>',
              '<div class="grp">Este análisis</div>']
    for clave, titulo, _art, _fase in SECCIONES:
        est, pista = estado_de_seccion(clave, ctx)
        if est == "con_dato":
            marca = " on" if clave == activo else ""
            partes.append(f'<a href="{ctx.url(clave)}" class="{marca.strip()}">{esc(titulo)}</a>')
        else:
            etiqueta = "no evaluado" if est == "no_evaluado" else (pista or "esperando")
            partes.append(
                f'<a href="{ctx.url(clave)}" class="{"on" if clave == activo else ""}"'
                f' style="color:var(--tinta-3)">{esc(titulo)}'
                f'<span class="pista">{esc(etiqueta)}</span></a>'
            )
    return f'<nav class="lat">{"".join(partes)}</nav>'


def armazon(titulo: str, cuerpo: str, *, miga: str = "", lateral: str = "",
            modo: str = tema.MODO_POR_DEFECTO, suelta: bool = False) -> str:
    """La página completa de la consola. Todo el CSS sale de tema.py."""
    clase = "consola suelta" if suelta else "consola"
    return f"""<!doctype html>
<html lang="es" data-modo="{esc(modo)}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(titulo)} · QAuto</title>
<style>{tema.css_consola(modo)}</style></head>
<body class="{clase}">
{lateral}
<div class="cont">
  <header class="sup"><div class="miga">{miga}</div>
    <div class="der"><span class="p e-gris e-liso">consola local</span></div></header>
  <main class="cnt-cuerpo">{cuerpo}</main>
</div>
</body></html>"""


def pagina_raiz(titulo: str, cuerpo: str, indice: dict, *, miga: str = "",
                activo: str = "webs", modo: str = tema.MODO_POR_DEFECTO) -> str:
    return armazon(titulo, cuerpo, miga=miga, modo=modo,
                   lateral=_lateral_raiz(activo, indice))


def pagina_run(titulo: str, cuerpo: str, ctx: Contexto, indice: dict, *,
               activo: str = "resumen", miga: str = "") -> str:
    return armazon(titulo, cuerpo, miga=miga, modo=ctx.modo_tema,
                   lateral=_lateral_run(activo, ctx, indice))


# ─────────────────────────────────────────────────────────────────────────────
# Utilidades compartidas por las secciones
# ─────────────────────────────────────────────────────────────────────────────

def leer_artefacto(run_dir, nombre: str):
    """El artefacto, o None si no está o no es JSON válido. Nunca revienta."""
    p = Path(run_dir) / nombre
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def nota(valor) -> str:
    """Una nota, o el hueco. Un `null` NUNCA se pinta como 0 (regla 6)."""
    if valor is None:
        return '<span class="v nulo">sin nota</span>'
    return f'<span class="v">{valor:.0f}</span>'


CLASE_SEVERIDAD = {"critica": "e-critico", "alta": "e-serio",
                   "media": "e-aviso", "baja": "e-gris"}


def pastillas_severidad(hallazgos: dict) -> str:
    """Las cuatro severidades, solo las que tienen algo."""
    if not hallazgos:
        return ""
    trozos = [f'<span class="p {CLASE_SEVERIDAD[s]}">{hallazgos.get(s, 0)} {s}</span>'
              for s in ("critica", "alta", "media", "baja") if hallazgos.get(s)]
    return f'<div class="sev">{"".join(trozos)}</div>' if trozos else ""


def fases_del_run(estado: dict | None) -> list[dict]:
    """Las nueve fases con su estado, en orden. Vacío si no hay estado.json."""
    if not estado:
        return []
    fases = estado.get("fases") or {}
    return [{"id": f, "nombre": NOMBRES[f],
             "estado": fases.get(f, {}).get("estado", "pendiente"),
             "motivo": fases.get(f, {}).get("motivo")}
            for f in FASES]


# ─────────────────────────────────────────────────────────────────────────────
# Piezas compartidas por todas las secciones
#
# Existen para que las nueve pantallas se parezcan entre sí sin copiar HTML:
# mismo encabezado, misma forma de declarar la fuente, mismo plegable. Si una
# sección necesita algo distinto, se añade aquí y lo heredan todas.
# ─────────────────────────────────────────────────────────────────────────────

def encabezado(titulo: str, resumen: str = "", fuente: str = "",
               derivada: bool = False) -> str:
    """El arranque de toda sección: título, una línea de resumen y la fuente.

    `fuente` no es decorativo: decir de dónde sale lo que se está viendo es
    parte de que el informe se pueda auditar. Toda sección debería declararla.
    """
    partes = [f"<h1>{esc(titulo)}</h1>"]
    if resumen:
        partes.append(f'<p class="baja">{resumen}</p>')
    if fuente:
        clase = "fuente derivada" if derivada else "fuente"
        etiqueta = "Derivado" if derivada else "Fuente"
        partes.append(f'<div class="{clase}"><b>{etiqueta}:</b> {fuente}</div>')
    return "".join(partes)


def plegable(resumen_html: str, cuerpo_html: str, abierto: bool = False,
             ancla: str = "") -> str:
    """Un bloque que se abre para ver el detalle.

    Usa `details.fold`, que ya vive en tema.py con sus estilos, sus reglas de
    impresión y su variante de alto contraste. Y usa `<details>` de HTML, no
    JavaScript: así el detalle también se abre en el informe autocontenido que
    el cliente recibe por correo y en el papel cuando se imprime.
    """
    ident = f' id="{esc(ancla)}"' if ancla else ""
    return (f'<details class="fold"{ident}{" open" if abierto else ""}>'
            f"<summary>{resumen_html}</summary>"
            f'<div class="cuerpo">{cuerpo_html}</div></details>')


def datos_sueltos(pares) -> str:
    """Una lista de «etiqueta → valor» para los detalles. Omite lo que no hay."""
    filas = [f'<div class="dato"><span class="dk">{esc(k)}</span>'
             f'<span class="dv">{v}</span></div>'
             for k, v in pares if v not in (None, "", [])]
    return f'<div class="datos">{"".join(filas)}</div>' if filas else ""


def pasos_bdd(pasos, guias=("Dado que", "Dado", "Cuando", "Entonces", "Y", "Pero",
                            "Given", "When", "Then", "And", "But")) -> str:
    """Los pasos de un recorrido, con su palabra guía separada."""
    lista = [p for p in (pasos or []) if p]
    if not lista:
        return ""
    filas = []
    for p in lista:
        limpio = str(p).strip()
        guia = ""
        for g in sorted(guias, key=len, reverse=True):
            if limpio.lower().startswith(g.lower() + " "):
                guia, limpio = g, limpio[len(g):].strip()
                break
        filas.append(f'<li><span class="g">{esc(guia)}</span>'
                     f"<span>{esc(limpio)}</span></li>")
    return f'<ul class="bdd">{"".join(filas)}</ul>'


def asset(ctx: Contexto, rel: str, mini: bool = False) -> str | None:
    """La URL de una captura o un vídeo según la salida.

    Es la única diferencia real entre la consola y el informe autocontenido, y
    por eso vive aquí y no repetida en cada sección.

    `mini=True` pide la versión ligera: solo tiene sentido en la consola, donde
    una rejilla puede cargar veinte capturas a la vez. El informe siempre lleva
    el original, porque ahí la captura es la prueba.
    """
    if not rel or not ctx.run_dir:
        return None
    if not (Path(ctx.run_dir) / rel).exists():
        return None
    if ctx.modo_assets == "embebido":
        return rel          # ruta relativa a la carpeta del run
    sufijo = "?mini=1" if mini else ""
    return f"/assets/{ctx.slug}/{ctx.run}/{rel}{sufijo}"


def vacia(titulo: str, motivo_titulo: str, motivo: str,
          detalle: str | None = None) -> str:
    """Una sección sin datos, pero con su título puesto.

    Un hueco suelto no dice en qué pantalla estás. Que la sección conserve su
    encabezado es lo que permite entender que **esta** pantalla es la que está
    vacía, y no que la consola se haya perdido.
    """
    return encabezado(titulo) + hueco(motivo_titulo, motivo, detalle)


def categoria(titulo: str, cuantos: int, explicacion: str = "") -> str:
    """La cabecera que separa un grupo de cosas del siguiente.

    Agrupar no es decorar: si veinte pruebas van seguidas sin corte, no se ve
    que diez son de listados y diez de formularios, ni que a los formularios se
    les aplica un criterio distinto.
    """
    return (f'<div class="cat"><h2>{esc(titulo)}</h2>'
            f'<span class="cn">{cuantos}</span>'
            + (f'<span class="cq">{esc(explicacion)}</span>' if explicacion else "")
            + '<span class="cd"></span></div>')
