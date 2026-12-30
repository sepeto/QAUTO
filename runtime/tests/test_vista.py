"""Los tests de la capa de vista.

El más importante es `test_toda_seccion_aguanta_sin_datos`: es lo que hace
cumplir la regla 6 de la casa sin depender de que nadie se acuerde. Si alguien
escribe una sección que revienta o que pinta un cero cuando no hay artefacto,
este test falla.
"""
from __future__ import annotations

import json
import re

import pytest

from qauto import indice, vista
from qauto.vista import mapa as v_mapa
from qauto.vista import proyectos as v_proyectos
from qauto.vista import recorridos as v_recorridos

SECCIONES_CONSTRUIDAS = {
    "mapa": v_mapa.seccion,
    "recorridos": v_recorridos.seccion,
}


def ctx_vacio(tmp_path=None):
    return vista.Contexto(run_dir=tmp_path, slug="una-web", run="un-run", estado=None)


# ─────────────────────────────────────────── el contrato: datos = None

@pytest.mark.parametrize("nombre,pintar", sorted(SECCIONES_CONSTRUIDAS.items()))
def test_toda_seccion_aguanta_sin_datos(nombre, pintar):
    """Sin artefacto: hueco declarado con motivo. Nunca una excepción."""
    salida = pintar(None, ctx_vacio())
    assert 'class="hueco"' in salida, f"{nombre} no devuelve el hueco declarado"
    assert len(re.sub(r"<[^>]+>", "", salida).strip()) > 40, \
        f"{nombre} devuelve un hueco sin explicación"


@pytest.mark.parametrize("nombre,pintar", sorted(SECCIONES_CONSTRUIDAS.items()))
def test_sin_datos_no_se_inventa_ninguna_cifra(nombre, pintar):
    """Regla 6: un hueco no pinta ceros ni notas. Declara, no estima."""
    texto = re.sub(r"<[^>]+>", " ", pintar(None, ctx_vacio()))
    assert not re.search(r"\b0\s*(?:%|/|hallazgos|pantallas|recorridos)", texto), \
        f"{nombre} inventa una cifra cuando no tiene datos"


@pytest.mark.parametrize("nombre,pintar", sorted(SECCIONES_CONSTRUIDAS.items()))
def test_sin_datos_dice_que_fase_falta(nombre, pintar):
    """El hueco tiene que decir de quién es la culpa, no solo que falta."""
    texto = re.sub(r"<[^>]+>", " ", pintar(None, ctx_vacio()))
    assert "fase" in texto.lower(), f"{nombre} no dice qué fase produce su dato"


# ─────────────────────────────────────────── el mapa, con datos de verdad

MAPA = {
    "objetivo": "https://ejemplo.test/",
    "universo_estimado": 3,
    "fuente_del_universo": "declarado",
    "estados": [
        {"id": "home", "nombre": "Inicio", "url": "https://ejemplo.test/",
         "tras_login": False, "captura": "capturas/home.png",
         "selectores": ["h1"], "transiciones": ["panel"]},
        {"id": "panel", "nombre": "Panel", "url": "https://ejemplo.test/panel",
         "tras_login": True, "captura": "capturas/panel.png",
         "selectores": [], "transiciones": []},
    ],
}


def test_mapa_pinta_todas_las_pantallas():
    salida = v_mapa.seccion(MAPA, ctx_vacio())
    assert salida.count('class="pant"') == 2
    assert "Inicio" in salida and "Panel" in salida


def test_mapa_marca_la_zona_privada():
    salida = v_mapa.seccion(MAPA, ctx_vacio())
    assert salida.count("zona privada") == 1, "solo una pantalla está tras login"


def test_mapa_avisa_cuando_el_universo_es_declarado():
    """Un universo declarado a mano cambia cómo se lee el mapa: hay que decirlo."""
    salida = v_mapa.seccion(MAPA, ctx_vacio())
    assert "declar" in salida.lower()
    assert "plantilla" in salida.lower()


def test_mapa_declara_la_captura_que_falta(tmp_path):
    """Una captura ausente deja hueco CON el nombre del fichero, no en silencio."""
    ctx = vista.Contexto(run_dir=tmp_path, slug="w", run="r", estado=None)
    salida = v_mapa.seccion(MAPA, ctx)
    assert "sinmini" in salida
    assert "capturas/home.png" in salida


# ─────────────────────────────────────────── los recorridos

RECORRIDOS = {
    "journeys": [
        {"id": "j-alta", "titulo": "Un cliente se da de alta", "hero": True,
         "criterio_aceptacion": "El alta termina y llega el correo",
         "pasos_bdd": ["Dado que el visitante está en la home",
                       "Cuando rellena el formulario", "Entonces recibe el correo"],
         "estados_implicados": ["home", "panel"]},
        {"id": "j-blog", "titulo": "Se lee un artículo", "hero": False,
         "criterio_aceptacion": "El artículo carga",
         "pasos_bdd": ["Cuando abre el artículo"], "estados_implicados": []},
    ],
}


def test_recorridos_destaca_los_criticos():
    """Solo el recorrido marcado como hero lleva la insignia de crítico.

    Se cuenta la insignia, no la frase: la frase tambien aparece como etiqueta
    dentro del detalle desplegable, y contarla ahi haria fragil el test.
    """
    salida = v_recorridos.seccion(RECORRIDOS, ctx_vacio())
    assert salida.count('<span class="p e-critico">crítico para el negocio</span>') == 1


def test_recorridos_pone_los_criticos_primero():
    salida = v_recorridos.seccion(RECORRIDOS, ctx_vacio())
    assert salida.index("Un cliente se da de alta") < salida.index("Se lee un artículo")


def test_recorridos_separa_la_palabra_guia_del_paso():
    salida = v_recorridos.seccion(RECORRIDOS, ctx_vacio())
    assert '<span class="g">Cuando</span>' in salida
    assert "rellena el formulario" in salida


def test_recorridos_avisa_si_ninguno_es_critico():
    """Sin recorridos críticos la priorización del informe pierde sentido."""
    sin_hero = {"journeys": [dict(RECORRIDOS["journeys"][1])]}
    salida = v_recorridos.seccion(sin_hero, ctx_vacio())
    assert "crítico" in salida.lower() and 'class="aviso"' in salida


# ─────────────────────────────────────────── el índice y la pantalla de webs

def test_indice_deja_la_nota_en_null_si_no_hay_evaluacion(tmp_path):
    """Regla 6: sin evaluacion.json la nota es null, jamás 0.0."""
    run = tmp_path / "una-web" / "2026-01-01_prueba"
    run.mkdir(parents=True)
    (run / "estado.json").write_text(json.dumps({
        "objetivo": "https://x.test", "profundidad": "estandar",
        "fases": {f: {"estado": "completada"} for f in
                  ["1", "2", "3", "4.1", "4.2", "5", "6", "7", "8"]},
    }), encoding="utf-8")

    datos = indice.construir(tmp_path)
    assert datos["webs"][0]["analisis"][0]["nota"] is None


def test_pantalla_de_webs_dice_sin_nota_y_no_cero(tmp_path):
    datos = {"esquema": 1, "generado": "", "webs": [{
        "slug": "una-web", "objetivo": "https://x.test",
        "analisis": [{"run": "r", "fecha": "2026-01-01", "estado": "cerrado",
                      "nota": None, "hallazgos": {}, "sin_refutar": None}],
    }]}
    salida = v_proyectos.lista_webs(datos)
    assert "sin nota" in salida
    assert ">0<" not in salida


def test_pantalla_de_webs_sin_ningun_analisis():
    salida = v_proyectos.lista_webs({"esquema": 1, "generado": "", "webs": []})
    assert "Aún no hay ningún análisis" in salida


# ─────────────────────────────────────────── el menú se lee del run, no se deduce

def test_una_seccion_sin_artefacto_sigue_en_el_menu(tmp_path):
    """Que algo falte también es información: no desaparece, se declara."""
    ctx = vista.Contexto(run_dir=tmp_path, slug="w", run="r", estado={
        "fases": {"2": {"estado": "pendiente"}}})
    estado, _pista = vista.estado_de_seccion("mapa", ctx)
    assert estado == "esperando"
    assert "Cartógrafo" in vista.motivo_de_espera("mapa", ctx)


def test_una_fase_omitida_se_distingue_de_una_pendiente(tmp_path):
    ctx = vista.Contexto(run_dir=tmp_path, slug="w", run="r", estado={
        "fases": {"2": {"estado": "omitida", "motivo": "sin autorización"}}})
    estado, _ = vista.estado_de_seccion("mapa", ctx)
    assert estado == "no_evaluado"
    assert "sin autorización" in vista.motivo_de_espera("mapa", ctx)


# ─────────────────────────────────────────── RNF-01: sin dependencias nuevas

def test_la_vista_no_importa_nada_de_terceros():
    import pathlib
    raiz = pathlib.Path(vista.__file__).parent
    permitidos = {"html", "json", "re", "dataclasses", "pathlib", "__future__",
                  "typing", "base64", "datetime", "collections"}
    for fichero in raiz.glob("*.py"):
        for linea in fichero.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^\s*(?:from|import)\s+([a-zA-Z_][\w.]*)", linea)
            if m and not m.group(1).startswith("."):
                modulo = m.group(1).split(".")[0]
                assert modulo in permitidos or modulo == "qauto", \
                    f"{fichero.name} importa '{modulo}', que no es biblioteca estándar"


def test_mime_conoce_los_formatos_de_evidencia_que_los_runs_usan():
    """Una captura servida como octet-stream es evidencia invisible.

    Pasó de verdad: un run capturó en WebP y el informe salió con 16 huecos
    donde debía haber pruebas, sin avisar de nada.
    """
    from qauto import ui
    for ext in ("png", "jpg", "jpeg", "webp", "gif", "avif", "svg"):
        assert ui._mime_de(f".{ext}").startswith("image/"), ext
    for ext in ("webm", "mp4"):
        assert ui._mime_de(f".{ext}").startswith("video/"), ext
