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
            if sev in hallazgos:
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
    coste_run = _leer(run_dir, "coste.json") or {}

    return {
        "run": run_dir.name,
        "fecha": _fecha_del_run(run_dir.name),
        "profundidad": (est or {}).get("profundidad"),
        "conducido_por": conducido.get("modelo"),
        "tokens": (coste_run.get("tokens") or {}).get("total_medido"),
        "estado": _estado_del_run(est),
        # nota_global puede no estar: null, nunca 0.0 (regla 6)
        "nota": (ev or {}).get("nota_global"),
        "hallazgos": hallazgos,
        "sin_refutar": sin_refutar,
        "degradaciones": degradaciones,
        "artefactos": artefactos,
        "informe": (run_dir / "index.html").exists(),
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


def construir_parser(sub):
    p = sub.add_parser("indice", help="agrega los análisis de disco en indice.json")
    p.add_argument("--base-dir", default="qauto-pruebas")
    p.add_argument("--json", action="store_true", help="imprime el índice en vez de escribirlo")
    p.set_defaults(func=main)
    return p


def main(args) -> int:
    if args.json:
        print(json.dumps(construir(args.base_dir), ensure_ascii=False, indent=2))
        return 0
    ruta = escribir(args.base_dir)
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    n_runs = sum(len(w["analisis"]) for w in datos["webs"])
    print(f"indice: {len(datos['webs'])} web(s), {n_runs} análisis → {ruta}")
    return 0
