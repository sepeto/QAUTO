"""vista/vivo.py — pantalla 03 del deck: el análisis mientras pasa.

Es la sección que justifica que exista una consola. Un informe se lee al final;
esto se mira **durante**, y contesta tres preguntas que hoy solo se pueden
responder abriendo `journal.jsonl` a mano:

  · ¿por dónde va?
  · ¿qué puedo ya mirar, sin esperar a que termine?
  · ¿se ha atascado, o está trabajando?

Y una cuarta que es la que vende el producto: **¿cuándo se ha parado a sí mismo?**
Cuando una puerta de calidad no se supera, el Director no avanza con un hueco:
repite la fase. Esa línea del diario es la prueba de que el filtro existe, y
aquí va destacada en vez de perdida entre las demás.

Se refresca sola con `<meta refresh>` mientras el run está vivo — sin
JavaScript, para que la sección siga siendo la misma en el informe congelado.
"""
from __future__ import annotations

from . import (SECCIONES, Contexto, categoria, encabezado, esc,
               estado_de_seccion, fases_del_run, hueco, vacia)
from ..estado import FASES, NOMBRES

REQUIERE = ("fases",)
APROVECHA = ("objetivo", "profundidad", "degradaciones_vivas")

SEGUNDOS_REFRESCO = 5

_ESTADO_FASE = {
    "completada": ("e-bien", "completada"),
    "en_curso":   ("e-aviso", "en curso"),
    "fallida":    ("e-critico", "falló"),
    "omitida":    ("e-gris", "omitida"),
    "pendiente":  ("e-gris", "pendiente"),
}

# Lo que el Director hace en cada fase, en una línea, para quien no lo sabe.
_QUE_HACE = {
    "1": "comprueba el entorno y abre el expediente del run",
    "2": "recorre el sitio y levanta el mapa de pantallas",
    "3": "saca del mapa los caminos que hace un cliente",
    "4.1": "ejecuta las pruebas y recoge capturas y vídeo",
    "4.2": "mide los aspectos técnicos con sus motores",
    "5": "ataca cada hallazgo grave para intentar tumbarlo",
    "6": "pondera, califica y redacta el informe",
    "7": "un segundo auditor sin contexto vuelve a recorrer la web",
    "8": "cierra el run y escribe la retrospectiva",
}

# Lo que delata que una puerta de completitud no se superó y la fase se repitió.
_SENALES_DE_PUERTA = ("puerta no superada", "puerta fallida", "se repite",
                      "reintent", "cobertura insuficiente", "vuelve a")


def _es_puerta(texto: str) -> bool:
    """¿Esta línea cuenta que una puerta de completitud NO se superó?

    Ojo con el falso positivo: «puerta estandar superada» es el mensaje de
    éxito y aparece en cada cierre de fase. Solo interesa lo contrario.
    """
    t = (texto or "").lower()
    if "superada" in t and "no superada" not in t:
        return False
    return any(s in t for s in _SENALES_DE_PUERTA)


def _puertas_del_estado(estado: dict | None) -> list[tuple[str, str]]:
    """Las puertas que saltaron, leídas del torno de fases.

    El Director deja el motivo en `estado.fases[N].motivo` cuando una puerta no
    se supera y repite la fase. Es la fuente principal: el diario suele contar
    el cierre, no el rechazo.
    """
    salidas = []
    for fid, f in ((estado or {}).get("fases") or {}).items():
        motivo = f.get("motivo") or ""
        if _es_puerta(motivo):
            salidas.append((fid, motivo))
    return sorted(salidas)


def _diario(ctx: Contexto) -> list[dict]:
    """El diario del run, tolerante a líneas rotas."""
    if not ctx.run_dir:
        return []
    p = ctx.run_dir / "journal.jsonl"
    if not p.exists():
        return []
    import json
    filas = []
    for linea in p.read_text(encoding="utf-8").splitlines():
        if not linea.strip():
            continue
        try:
            filas.append(json.loads(linea))
        except json.JSONDecodeError:
            continue          # una línea rota no tumba la pantalla
    return filas


def esta_vivo(estado: dict | None) -> bool:
    """¿Queda algo por hacer? Determina si la página se refresca sola."""
    if not estado:
        return False
    fases = estado.get("fases") or {}
    if not fases:
        return False
    valores = [fases.get(f, {}).get("estado", "pendiente") for f in FASES]
    return any(v in ("en_curso", "pendiente") for v in valores)


def _mapa_de_fases(fases: list) -> str:
    trozos = []
    for f in fases:
        clase, texto = _ESTADO_FASE.get(f["estado"], ("e-gris", f["estado"]))
        motivo = f.get("motivo") or ""
        pista = _QUE_HACE.get(f["id"], "")
        if motivo:
            pista = f"{pista} — {motivo}" if pista else motivo
        repetida = _es_puerta(motivo)
        trozos.append(
            f'<div class="fase {f["estado"]}{" repetida" if repetida else ""}" '
            f'title="{esc(pista)}">'
            f'<div class="fn">{esc(f["id"])}</div>'
            f'<div class="fm">{esc(f["nombre"])}</div>'
            f'<span class="p {clase}">{esc(texto)}</span>'
            + ('<span class="p e-serio" title="Una puerta de completitud no se '
               'superó y la fase se repitió">se repitió</span>' if repetida else "")
            + "</div>")
    return f'<div class="fases">{"".join(trozos)}</div>'


def seccion(datos, ctx: Contexto) -> str:
    """Contrato de sección: `datos` es estado.json ya validado, o None."""
    estado = datos if datos is not None else ctx.estado
    if not estado:
        return vacia("En curso", "No hay estado de este análisis",
                     "No se ha podido leer «estado.json» de esta carpeta.",
                     "Sin él no se sabe por qué fase va ni qué ha cerrado.")

    fases = fases_del_run(estado)
    vivo = esta_vivo(estado)
    hechas = sum(1 for f in fases if f["estado"] in ("completada", "omitida"))
    ahora = next((f for f in fases if f["estado"] == "en_curso"), None)
    rotas = [f for f in fases if f["estado"] == "fallida"]

    # ── qué se puede mirar ya, sin esperar al final ─────────────────────────
    listas, esperando = [], []
    for clave, titulo, _art, _fase in SECCIONES:
        if clave in ("resumen", "vivo", "evolucion"):
            continue
        est, pista = estado_de_seccion(clave, ctx)
        (listas if est == "con_dato" else esperando).append((clave, titulo, pista))

    ya = "".join(
        f'<a class="p e-bien" style="text-decoration:none;margin:0 6px 6px 0" '
        f'href="{ctx.url(c)}">{esc(t)}</a>' for c, t, _ in listas)
    aun = "".join(
        f'<span class="p e-gris" style="margin:0 6px 6px 0">{esc(t)}'
        + (f" · {esc(p)}" if p else "") + "</span>" for c, t, p in esperando)

    # ── el registro, en lenguaje humano ─────────────────────────────────────
    filas = []
    for e in reversed(_diario(ctx)):
        salida = e.get("salida") or ""
        puerta = _es_puerta(salida)
        arts = e.get("artefactos") or []
        chips = "".join(f'<span class="enl">{esc(a)}</span>' for a in arts)
        fase = str(e.get("fase", ""))
        filas.append(
            f'<div class="reg{" puerta" if puerta else ""}">'
            f'<div class="rf">{esc(fase)}</div>'
            f'<div class="rc">'
            f'<div class="ra">{esc(e.get("agente") or "—")}'
            + ('<span class="p e-serio" title="El Director no avanzó con un '
               'hueco: repitió la fase">puerta de calidad</span>' if puerta else "")
            + f'</div><div class="rs">{esc(salida)}</div>'
            + (f'<div class="rt">{chips}</div>' if chips else "")
            + "</div></div>")

    registro = (f'<div class="reg-lista">{"".join(filas)}</div>' if filas else
                hueco("El diario está vacío",
                      "Todavía no hay ninguna línea en «journal.jsonl»."))

    puertas = _puertas_del_estado(estado)
    n_diario = sum(1 for e in _diario(ctx) if _es_puerta(e.get("salida") or ""))
    aviso_puerta = ""
    if puertas or n_diario:
        detalle = "".join(
            f'<div class="tx" style="margin-top:7px"><b>Fase {esc(fid)} · '
            f'{esc(NOMBRES.get(fid, fid))}:</b> {esc(m)}</div>'
            for fid, m in puertas)
        aviso_puerta = (
            f'<div class="aviso" style="border-left:3px solid var(--estado-serio)">'
            f'<b>{len(puertas) + n_diario} vez/veces el análisis se paró a sí '
            "mismo.</b> Una puerta de completitud no se superó, y el Director "
            "repitió la fase en vez de avanzar con un hueco. Esto no es un fallo "
            "del análisis: es la prueba de que el filtro existe."
            + detalle + "</div>")

    if ahora:
        titular = f"Fase {ahora['id']} · {ahora['nombre']}"
        sub = _QUE_HACE.get(ahora["id"], "")
    elif rotas:
        titular = f"Detenido en la fase {rotas[0]['id']}"
        sub = rotas[0].get("motivo") or "sin motivo escrito"
    elif vivo:
        titular = "En pausa"
        sub = "Ninguna fase abierta, y quedan fases por hacer."
    else:
        titular = "Análisis terminado"
        sub = "Las nueve fases están cerradas."

    cabecera = (
        f'<div class="cobertura"><div class="par">'
        f'<span>{esc(titular)}</span><b>{hechas} de {len(fases)}</b></div>'
        f'<div class="riel"><i style="width:{round(100 * hechas / len(fases))}%"></i></div>'
        f'<div class="pie">{esc(sub)}</div></div>')

    refresco = ""
    if vivo:
        refresco = (f'<meta http-equiv="refresh" content="{SEGUNDOS_REFRESCO}">'
                    '<div class="fuente"><b>En vivo:</b> esta página se refresca '
                    f'sola cada {SEGUNDOS_REFRESCO} segundos mientras el análisis '
                    "corre. La consola es una ventana: si la cierra, el run sigue.</div>")

    return (encabezado(
        "En curso",
        f"{hechas} de {len(fases)} fases · {esc(estado.get('objetivo') or '')}"
        + (f" · {esc(estado.get('profundidad'))}" if estado.get("profundidad") else ""),
        "«estado.json» y «journal.jsonl» — el torno de fases y el diario que "
        "cada especialista va escribiendo.")
        + refresco + cabecera + _mapa_de_fases(fases) + aviso_puerta
        + categoria("Ya se puede mirar", len(listas),
                    "Estas secciones tienen su artefacto escrito: no hace falta "
                    "esperar a que el análisis termine.")
        + (f'<div class="sev" style="gap:0">{ya}</div>' if ya else
           '<p class="baja">Todavía ninguna.</p>')
        + (categoria("Todavía no", len(esperando),
                     "Esperan a que cierre la fase que las escribe.")
           + f'<div class="sev" style="gap:0">{aun}</div>' if aun else "")
        + categoria("El registro del análisis", len(filas),
                    "Lo más reciente arriba. Cada línea la escribe el "
                    "especialista que actuó.")
        + registro)
