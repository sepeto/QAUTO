"""validar.py — valida todos los artefactos de un run y las reglas de credibilidad.

`python -m qauto validar --todo --run-dir $RUN`. Además de los esquemas, aplica
las reglas de la casa: un hallazgo critica/alta en `sin_refutar` no pasa, y un
`retirado` sin motivo tampoco (RF-19, RF-20).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import contratos

ARTEFACTOS = ("estado", "mapa", "journeys", "resultados", "auditoria",
              "evaluacion", "relato")


def _reglas_credibilidad(auditoria: dict) -> list[str]:
    fallos = []
    for h in auditoria.get("hallazgos", []):
        sev = h.get("severidad")
        ref = h.get("refutacion", {})
        estado = ref.get("estado")
        if sev in ("critica", "alta") and estado == "sin_refutar":
            fallos.append(f"hallazgo '{h.get('id')}' {sev} sin refutar: no publicable")
        if estado == "retirado" and not ref.get("motivo_de_retirada"):
            fallos.append(f"hallazgo '{h.get('id')}' retirado sin motivo")
    return fallos


AUTOR_DE_TESTS = "qauto-probador"


def _reglas_procedencia(resultados: dict) -> list[str]:
    """RF-104: el juicio debe traer procedencia y no ser el autor del test."""
    fallos = []
    for r in resultados.get("resultados", []):
        j = r.get("juicio")
        if not j:
            continue
        proc = j.get("procedencia")
        if not proc:
            fallos.append(f"test '{r.get('test')}': juicio sin sello de procedencia")
        elif proc == AUTOR_DE_TESTS:
            fallos.append(f"test '{r.get('test')}': el juez no puede ser el autor ({proc})")
    return fallos


def validar_run(run_dir) -> tuple[int, list[str]]:
    run_dir = Path(run_dir)
    problemas: list[str] = []
    for nombre in ARTEFACTOS:
        ruta = run_dir / f"{nombre}.json"
        if not ruta.exists():
            continue
        inst = json.loads(ruta.read_text(encoding="utf-8"))
        errores = contratos.validar_artefacto(nombre, inst)
        problemas += [f"{nombre}.json: {e}" for e in errores]
        if nombre == "auditoria":
            problemas += _reglas_credibilidad(inst)
        if nombre == "resultados":
            from .prueba import problemas_de_evidencia
            jo = run_dir / "journeys.json"
            jo = json.loads(jo.read_text(encoding="utf-8")).get("journeys", []) if jo.exists() else []
            problemas += _reglas_procedencia(inst) + problemas_de_evidencia(run_dir, inst.get("resultados", []), jo)
    # relato.json (informe legible) valida si existe
    rl = run_dir / "relato.json"
    if rl.exists():
        problemas += [f"relato.json: {e}" for e in
                      contratos.validar_artefacto("relato", json.loads(rl.read_text(encoding="utf-8")))]
    # evaluacion.json valida si existe
    ev = run_dir / "evaluacion.json"
    if ev.exists():
        problemas += [f"evaluacion.json: {e}" for e in
                      contratos.validar_artefacto("evaluacion", json.loads(ev.read_text(encoding="utf-8")))]
    return (1 if problemas else 0), problemas


def construir_parser(sub):
    p = sub.add_parser("validar", help="valida los artefactos y las reglas de credibilidad")
    p.add_argument("--run-dir", required=True)
    p.add_argument("--todo", action="store_true")
    p.set_defaults(func=main)
    return p


def main(args) -> int:
    codigo, problemas = validar_run(args.run_dir)
    if problemas:
        print("VALIDACIÓN FALLIDA:")
        for p in problemas:
            print(f"  - {p}")
    else:
        print("validar: OK, todos los artefactos presentes cumplen su contrato")
    return codigo
