"""evaluar.py — agrega la evaluación holística del agente (RF-114).

El agente `qauto-evaluador` produce su opinión y 4 scores; este módulo la valida
contra el contrato y la persiste. No opina: solo valida y guarda (regla 3).

  python -m qauto evaluar --run-dir R --desde -   # JSON del evaluador por stdin
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import contratos


def escribir(run_dir, texto: str) -> tuple[int, str]:
    try:
        inst = json.loads(texto)
    except json.JSONDecodeError as e:
        return 1, f"JSON ilegible: {e}"
    inst.setdefault("esquema", 4)
    s = inst.get("scores", {})
    if s:
        inst.setdefault("nota_global", round(sum(v for v in s.values()) / len(s), 1))
    errores = contratos.validar_artefacto("evaluacion", inst)
    if errores:
        return 1, "evaluacion inválida, NO se escribe: " + "; ".join(errores[:3])
    (Path(run_dir) / "evaluacion.json").write_text(
        json.dumps(inst, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0, f"evaluacion.json escrita · nota global {inst.get('nota_global')}"


def construir_parser(sub):
    p = sub.add_parser("evaluar", help="agrega la evaluación holística (validada)")
    p.add_argument("--run-dir", required=True)
    p.add_argument("--desde", default="-", help="'-' para stdin, o una ruta")
    p.set_defaults(func=main)
    return p


def main(args) -> int:
    texto = sys.stdin.read() if args.desde == "-" else Path(args.desde).read_text(encoding="utf-8")
    codigo, mensaje = escribir(args.run_dir, texto)
    print(mensaje)
    return codigo
