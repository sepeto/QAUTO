"""vista/chat.py — pedir una prueba mientras el análisis corre.

Es la promesa insignia del deck y hasta ahora no existía. Lo que la hace posible
sin infraestructura nueva es que **el puente ya estaba**: `cola.py` lleva
mensajes de la web a la terminal, y el Director ya para a mirar
`_control_stop` entre fases. Solo hacía falta un segundo tipo de mensaje.

Dos decisiones que no se negocian:

**La latencia se declara.** El panel dice *cuándo* se atenderá la petición. Nada
de animaciones que sugieran tiempo real: el Director solo puede atender donde ya
para, y fingir lo contrario sería exactamente lo que la regla 6 prohíbe,
aplicado a la interacción en vez de a una cifra.

**El rechazo es un estado de primera clase.** Si se pide algo fuera de alcance
—una prueba de carga sobre una web ajena, por ejemplo— el motivo queda escrito
en el expediente del run, no se pierde en una conversación.
"""
from __future__ import annotations

from . import Contexto, categoria, encabezado, esc, hueco, plegable, vacia
from .vivo import esta_vivo

REQUIERE = ()
APROVECHA = ()

_ESTADO = {
    "en_cola":   ("e-aviso", "en cola",
                  "Escrita y esperando al siguiente punto de recogida."),
    "tomada":    ("e-aviso", "atendiéndose",
                  "El Director la ha recogido y está trabajando en ella."),
    "aceptada":  ("e-bien", "aceptada",
                  "Entró en el plan del análisis."),
    "rechazada": ("e-serio", "rechazada",
                  "No se pudo hacer, y el motivo quedó escrito."),
}


def _peticiones(ctx: Contexto) -> list[dict]:
    if not ctx.run_dir:
        return []
    from .. import cola
    return cola.peticiones(ctx.run_dir)


def _burbuja(p: dict) -> str:
    clase, texto, pista = _ESTADO.get(p.get("estado"), ("e-gris", p.get("estado"), ""))
    partes = [
        f'<div class="peti">'
        f'<div class="pcab"><span class="p {clase}" title="{esc(pista)}">'
        f'{esc(texto)}</span>'
        f'<span class="pfe">{esc(p.get("escrita") or "")}</span></div>'
        f'<div class="pyo">{esc(p.get("texto") or "")}</div>']

    if p.get("estado") == "en_cola" and p.get("punto_de_recogida"):
        partes.append(
            f'<div class="pesp">Se atenderá <b>{esc(p["punto_de_recogida"])}</b>. '
            "No es inmediato: el Director solo puede recogerla donde ya para.</div>")

    if p.get("respuesta"):
        partes.append(f'<div class="pel">{esc(p["respuesta"])}</div>')

    if p.get("motivo_del_rechazo"):
        partes.append(f'<div class="prech"><b>Por qué no:</b> '
                      f'{esc(p["motivo_del_rechazo"])}</div>')

    anadidas = p.get("pruebas_anadidas") or []
    if anadidas:
        chips = "".join(f'<span class="enl">{esc(a)}</span>' for a in anadidas)
        partes.append(f'<div class="pan"><span class="rot">entró en el plan como</span>'
                      f"{chips}</div>")
    partes.append("</div>")
    return "".join(partes)


def formulario(ctx: Contexto, activo: bool) -> str:
    """El campo para escribir. Deshabilitado y explicado si no hay run vivo."""
    if not activo:
        return ('<div class="hueco"><div class="ic"></div><div class="tx">'
                "<h3>Este análisis ya terminó</h3>"
                "<p>Solo se pueden pedir pruebas <b>mientras el análisis corre</b>: "
                "una petición sobre un run cerrado no tendría dónde entrar. Para "
                "probar algo más sobre esta web, lance un análisis nuevo.</p>"
                "</div></div>")
    return f"""
<form class="pform" method="post" action="/peticion">
  <input type="hidden" name="slug" value="{esc(ctx.slug)}">
  <input type="hidden" name="run" value="{esc(ctx.run)}">
  <label class="pl2" for="txt">Pida una prueba más</label>
  <textarea id="txt" name="texto" rows="3" required minlength="3"
    placeholder="Por ejemplo: en el formulario de contacto, prueba también con un NIE y con un teléfono portugués."></textarea>
  <div class="pfila">
    <select name="punto">
      <option value="en_4_1">cuanto antes · dentro de la fase de pruebas</option>
      <option value="entre_fases">sin prisa · al cerrar la fase actual</option>
    </select>
    <button type="submit">Encolar la petición</button>
  </div>
  <div class="pnota">Va a la misma cola por la que la web pide los análisis. La
    terminal la recoge en el siguiente punto de parada del Director.</div>
</form>"""


def seccion(datos, ctx: Contexto) -> str:
    """Contrato de sección: aquí `datos` no se usa — las peticiones se leen del run."""
    if not ctx.run_dir:
        return vacia("Pedir una prueba", "No hay ningún análisis seleccionado",
                     "Las peticiones van dirigidas a un run concreto.")

    activo = esta_vivo(ctx.estado)
    lista = _peticiones(ctx)

    resumen = f"{len(lista)} petición(es)"
    if lista:
        por_estado = {}
        for p in lista:
            por_estado[p.get("estado")] = por_estado.get(p.get("estado"), 0) + 1
        resumen += " · " + " · ".join(
            f"{n} {_ESTADO.get(e, (None, e))[1]}" for e, n in por_estado.items())

    cuerpo = ""
    if lista:
        cuerpo = (categoria("La conversación", len(lista),
                            "Queda en el expediente del run, igual que el resto "
                            "del análisis. Incluidas las que se rechazaron.")
                  + f'<div class="petis">{"".join(_burbuja(p) for p in lista)}</div>')
    else:
        cuerpo = hueco(
            "Todavía no se ha pedido nada",
            "Nadie ha escrito ninguna petición para este análisis.",
            "Se puede pedir cualquier prueba adicional mientras el análisis "
            "corre: entra en el plan y aparece en la evidencia y en el informe.")

    como = plegable(
        '<span class="ti">Cómo funciona esto por dentro</span>'
        '<span class="p e-gris">ficha explicativa</span>',
        '<div class="gg">'
        '<div class="gt"><div class="gk">el puente</div><div class="gv">'
        "<b>La web no ejecuta nada.</b> Escribe la petición en una carpeta y la "
        "terminal la recoge. Es el mismo mecanismo por el que la web pide un "
        "análisis nuevo, con un segundo tipo de mensaje.</div></div>"
        '<div class="gt"><div class="gk">la espera</div><div class="gv">'
        "<b>No es instantáneo, y se dice.</b> El Director solo puede atender "
        "donde ya para: entre fases, o entre recorrido y recorrido dentro de la "
        "fase de pruebas. Fingir tiempo real sería vender algo que no hay.</div></div>"
        '<div class="gt"><div class="gk">el rastro</div><div class="gv">'
        "<b>Todo queda escrito</b>, también lo que se rechaza. Una petición "
        "fuera de alcance deja su motivo en el expediente del run, no en una "
        "conversación que se pierde.</div></div>"
        "</div>")

    return (encabezado(
        "Pedir una prueba", resumen,
        "«_peticiones/» dentro del run — la cola que comparte con los pedidos "
        "de análisis.")
        + como + formulario(ctx, activo) + cuerpo)
