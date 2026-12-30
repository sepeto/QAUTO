"""indice.py — el agregado de los análisis que hay en disco.

Recorre `qauto-pruebas/<slug>/<fecha>/` y escribe `indice.json` con lo que
encuentra: webs, sus análisis, fecha, profundidad, nota, hallazgos por severidad
y cuántos quedaron sin refutar.

Regla 6 de la casa: **solo agrega lo que ya está escrito**. Si un run no tiene
`evaluacion.json`, su nota va `null`, no cero. Si un artefacto está corrupto, ese
run se marca `incompleto` en vez de inventarle cifras.

  python -m qauto indice --base-dir qauto-pruebas
  python -m qauto indice --base-dir qauto-pruebas --json
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

from . import contratos
from .estado import FASES

SEVERIDADES = ("critica", "alta", "media", "baja")


def _leer(run_dir: Path, nombre: str):
    """Lee un artefacto del run. None si no existe o no es JSON válido."""
    p = run_dir / nombre
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def _estado_del_run(est: dict | None) -> str:
    """cerrado | en_curso | incompleto | sin_estado — leído, no deducido."""
    if not est:
        return "sin_estado"
    fases = est.get("fases") or {}
    if not fases:
        return "sin_estado"
    valores = [fases.get(f, {}).get("estado", "pendiente") for f in FASES]
    if all(v == "completada" for v in valores):
        return "cerrado"
    if any(v in ("en_curso",) for v in valores):
        return "en_curso"
    if any(v in ("fallida",) for v in valores):
        return "incompleto"
    if any(v in ("completada", "omitida") for v in valores):
        return "en_curso"
    return "incompleto"


def _fecha_del_run(nombre: str) -> str | None:
    """La fecha va en el nombre de la carpeta: 2026-08-12_175244_estandar_web."""
    trozo = nombre.split("_", 1)[0]
    try:
        datetime.strptime(trozo, "%Y-%m-%d")
        return trozo
    except ValueError:
        return None


def resumir_run(run_dir: Path) -> dict:
    """Lo que se sabe de UN análisis, sin abrir el informe de 45 MB."""
    est = _leer(run_dir, "estado.json")
    ev = _leer(run_dir, "evaluacion.json")
    aud = _leer(run_dir, "auditoria.json")

    hallazgos = {s: 0 for s in SEVERIDADES}
    sin_refutar = None
    degradaciones = None
    if aud:
        lista = aud.get("hallazgos") or []
        for h in lista:
            sev = h.get("severidad")
            if sev in hallazgos and (h.get("refutacion") or {}).get("estado") != "retirado":
                hallazgos[sev] += 1
        sin_refutar = sum(
            1 for h in lista
            if (h.get("refutacion") or {}).get("estado") == "sin_refutar"
        )
        degradaciones = len(aud.get("degradaciones") or [])

    artefactos = sorted(
        p.name for p in run_dir.glob("*.json*") if p.is_file()
    ) + sorted(p.name for p in run_dir.glob("*.md") if p.is_file())

    # Quién condujo el run y cuánto consumió. Dos análisis de la misma web
    # pueden no ser comparables si los condujo alguien distinto: sin este dato
    # a la vista, la comparación entre runs engaña.
    conducido = (est or {}).get("conducido_por") or {}
    motor = _leer(run_dir, "motor.json") or {}
    relato = _leer(run_dir, "relato.json") or {}
    pruebas = None
    res = (_leer(run_dir, "resultados.json") or {}).get("resultados")
    if res is not None:
        pruebas = {v: sum(1 for r in res if r.get("veredicto") == v)
                   for v in ("pasa", "falla", "no_evaluado")}

    return {
        "run": run_dir.name,
        "fecha": _fecha_del_run(run_dir.name),
        "profundidad": (est or {}).get("profundidad"),
        "conducido_por": conducido.get("modelo"),
        "pruebas": pruebas,
        "scores": (ev or {}).get("scores"),
        "titulo": relato.get("titulo"),
        "frase": (relato.get("veredicto") or {}).get("frase"),
        "coste_usd": motor.get("coste_usd"),
        "estado": _estado_del_run(est),
        # nota_global puede no estar: null, nunca 0.0 (regla 6)
        "nota": (ev or {}).get("nota_global"),
        "hallazgos": hallazgos,
        "sin_refutar": sin_refutar,
        "degradaciones": degradaciones,
        "artefactos": artefactos,
        "informe": (run_dir / "informe" / "index.html").exists(),
    }


def construir(base_dir) -> dict:
    """Recorre la carpeta de pruebas y devuelve el índice completo."""
    base_dir = Path(base_dir)
    webs = []
    if base_dir.exists():
        for carpeta in sorted(base_dir.iterdir()):
            if not carpeta.is_dir() or carpeta.name.startswith("_"):
                continue
            runs = [d for d in carpeta.iterdir()
                    if d.is_dir() and (d / "estado.json").exists()]
            if not runs:
                continue
            analisis = sorted(
                (resumir_run(d) for d in runs),
                key=lambda a: a["run"], reverse=True,
            )
            objetivo = None
            for d in sorted(runs, key=lambda p: p.name, reverse=True):
                est = _leer(d, "estado.json")
                if est and est.get("objetivo"):
                    objetivo = est["objetivo"]
                    break
            webs.append({"slug": carpeta.name, "objetivo": objetivo,
                         "analisis": analisis})
    return {
        "esquema": 1,
        "generado": datetime.now().isoformat(timespec="seconds"),
        "webs": webs,
    }


def escribir(base_dir) -> Path:
    """Construye, valida contra el contrato y escribe indice.json (regla 4)."""
    base_dir = Path(base_dir)
    datos = construir(base_dir)
    errores = contratos.validar_artefacto("indice", datos)
    if errores:
        raise ValueError("indice.json no cumple su contrato:\n  " + "\n  ".join(errores))
    base_dir.mkdir(parents=True, exist_ok=True)
    ruta = base_dir / "indice.json"
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    return ruta


def cargar(base_dir) -> dict:
    """El índice de disco; si no está o está viejo, se reconstruye al vuelo."""
    base_dir = Path(base_dir)
    ruta = base_dir / "indice.json"
    if not ruta.exists():
        return construir(base_dir)
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return construir(base_dir)


def anterior_de(run_dir) -> Path | None:
    """La última auditoría CERRADA de la misma web, anterior a esta."""
    run_dir = Path(run_dir)
    previas = [d for d in run_dir.parent.glob("*/") if d.name < run_dir.name
               and _estado_del_run(_leer(d, "estado.json")) == "cerrado"]
    return max(previas, key=lambda d: d.name, default=None)


def comparar(antes, despues) -> dict:
    """Qué cambió entre dos auditorías de la misma web. Solo dice lo que consta.

    Las pruebas se emparejan por su id. Un hallazgo es «arreglado» solo si la
    prueba que lo demostraba se repitió y ahora pasa; si no, «sin comprobar».
    """
    antes, despues = Path(antes), Path(despues)
    def pruebas(d):
        return {r["test"]: r for r in (_leer(d, "resultados.json") or {}).get("resultados", [])}
    def hallazgos(d):
        return [h for h in (_leer(d, "auditoria.json") or {}).get("hallazgos", [])
                if (h.get("refutacion") or {}).get("estado") != "retirado"]
    a, b = pruebas(antes), pruebas(despues)
    p = {k: [] for k in ("arregladas", "rotas", "siguen_fallando", "siguen_bien",
                         "nuevas", "no_repetidas", "sin_veredicto")}
    for t, r in b.items():
        f = {"test": t, "titulo": r.get("titulo") or t, "ahora": r["veredicto"],
             "antes": a[t]["veredicto"] if t in a else None}
        par = (f["antes"], f["ahora"])
        p["nuevas" if t not in a else "arregladas" if par == ("falla", "pasa")
          else "rotas" if par == ("pasa", "falla") else "siguen_fallando" if par == ("falla", "falla")
          else "siguen_bien" if par == ("pasa", "pasa") else "sin_veredicto"].append(f)
    p["no_repetidas"] = [{"test": t, "titulo": r.get("titulo") or t, "antes": r["veredicto"], "ahora": None}
                         for t, r in a.items() if t not in b]
    ha, hb = hallazgos(antes), hallazgos(despues)
    vistos = {h.get("anterior") for h in hb if h.get("anterior")}
    ficha = lambda h: {"id": h["id"], "titulo": h["titulo"], "severidad": h["severidad"]}  # noqa: E731
    h = {"nuevos": [], "siguen": [], "arreglados": [], "sin_comprobar": []}
    previos = {x["id"] for x in ha}
    for x in hb:
        h["siguen" if x.get("anterior") in previos else "nuevos"].append(ficha(x))
    for x in ha:
        if x["id"] not in vistos:
            ok = x.get("test") in b and b[x["test"]]["veredicto"] == "pasa"
            h["arreglados" if ok else "sin_comprobar"].append(ficha(x))
    ea, eb = (_leer(d, "evaluacion.json") or {} for d in (antes, despues))
    notas = {k: {"antes": (ea.get("scores") or {}).get(k), "ahora": v}
             for k, v in (eb.get("scores") or {}).items()}
    niveles = [(_leer(d, "estado.json") or {}).get("profundidad") for d in (antes, despues)]
    return {"antes": antes.name, "despues": despues.name, "pruebas": p, "hallazgos": h, "notas": notas,
            "nota": {"antes": ea.get("nota_global"), "ahora": eb.get("nota_global")},
            "niveles": niveles}


def para_repetir(run_dir) -> dict:
    """Lo que la nueva auditoría hereda de la anterior: mismas pruebas, mismos ids."""
    previa = anterior_de(run_dir)
    if not previa:
        return {"anterior": None}
    return {"anterior": str(previa),
            "nota": "Repite estas pruebas con el MISMO id y añade las que falten. Si un hallazgo sigue, "
                    "pon su id en el campo `anterior` del nuevo.",
            "journeys": (_leer(previa, "journeys.json") or {}).get("journeys", []),
            "scripts": sorted(p.relative_to(previa).as_posix() for p in (previa / "tests").glob("*.py")),
            "hallazgos": [{k: x.get(k) for k in ("id", "titulo", "test", "severidad")}
                          for x in (_leer(previa, "auditoria.json") or {}).get("hallazgos", [])]}


def construir_parser(sub):
    p = sub.add_parser("indice", help="agrega los análisis de disco en indice.json")
    p.add_argument("--base-dir", default="qauto-pruebas")
    p.add_argument("--json", action="store_true", help="imprime el índice en vez de escribirlo")
    p.set_defaults(func=main)
    c = sub.add_parser("comparar", help="qué cambió frente a otra auditoría de la misma web")
    c.add_argument("--run-dir", required=True)
    c.add_argument("--con", help="run anterior; por defecto, el último cerrado de esa web")
    c.set_defaults(func=main_comparar)
    a = sub.add_parser("anterior", help="pruebas y hallazgos de la auditoría anterior, para repetirlos")
    a.add_argument("--run-dir", required=True)
    a.set_defaults(func=main_anterior)
    return p


def main_comparar(args) -> int:
    con = args.con or anterior_de(args.run_dir)
    if not con:
        print("comparar: no hay una auditoría anterior cerrada de esta web")
        return 1
    print(json.dumps(comparar(con, args.run_dir), ensure_ascii=False, indent=2))
    return 0


def main_anterior(args) -> int:
    print(json.dumps(para_repetir(args.run_dir), ensure_ascii=False, indent=2))
    return 0


def main(args) -> int:
    if args.json:
        print(json.dumps(construir(args.base_dir), ensure_ascii=False, indent=2))
        return 0
    ruta = escribir(args.base_dir)
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    n_runs = sum(len(w["analisis"]) for w in datos["webs"])
    print(f"indice: {len(datos['webs'])} web(s), {n_runs} análisis → {ruta}")
    return 0
