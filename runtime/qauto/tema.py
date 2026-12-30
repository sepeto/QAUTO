"""Sistema visual de QAuto.

Tokens de color, paleta de datos validada, los cinco modos de
previsualización y la hoja de estilos que consume `dashboard.py`.

La paleta de datos está **validada** con el validador de visualización contra
la superficie real de cada modo — no elegida a ojo.

Para poner tu marca: cambia `MARCA`, los `vars` de cada modo y `NOMBRE`.
"""

from __future__ import annotations

import base64
import os
from functools import lru_cache
from pathlib import Path

__all__ = [
    "MARCA", "SERIES", "TOPE_TODOS_CONTRA_TODOS", "ESTADO", "MODOS",
    "css", "fuente_css", "marcador_svg", "patrones_svg",
    "serie", "modo_valido",
]


# ─────────────────────────────────────────────────────────────────────────────
# 1 · Marca
# ─────────────────────────────────────────────────────────────────────────────

MARCA = {
    "oscuro":       "#12343B",   # superficies oscuras y titulares
    "acento":     "#0F766E",   # acento primario
    "cta":        "#C2410C",   # reservado a la llamada a la acción principal
    "acento_suave": "#3B7F86",
    "tinta":      "#2E2E2E",
    "gris_osc":   "#555555",
    "gris_med":   "#696969",
    "gris_2":     "#E8E8E8",
    "gris_1":     "#F8F8F8",
}

#: Degradado de las cabeceras.
DEGRADADO_MARCA = "linear-gradient(to top, #12343B, rgba(18,52,59,0))"

#: Forma de los marcadores de sección.
MARCADOR = "circle(50%)"

#: Nombre que firma el informe completo.
NOMBRE = "QAuto"


# ─────────────────────────────────────────────────────────────────────────────
# 2 · Paleta de datos (validada, no elegida a ojo)
# ─────────────────────────────────────────────────────────────────────────────

#: Series categóricas en **orden fijo**. Nunca se ciclan: una séptima serie se
#: agrupa en «Otros» o se facetea, jamás se genera un tono nuevo.
#:
#: Verificado en pares adyacentes (barras, áreas, líneas) en ambos modos:
#: banda de luminosidad, suelo de croma, separación para daltonismo y contraste.
SERIES = {
    "claro":    ["#2A5BE8", "#DC2A2A", "#00A088", "#C77500", "#8B45E0", "#D6259B"],
    "profundo": ["#6B8AFF", "#E8484F", "#13A98A", "#C08512", "#A177E8", "#DB4F9E"],
}

#: Tope para formas que enfrentan todos los pares entre sí (dispersión,
#: burbujas, mapas de calor): solo los tres primeros slots están verificados
#: para ese caso, en ambos modos. A partir del cuarto: agrupar o facetear.
TOPE_TODOS_CONTRA_TODOS = 3

#: Colores de estado. **Fijos, nunca tematizados**, deliberadamente distintos de
#: los slots de serie y del color de llamada a la acción. Van siempre con icono y etiqueta.
ESTADO = {
    "bien":    {"color": "#0CA30C", "icono": "●", "etiqueta": "bien"},
    "aviso":   {"color": "#FAB219", "icono": "▲", "etiqueta": "aviso"},
    "serio":   {"color": "#EC835A", "icono": "◆", "etiqueta": "serio"},
    "critico": {"color": "#D03B3B", "icono": "■", "etiqueta": "crítico"},
    "gris":    {"color": "#898781", "icono": "○", "etiqueta": "no verificable"},
}

#: Severidad de hallazgo → color de estado. La severidad ordena el plan de
#: acción; no pondera el score.
SEVERIDAD_A_ESTADO = {
    "critico": "critico", "alto": "serio", "medio": "aviso",
    "bajo": "gris", "info": "gris",
}


# ─────────────────────────────────────────────────────────────────────────────
# 3 · Los cinco modos
# ─────────────────────────────────────────────────────────────────────────────
#
# Los cinco salen de los mismos tokens: cambian superficies y densidad, **no el
# significado de un color**. Cambiar de modo no cambia ningún dato ni ningún
# veredicto, y el validador comprueba que el recuento de hallazgos visibles es
# idéntico en los cinco.

MODOS: dict[str, dict] = {
    "claro": {
        "etiqueta": "Claro",
        "descripcion": "El entregable. Se lee en pantalla y se imprime decente.",
        "paleta": "claro",
        "vars": {
            "plano": "#F8F8F8", "sup": "#FFFFFF", "sup-2": "#FBFBFD",
            "tinta": "#2E2E2E", "tinta-2": "#555555", "tinta-3": "#696969",
            "titular": "#12343B", "acento": "#0F766E", "acento-tinta": "#FFFFFF",
            "borde": "rgba(18,52,59,.12)", "borde-fuerte": "rgba(18,52,59,.28)",
            "rejilla": "#E8E8E8", "eje": "#C9C9CE",
            "sombra": "0 1px 2px rgba(18,52,59,.06), 0 10px 30px rgba(18,52,59,.07)",
            "sombra-alta": "0 2px 6px rgba(18,52,59,.08), 0 22px 50px rgba(18,52,59,.11)",
            "hero-fondo": "linear-gradient(148deg,#12343B 0%,#14474D 45%,#0F766E 130%)",
            "hero-tinta": "#FFFFFF",
            "velo": "linear-gradient(to top,rgba(18,52,59,.92),rgba(18,52,59,.35))",
            "brillo": "radial-gradient(60% 70% at 12% 0%,rgba(15,118,110,.10),transparent 70%)",
            "radio": "14px", "borde-ancho": "1px",
        },
    },
    "profundo": {
        "etiqueta": "Profundo",
        "descripcion": "Presentación en sala y proyector. El modo que impresiona.",
        "paleta": "profundo",
        "vars": {
            "plano": "#071A1E", "sup": "#0E2A30", "sup-2": "#143A42",
            "tinta": "#FFFFFF", "tinta-2": "#C3D9DC", "tinta-3": "#93B1B6",
            "titular": "#FFFFFF", "acento": "#4FC3B5", "acento-tinta": "#071A1E",
            "borde": "rgba(255,255,255,.16)", "borde-fuerte": "rgba(255,255,255,.38)",
            "rejilla": "rgba(255,255,255,.10)", "eje": "rgba(255,255,255,.30)",
            "sombra": "0 1px 2px rgba(0,0,0,.45), 0 12px 34px rgba(0,0,0,.40)",
            "sombra-alta": "0 2px 8px rgba(0,0,0,.5), 0 26px 60px rgba(0,0,0,.45)",
            "hero-fondo": "linear-gradient(148deg,#071A1E 0%,#143A42 50%,#0F766E 150%)",
            "hero-tinta": "#FFFFFF",
            "velo": "linear-gradient(to top,rgba(7,26,30,.94),rgba(7,26,30,.30))",
            "brillo": ("radial-gradient(50% 60% at 8% -5%,rgba(79,195,181,.28),transparent 70%),"
                       "radial-gradient(45% 55% at 100% 8%,rgba(199,117,0,.12),transparent 70%)"),
            "radio": "14px", "borde-ancho": "1px",
        },
    },
    "alto-contraste": {
        "etiqueta": "Alto contraste",
        "descripcion": "Accesibilidad y visión reducida. Bordes gruesos y textura además de color.",
        "paleta": "claro",
        "textura": True,
        "vars": {
            "plano": "#FFFFFF", "sup": "#FFFFFF", "sup-2": "#FFFFFF",
            "tinta": "#000000", "tinta-2": "#000000", "tinta-3": "#1A1A1A",
            "titular": "#000000", "acento": "#0000CC", "acento-tinta": "#FFFFFF",
            "borde": "#000000", "borde-fuerte": "#000000",
            "rejilla": "#767676", "eje": "#000000",
            "sombra": "none", "sombra-alta": "none",
            "hero-fondo": "#000000", "hero-tinta": "#FFFFFF",
            "velo": "rgba(0,0,0,.88)", "brillo": "none",
            "radio": "4px", "borde-ancho": "2px",
        },
    },
    "impresion": {
        "etiqueta": "Impresión",
        "descripcion": "PDF y papel. Sin degradados, sin sombras, series por textura.",
        "paleta": "claro",
        "textura": True,
        "vars": {
            "plano": "#FFFFFF", "sup": "#FFFFFF", "sup-2": "#FFFFFF",
            "tinta": "#111111", "tinta-2": "#333333", "tinta-3": "#555555",
            "titular": "#000000", "acento": "#12343B", "acento-tinta": "#FFFFFF",
            "borde": "#999999", "borde-fuerte": "#333333",
            "rejilla": "#DDDDDD", "eje": "#666666",
            "sombra": "none", "sombra-alta": "none",
            "hero-fondo": "#FFFFFF", "hero-tinta": "#000000",
            "velo": "rgba(255,255,255,0)", "brillo": "none",
            "radio": "6px", "borde-ancho": "1px",
        },
    },
    "neutro-cliente": {
        "etiqueta": "Neutro",
        "descripcion": "Gris y sin el nombre de QAuto. Para entregar el informe bajo la marca del cliente.",
        "paleta": "claro",
        "sin_marca": True,   # oculta el nombre y retira el color del chrome
        "vars": {
            "plano": "#F4F4F5", "sup": "#FFFFFF", "sup-2": "#FAFAFA",
            "tinta": "#1A1A1A", "tinta-2": "#4A4A4A", "tinta-3": "#6E6E6E",
            "titular": "#1A1A1A", "acento": "#3A3A3A", "acento-tinta": "#FFFFFF",
            "borde": "rgba(0,0,0,.12)", "borde-fuerte": "rgba(0,0,0,.30)",
            "rejilla": "#E4E4E5", "eje": "#B4B4B6",
            "sombra": "0 1px 2px rgba(0,0,0,.05), 0 10px 26px rgba(0,0,0,.06)",
            "sombra-alta": "0 2px 6px rgba(0,0,0,.07), 0 20px 44px rgba(0,0,0,.09)",
            "hero-fondo": "linear-gradient(148deg,#2B2B2E 0%,#404046 100%)",
            "hero-tinta": "#FFFFFF",
            "velo": "linear-gradient(to top,rgba(30,30,32,.92),rgba(30,30,32,.35))",
            "brillo": "none",
            "radio": "12px", "borde-ancho": "1px",
        },
    },
}

MODO_POR_DEFECTO = "claro"


def modo_valido(nombre: str | None) -> str:
    """Devuelve un modo existente; cae al de por defecto si no lo reconoce."""
    return nombre if nombre in MODOS else MODO_POR_DEFECTO


def serie(indice: int, paleta: str = "claro") -> str:
    """Color de la serie *indice* (0-based) sin ciclar.

    Pedir más series de las que hay es un error de diseño del gráfico, no algo
    que se resuelva generando un tono: se devuelve el gris de «no verificable»
    para que se vea en la revisión.
    """
    tonos = SERIES.get(paleta, SERIES["claro"])
    return tonos[indice] if 0 <= indice < len(tonos) else ESTADO["gris"]["color"]


# ─────────────────────────────────────────────────────────────────────────────
# 4 · Assets embebidos
# ─────────────────────────────────────────────────────────────────────────────

def _dir_assets() -> Path | None:
    """Localiza `skills/qauto/assets/`, con `QAUTO_ASSETS` como anulación."""
    env = os.environ.get("QAUTO_ASSETS")
    if env and Path(env).is_dir():
        return Path(env)
    aqui = Path(__file__).resolve()
    for cand in (
        aqui.parents[2] / ".claude" / "skills" / "qauto" / "assets",  # runtime/qauto → <raíz>/.claude/...
        aqui.parents[2] / "skills" / "qauto" / "assets",
        aqui.parents[1] / "assets",
        aqui.parent / "assets",
    ):
        if cand.is_dir():
            return cand
    return None


@lru_cache(maxsize=8)
def _data_uri(relativa: str, mime: str) -> str | None:
    base = _dir_assets()
    if base is None:
        return None
    f = base / relativa
    if not f.is_file():
        return None
    return f"data:{mime};base64," + base64.b64encode(f.read_bytes()).decode("ascii")


def fuente_css() -> str:
    """`@font-face` con Raleway embebida, o cadena vacía si no está el asset.

    El entregable abre en `file://` sin red: una `@import` a un servicio de
    fuentes sería una promesa rota. Sin el asset, la pila de reserva mantiene el
    informe correcto, con otra letra.
    """
    uri = _data_uri("fuentes/raleway-latin.woff2", "font/woff2")
    if not uri:
        return ""
    return (
        "@font-face{font-family:'Raleway';font-style:normal;font-weight:100 900;"
        f"font-display:swap;src:url({uri}) format('woff2');"
        "unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,"
        "U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,"
        "U+2212,U+2215,U+FEFF,U+FFFD;}"
    )


def hay_fuente() -> bool:
    """`True` si la tipografía de marca va embebida en el entregable."""
    return bool(fuente_css())


def marcador_svg(relleno: str = "currentColor", lado: int = 16) -> str:
    """Punto usado como marcador."""
    return (
        f'<svg viewBox="0 0 24 24" width="{lado}" height="{lado}" aria-hidden="true" '
        f'focusable="false"><circle cx="12" cy="12" r="10.5" '
        f'fill="{relleno}"/></svg>'
    )


def patrones_svg(paleta: str = "claro") -> str:
    """`<defs>` con una textura por serie, para `alto-contraste` e `impresion`.

    La textura es el canal de accesibilidad: cuando el color no puede cargar la
    identidad solo, la carga la trama. Se alterna 45° y 135°, y la densidad
    aumenta con el índice de slot para que también funcione en escala de grises.
    """
    trozos = ['<defs>']
    for i, color in enumerate(SERIES.get(paleta, SERIES["claro"])):
        ang = 45 if i % 2 == 0 else 135
        paso = 5 + i          # densidad creciente: legible en gris y en papel
        trozos.append(
            f'<pattern id="tex-{i}" patternUnits="userSpaceOnUse" width="{paso}" '
            f'height="{paso}" patternTransform="rotate({ang})">'
            f'<rect width="{paso}" height="{paso}" fill="{color}" fill-opacity=".18"/>'
            f'<line x1="0" y1="0" x2="0" y2="{paso}" stroke="{color}" stroke-width="2"/>'
            f'</pattern>'
        )
    trozos.append('</defs>')
    return "".join(trozos)


# ─────────────────────────────────────────────────────────────────────────────
# 5 · La hoja de estilos
# ─────────────────────────────────────────────────────────────────────────────

def _bloque_modo(nombre: str, cfg: dict) -> str:
    vars_css = "".join(f"--{k}:{v};" for k, v in cfg["vars"].items())
    paleta = cfg.get("paleta", "claro")
    vars_css += "".join(f"--serie-{i+1}:{c};" for i, c in enumerate(SERIES[paleta]))
    vars_css += "".join(f"--estado-{k}:{v['color']};" for k, v in ESTADO.items())
    sel = f':root[data-modo="{nombre}"]'
    fuera = ""
    if cfg.get("sin_marca"):
        fuera = f'{sel} .marca-logo,{sel} .marca-solo{{display:none!important}}'
    if cfg.get("textura"):
        fuera += f'{sel} .usa-textura .marca-datos{{stroke:var(--tinta);stroke-width:1.5}}'
    return f"{sel}{{{vars_css}}}{fuera}"


_CSS_ESTATICO = r"""
/* ═══ base ═══════════════════════════════════════════════════════════════ */
*,*::before,*::after{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{
  margin:0;background:var(--plano);color:var(--tinta);
  font-family:Raleway,"Segoe UI",system-ui,-apple-system,sans-serif;
  font-size:15px;line-height:1.62;font-weight:400;
  -webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility;
}
body::before{
  content:"";position:fixed;inset:0;pointer-events:none;z-index:0;
  background:var(--brillo);
}
.qa-wrap{position:relative;z-index:1;max-width:1240px;margin:0 auto;padding:0 22px 110px}
a{color:var(--acento);text-underline-offset:3px}
code,kbd{font-family:ui-monospace,"Cascadia Code",Consolas,monospace;font-size:.9em}
:focus-visible{outline:3px solid var(--acento);outline-offset:3px;border-radius:4px}
::selection{background:color-mix(in srgb,var(--acento) 26%,transparent)}

h1,h2,h3,h4{color:var(--titular);letter-spacing:-.018em;margin:0;text-wrap:balance}
h1{font-size:clamp(30px,5vw,52px);line-height:1.08;font-weight:300}
h1 strong{font-weight:700}
h2{font-size:clamp(21px,2.6vw,31px);line-height:1.16;font-weight:650;letter-spacing:-.024em}
h3{font-size:16.5px;font-weight:650;letter-spacing:-.012em}
h4{font-size:14.5px;font-weight:650}
p{margin:0 0 12px}
.sub{color:var(--tinta-2);max-width:76ch;margin:0 0 26px;font-size:15.5px;line-height:1.6}
.num{font-variant-numeric:tabular-nums}

/* ═══ marcador de sección ═══════════════════════ */
.hex{
  display:inline-grid;place-items:center;flex:0 0 auto;
  clip-path:circle(50%);
  width:34px;aspect-ratio:1/1.1;color:var(--acento-tinta);
  background:linear-gradient(140deg,var(--acento),color-mix(in srgb,var(--acento) 62%,var(--titular)));
  font-size:12.5px;font-weight:700;letter-spacing:.02em;
  transition:transform .25s cubic-bezier(.22,.9,.3,1);
}
.sec-cab:hover .hex{transform:rotate(-8deg) scale(1.06)}
.hex.sm{width:15px;font-size:0;background:var(--acento)}
.hex.lg{width:46px;font-size:15px}
li>.hex.sm{margin-right:9px}

/* ═══ cabecera hero ══════════════════════════════════════════════════════ */
/* Tres capas sobre el degradado de marca: una malla de luz, una trama de
   puntos y el velo. Todas son *chrome*: ni una
   toca una marca de datos. */
.hero{
  position:relative;overflow:hidden;border-radius:calc(var(--radio) + 12px);
  background:var(--hero-fondo);color:var(--hero-tinta);
  padding:clamp(34px,5.2vw,72px) clamp(28px,4.6vw,64px);
  margin:22px 0 48px;box-shadow:var(--sombra-alta);
  isolation:isolate;
}
/* Malla de luz: dos focos que dan profundidad al plano. */
.hero::before{
  content:"";position:absolute;inset:0;z-index:-2;pointer-events:none;
  background:
    radial-gradient(42% 78% at 82% -10%, color-mix(in srgb,var(--acento) 55%,transparent), transparent 68%),
    radial-gradient(38% 62% at -6% 104%, color-mix(in srgb,var(--acento) 32%,transparent), transparent 70%);
  opacity:.85;
}
/* Círculo sobredimensionado y sangrado por la derecha. Se desvanece
   con una máscara hacia abajo y a la izquierda: sin ella el recorte deja un
   canto duro en mitad del hero que se lee como un error de maquetación, no
   como un motivo de marca. */
.hero::after{
  content:"";position:absolute;right:-18%;top:-64%;width:66%;aspect-ratio:1;z-index:-1;
  background:var(--velo);opacity:.34;pointer-events:none;
  clip-path:circle(50%);
  -webkit-mask-image:linear-gradient(205deg,#000 28%,transparent 78%);
          mask-image:linear-gradient(205deg,#000 28%,transparent 78%);
}
.hero>*{position:relative;z-index:1}
.hero h1{
  color:var(--hero-tinta);font-size:clamp(34px,6vw,64px);line-height:1.04;
  letter-spacing:-.03em;font-weight:200;text-wrap:balance;
}
.hero h1 strong{
  font-weight:700;letter-spacing:-.035em;
  background:linear-gradient(96deg,var(--hero-tinta) 22%,color-mix(in srgb,var(--hero-tinta) 62%,var(--acento)) 100%);
  -webkit-background-clip:text;background-clip:text;color:transparent;
}
.hero .lede{
  color:color-mix(in srgb,var(--hero-tinta) 80%,transparent);
  font-size:clamp(15px,1.55vw,19px);max-width:62ch;margin:18px 0 0;
  font-weight:300;line-height:1.55;
}
.marca-logo{
  font-size:clamp(20px,2.2vw,26px);font-weight:800;letter-spacing:-.01em;
  margin-bottom:clamp(26px,3.4vw,38px);
}
.hero-meta{display:flex;flex-wrap:wrap;gap:9px;margin-top:clamp(26px,3.2vw,36px)}
.pill{
  font-size:12px;padding:6px 15px;border-radius:999px;font-weight:550;
  letter-spacing:.015em;backdrop-filter:blur(6px);
  border:1px solid color-mix(in srgb,var(--hero-tinta) 32%,transparent);
  background:color-mix(in srgb,var(--hero-tinta) 9%,transparent);
  color:color-mix(in srgb,var(--hero-tinta) 92%,transparent);
  transition:border-color .18s ease, background .18s ease;
}
.pill:hover{
  border-color:color-mix(in srgb,var(--hero-tinta) 62%,transparent);
  background:color-mix(in srgb,var(--hero-tinta) 16%,transparent);
}

/* ═══ conmutador de modo ═════════════════════════════════════════════════ */
.modos{
  position:sticky;top:0;z-index:30;display:flex;gap:6px;flex-wrap:wrap;
  align-items:center;padding:10px 0;margin-bottom:6px;
  background:color-mix(in srgb,var(--plano) 88%,transparent);
  backdrop-filter:blur(9px);border-bottom:1px solid var(--borde);
}
.modos .et{font-size:11px;text-transform:uppercase;letter-spacing:.1em;
  color:var(--tinta-3);font-weight:650;margin-right:6px}
.modos button{
  font:inherit;font-size:12.5px;font-weight:550;padding:6px 13px;cursor:pointer;
  border-radius:999px;border:var(--borde-ancho) solid var(--borde);
  background:var(--sup);color:var(--tinta-2);transition:.14s ease;
}
.modos button:hover{border-color:var(--borde-fuerte);color:var(--tinta);transform:translateY(-1px)}
.modos button[aria-pressed="true"]{
  background:var(--acento);color:var(--acento-tinta);border-color:var(--acento);
  box-shadow:0 2px 10px color-mix(in srgb,var(--acento) 34%,transparent)}

/* ═══ superficies ════════════════════════════════════════════════════════ */
.card{
  background:var(--sup);border:var(--borde-ancho) solid var(--borde);
  border-radius:var(--radio);box-shadow:var(--sombra);
  transition:transform .22s cubic-bezier(.22,.9,.3,1), box-shadow .22s ease, border-color .22s ease;
}
.card:hover{transform:translateY(-2px);box-shadow:var(--sombra-alta);border-color:var(--borde-fuerte)}
section{margin:0 0 clamp(48px,6vw,74px);scroll-margin-top:82px}
.sec-cab{display:flex;align-items:center;gap:14px;margin-bottom:8px}
/* Filete de marca bajo cada título: ordena la página sin añadir ruido. */
.sec-cab::after{
  content:"";flex:1;height:1px;
  background:linear-gradient(90deg,var(--borde-fuerte),transparent);
}
.grid{display:grid;gap:16px}
@media(min-width:780px){.g2{grid-template-columns:1fr 1fr}.g3{grid-template-columns:repeat(3,1fr)}}

/* ═══ tarjetas KPI ═══════════════════════════════════════════════════════ */
.kpis{display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(182px,1fr))}
.kpi{
  position:relative;overflow:hidden;padding:22px 21px 19px;
  background:var(--sup);border:var(--borde-ancho) solid var(--borde);
  border-radius:var(--radio);box-shadow:var(--sombra);
  transition:transform .22s cubic-bezier(.22,.9,.3,1), box-shadow .22s ease;
}
.kpi:hover{transform:translateY(-3px);box-shadow:var(--sombra-alta)}
/* Filete de estado a la izquierda + un halo del mismo color al fondo. El halo
   es decoración de tarjeta, no codifica valor: el estado lo dicen el filete,
   la cifra y el texto. */
.kpi::after{content:"";position:absolute;inset:0 auto 0 0;width:3px;background:var(--acento)}
.kpi::before{
  content:"";position:absolute;right:-30%;top:-60%;width:75%;aspect-ratio:1;
  border-radius:50%;pointer-events:none;opacity:.05;background:var(--acento);
  transition:opacity .22s ease,transform .22s ease;
}
.kpi:hover::before{opacity:.1;transform:scale(1.12)}
.kpi.est-bien::after,.kpi.est-bien::before{background:var(--estado-bien)}
.kpi.est-aviso::after,.kpi.est-aviso::before{background:var(--estado-aviso)}
.kpi.est-serio::after,.kpi.est-serio::before{background:var(--estado-serio)}
.kpi.est-critico::after,.kpi.est-critico::before{background:var(--estado-critico)}
.kpi .et{font-size:11px;font-weight:700;color:var(--tinta-3);
  text-transform:uppercase;letter-spacing:.085em}
.kpi .val{font-size:clamp(34px,4vw,46px);line-height:1;font-weight:700;
  letter-spacing:-.038em;margin:11px 0 5px;color:var(--titular)}
.kpi .nota{font-size:12.5px;color:var(--tinta-2);line-height:1.5}
.delta{font-weight:700;font-variant-numeric:tabular-nums}
.delta.mejor{color:var(--estado-bien)}
.delta.peor{color:var(--estado-critico)}

/* ═══ insignias de estado — icono + etiqueta, nunca solo color ══════════ */
.tag{
  display:inline-flex;align-items:center;gap:5px;white-space:nowrap;
  font-size:10.5px;font-weight:700;letter-spacing:.055em;text-transform:uppercase;
  padding:3px 8px;border-radius:5px;border:1px solid currentColor;
}
.tag i{font-style:normal;font-size:9px;line-height:1}
.tag.critico{color:var(--estado-critico);background:color-mix(in srgb,var(--estado-critico) 12%,transparent)}
.tag.alto   {color:var(--estado-serio);  background:color-mix(in srgb,var(--estado-serio) 16%,transparent)}
.tag.medio  {color:var(--tinta);         background:color-mix(in srgb,var(--estado-aviso) 22%,transparent);border-color:var(--estado-aviso)}
.tag.bajo,.tag.info{color:var(--tinta-3);background:transparent}
.tag.ok     {color:var(--estado-bien);   background:color-mix(in srgb,var(--estado-bien) 12%,transparent)}

/* ═══ barra de filtros — una fila, encima, repinta todo lo de debajo ════ */
.filtros{
  position:sticky;top:46px;z-index:20;display:flex;flex-wrap:wrap;gap:9px;
  align-items:center;padding:12px 15px;margin-bottom:18px;
  background:var(--sup);border:var(--borde-ancho) solid var(--borde);
  border-radius:var(--radio);box-shadow:var(--sombra);
}
.filtros label{font-size:11px;font-weight:650;color:var(--tinta-3);
  text-transform:uppercase;letter-spacing:.06em}
.filtros select{
  font:inherit;font-size:13px;padding:6px 10px;border-radius:8px;
  border:var(--borde-ancho) solid var(--borde);background:var(--sup-2);
  color:var(--tinta);cursor:pointer;max-width:190px;
}
.filtros .cuenta{margin-left:auto;font-size:12.5px;color:var(--tinta-2);font-weight:600}
.filtros button.limpiar{
  font:inherit;font-size:12px;padding:5px 11px;border-radius:999px;cursor:pointer;
  border:var(--borde-ancho) solid var(--borde);background:transparent;color:var(--tinta-2)}

/* ═══ desplegables ═══════════════════════════════════════════════════════ */
details.fold{
  position:relative;background:var(--sup);border:var(--borde-ancho) solid var(--borde);
  border-radius:var(--radio);box-shadow:var(--sombra);margin-bottom:11px;overflow:hidden;
  transition:border-color .2s ease, box-shadow .2s ease;
}
details.fold:hover{border-color:var(--borde-fuerte);box-shadow:var(--sombra-alta)}
details.fold[open]{border-color:var(--borde-fuerte)}
/* Filete de acento a la izquierda cuando está abierta: marca dónde estás. */
details.fold[open]::before{
  content:"";position:absolute;inset:0 auto 0 0;width:3px;background:var(--acento);z-index:1;
}
details.fold>summary{
  cursor:pointer;list-style:none;padding:16px 19px;display:flex;gap:11px;
  align-items:center;flex-wrap:wrap;font-weight:600;
}
details.fold>summary::-webkit-details-marker{display:none}
details.fold>summary::after{
  content:"";margin-left:auto;width:8px;height:8px;flex:0 0 auto;
  border-right:2px solid var(--tinta-3);border-bottom:2px solid var(--tinta-3);
  transform:rotate(45deg);transition:transform .18s ease;
}
details.fold[open]>summary::after{transform:rotate(-135deg)}
details.fold>summary:hover{background:color-mix(in srgb,var(--acento) 5%,transparent)}
details.fold .cuerpo{padding:0 18px 18px;border-top:1px solid var(--borde)}
details.fold .cuerpo>*:first-child{margin-top:14px}
.criterio{
  font-size:14px;color:var(--tinta-2);border-left:3px solid var(--acento);
  padding:9px 14px;border-radius:0 8px 8px 0;
  background:color-mix(in srgb,var(--acento) 6%,transparent);
}

/* ═══ tablas ═════════════════════════════════════════════════════════════ */
.scroll{overflow-x:auto;-webkit-overflow-scrolling:touch;border-radius:var(--radio)}
table{border-collapse:collapse;width:100%;font-size:13.5px;min-width:580px}
th,td{text-align:left;padding:10px 13px;border-bottom:1px solid var(--borde);vertical-align:top}
th{font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:var(--tinta-3);
  font-weight:700;white-space:nowrap;position:sticky;top:0;background:var(--sup)}
tbody tr:last-child td{border-bottom:0}
tbody tr:hover{background:color-mix(in srgb,var(--acento) 4%,transparent)}
td.n{font-variant-numeric:tabular-nums;white-space:nowrap}

/* ═══ gráficos ═══════════════════════════════════════════════════════════ */
figure{margin:0}
.chart{padding:20px 18px 12px}
svg.viz{display:block;width:100%;height:auto;overflow:visible}
figcaption{font-size:12.5px;color:var(--tinta-3);margin-top:11px}
.leyenda{display:flex;flex-wrap:wrap;gap:15px;margin:0 0 14px;font-size:13px;color:var(--tinta-2)}
.leyenda .sw{width:11px;height:11px;border-radius:3px;display:inline-block;margin-right:7px;vertical-align:-1px}
.marca-datos{transition:opacity .15s ease}
.viz:hover .marca-datos{opacity:.55}
.viz .marca-datos:hover,.viz g:focus-visible .marca-datos{opacity:1}
.tip{
  position:fixed;pointer-events:none;z-index:60;max-width:290px;opacity:0;
  background:var(--sup);border:var(--borde-ancho) solid var(--borde-fuerte);
  border-radius:10px;padding:11px 13px;box-shadow:var(--sombra-alta);
  font-size:12.5px;color:var(--tinta);transition:opacity .1s;
}
.tip b{display:block;margin-bottom:4px}
.tip .m{color:var(--tinta-3);font-variant-numeric:tabular-nums}

/* ═══ journeys: vídeo + tira de pasos ════════════════════════════════════ */
.journey{display:grid;gap:18px}
@media(min-width:900px){.journey{grid-template-columns:minmax(0,1.25fr) minmax(0,1fr)}}
.journey video{width:100%;border-radius:10px;background:#000;display:block}
.pasos{list-style:none;margin:0;padding:0;display:grid;gap:7px;max-height:430px;overflow-y:auto}
.pasos li{display:flex;gap:11px;padding:9px 11px;border-radius:9px;cursor:pointer;
  border:1px solid var(--borde);background:var(--sup-2);transition:.13s ease}
.pasos li:hover{border-color:var(--borde-fuerte)}
.pasos li[aria-current="true"]{border-color:var(--acento);
  background:color-mix(in srgb,var(--acento) 8%,transparent)}
.pasos .n{font-variant-numeric:tabular-nums;font-weight:700;color:var(--tinta-3);min-width:19px}
.pasos .txt{font-size:13px}
.pasos .esp{display:block;color:var(--tinta-3);font-size:12px;margin-top:2px}
/* Lo que pasó de verdad, bajo lo que se esperaba. El icono acompaña siempre al
   color: nunca se codifica el resultado solo con el tono. */
.pasos .real{display:block;font-size:12px;margin-top:3px;font-weight:550;color:var(--tinta-2)}
.pasos .real.paso-ok{color:var(--estado-bien)}
.pasos .real.paso-mal{color:var(--estado-critico)}
.pasos .ev{display:inline-block;margin-top:4px;font-size:11.5px;color:var(--acento);
  text-decoration:underline;text-underline-offset:2px}
.pasos li:has(.paso-mal){border-color:var(--estado-critico);
  background:color-mix(in srgb,var(--estado-critico) 6%,transparent)}
.pasos .t{margin-left:auto;font-size:11.5px;color:var(--tinta-3);font-variant-numeric:tabular-nums}

/* ═══ línea de fases ═════════════════════════════════════════════════════ */
.fases{display:grid;gap:0}
.fase{display:grid;grid-template-columns:auto 1fr;gap:17px;padding-bottom:20px}
.fase .rail{display:flex;flex-direction:column;align-items:center;width:34px}
.fase .rail .ln{flex:1;width:2px;background:var(--rejilla);margin-top:6px;min-height:12px}
.fase:last-child .rail .ln{display:none}

/* ═══ capturas con overlay ═══════════════════════════════════════════════ */
.shotwrap{position:relative;display:inline-block;max-width:100%;line-height:0}
.shotwrap img{max-width:100%;height:auto;border-radius:10px;border:1px solid var(--borde)}
.hot{position:absolute;border:2px solid;border-radius:5px;cursor:help}
.hot.bien{border-color:var(--estado-bien);background:color-mix(in srgb,var(--estado-bien) 14%,transparent)}
.hot.mal{border-color:var(--estado-critico);background:color-mix(in srgb,var(--estado-critico) 15%,transparent)}
.hot.dudoso{border-color:var(--estado-aviso);background:color-mix(in srgb,var(--estado-aviso) 18%,transparent)}
.hot.gris{border-color:var(--estado-gris);background:color-mix(in srgb,var(--estado-gris) 14%,transparent)}

/* ═══ franja de degradación · lo que no se pudo medir ════════════════════ */
.degradacion{
  display:flex;gap:11px;align-items:flex-start;padding:13px 16px;margin:0 0 26px;
  border-radius:var(--radio);font-size:13.5px;color:var(--tinta-2);
  border:var(--borde-ancho) solid var(--estado-aviso);
  background:color-mix(in srgb,var(--estado-aviso) 10%,transparent);
}
footer{border-top:1px solid var(--borde);padding-top:24px;color:var(--tinta-3);font-size:12.5px}
.oculto{display:none!important}

/* ═══ entrada, una sola vez ══════════════════════════════════════════════ */
@keyframes sube{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:none}}
.anim{animation:sube .5s cubic-bezier(.22,.9,.3,1) both}

/* Revelado al entrar en pantalla. Se aplica SOLO si el script marca `.reveal`,
   así que sin JavaScript todo se ve desde el principio: el contenido nunca
   depende de la animación para existir. */
.reveal{opacity:0;transform:translateY(18px)}
.reveal.visible{opacity:1;transform:none;
  transition:opacity .55s cubic-bezier(.22,.9,.3,1), transform .55s cubic-bezier(.22,.9,.3,1)}
.kpis .kpi.visible{transition-delay:calc(var(--i,0) * 55ms)}
.grid > .visible{transition-delay:calc(var(--i,0) * 65ms)}

/* Las barras crecen desde la línea base, una sola vez. */
@keyframes crece{from{transform:scaleX(0)}to{transform:scaleX(1)}}
svg.viz rect.marca-datos{transform-origin:left center;animation:crece .6s cubic-bezier(.22,.9,.3,1) both}

@media (prefers-reduced-motion: reduce){
  *,*::before,*::after{animation-duration:.001ms!important;animation-iteration-count:1!important;
    transition-duration:.001ms!important;scroll-behavior:auto!important}
  .reveal{opacity:1!important;transform:none!important}
  .card:hover,.kpi:hover{transform:none}
}
@media print{
  .modos,.filtros,.tip{display:none!important}
  body{background:#fff}
  .card,details.fold,.kpi{break-inside:avoid;box-shadow:none;transform:none!important}
  details.fold{border:1px solid #999}
  details.fold[open]>summary::after{display:none}
  a[href^="http"]::after{content:" (" attr(href) ")";font-size:.85em;color:#555}
  /* En papel no hay focos ni halos: solo tinta. */
  .hero::before,.hero::after,.kpi::before,body::before{display:none!important}
  .hero h1 strong{-webkit-text-fill-color:currentColor;color:inherit;background:none}
  .reveal{opacity:1!important;transform:none!important}
}
/* Los modos sin adornos apagan las capas decorativas del hero y de las
   tarjetas: en alto contraste y en impresión, el fondo compite con el texto. */
:root[data-modo="alto-contraste"] .hero::before,
:root[data-modo="alto-contraste"] .kpi::before,
:root[data-modo="impresion"] .hero::before,
:root[data-modo="impresion"] .hero::after,
:root[data-modo="impresion"] .kpi::before{display:none}
:root[data-modo="alto-contraste"] .hero h1 strong,
:root[data-modo="impresion"] .hero h1 strong{
  -webkit-text-fill-color:currentColor;color:inherit;background:none}
:root[data-modo="alto-contraste"] .hex{background:var(--acento)}

@media (forced-colors: active){
  .kpi::after,.kpi::before,.hero::before,.hero::after,body::before{forced-color-adjust:none}
  .card,.kpi,details.fold,.tag{border:1px solid CanvasText}
  .hero h1 strong{-webkit-text-fill-color:currentColor;color:inherit;background:none}
  .reveal{opacity:1!important;transform:none!important}
}
"""


def css(modo_inicial: str = MODO_POR_DEFECTO) -> str:
    """Hoja de estilos completa: fuente embebida, los cinco modos y componentes.

    Se inyecta en línea en el `index.html`. Sin CDN y sin `fetch`: el entregable
    abre en `file://` y debe seguir siendo el mismo dentro de dos años.
    """
    modos = "".join(_bloque_modo(n, c) for n, c in MODOS.items())
    raiz = f':root{{color-scheme:light}}:root[data-modo="profundo"]{{color-scheme:dark}}'
    return f"{fuente_css()}{raiz}{modos}{_CSS_ESTATICO}{_CSS_ENLACE_LEGIBLE}"


# ─────────────────────────────────────────────────────────────────────────────
# 6 · El armazón de la consola
# ─────────────────────────────────────────────────────────────────────────────

# Solo se AÑADE: ninguna regla anterior se toca, porque el informe
# autocontenido depende de `css()` tal y como está.

_CSS_CONSOLA = r"""
*{box-sizing:border-box}
body.consola{margin:0;background:var(--plano);color:var(--tinta-2);
  display:grid;grid-template-columns:246px 1fr;min-height:100vh}
body.consola.suelta{grid-template-columns:1fr}

/* ---- barra lateral ---- */
.lat{background:var(--sup);border-right:1px solid var(--borde);padding:18px 0;
  display:flex;flex-direction:column;gap:2px;position:sticky;top:0;height:100vh;overflow-y:auto}
.lat .marca{display:flex;align-items:center;gap:9px;padding:0 18px 16px;
  font-weight:800;font-size:16px;color:var(--titular);letter-spacing:-.02em}
.lat .marca .mk{width:26px;height:26px;border-radius:7px;background:var(--acento);
  color:var(--acento-tinta);display:grid;place-items:center;font-size:14px;flex:0 0 auto}
.lat .grp{padding:14px 18px 5px;font-size:10px;font-weight:800;letter-spacing:.13em;
  text-transform:uppercase;color:var(--tinta-3)}
.lat a,.lat span.it{display:flex;align-items:center;gap:9px;padding:8px 18px;
  font-size:13.5px;color:var(--tinta-2);text-decoration:none;border-left:3px solid transparent}
.lat a:hover{background:var(--sup-2);color:var(--titular)}
.lat a.on{background:var(--sup-2);color:var(--titular);font-weight:700;border-left-color:var(--acento)}
.lat span.it{color:var(--tinta-3);cursor:default}
.lat .pista{margin-left:auto;font-size:9.5px;font-weight:700;text-transform:uppercase;
  letter-spacing:.07em;color:var(--tinta-3);border:1px solid var(--borde);
  border-radius:99px;padding:1px 7px;white-space:nowrap}
.lat .c{margin-left:auto;font-size:11px;font-weight:700;color:var(--tinta-3);
  background:var(--sup-2);border-radius:99px;padding:1px 8px}

/* ---- contenido ---- */
.cont{min-width:0;display:flex;flex-direction:column}
.sup{display:flex;align-items:center;gap:12px;padding:13px 26px;
  border-bottom:1px solid var(--borde);background:var(--sup);position:sticky;top:0;z-index:5}
.miga{display:flex;align-items:center;gap:7px;font-size:12.5px;color:var(--tinta-3);
  flex-wrap:wrap;min-width:0}
.miga a{color:var(--tinta-2);text-decoration:none}
.miga a:hover{color:var(--acento)}
.miga b{color:var(--titular);font-weight:700}
.sup .der{margin-left:auto;display:flex;align-items:center;gap:9px}
.cnt-cuerpo{padding:26px;max-width:1180px;width:100%}
.cnt-cuerpo h1{margin:0 0 4px;font-size:26px;font-weight:800;letter-spacing:-.025em;color:var(--titular)}
.cnt-cuerpo .baja{margin:0 0 22px;font-size:14px;color:var(--tinta-3)}
.cnt-cuerpo h2{margin:30px 0 12px;font-size:17px;font-weight:800;color:var(--titular);letter-spacing:-.015em}

/* ---- pastillas de estado ---- */
.p{display:inline-flex;align-items:center;gap:5px;font-size:11px;font-weight:700;
  border-radius:99px;padding:2px 10px;white-space:nowrap;border:1px solid transparent}
.p::before{content:'';width:7px;height:7px;border-radius:50%;background:currentColor}
.p.e-bien{color:var(--estado-bien);background:color-mix(in srgb,var(--estado-bien) 12%,transparent)}
.p.e-aviso{color:var(--estado-aviso);background:color-mix(in srgb,var(--estado-aviso) 14%,transparent)}
.p.e-serio{color:var(--estado-serio);background:color-mix(in srgb,var(--estado-serio) 14%,transparent)}
.p.e-critico{color:var(--estado-critico);background:color-mix(in srgb,var(--estado-critico) 13%,transparent)}
.p.e-gris{color:var(--tinta-3);background:var(--sup-2);border-color:var(--borde)}
.p.e-liso::before{display:none}

/* ---- tarjetas de web ---- */
.rej{display:grid;gap:14px;grid-template-columns:repeat(auto-fill,minmax(310px,1fr))}
.tj{background:var(--sup);border:1px solid var(--borde);border-radius:var(--radio);
  padding:17px 19px;text-decoration:none;color:inherit;display:block;transition:.15s}
.tj:hover{border-color:var(--acento);box-shadow:var(--sombra)}
.tj .tit{font-size:15.5px;font-weight:800;color:var(--titular);letter-spacing:-.015em}
.tj .u{font-size:11.5px;color:var(--tinta-3);margin-top:1px;word-break:break-all}
.tj .cifras{display:flex;gap:20px;margin-top:15px;padding-top:13px;border-top:1px solid var(--borde)}
.tj .cf .v{font-size:20px;font-weight:800;color:var(--titular);line-height:1.1;
  font-variant-numeric:tabular-nums}
.tj .cf .v.nulo{color:var(--tinta-3);font-size:13px;font-weight:600}
.tj .cf .k{font-size:10px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;
  color:var(--tinta-3);margin-top:2px}
.tj .sev{display:flex;align-items:center;gap:5px;margin-top:12px;flex-wrap:wrap;align-items:center}

/* ---- tabla de análisis ---- */
.rueda{overflow-x:auto;border:1px solid var(--borde);border-radius:var(--radio);background:var(--sup)}
table.ct{border-collapse:collapse;width:100%;min-width:620px}
table.ct th{text-align:left;font-size:10px;font-weight:800;letter-spacing:.12em;
  text-transform:uppercase;color:var(--tinta-3);padding:11px 15px;border-bottom:1px solid var(--borde)}
table.ct td{padding:11px 15px;font-size:13.5px;border-top:1px solid var(--borde);vertical-align:middle}
table.ct tr:first-child td{border-top:0}
table.ct tbody tr:hover{background:var(--sup-2)}
table.ct a{color:var(--titular);font-weight:700;text-decoration:none}
table.ct a:hover{color:var(--acento)}
table.ct td.cifra{font-variant-numeric:tabular-nums;text-align:right}

/* ---- el hueco declarado (regla 6) ---- */
.hueco{background:var(--sup);border:1px dashed var(--borde-fuerte);border-radius:var(--radio);
  padding:26px 28px;display:flex;gap:16px;align-items:flex-start}
.hueco .ic{width:26px;height:26px;border-radius:50%;border:2px solid var(--tinta-3);
  flex:0 0 auto;margin-top:1px}
.hueco .tx h3{margin:0 0 5px;font-size:15px;font-weight:800;color:var(--titular)}
.hueco .tx p{margin:0;font-size:13.5px;color:var(--tinta-3);line-height:1.55;max-width:62ch}
.hueco .tx p + p{margin-top:8px}

/* ---- avisos ---- */
.aviso{background:color-mix(in srgb,var(--estado-aviso) 9%,transparent);
  border:1px solid color-mix(in srgb,var(--estado-aviso) 32%,transparent);
  border-radius:var(--radio);padding:13px 16px;font-size:13px;color:var(--tinta-2);
  line-height:1.55;margin:0 0 18px}
.aviso b{color:var(--titular)}
.vacio{text-align:center;padding:70px 20px;color:var(--tinta-3)}
.vacio h2{margin:0 0 6px;color:var(--titular)}
@media(max-width:820px){
  body.consola{grid-template-columns:1fr}
  .lat{position:static;height:auto;flex-direction:row;flex-wrap:wrap;padding:10px}
  .lat .grp,.lat .marca{width:100%}
}
"""


def css_consola(modo_inicial: str = MODO_POR_DEFECTO) -> str:
    """La hoja de la consola: la misma marca de `css()` más el armazón.

    La consola y el informe comparten paleta, tipografía y componentes; lo que
    añade esto es solo la navegación (barra lateral, migas, tarjetas), que en un
    fichero suelto no tiene sentido.
    """
    return css(modo_inicial) + _CSS_CONSOLA + _CSS_CONSOLA_F2 + _CSS_CONSOLA_F3 + _CSS_CONSOLA_F4 + _CSS_CONSOLA_F5 + _CSS_CONSOLA_F6 + _CSS_CONSOLA_F7 + _CSS_CONSOLA_F8 + _CSS_CONSOLA_F9 + _CSS_CONSOLA_F10


# ─── 6.b · Fase 2: mapa del sitio y recorridos ───────────────────────────────

_CSS_CONSOLA_F2 = r"""
/* ---- mapa del sitio ---- */
.pantallas{display:grid;gap:12px;grid-template-columns:repeat(auto-fill,minmax(238px,1fr))}
.pant{background:var(--sup);border:1px solid var(--borde);border-radius:var(--radio);
  overflow:hidden;display:flex;flex-direction:column}
.pant .mini{width:100%;aspect-ratio:16/10;object-fit:cover;object-position:top center;
  background:var(--sup-2);border-bottom:1px solid var(--borde);display:block}
.pant .sinmini{width:100%;aspect-ratio:16/10;background:var(--sup-2);
  border-bottom:1px dashed var(--borde-fuerte);display:grid;place-items:center;
  font-size:11px;color:var(--tinta-3);text-align:center;padding:10px}
.pant .cpo{padding:11px 13px 13px;display:flex;flex-direction:column;gap:3px;flex:1}
.pant .nm{font-size:13.5px;font-weight:800;color:var(--titular);letter-spacing:-.01em;
  display:flex;align-items:center;gap:6px}
.pant .ur{font-size:10.5px;color:var(--tinta-3);word-break:break-all;line-height:1.4}
.pant .pie{margin-top:auto;padding-top:9px;display:flex;flex-wrap:wrap;gap:5px}
.candado{font-size:9.5px;font-weight:800;text-transform:uppercase;letter-spacing:.06em;
  color:var(--estado-aviso);background:color-mix(in srgb,var(--estado-aviso) 13%,transparent);
  border-radius:99px;padding:1px 7px;white-space:nowrap}
.enl{font-size:10.5px;color:var(--tinta-3);background:var(--sup-2);border:1px solid var(--borde);
  border-radius:99px;padding:1px 8px;text-decoration:none}
.enl:hover{border-color:var(--acento);color:var(--acento)}

/* ---- recorridos ---- */
.recs{display:flex;flex-direction:column;gap:12px}
.rec{background:var(--sup);border:1px solid var(--borde);border-radius:var(--radio);
  padding:16px 19px 17px}
.rec.clave{border-left:3px solid var(--acento)}
.rec .cab{display:flex;align-items:flex-start;gap:10px;flex-wrap:wrap}
.rec .ti{font-size:15px;font-weight:800;color:var(--titular);letter-spacing:-.015em;flex:1;
  min-width:200px;line-height:1.35}
.rec .cri{margin:9px 0 0;font-size:13px;color:var(--tinta-2);line-height:1.55;
  padding-left:12px;border-left:2px solid var(--borde)}
.bdd{margin:12px 0 0;padding:0;list-style:none;display:flex;flex-direction:column;gap:4px}
.bdd li{font-size:12.5px;color:var(--tinta-2);display:flex;gap:9px;line-height:1.5}
.bdd li .g{font-size:9.5px;font-weight:800;letter-spacing:.07em;text-transform:uppercase;
  color:var(--tinta-3);min-width:52px;padding-top:2px;flex:0 0 auto}
.chips{display:flex;flex-wrap:wrap;gap:5px;margin-top:12px;padding-top:11px;
  border-top:1px solid var(--borde)}
.chips .rot{font-size:10px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;
  color:var(--tinta-3);margin-right:3px;align-self:center}
"""


def css_consola_f2() -> str:
    """Componentes de la fase 2. Se concatena a `css_consola()`."""
    return _CSS_CONSOLA_F2


# ─── 6.c · Fase 3: evidencia y hallazgos ─────────────────────────────────────

_CSS_CONSOLA_F3 = r"""
/* ---- evidencia ---- */
.prueba{background:var(--sup);border:1px solid var(--borde);border-radius:var(--radio);
  margin-bottom:14px;overflow:hidden}
.prueba.cae{border-color:var(--estado-critico)}
.prueba > .cab{display:flex;align-items:flex-start;gap:10px;flex-wrap:wrap;
  padding:14px 18px;border-bottom:1px solid var(--borde)}
.prueba > .cab .ti{font-size:14.5px;font-weight:800;color:var(--titular);flex:1;
  min-width:220px;letter-spacing:-.012em;line-height:1.35}
.prueba .breve{padding:11px 18px 0;font-size:12.5px;color:var(--tinta-2);line-height:1.55}
.tira{display:flex;gap:10px;overflow-x:auto;padding:13px 18px 16px}
.paso{flex:0 0 210px;text-decoration:none;color:inherit;display:block}
.paso img{width:100%;aspect-ratio:16/10;object-fit:cover;object-position:top center;
  border:1px solid var(--borde);border-radius:9px;background:var(--sup-2);display:block}
.paso:hover img{border-color:var(--acento)}
.paso .pie-txt{font-size:11px;color:var(--tinta-3);margin-top:6px;line-height:1.45;
  display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.paso .salto{display:inline-block;margin-top:4px;font-size:10px;font-weight:800;
  letter-spacing:.05em;color:var(--acento);background:color-mix(in srgb,var(--acento) 11%,transparent);
  border-radius:99px;padding:1px 8px}
.faltafoto{flex:0 0 210px;aspect-ratio:16/10;border:1px dashed var(--borde-fuerte);
  border-radius:9px;background:var(--sup-2);display:grid;place-items:center;padding:10px;
  font-size:10.5px;color:var(--tinta-3);text-align:center;word-break:break-all}
.cine{padding:0 18px 16px}
.cine video{width:100%;max-width:540px;border-radius:10px;border:1px solid var(--borde);
  background:#000;display:block}
.cine .rot{font-size:10px;font-weight:800;letter-spacing:.09em;text-transform:uppercase;
  color:var(--tinta-3);margin-bottom:7px}

/* ---- hallazgos ---- */
.ejes{display:grid;gap:10px;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));
  margin-bottom:24px}
.eje{background:var(--sup);border:1px solid var(--borde);border-radius:var(--radio);
  padding:13px 15px}
.eje .nb{font-size:11px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;
  color:var(--tinta-3)}
.eje .vl{font-size:26px;font-weight:800;color:var(--titular);line-height:1.15;margin-top:3px;
  font-variant-numeric:tabular-nums}
.eje .vl.sin{font-size:13px;font-weight:700;color:var(--tinta-3);padding:7px 0 6px}
.eje .mt{font-size:10.5px;color:var(--tinta-3);margin-top:5px;line-height:1.45}
.hz{background:var(--sup);border:1px solid var(--borde);border-radius:var(--radio);
  padding:16px 19px;margin-bottom:11px;border-left:3px solid var(--borde-fuerte)}
.hz.sev-critica{border-left-color:var(--estado-critico)}
.hz.sev-alta{border-left-color:var(--estado-serio)}
.hz.sev-media{border-left-color:var(--estado-aviso)}
.hz.sev-baja{border-left-color:var(--tinta-3)}
.hz.fuera{opacity:.62;border-left-style:dashed}
.hz .cab{display:flex;align-items:flex-start;gap:9px;flex-wrap:wrap}
.hz .ti{font-size:14.5px;font-weight:800;color:var(--titular);flex:1;min-width:230px;
  letter-spacing:-.012em;line-height:1.35}
.hz.fuera .ti{text-decoration:line-through;text-decoration-thickness:1.5px}
.hz .de{margin:9px 0 0;font-size:13px;color:var(--tinta-2);line-height:1.6}
.hz .cod{font-family:var(--mono,ui-monospace,Consolas,monospace);font-size:10.5px;
  color:var(--tinta-3)}
.retirado{margin:11px 0 0;padding:10px 13px;border-radius:9px;font-size:12.5px;
  line-height:1.55;background:color-mix(in srgb,var(--estado-bien) 9%,transparent);
  border:1px solid color-mix(in srgb,var(--estado-bien) 28%,transparent);color:var(--tinta-2)}
.retirado b{color:var(--estado-bien)}
.lentes{margin-top:12px;border-top:1px solid var(--borde);padding-top:11px;
  display:flex;flex-direction:column;gap:8px}
.lente{display:flex;gap:10px;font-size:12px;line-height:1.55;color:var(--tinta-2)}
.lente .nm{flex:0 0 92px;font-size:9.5px;font-weight:800;letter-spacing:.07em;
  text-transform:uppercase;color:var(--tinta-3);padding-top:2px}
.lente .vd{flex:0 0 auto;font-size:9.5px;font-weight:800;padding-top:2px}
.lente .vd.si{color:var(--estado-critico)}
.lente .vd.no{color:var(--estado-bien)}
.pruebas-de{margin-top:10px;display:flex;flex-wrap:wrap;gap:5px}
"""


def css_consola_f3() -> str:
    """Componentes de la fase 3."""
    return _CSS_CONSOLA_F3


# ─── 6.d · Fase 4: plan de pruebas y alcance ─────────────────────────────────

_CSS_CONSOLA_F4 = r"""
/* ---- de dónde sale lo que se está viendo ---- */
.fuente{display:flex;align-items:center;gap:8px;font-size:11.5px;color:var(--tinta-3);
  background:var(--sup-2);border:1px solid var(--borde);border-radius:99px;
  padding:5px 13px;margin:0 0 18px;width:fit-content;max-width:100%;line-height:1.45}
.fuente b{color:var(--tinta-2);font-weight:700}
.fuente.derivada{border-style:dashed}

/* ---- plan de pruebas ---- */
.plan{width:100%;border-collapse:collapse;background:var(--sup)}
.plan th{text-align:left;font-size:10px;font-weight:800;letter-spacing:.12em;
  text-transform:uppercase;color:var(--tinta-3);padding:11px 15px;
  border-bottom:1px solid var(--borde);white-space:nowrap}
.plan td{padding:11px 15px;font-size:13.5px;border-top:1px solid var(--borde);
  vertical-align:top;line-height:1.5}
.plan tr:first-child td{border-top:0}
.plan .qu{color:var(--titular);font-weight:700}
.plan .co{font-family:var(--mono,ui-monospace,Consolas,monospace);font-size:10.5px;
  color:var(--tinta-3);display:block;margin-top:2px}
.plan td.mini2{text-align:center;font-variant-numeric:tabular-nums;white-space:nowrap}

/* ---- alcance y límites ---- */
.limites{display:flex;flex-direction:column;gap:11px;margin-bottom:26px}
.limite{background:var(--sup);border:1px solid var(--borde);border-radius:var(--radio);
  border-left:3px solid var(--estado-aviso);padding:14px 18px}
.limite.duro{border-left-color:var(--estado-critico)}
.limite.blando{border-left-color:var(--tinta-3)}
.limite .qu{font-size:10px;font-weight:800;letter-spacing:.1em;text-transform:uppercase;
  color:var(--tinta-3);margin-bottom:5px}
.limite .tx{font-size:13px;color:var(--tinta-2);line-height:1.6}
.cobertura{background:var(--sup);border:1px solid var(--borde);border-radius:var(--radio);
  padding:18px 20px;margin-bottom:22px}
.cobertura .par{display:flex;justify-content:space-between;align-items:baseline;
  font-size:13px;color:var(--tinta-3);margin-bottom:9px;gap:14px;flex-wrap:wrap}
.cobertura .par b{color:var(--titular);font-size:19px;font-weight:800;
  font-variant-numeric:tabular-nums}
.riel{height:9px;border-radius:99px;background:var(--sup-2);overflow:hidden;
  border:1px solid var(--borde)}
.riel i{display:block;height:100%;background:var(--acento);border-radius:99px}
.cobertura .pie{margin-top:10px;font-size:11.5px;color:var(--tinta-3);line-height:1.55}
"""


def css_consola_f4() -> str:
    """Componentes de la fase 4."""
    return _CSS_CONSOLA_F4


# ─── 6.e · Refinado: detalles, datos sueltos y evolución ─────────────────────

_CSS_CONSOLA_F5 = r"""
/* ---- el summary de un plegable de la consola ---- */
/* details.fold y .delta ya los define el tema base: aqui solo se anaden
   los modificadores que la consola necesita. */
details.fold>summary::after{content:'';width:7px;height:7px;margin-left:auto;flex:0 0 auto;
  border-right:2px solid var(--tinta-3);border-bottom:2px solid var(--tinta-3);
  transform:rotate(45deg);transition:transform .18s;margin-top:-3px}
details.fold>summary .ti{font-size:14.5px;font-weight:800;color:var(--titular);
  letter-spacing:-.012em;line-height:1.35;flex:1;min-width:180px}
details.fold>summary .co{font-family:var(--mono,ui-monospace,Consolas,monospace);
  font-size:10.5px;color:var(--tinta-3);font-weight:500;width:100%;margin-top:-4px}
details.fold.cae{border-left:3px solid var(--estado-critico)}
details.fold.clave{border-left:3px solid var(--acento)}
details.fold.sev-critica{border-left:3px solid var(--estado-critico)}
details.fold.sev-alta{border-left:3px solid var(--estado-serio)}
details.fold.sev-media{border-left:3px solid var(--estado-aviso)}
details.fold.sev-baja{border-left:3px solid var(--tinta-3)}
details.fold.fuera{opacity:.62}
details.fold.fuera>summary .ti{text-decoration:line-through;text-decoration-thickness:1.5px}

/* ---- pares etiqueta/valor dentro de un detalle ---- */
.datos{display:grid;gap:0;margin:2px 0 0}
.dato{display:grid;grid-template-columns:150px 1fr;gap:14px;padding:7px 0;
  border-top:1px solid var(--borde);font-size:12.5px;line-height:1.55}
.dato:first-child{border-top:0}
.dato .dk{font-size:10px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;
  color:var(--tinta-3);padding-top:2px}
.dato .dv{color:var(--tinta-2);word-break:break-word}
.dato .dv a{color:var(--acento);text-decoration:none}
.dato .dv a:hover{text-decoration:underline}
.subt{font-size:10px;font-weight:800;letter-spacing:.1em;text-transform:uppercase;
  color:var(--tinta-3);margin:16px 0 7px}

/* ---- evolución ---- */
.evo{display:flex;flex-direction:column;gap:0;background:var(--sup);
  border:1px solid var(--borde);border-radius:var(--radio);overflow:hidden}
.evo .fila{display:grid;grid-template-columns:96px 62px 1fr;gap:14px;align-items:center;
  padding:13px 18px;border-top:1px solid var(--borde)}
.evo .fila:first-child{border-top:0}
.evo .fe{font-size:12px;color:var(--tinta-3);font-variant-numeric:tabular-nums}
.evo .nt{font-size:22px;font-weight:800;color:var(--titular);text-align:right;
  font-variant-numeric:tabular-nums;line-height:1}
.evo .nt.sin{font-size:11px;font-weight:700;color:var(--tinta-3)}
.evo .bar{display:flex;height:22px;border-radius:6px;overflow:hidden;
  border:1px solid var(--borde)}
.evo .bar i{display:block;height:100%}
.evo .bar i.critica{background:var(--estado-critico)}
.evo .bar i.alta{background:var(--estado-serio)}
.evo .bar i.media{background:var(--estado-aviso)}
.evo .bar i.baja{background:var(--tinta-3);opacity:.45}
.evo .bar i.nada{background:var(--sup-2);flex:1}
.delta.plano{color:var(--tinta-3)}   /* el tema define .mejor y .peor */
"""


def css_consola_f5() -> str:
    """Componentes del refinado de interfaz."""
    return _CSS_CONSOLA_F5


# ─── 6.f · Glosario, categorías y fichas explicativas ────────────────────────

_CSS_CONSOLA_F6 = r"""
/* ---- la ficha explicativa ---- */
.gg{display:grid;gap:0;margin:2px 0 0}
.gt{display:grid;grid-template-columns:132px 1fr;gap:14px;padding:9px 0;
  border-top:1px solid var(--borde);font-size:12.5px;line-height:1.55}
.gt:first-child{border-top:0}
.gt .gk{font-size:11px;font-weight:800;color:var(--titular);padding-top:1px}
.gt .gv{color:var(--tinta-3)}
.gt .gv b{color:var(--tinta-2);font-weight:600}

/* ---- cabecera de categoría ---- */
.cat{display:flex;align-items:baseline;gap:10px;margin:26px 0 11px;flex-wrap:wrap}
.cat:first-of-type{margin-top:14px}
.cat h2{margin:0;font-size:15px}
.cat .cn{font-size:11px;font-weight:700;color:var(--tinta-3);
  background:var(--sup-2);border:1px solid var(--borde);border-radius:99px;
  padding:1px 9px;font-variant-numeric:tabular-nums}
.cat .cq{font-size:12px;color:var(--tinta-3);flex:1;min-width:180px;line-height:1.45}
.cat .cd{flex-basis:100%;height:1px;background:var(--borde);margin-top:2px}

/* una etiqueta con explicacion al pasar por encima */
.p[title]{cursor:help}
"""


def css_consola_f6() -> str:
    """Glosario, categorías y fichas."""
    return _CSS_CONSOLA_F6


# ─── 6.g · El run en vivo ────────────────────────────────────────────────────

_CSS_CONSOLA_F7 = r"""
.fases{display:grid;gap:7px;grid-template-columns:repeat(auto-fit,minmax(118px,1fr));
  margin:18px 0 22px}
.fase{background:var(--sup);border:1px solid var(--borde);border-radius:10px;
  padding:11px 10px;text-align:center;display:flex;flex-direction:column;gap:5px;
  align-items:center;transition:.25s}
.fase .fn{font-size:10px;font-weight:800;letter-spacing:.08em;color:var(--tinta-3);
  font-variant-numeric:tabular-nums}
.fase .fm{font-size:11.5px;font-weight:700;color:var(--titular);line-height:1.3}
.fase.completada{border-color:color-mix(in srgb,var(--estado-bien) 45%,var(--borde))}
.fase.en_curso{border-color:var(--acento);
  animation:latir 1.4s ease-in-out infinite}
.fase.fallida{border-color:var(--estado-critico)}
.fase.omitida{opacity:.55}
@keyframes latir{0%,100%{box-shadow:0 0 0 0 color-mix(in srgb,var(--acento) 45%,transparent)}
  50%{box-shadow:0 0 0 6px transparent}}
@media(prefers-reduced-motion:reduce){.fase.en_curso{animation:none}}

.reg-lista{display:flex;flex-direction:column;gap:0;background:var(--sup);
  border:1px solid var(--borde);border-radius:var(--radio);overflow:hidden}
.reg{display:grid;grid-template-columns:44px 1fr;gap:13px;padding:12px 17px;
  border-top:1px solid var(--borde)}
.reg:first-child{border-top:0}
.reg .rf{font-size:10.5px;font-weight:800;color:var(--tinta-3);
  font-variant-numeric:tabular-nums;padding-top:2px}
.reg .ra{font-size:11px;font-weight:800;letter-spacing:.05em;text-transform:uppercase;
  color:var(--tinta-3);display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.reg .rs{font-size:13px;color:var(--tinta-2);line-height:1.55;margin-top:3px}
.reg .rt{display:flex;flex-wrap:wrap;gap:5px;margin-top:7px}
.reg.puerta{background:color-mix(in srgb,var(--estado-serio) 7%,transparent);
  border-left:3px solid var(--estado-serio)}
.reg.puerta .ra{color:var(--estado-serio)}
"""


def css_consola_f7() -> str:
    """El run en vivo."""
    return _CSS_CONSOLA_F7
_CSS_CONSOLA_F7 += """
.fase.repetida{border-color:var(--estado-serio);
  background:color-mix(in srgb,var(--estado-serio) 6%,transparent)}
"""


# ─── 6.h · Peticiones en caliente ────────────────────────────────────────────

_CSS_CONSOLA_F8 = r"""
.pform{background:var(--sup);border:1px solid var(--borde);border-radius:var(--radio);
  padding:17px 19px;margin:16px 0 22px}
.pform .pl2{display:block;font-size:11px;font-weight:800;letter-spacing:.08em;
  text-transform:uppercase;color:var(--tinta-3);margin-bottom:8px}
.pform textarea{width:100%;font:inherit;font-size:13.5px;line-height:1.55;
  padding:11px 13px;border:1px solid var(--borde);border-radius:10px;
  background:var(--sup-2);color:var(--tinta);resize:vertical}
.pform textarea:focus{outline:none;border-color:var(--acento);
  box-shadow:0 0 0 3px color-mix(in srgb,var(--acento) 15%,transparent)}
.pform .pfila{display:flex;gap:9px;margin-top:11px;flex-wrap:wrap;align-items:center}
.pform select{font:inherit;font-size:12.5px;padding:8px 12px;border-radius:99px;
  border:1px solid var(--borde);background:var(--sup-2);color:var(--tinta-2)}
.pform button{font:inherit;font-size:13px;font-weight:700;padding:9px 20px;
  border-radius:99px;border:0;background:var(--acento);color:var(--acento-tinta);
  cursor:pointer}
.pform button:hover{filter:brightness(1.08)}
.pform .pnota{font-size:11.5px;color:var(--tinta-3);margin-top:10px;line-height:1.5}

.petis{display:flex;flex-direction:column;gap:11px}
.peti{background:var(--sup);border:1px solid var(--borde);border-radius:var(--radio);
  padding:14px 17px}
.peti .pcab{display:flex;align-items:center;gap:9px;margin-bottom:8px;flex-wrap:wrap}
.peti .pfe{font-size:10.5px;color:var(--tinta-3);margin-left:auto;
  font-variant-numeric:tabular-nums}
.peti .pyo{font-size:13.5px;color:var(--titular);font-weight:600;line-height:1.5;
  padding-left:11px;border-left:3px solid var(--acento)}
.peti .pesp{margin-top:9px;font-size:12px;color:var(--tinta-3);line-height:1.5;
  background:var(--sup-2);border-radius:8px;padding:8px 11px}
.peti .pel{margin-top:10px;font-size:13px;color:var(--tinta-2);line-height:1.55;
  padding-left:11px;border-left:3px solid var(--borde-fuerte)}
.peti .prech{margin-top:10px;font-size:12.5px;line-height:1.55;color:var(--tinta-2);
  background:color-mix(in srgb,var(--estado-serio) 8%,transparent);
  border:1px solid color-mix(in srgb,var(--estado-serio) 26%,transparent);
  border-radius:9px;padding:9px 12px}
.peti .pan{margin-top:10px;display:flex;flex-wrap:wrap;gap:5px;align-items:center}
.peti .pan .rot{font-size:9.5px;font-weight:800;letter-spacing:.08em;
  text-transform:uppercase;color:var(--tinta-3)}
"""


def css_consola_f8() -> str:
    """Peticiones en caliente."""
    return _CSS_CONSOLA_F8


# ─── 6.i · Opinión de conjunto (el evaluador) ────────────────────────────────

_CSS_CONSOLA_F9 = r"""
.evs{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(320px,1fr))}
.ev{background:var(--sup);border:1px solid var(--borde);border-radius:var(--radio);
  padding:16px 18px;display:flex;flex-direction:column;gap:11px}
.ev .evc{display:flex;gap:15px;align-items:flex-start}
.ev .evn{font-size:38px;font-weight:800;line-height:.95;letter-spacing:-.04em;
  font-variant-numeric:tabular-nums;min-width:66px}
.ev .evn.n-bien{color:var(--estado-bien)}
.ev .evn.n-aviso{color:var(--estado-aviso)}
.ev .evn.n-serio{color:var(--estado-serio)}
.ev .evn.n-critico{color:var(--estado-critico)}
.ev .evn.n-gris{color:var(--tinta-3);font-size:16px;padding-top:9px}
.ev .evt{flex:1;min-width:0}
.ev .evh{font-size:15px;font-weight:800;color:var(--titular);letter-spacing:-.015em}
.ev .evp{font-size:12px;color:var(--tinta-3);margin:1px 0 7px}
.ev .evr{font-size:12.5px;color:var(--tinta-2);line-height:1.6;
  padding-top:11px;border-top:1px solid var(--borde)}
.ev .evr.sin{color:var(--tinta-3);font-style:italic}

.opin{background:var(--sup);border:1px solid var(--borde);
  border-left:3px solid var(--acento);border-radius:var(--radio);
  padding:19px 22px;font-size:14.5px;line-height:1.7;color:var(--tinta-2);
  max-width:76ch}
"""


def css_consola_f9() -> str:
    """La opinión de conjunto."""
    return _CSS_CONSOLA_F9


# ─── El informe legible ─────────────────────────────────────────────────

# El enlace que el dashboard (index.html) pone arriba hacia informe/index.html.
_CSS_ENLACE_LEGIBLE = r"""
.enlace-legible{display:flex;align-items:center;gap:12px;flex-wrap:wrap;
  background:var(--sup);border:1px solid var(--borde);border-left:4px solid var(--acento);
  border-radius:12px;padding:12px 16px;margin:0 0 16px}
.enlace-legible a{font-weight:800;color:var(--acento);text-decoration:none;font-size:15px}
.enlace-legible a:hover{text-decoration:underline}
.enlace-legible a:focus-visible{outline:2px solid var(--acento);outline-offset:2px}
.enlace-legible .mut{font-size:12.5px;color:var(--tinta-3)}
"""

# La sección de consola «Informe legible» (vista/relato.py).
_CSS_CONSOLA_F10 = r"""
.rl-ir{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin:6px 0 16px}
.rl-ir a.p{text-decoration:none;padding:8px 16px}
.rl-pista{font-size:12.5px;color:var(--tinta-3)}
.rl-veredicto{background:var(--sup);border:1px solid var(--borde);
  border-left:5px solid var(--tinta-3);border-radius:var(--radio);padding:18px 22px;max-width:86ch}
.rl-veredicto.rl-falla{border-left-color:var(--estado-critico)}
.rl-veredicto.rl-aviso{border-left-color:var(--estado-aviso)}
.rl-veredicto.rl-pasa{border-left-color:var(--estado-bien)}
.rl-veredicto h2{font-size:19px;font-weight:800;color:var(--titular);line-height:1.35;
  letter-spacing:-.015em;margin:8px 0 6px}
.rl-veredicto p{font-size:14px;line-height:1.65;color:var(--tinta-2);margin:6px 0}
.rl-ojo{display:flex;gap:8px;align-items:center;font-size:10.5px;font-weight:800;
  letter-spacing:.08em;text-transform:uppercase;color:var(--tinta-3)}
.rl-cifras{font-size:12.5px!important;color:var(--tinta-3)!important;font-variant-numeric:tabular-nums}
.rl-sec{font-size:15px;font-weight:800;color:var(--titular);margin:22px 0 10px}
.rl-ideas{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr))}
.rl-idea{background:var(--sup);border:1px solid var(--borde);border-radius:var(--radio);padding:14px 16px}
.rl-idea.rl-falla{border-top:3px solid var(--estado-critico)}
.rl-idea.rl-aviso{border-top:3px solid var(--estado-aviso)}
.rl-idea.rl-pasa{border-top:3px solid var(--estado-bien)}
.rl-idea h3{font-size:14.5px;font-weight:800;color:var(--titular);margin:8px 0 4px;line-height:1.35}
.rl-idea p{font-size:13px;color:var(--tinta-2);line-height:1.6;margin:0}
"""


def css_consola_f10() -> str:
    """El informe legible en la consola."""
    return _CSS_CONSOLA_F10
