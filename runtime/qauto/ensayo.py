"""ensayo.py — run en seco de las 8 fases, sin agentes ni red (RF-07).

el ensayo conduce el run como se conduce de verdad ahora — la 4.2 abierta
en SOLAPE nada más cerrar la 1, la 4.1 escrita en dos parciales y unida con
`fusionar`, la 5 abierta en solape en cuanto aparece el fallo grave, y el
relato.json que exigen las fases 6 (informe legible) y 8 (definitivo).

Construye un run de juguete con artefactos válidos, lo conduce con el Director de
punta a punta y comprueba que encuentra el fallo sembrado. `--sin-fallo` lo quita
y el ensayo debe fallar: así se prueba que el ensayo de verdad detecta algo.
"""
from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

from . import artefacto, director, fusionar
from .estado import Estado, FASES


def _mapa():
    return {"esquema": 4, "objetivo": "sitio.juguete.invalid",
            "universo_estimado": 3, "fuente_del_universo": "declarado",
            "estados": [{"id": "s1", "nombre": "Inicio", "url": "http://sitio.juguete.invalid/",
                         "tras_login": False, "captura": "capturas/s1.png", "selectores": ["#login"]}]}


def _journeys():
    return {"esquema": 4, "journeys": [
        {"id": "j1-entrar", "titulo": "Entrar y ver el panel", "hero": True,
         "criterio_aceptacion": "El usuario ve su panel tras entrar",
         "pasos_bdd": ["Dado que tengo credenciales", "Cuando entro", "Entonces veo el panel"],
         "estados_implicados": ["s1"]}]}


def _juicio_min(nota, breve):
    return {"metricas": {"credibilidad": {"valor": 75, "banda": 75, "anclaje_citado": "x"}},
            "nota": nota, "pesos_de": "ensayo", "avisos": [], "procedencia": "ensayo-juez"}


def _resultados(con_fallo: bool):
    res = [{"test": "j1-entrar", "veredicto": "pasa", "tipo": "e2e",
            "estado_breve": "✓ Entra al panel", "seccion": "inicio", "tipo_seccion": "panel",
            "criterio_aceptacion": "ve el panel", "pasos_bdd": ["Cuando entro", "Entonces veo el panel"],
            "evidencia": [{"paso": "1. Cuando entro", "captura": "capturas/s1.png", "t_video": 1.0,
                           "esperado": "Entra en su panel", "ocurrido": "Ve su panel", "estado": "pasa"},
                          {"paso": "2. Entonces veo el panel", "captura": "capturas/s1.png", "t_video": 3.0,
                           "esperado": "Sale su nombre", "ocurrido": "Sale su nombre", "estado": "pasa"}],
            "video": "videos/j1.webm", "hero": True,
            "clasificacion_fallo": None, "juicio": _juicio_min(80, "ok")}]
    if con_fallo:
        res.append({"test": "j1-fallo-sembrado", "veredicto": "falla", "tipo": "e2e",
                    "estado_breve": "✗ El botón guardar no persiste", "seccion": "form", "tipo_seccion": "formulario",
                    "criterio_aceptacion": "el botón guarda", "pasos_bdd": ["Cuando pulso guardar"],
                    "evidencia": [{"paso": "1. Cuando pulso guardar", "captura": "capturas/x.png", "t_video": 2.0,
                                   "esperado": "El cambio sigue al recargar", "ocurrido": "El cambio desaparece",
                                   "estado": "falla"}],
                    "video": "videos/fallo.webm",
                    "clasificacion_fallo": "producto", "juicio": _juicio_min(40, "falla")})
    return {"esquema": 4, "resultados": res}


def _evaluacion():
    return {"esquema": 4, "scores": {"ux": 60, "confianza": 70, "claridad": 65, "adecuacion_negocio": 60},
            "por_que": {"ux": "juguete", "confianza": "juguete", "claridad": "juguete", "adecuacion_negocio": "juguete"},
            "opinion": "Sitio de juguete del ensayo; sin valoración real.", "nota_global": 64,
            "procedencia": "ensayo-evaluador"}


def _auditoria(con_fallo: bool):
    hallazgos = []
    if con_fallo:
        hallazgos.append({
            "id": "H1", "titulo": "El botón guardar no persiste", "eje": "funcional",
            "severidad": "alta", "descripcion": "Guardar no escribe en backend",
            "clase": "producto", "evidencia": ["capturas/x.png"],
            "refutacion": {"estado": "verificado", "motivo_de_retirada": None,
                           "refutadores": [{"lente": "reproduce", "refuta": False,
                                            "argumento": "se reproduce en 3 de 3 intentos", "artefactos": []}]}})
    return {"esquema": 4, "objetivo": "sitio.juguete.invalid", "run": "ensayo",
            "idioma": "es", "preset": "juguete",
            "ejes": [{"eje": "seguridad", "estado": "medido", "nota": 70, "motor": "urllib", "motivo": None},
                     {"eje": "carga", "estado": "no_evaluado", "nota": None, "motor": "lighthouse",
                      "motivo": "sin red en el ensayo"}],
            "hallazgos": hallazgos, "no_me_los_creeria": [],
            "coste_eur": None, "degradaciones": ["ensayo en seco: sin motores reales",
                                                  "coste en tokens: sin instrumentar (no viable con este harness)"]}


def _relato(con_fallo: bool):
    ideas = [{"estado": "pasa", "titulo": "Se entra al panel", "texto": "El acceso funciona a la primera."}]
    grupos = []
    if con_fallo:
        ideas.append({"estado": "falla", "titulo": "Guardar no guarda",
                      "texto": "El botón responde, pero el cambio se pierde al recargar."})
        grupos.append({"tema": "Datos que se pierden", "idea": "Lo que se guarda no persiste.",
                       "items": [{"id": "H1", "severidad": "alta", "titulo": "Guardar no persiste",
                                  "idea": "El cambio desaparece al recargar.",
                                  "detalle": "Sin escritura en el servidor tras pulsar guardar.",
                                  "evidencia": ["capturas/x.png"]}]})
    return {"esquema": 1, "titulo": "Sitio de juguete · ensayo", "titulo_corto": "QAuto ensayo",
            "subtitulo": "Run en seco", "objetivo": "sitio.juguete.invalid", "provisional": True,
            "veredicto": {"estado": "falla" if con_fallo else "pasa",
                          "frase": "Se entra bien, pero guardar no guarda." if con_fallo
                          else "Todo lo probado funciona.",
                          "parrafos": ["Ensayo en seco: datos de juguete."]},
            "ideas_clave": ideas,
            "pasos_hero": {"1": "Entrar", "2": "Ver el panel"},
            "flujos": [{"test": "j1-entrar", "nombre": "Entrar y ver el panel",
                        "url": "http://sitio.juguete.invalid/", "resumen": "Entra a la primera.",
                        "pasos": {"1": {"estado": "pasa", "idea": "Entra con sus credenciales."},
                                  "2": {"estado": "pasa", "idea": "Ve su panel.", "detalle": None}}}],
            "grupos_hallazgos": grupos}


def correr(con_fallo=True, base_dir=None) -> tuple[int, str]:
    tmp = Path(base_dir) if base_dir else Path(tempfile.mkdtemp(prefix="qauto-ensayo-"))
    run_dir = tmp / "ensayo-run"
    Estado.crear(run_dir, objetivo="sitio.juguete.invalid", preset="juguete")

    # fase 1: sin artefacto
    director.ejecutar(run_dir, "1")
    # Minuto 0: la auditoría (4.2) se abre en solape, sin esperar al mapa
    if director.ejecutar(run_dir, "4.2", solapar_fase=True) != 0:
        return 1, "ensayo: la 4.2 no se pudo abrir en solape"
    # fase 2: mapa
    artefacto.escribir(run_dir, "mapa", json.dumps(_mapa()))
    director.ejecutar(run_dir, "2")
    # fase 3: journeys
    artefacto.escribir(run_dir, "journeys", json.dumps(_journeys()))
    director.ejecutar(run_dir, "3")
    # la 4.2 solapada cierra antes que la 4.1, que sigue en marcha
    if director.ejecutar(run_dir, "4.2") != 0:
        return 1, "ensayo: la 4.2 solapada no cerró antes que la 4.1"
    # capturas y vídeos de juguete: la puerta comprueba que existen en disco
    for f in ("capturas/s1.png", "capturas/x.png", "videos/j1.webm", "videos/fallo.webm"):
        (run_dir / f).parent.mkdir(exist_ok=True)
        (run_dir / f).write_bytes(b"ensayo")
    # fase 4.1: dos probadores por lotes → _parcial/ → fusionar
    res = _resultados(con_fallo)["resultados"]
    (run_dir / "_parcial").mkdir(exist_ok=True)
    for i, lote in enumerate((res[:1], res[1:])):
        if lote:
            (run_dir / "_parcial" / f"lote-{i + 1}.json").write_text(
                json.dumps({"esquema": 4, "resultados": lote}, ensure_ascii=False), encoding="utf-8")
    cod, msg, _ = fusionar.fusionar(run_dir)
    if cod != 0:
        return 1, f"ensayo: {msg}"
    # La 5 se abre en cuanto hay un fallo grave, antes de cerrar la 4.1
    if con_fallo and director.ejecutar(run_dir, "5", solapar_fase=True) != 0:
        return 1, "ensayo: la 5 no se abrió en solape pese al fallo grave"
    director.ejecutar(run_dir, "4.1")
    director.ejecutar(run_dir, "5")
    # fase 6: auditoria + evaluación holística (necesaria para la puerta)
    artefacto.escribir(run_dir, "auditoria", json.dumps(_auditoria(con_fallo)))
    (run_dir / "evaluacion.json").write_text(json.dumps(_evaluacion(), ensure_ascii=False), encoding="utf-8")
    artefacto.escribir(run_dir, "relato", json.dumps(_relato(con_fallo), ensure_ascii=False))
    director.ejecutar(run_dir, "6")
    if not (run_dir / "informe" / "index.html").exists():
        return 1, "ensayo: la fase 6 no generó el informe legible"
    # fase 7, 8: sus documentos los escribirían el respondedor ciego, el juez
    # (modo examen) y el Cronista; sin ellos la puerta no deja cerrarlas.
    (run_dir / "_ciego").mkdir(exist_ok=True)
    (run_dir / "_ciego" / "respuestas.md").write_text("# Respuestas a ciegas (ensayo)\n", encoding="utf-8")
    (run_dir / "examen.md").write_text("# Examen a ciegas (ensayo)\nEl informe se sostiene.\n",
                                       encoding="utf-8")
    if director.ejecutar(run_dir, "7") != 0:
        return 1, "ensayo: la fase 7 no cerró con su examen escrito"
    (run_dir / "retrospectiva.md").write_text("# Retrospectiva (ensayo)\nCoste en tokens: sin instrumentar.\n",
                                              encoding="utf-8")
    if director.ejecutar(run_dir, "8") != 0:
        return 1, "ensayo: la fase 8 no cerró con su retrospectiva"
    if json.loads((run_dir / "relato.json").read_text(encoding="utf-8")).get("provisional") is not False:
        return 1, "ensayo: la fase 8 no dejó el relato definitivo"

    est = Estado.cargar(run_dir)
    est.cerrar_run()

    # ¿encuentra el fallo sembrado?
    res = json.loads((run_dir / "resultados.json").read_text(encoding="utf-8"))
    hay_fallo = any(r["veredicto"] == "falla" for r in res["resultados"])
    if con_fallo and not hay_fallo:
        return 1, "ensayo: NO encontró el fallo sembrado (regresión del propio ensayo)"
    if not con_fallo and hay_fallo:
        return 1, "ensayo: encontró un fallo que no se sembró"
    if not con_fallo:
        # sin fallo, el ensayo debe 'fallar' porque no hay nada que detectar
        return 1, "ensayo --sin-fallo: correcto, no había fallo que encontrar (rojo esperado)"
    return 0, (f"ensayo: OK · 8 fases recorridas en seco · solape 4.2/5 · fusión de parciales · "
               f"informe legible · fallo sembrado detectado · run en {run_dir}")


def construir_parser(sub):
    p = sub.add_parser("ensayo", help="run en seco de las 8 fases, sin agentes ni red")
    p.add_argument("--sin-fallo", action="store_true", help="quita el fallo sembrado (debe dar rojo)")
    p.add_argument("--run-dir", help="dónde dejar el run de ensayo (por defecto, temporal)")
    p.set_defaults(func=main)
    return p


def main(args) -> int:
    codigo, mensaje = correr(con_fallo=not args.sin_fallo, base_dir=args.run_dir)
    print(mensaje)
    return codigo
