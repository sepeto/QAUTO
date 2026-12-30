"""informe.py — un solo informe: `informe/index.html`, que se abre con doble clic.

Junta lo que dejó la auditoría y lo incrusta como datos en una página. Las
capturas y los vídeos se enlazan (`../capturas/…`), así que para compartirlo se
envía la carpeta del run entera. Aquí no se redacta ni se puntúa nada.

Todo lo que viene de la web auditada es texto ajeno: viaja como JSON escapado y
la página lo pinta siempre como texto, nunca como HTML.
"""
from __future__ import annotations

import base64
import json
import os
import re
from pathlib import Path

from .estado import FASES

WEB = Path(__file__).resolve().parent / "web"
TOPE_TEXTO = 400_000
TEXTO = {".json", ".jsonl", ".md", ".txt", ".py", ".js", ".ts", ".csv", ".yml", ".yaml", ".log", ".html"}
IMAGEN = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
VIDEO = {".webm", ".mp4"}
# Ficheros de sesión del navegador y claves: se dice que existen, no se enseñan.
RESERVADO = re.compile(r"(^|[/_.-])(state|storage[_-]?state|cookies?|sesion|session|secret\w*|"
                       r"credencial\w*|auth)[^/]*\.(json|txt)$|\.env", re.I)
IGNORAR = {"__pycache__", "informe", "_mini", "node_modules", ".pytest_cache"}

NOMBRES = {"1": "Preparativos", "2": "Mapa", "3": "Recorridos", "4.1": "Pruebas", "4.2": "Medidas",
           "5": "Debate", "6": "Notas e informe", "7": "Examen a ciegas", "8": "Cierre"}
QUE_ES = {
    "1": "Se comprueba que hay todo lo necesario, se fija el nivel y se deja preparado el entorno.",
    "2": "Un agente recorre la web y hace una captura de cada pantalla. Sale el mapa de lo que existe.",
    "3": "Se eligen los recorridos que importan y se escribe, antes de probar, qué significa que funcionen.",
    "4.1": "Cada recorrido se convierte en una prueba de verdad: pasos, capturas y lo esperado frente a lo ocurrido.",
    "4.2": "Se mide lo que no se ve a simple vista: carga, accesibilidad, seguridad básica y buscadores.",
    "5": "Otro agente intenta tumbar cada hallazgo. Lo que no aguanta se corrige o se retira.",
    "6": "Los jueces puntúan las pruebas y la web en conjunto, y se redacta el informe.",
    "7": "Un agente que no ha visto el informe usa la web y contesta un examen. Se compara con lo publicado.",
    "8": "Se anota qué falló durante la auditoría y qué conviene recordar para la próxima.",
}
JUECES = [
    {"id": "juez", "nombre": "Juez de las pruebas", "mira": "Las capturas, los vídeos y el código de cada prueba.",
     "no_mira": "La opinión de quien escribió la prueba.",
     "encargo": "Decide cuánto te puedes creer cada resultado, también los que pasan. Tiene que citar "
                "la frase exacta de su escala, así que no puede puntuar a ojo."},
    {"id": "evaluador", "nombre": "Evaluador de la web", "mira": "La web entera: pantallas, resultados y hallazgos.",
     "no_mira": "Cada prueba por separado.",
     "encargo": "Da la opinión de conjunto: si se usa bien, si da confianza, si se entiende y si sirve para lo que existe."},
    {"id": "abogado", "nombre": "Abogado del diablo", "mira": "Cada hallazgo grave, desde cuatro enfoques.",
     "no_mira": "Las notas de los otros jueces.",
     "encargo": "Intenta demostrar que el hallazgo es falso, exagerado o que está mal contado."},
    {"id": "ciego", "nombre": "Examinador a ciegas", "mira": "Solo la web.",
     "no_mira": "El informe, los resultados y las soluciones.",
     "encargo": "Contesta preguntas concretas usando la web. Si no coincide con el informe, algo está mal en uno de los dos."},
]


def _leer(run: Path, nombre: str):
    p = run / nombre
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
    except (ValueError, OSError):
        return None


def _grupo(rel: str) -> str:
    """En qué cajón del explorador va cada fichero."""
    raiz, nombre = rel.split("/")[0], rel.split("/")[-1]
    if nombre == "consumo.json":
        return "gasto"
    if raiz == "capturas" or nombre in ("mapa.json", "journeys.json", "mapeo.json"):
        return "encontrado"
    if raiz in ("tests", "videos", "_parcial", "_brief") or nombre == "resultados.json":
        return "probado"
    if "_bruto" in rel:
        return "medido"
    if raiz == "_ciego" or nombre in ("calibracion.json", "juicios.json", "evaluacion.json", "auditoria.json", "examen.md"):
        return "juzgado"
    if nombre in ("estado.json", "journal.jsonl", "motor.json", "plan.md") or raiz == "_motor":
        return "diario"
    return "contado" if nombre in ("relato.json", "retrospectiva.md") else "resto"


def archivos(run: Path) -> list[dict]:
    secreto = os.environ.get("QAUTO_SECRETO") or ""
    out = []
    for p in sorted(run.rglob("*")):
        rel = p.relative_to(run).as_posix()
        if not p.is_file() or IGNORAR & set(rel.split("/")):
            continue
        ext, tam = p.suffix.lower(), p.stat().st_size
        a = {"ruta": rel, "grupo": _grupo(rel), "tam": tam,
             "tipo": "imagen" if ext in IMAGEN else "video" if ext in VIDEO else "texto" if ext in TEXTO else "otro"}
        if RESERVADO.search(rel):
            a |= {"tipo": "otro", "aviso": "Contiene la sesión del navegador o una clave. No se muestra ni se enlaza.",
                  "reservado": True}
        elif a["tipo"] == "texto" and tam > TOPE_TEXTO:
            a["aviso"] = "Es demasiado grande para incluirlo aquí. Ábrelo en su carpeta."
        elif a["tipo"] == "texto":
            t = p.read_text(encoding="utf-8", errors="replace")
            a["texto"] = t.replace(secreto, "••••••") if secreto else t
        out.append(a)
    return out


def _n(n: int, uno: str, varios: str) -> str:
    return f"{n} {uno if n == 1 else varios}"


def resumen_fases(run: Path) -> list[dict]:
    """Por fase: qué es, qué se hizo aquí (contado de los artefactos) y cuándo."""
    est = (_leer(run, "estado.json") or {}).get("fases", {})
    rel = (_leer(run, "relato.json") or {}).get("fases") or {}
    mapa = (_leer(run, "mapa.json") or {}).get("estados", [])
    jo = (_leer(run, "journeys.json") or {}).get("journeys", [])
    res = (_leer(run, "resultados.json") or {}).get("resultados", [])
    aud = _leer(run, "auditoria.json") or {}
    hall = aud.get("hallazgos", [])
    v = lambda k: sum(1 for r in res if r.get("veredicto") == k)  # noqa: E731
    atacados = [h for h in hall if (h.get("refutacion") or {}).get("refutadores")]
    retirados = [h for h in hall if (h.get("refutacion") or {}).get("estado") == "retirado"]
    medidos = [e["eje"] for e in aud.get("ejes", []) if e.get("estado") == "medido"]
    contado = {
        "2": mapa and f"{_n(len(mapa), 'pantalla encontrada', 'pantallas encontradas')}.",
        "3": jo and f"{_n(len(jo), 'recorrido elegido', 'recorridos elegidos')}, {sum(1 for j in jo if j.get('hero'))} de importancia crítica.",
        "4.1": res and f"{_n(len(res), 'prueba', 'pruebas')}: {v('pasa')} pasan, {v('falla')} fallan"
                       + (f" y {v('no_evaluado')} sin evaluar." if v("no_evaluado") else "."),
        "4.2": medidos and f"Se midió: {', '.join(medidos)}.",
        "5": atacados and f"{_n(len(atacados), 'hallazgo puesto a prueba', 'hallazgos puestos a prueba')}, {_n(len(retirados), 'retirado', 'retirados')}.",
        "6": any(r.get("juicio") for r in res) and f"{_n(sum(1 for r in res if r.get('juicio')), 'prueba puntuada', 'pruebas puntuadas')} y nota de la web en cuatro áreas.",
        "7": (run / "examen.md").exists() and "Examen contestado y cotejado con el informe.",
        "8": (run / "retrospectiva.md").exists() and "Retrospectiva escrita.",
    }
    return [{"id": f, "nombre": NOMBRES[f], "que": QUE_ES[f], "hecho": rel.get(f) or None,
             "contado": contado.get(f) or None, "estado": est.get(f, {}).get("estado", "pendiente"),
             "motivo": est.get(f, {}).get("motivo"), "ini": est.get(f, {}).get("abierta_en"),
             "fin": est.get(f, {}).get("cerrada_en"), "artefactos": est.get(f, {}).get("artefactos", [])}
            for f in FASES]


def datos(run_dir, provisional: bool | None = None) -> dict:
    from . import indice, relato as mod_relato
    run = Path(run_dir)
    est = _leer(run, "estado.json") or {}
    r = _leer(run, "relato.json") or mod_relato.relato_vacio(run)
    if provisional is not None:
        r = {**r, "provisional": provisional}
    previa = indice.anterior_de(run)
    return {"run": run.name, "web": run.resolve().parent.name, "objetivo": est.get("objetivo"),
            "profundidad": est.get("profundidad"), "preset": est.get("preset"), "relato": r,
            "estilo": ((_leer(run, "motor.json") or {}).get("pedido") or {}).get("estilo"),
            "fases": resumen_fases(run), "jueces": JUECES, "archivos": archivos(run),
            "comparacion": indice.comparar(previa, run) if previa else None}


# familia, fichero, pesos que cubre. Todas con licencia OFL, recortadas a español. Las dos «QAuto»
# son Bowlby One y Marcellus: su licencia pide otro nombre al modificarlas.
FUENTES = (("Geist", "geist.woff2", "100 900"), ("Manrope", "manrope.woff2", "800"), ("Michroma", "michroma.woff2", "400"),
           ("Bodoni Moda", "bodoni.woff2", "700"), ("Archivo", "archivo.woff2", "800"), ("Martian Mono", "martian.woff2", "600"),
           ("Tilt Neon", "tiltneon.woff2", "400"), ("Chakra Petch", "chakra.woff2", "600"), ("Fredoka", "fredoka.woff2", "600"),
           ("QAuto Brutal", "bowlby.woff2", "400"), ("QAuto Esmeralda", "marcellus.woff2", "400"))


def fuentes_css() -> str:
    def b64(n):
        return base64.b64encode((WEB / "fuentes" / n).read_bytes()).decode("ascii")
    return "".join(f"@font-face{{font-family:'{fam}';src:url(data:font/woff2;base64,{b64(f)}) format('woff2');"
                   f"font-weight:{peso};font-display:swap}}"
                   for fam, f, peso in FUENTES)


def pagina(titulo: str, guion: str, datos_pagina=None) -> str:
    """El armazón común de la biblioteca y del informe. Sin nada externo."""
    lee = lambda n: (WEB / n).read_text(encoding="utf-8")  # noqa: E731
    t = re.sub(r"[<>&]", "", titulo)
    # «<» escapado: un </script> dentro de un dato no puede cerrar la etiqueta.
    d = json.dumps(datos_pagina, ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    return ('<!doctype html><html lang="es" data-e="aurora"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>{t}</title><style>{fuentes_css()}{lee('qauto.css')}</style></head><body>"
            '<div class="aurora" aria-hidden="true"><i></i><i></i><i></i></div><div id="app"></div>'
            "<noscript>Este informe necesita JavaScript para mostrarse.</noscript>"
            f'<script type="application/json" id="datos">{d}</script>'
            f"<script>{lee('logos.js')}\n{lee('comun.js')}\n{lee(guion)}</script></body></html>")


def escribir(run_dir, provisional: bool | None = None) -> Path:
    from . import relato as mod_relato
    d = datos(run_dir, provisional)
    dest = Path(run_dir) / "informe" / "index.html"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(pagina(mod_relato.titulo_de(d["relato"]), "informe.js", d), encoding="utf-8")
    return dest
