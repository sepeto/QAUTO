"""vista/relato.py — «Informe legible»: el veredicto y las ideas clave, en la consola.

El resto de la consola enseña TODO lo que midió el run. Esta pantalla enseña lo
que una persona necesita entender en un minuto —el veredicto y como mucho seis
ideas— y lleva al informe legible completo (`informe/index.html`), el de las
pestañas Resumen / Flujos completos / Hallazgos / Cobertura.

Fuente: `relato.json`, escrito por el Cronista o el Director siguiendo la skill
`qauto-informe` y validado al escribir. El código no redacta: si no hay relato,
la sección lo declara ⚪ (regla 6), no se lo inventa.
"""
from __future__ import annotations

from pathlib import Path

from . import Contexto, asset, encabezado, esc, vacia

REQUIERE = ("titulo", "veredicto", "ideas_clave")
APROVECHA = ("subtitulo", "provisional", "flujos", "grupos_hallazgos", "titulo_corto")

# El mismo vocabulario de estados que el informe legible, en clases del tema.
_CLASE = {"pasa": "e-bien", "aviso": "e-aviso", "falla": "e-critico",
          "pend": "e-gris", "no_evaluado": "e-gris"}
_ETIQUETA = {"pasa": "Pasa", "aviso": "Con reservas", "falla": "Falla",
             "pend": "Pendiente", "no_evaluado": "No evaluado"}


def _pastilla(estado) -> str:
    return (f'<span class="p {_CLASE.get(estado, "e-gris")}">'
            f'{esc(_ETIQUETA.get(estado, "Pendiente"))}</span>')


def _enlace(ctx: Contexto) -> str:
    """El botón al informe completo, o la línea que dice por qué no lo hay."""
    url = asset(ctx, "informe/index.html")
    if url:
        return (f'<p class="rl-ir"><a class="p e-bien" href="{esc(url)}" target="_blank" '
                'rel="noopener">Abrir el informe legible completo</a>'
                '<span class="rl-pista">Resumen · Flujos completos · Hallazgos · Cobertura</span></p>')
    return ('<p class="rl-ir"><span class="p e-gris">⚪ informe/index.html sin generar</span>'
            '<span class="rl-pista">Se genera con python -m qauto relato --run-dir &lt;RUN&gt; '
            '(el Director lo hace al cerrar las fases 6 y 8).</span></p>')


def seccion(datos, ctx: Contexto) -> str:
    """Contrato de sección: `datos` es relato.json ya validado, o None."""
    if datos is None:
        return vacia(
            "Informe legible",
            "Este análisis todavía no tiene relato",
            "No existe «relato.json» en la carpeta del run.",
            "Lo escriben el Cronista o el Director con la skill qauto-informe en la "
            "fase 6, y se vuelve definitivo en la 8. Mientras tanto, el informe "
            "provisional (python -m qauto relato --provisional) enseña lo ya probado.")

    v = datos.get("veredicto") or {}
    estado = v.get("estado") or "pend"
    prov = ('<span class="p e-aviso rl-prov">Provisional</span>'
            if datos.get("provisional") else "")
    parrafos = "".join(f"<p>{esc(p)}</p>" for p in (v.get("parrafos") or []) if p)
    flujos = datos.get("flujos") or []
    grupos = datos.get("grupos_hallazgos") or []
    n_hall = sum(len(g.get("items") or []) for g in grupos)
    cifras = (f'<p class="rl-cifras">{len(flujos)} flujos completos contados · '
              f'{n_hall} hallazgos en {len(grupos)} temas</p>')

    ideas = datos.get("ideas_clave") or []
    if ideas:
        tarjetas = "".join(
            f'<article class="rl-idea rl-{esc(i.get("estado") or "pend")}">'
            f'<div class="rl-ic">{_pastilla(i.get("estado"))}</div>'
            f'<h3>{esc(i.get("titulo"))}</h3><p>{esc(i.get("texto"))}</p></article>'
            for i in ideas)
        bloque_ideas = f'<h2 class="rl-sec">Ideas clave</h2><div class="rl-ideas">{tarjetas}</div>'
    else:
        bloque_ideas = ('<h2 class="rl-sec">Ideas clave</h2>'
                        '<p class="rl-pista">⚪ El relato todavía no tiene ideas clave.</p>')

    sub = datos.get("subtitulo") or ""
    return (encabezado("Informe legible", esc(sub),
                       "«relato.json» — la narrativa del run, escrita con la skill "
                       "qauto-informe · la página completa es «informe/index.html».")
            + _enlace(ctx)
            + f'<section class="rl-veredicto rl-{esc(estado)}">'
              f'<div class="rl-ojo">Veredicto {_pastilla(estado)}{prov}</div>'
              f'<h2>{esc(v.get("frase"))}</h2>{parrafos}{cifras}</section>'
            + bloque_ideas)


def hay_informe(run_dir) -> bool:
    """¿Existe ya el informe legible generado? (lo usa el dashboard)."""
    return bool(run_dir) and (Path(run_dir) / "informe" / "index.html").exists()
