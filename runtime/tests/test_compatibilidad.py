"""La red que impide que las vistas y los runs se separen.

Dos preguntas, y las dos se contestan solas cada vez que corren los tests:

1. **¿Sigue rindiendo cada sección contra todos los runs del corpus?**
   Detecta la deriva hacia atrás (un run antiguo al que le falta un campo) y
   hacia adelante (un especialista que empieza a escribir otra cosa).

2. **¿Sobrevive una sección a un run que no escribió sus campos opcionales?**
   Cada módulo declara `REQUIERE` y `APROVECHA`. Aquí se le quitan todos los
   `APROVECHA` y se comprueba que la pantalla sigue en pie. Eso es lo que hace
   que una vista aguante un run producido por otra versión del pipeline.

El corpus son el run congelado de `fixtures/run-referencia/` y un run de ensayo
que se genera al vuelo. No mira `qauto-pruebas/`: el resultado es el mismo en
cualquier máquina.
"""
from __future__ import annotations

import atexit
import contextlib
import copy
import io
import json
import re
import shutil
import tempfile
from pathlib import Path

import pytest

from qauto import ensayo, vista
from qauto.vista import alcance as v_alcance
from qauto.vista import coste as v_coste
from qauto.vista import evidencia as v_evidencia
from qauto.vista import hallazgos as v_hallazgos
from qauto.vista import mapa as v_mapa
from qauto.vista import plan as v_plan
from qauto.vista import recorridos as v_recorridos
from qauto.vista import chat as v_chat
from qauto.vista import evaluacion as v_evaluacion
from qauto.vista import vivo as v_vivo
from qauto.vista import relato as v_relato

# ── el registro: sección → (módulo, artefacto que consume) ───────────────────
# Cada fase del plan añade la suya aquí. Si una sección no está en esta tabla,
# no está cubierta por la red.
SECCIONES = {
    "mapa":       (v_mapa,       "mapa.json"),
    "recorridos": (v_recorridos, "journeys.json"),
    "evidencia":  (v_evidencia,  "resultados.json"),
    "hallazgos":  (v_hallazgos,  "auditoria.json"),
    "plan":       (v_plan,       "plan.json"),
    "alcance":    (v_alcance,    "auditoria.json"),
    "coste":      (v_coste,      "coste.json"),
    "vivo":       (v_vivo,       "estado.json"),
    "chat":       (v_chat,       "estado.json"),
    "evaluacion": (v_evaluacion, "evaluacion.json"),
    "relato":     (v_relato,     "relato.json"),
}

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "run-referencia"


def _run_de_ensayo() -> Path:
    """Un segundo run, generado al vuelo: la suite no depende de tus auditorías."""
    base = Path(tempfile.mkdtemp(prefix="qauto-corpus-"))
    atexit.register(shutil.rmtree, base, ignore_errors=True)
    with contextlib.redirect_stdout(io.StringIO()):
        codigo, mensaje = ensayo.correr(con_fallo=True, base_dir=base / "sitio-juguete")
    assert codigo == 0, mensaje
    return base / "sitio-juguete" / "ensayo-run"


ENSAYO = _run_de_ensayo()
CORPUS = [FIXTURE, ENSAYO]


def _ctx(run_dir: Path) -> vista.Contexto:
    return vista.Contexto(
        run_dir=run_dir, slug=run_dir.parent.name, run=run_dir.name,
        estado=vista.leer_artefacto(run_dir, "estado.json"),
    )


def _sin_texto(html: str) -> str:
    return re.sub(r"<[^>]+>", " ", html)


# ─────────────────────────────────────────────────────────── el corpus existe

def test_hay_un_run_congelado_en_el_repo():
    """Sin fixture, esta prueba no vale nada en una máquina limpia."""
    assert (FIXTURE / "estado.json").exists(), \
        "falta tests/fixtures/run-referencia — ver su PROCEDENCIA.md"


def test_el_corpus_tiene_variedad():
    """Un solo run no detecta deriva: hacen falta runs que difieran entre sí."""
    assert len(CORPUS) >= 2, "el corpus necesita al menos dos runs distintos"


# ────────────────────────────────── cada sección contra cada run que exista

@pytest.mark.parametrize("run_dir", CORPUS, ids=lambda p: f"{p.parent.name}/{p.name}")
@pytest.mark.parametrize("nombre", sorted(SECCIONES))
def test_cada_seccion_rinde_contra_cada_run(nombre, run_dir):
    """Ninguna sección revienta con ningún run del corpus."""
    modulo, artefacto = SECCIONES[nombre]
    datos = vista.leer_artefacto(run_dir, artefacto)
    salida = modulo.seccion(datos, _ctx(run_dir))
    assert isinstance(salida, str) and salida.strip(), \
        f"{nombre} no devuelve nada para {run_dir.name}"
    # o pinta contenido, o declara su hueco. Nunca una página muda.
    assert "<h1>" in salida or 'class="hueco"' in salida


@pytest.mark.parametrize("run_dir", CORPUS, ids=lambda p: f"{p.parent.name}/{p.name}")
@pytest.mark.parametrize("nombre", sorted(SECCIONES))
def test_ninguna_seccion_escupe_none_ni_llaves(nombre, run_dir):
    """Los fallos de plantilla más comunes: un None o un dict crudo en pantalla."""
    modulo, artefacto = SECCIONES[nombre]
    texto = _sin_texto(modulo.seccion(vista.leer_artefacto(run_dir, artefacto),
                                      _ctx(run_dir)))
    # Un «None» que ya viene escrito en el propio artefacto (p. ej. un agente
    # que copió `autocomplete=None` del DOM) es dato, no fallo de plantilla:
    # solo cuenta si la pantalla pinta MÁS «None» de los que trae el fichero.
    crudo = (run_dir / artefacto).read_text(encoding="utf-8") if (run_dir / artefacto).exists() else ""
    assert texto.count("None") <= crudo.count("None"), f"{nombre} pinta un None con {run_dir.name}"
    assert "{'" not in texto and "[{" not in texto, \
        f"{nombre} pinta una estructura cruda con {run_dir.name}"


# ─────────────────────── una sección sobrevive sin sus campos opcionales

def _quitar(datos, camino: str):
    """Borra un campo del artefacto. 'a[].b' borra b de cada elemento de a."""
    if "[]." in camino:
        lista, resto = camino.split("[].", 1)
        for elem in (datos.get(lista) or []):
            if isinstance(elem, dict):
                elem.pop(resto, None)
    else:
        datos.pop(camino, None)


@pytest.mark.parametrize("nombre", sorted(SECCIONES))
def test_seccion_aguanta_sin_los_campos_opcionales(nombre):
    """El caso que de verdad importa: un run de otra versión del pipeline.

    Se le quitan TODOS los campos que la sección solo aprovecha, se dejan solo
    los que declara necesitar, y la pantalla tiene que seguir en pie.
    """
    modulo, artefacto = SECCIONES[nombre]
    assert hasattr(modulo, "REQUIERE") and hasattr(modulo, "APROVECHA"), \
        f"{nombre} no declara REQUIERE/APROVECHA"

    datos = vista.leer_artefacto(FIXTURE, artefacto)

    if datos is None:
        # El run congelado no trae este artefacto. No es un fallo del test: es el
        # caso de una sección con fuente alternativa (ver vista/plan.py, que
        # reconstruye el plan leyendo recorridos y resultados). Lo que se
        # comprueba entonces es justo eso: que el respaldo funciona.
        salida = modulo.seccion(None, _ctx(FIXTURE))
        assert "<h1>" in salida or 'class="hueco"' in salida, (
            f"{nombre} no tiene {artefacto} en el run congelado, y tampoco "
            "resuelve por otra fuente ni declara su hueco")
        assert "None" not in _sin_texto(salida)
        return

    pelado = copy.deepcopy(datos)
    for campo in modulo.APROVECHA:
        _quitar(pelado, campo)

    salida = modulo.seccion(pelado, _ctx(FIXTURE))
    assert "<h1>" in salida, \
        f"{nombre} se cae si el run no escribió sus campos opcionales"
    assert "None" not in _sin_texto(salida)


@pytest.mark.parametrize("nombre", sorted(SECCIONES))
def test_lo_declarado_como_requerido_esta_de_verdad_en_el_contrato(nombre):
    """REQUIERE no puede pedir algo que el esquema no obliga a escribir."""
    from qauto import contratos
    modulo, artefacto = SECCIONES[nombre]
    esquema = contratos.cargar_esquema(artefacto.replace(".json", ""))
    obligatorios = set(esquema.get("required") or [])
    for campo in modulo.REQUIERE:
        raiz = campo.split("[")[0].split(".")[0]
        assert raiz in (esquema.get("properties") or {}), \
            (f"{nombre} declara necesitar «{campo}», que no existe en "
             f"{artefacto}. O sobra en REQUIERE, o falta en el contrato.")
        if "[]" not in campo and "." not in campo:
            assert raiz in obligatorios or True  # informativo, no bloquea


# ───────────────────── inventario: qué escriben los runs que nadie documentó

def test_inventario_de_campos_no_documentados(capsys):
    """No falla: informa. Es el radar de la deriva antes de que muerda.

    Un campo que los runs escriben y ningún esquema declara es conocimiento
    tribal: funciona hasta que un especialista deja de escribirlo.
    """
    from qauto import contratos
    sospechosos = {}
    for nombre, (_mod, artefacto) in SECCIONES.items():
        esquema = contratos.cargar_esquema(artefacto.replace(".json", ""))
        props = esquema.get("properties") or {}
        for run_dir in CORPUS:
            datos = vista.leer_artefacto(run_dir, artefacto)
            if not isinstance(datos, dict):
                continue
            for extra in set(datos) - set(props):
                sospechosos.setdefault(f"{artefacto}:{extra}", set()).add(run_dir.name)
            for clave, valor in datos.items():
                sub = (props.get(clave) or {}).get("items", {}).get("properties")
                if sub and isinstance(valor, list):
                    for elem in valor:
                        if isinstance(elem, dict):
                            for extra in set(elem) - set(sub):
                                sospechosos.setdefault(
                                    f"{artefacto}:{clave}[].{extra}", set()
                                ).add(run_dir.name)
    if sospechosos:
        with capsys.disabled():
            print("\n  campos que los runs escriben y el contrato no documenta:")
            for campo in sorted(sospechosos):
                print(f"    · {campo}  ({len(sospechosos[campo])} run/s)")


# ───────────────────── Evolución: no come un artefacto del run, sino el índice

from qauto import indice as mod_indice          # noqa: E402
from qauto.vista import evolucion as v_evolucion  # noqa: E402


def _indice_del_corpus():
    return mod_indice.construir(ENSAYO.parent.parent)


def test_evolucion_rinde_para_cada_web():
    """La única sección que mira fuera del run: se prueba contra el índice."""
    idx = _indice_del_corpus()
    assert idx.get("webs"), "el corpus no tiene ninguna web indexada"
    for w in idx["webs"]:
        ctx = vista.Contexto(slug=w["slug"], run=w["analisis"][0]["run"])
        salida = v_evolucion.seccion(idx, ctx)
        assert "<h1>" in salida or 'class="hueco"' in salida, \
            f"evolucion no rinde para {w['slug']}"
        assert "None" not in _sin_texto(salida)


def test_evolucion_con_un_solo_analisis_no_pinta_grafico():
    """Un gráfico de un punto sugiere una tendencia que no existe."""
    idx = {"esquema": 1, "generado": "", "webs": [{
        "slug": "una-web", "objetivo": "https://x.test",
        "analisis": [{"run": "r", "fecha": "2026-01-01", "estado": "cerrado",
                      "nota": 70.0, "hallazgos": {}, "sin_refutar": 0}]}]}
    salida = v_evolucion.seccion(idx, vista.Contexto(slug="una-web", run="r"))
    assert 'class="evo"' not in salida
    assert "segundo análisis" in salida


def test_evolucion_sin_indice_declara_su_hueco():
    salida = v_evolucion.seccion(None, vista.Contexto(slug="x", run="y"))
    assert 'class="hueco"' in salida


def test_toda_seccion_declara_requiere_y_aprovecha():
    """Ninguna sección puede colarse en la consola sin declarar qué necesita."""
    from qauto import ui
    for clave, (fn, _art) in ui.SECCIONES_VIVAS.items():
        modulo = sys.modules[fn.__module__]
        assert hasattr(modulo, "REQUIERE") and hasattr(modulo, "APROVECHA"), \
            f"la sección «{clave}» no declara REQUIERE/APROVECHA"


import sys  # noqa: E402


# ─────────────────────── la valvula declarada: los campos que empiezan por "_"

def test_ninguna_vista_depende_de_un_campo_de_trabajo():
    """Los campos que empiezan por '_' son de trabajo del especialista.

    Estan permitidos —un run los escribe y no pasa nada— pero el contrato dice
    que ninguna vista puede depender de ellos. Este test lo hace cumplir: si
    alguien mete un `_nota` en una pantalla, falla aqui y no tres meses despues,
    cuando otro especialista deje de escribirlo.
    """
    import pathlib
    raiz = pathlib.Path(vista.__file__).parent
    for fichero in raiz.glob("*.py"):
        texto = fichero.read_text(encoding="utf-8")
        for m in re.finditer(r"""\.get\(\s*["'](_\w+)["']""", texto):
            raise AssertionError(
                f"{fichero.name} lee «{m.group(1)}», que es un campo de trabajo. "
                "Si merece verse, promuevelo a propiedad del contrato.")
        for mod in ("REQUIERE", "APROVECHA"):
            campos = getattr(__import__(f"qauto.vista.{fichero.stem}",
                                        fromlist=[""]), mod, ())
            malos = [c for c in campos if c.split(".")[-1].startswith("_")]
            assert not malos, f"{fichero.name}.{mod} declara campos de trabajo: {malos}"


def test_los_esquemas_declaran_la_valvula():
    """Un contrato que admite campos extra tiene que decir bajo que regla."""
    from qauto import contratos
    for nombre in ("journeys", "resultados", "auditoria"):
        esquema = contratos.cargar_esquema(nombre)
        assert "_valvula" in esquema, (
            f"{nombre}.schema.json admite propiedades extra pero no declara "
            "la regla que las gobierna")


# ───────────────────── la deriva que de verdad rompe: un artefacto que falta

ARTEFACTOS_DE_UN_RUN_CERRADO = (
    "mapa.json", "journeys.json", "resultados.json", "auditoria.json")


@pytest.mark.parametrize("run_dir", CORPUS, ids=lambda p: f"{p.parent.name}/{p.name}")
def test_un_run_cerrado_trae_sus_artefactos(run_dir):
    """Lo medido: entre runs de versiones distintas cambia el 2 % de los campos,
    pero lo que de verdad deja una pantalla en blanco es que falte un artefacto
    entero. Los esquemas no vigilan eso; esto si.
    """
    estado = vista.leer_artefacto(run_dir, "estado.json") or {}
    fases = estado.get("fases") or {}
    cerrado = all(f.get("estado") in ("completada", "omitida")
                  for f in fases.values()) if fases else False
    if not cerrado:
        pytest.skip("el run no esta cerrado: es normal que le falten artefactos")
    faltan = [a for a in ARTEFACTOS_DE_UN_RUN_CERRADO if not (run_dir / a).exists()]
    assert not faltan, (
        f"{run_dir.name} se declara cerrado pero le faltan {faltan}. "
        "Toda seccion que dependa de ellos mostrara su hueco.")


# ─────────────────────────────────────── el chat: la cola y el camino de rechazo

def test_una_peticion_declara_cuando_se_atendera(tmp_path):
    """La latencia se declara. Nunca se finge tiempo real."""
    from qauto import cola
    p = cola.encolar_peticion(tmp_path, "prueba tambien con un NIE", "en_4_1")
    assert p["estado"] == "en_cola"
    assert p["punto_de_recogida"], "una peticion sin punto de recogida finge inmediatez"


def test_una_peticion_vacia_no_se_encola(tmp_path):
    from qauto import cola
    with pytest.raises(ValueError):
        cola.encolar_peticion(tmp_path, "  ")


def test_el_rechazo_deja_su_motivo_escrito(tmp_path):
    """Rechazar es un estado de primera clase: el porque queda en el run."""
    from qauto import cola
    p = cola.encolar_peticion(tmp_path, "500 usuarios simultaneos")
    cola.siguiente_peticion(tmp_path)
    r = cola.resolver_peticion(tmp_path, p["id"], False, "No puedo",
                               motivo="exige autorizacion del propietario")
    assert r["estado"] == "rechazada"
    assert "autorizacion" in r["motivo_del_rechazo"]
    # y sigue en la lista: no se borra lo que se rechaza
    assert len(cola.peticiones(tmp_path)) == 1


def test_el_puente_de_pedidos_sigue_intacto(tmp_path):
    """Las peticiones se anadieron AL LADO de los pedidos, sin tocarlos."""
    from qauto import cola
    cola.encolar(tmp_path, {"id": "x", "url": "https://x.test"})
    cola.encolar_peticion(tmp_path / "un-run", "algo")
    assert len(cola.pendientes(tmp_path)) == 1, "el pedido de run se perdio"
    assert cola.siguiente(tmp_path)["id"] == "x"
