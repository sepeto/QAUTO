"""contexto.py — el bloque < 2 KB que reciben los agentes (RF-05).

Rutas y estados, nunca contenidos. `python -m qauto contexto --fase N --run-dir R`.
"""
from __future__ import annotations

import argparse
import json

from .estado import Estado


def construir_parser(sub):
    p = sub.add_parser("contexto", help="bloque de estado < 2 KB para un agente")
    p.add_argument("--run-dir", required=True)
    p.add_argument("--fase", required=True)
    p.set_defaults(func=main)
    return p


def main(args) -> int:
    est = Estado.cargar(args.run_dir)
    ctx = est.contexto(args.fase)
    texto = json.dumps(ctx, ensure_ascii=False, indent=2)
    if len(texto.encode("utf-8")) > 2048:
        ctx["_aviso"] = "contexto > 2 KB: recórtalo"
        texto = json.dumps(ctx, ensure_ascii=False, indent=2)
    print(texto)
    return 0
