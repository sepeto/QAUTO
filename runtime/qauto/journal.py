"""journal.py — el diario compartido del run (RF-102, anti-amnesia).

Cada especialista, al terminar, registra un paso; al empezar, lee la cola. Es la
memoria narrativa que evita que un agente olvide lo que hizo el anterior.

  python -m qauto journal --run-dir R --append -   # (JSON por stdin)
  python -m qauto journal --run-dir R --tail 10
"""
from __future__ import annotations

import argparse
import json
import sys

from .estado import Estado


def construir_parser(sub):
    p = sub.add_parser("journal", help="diario compartido del run")
    p.add_argument("--run-dir", required=True)
    p.add_argument("--append", metavar="ORIGEN", help="'-' para leer un paso JSON de stdin")
    p.add_argument("--tail", type=int, metavar="N", help="muestra los últimos N pasos")
    p.set_defaults(func=main)
    return p


def main(args) -> int:
    est = Estado.cargar(args.run_dir)
    if args.append:
        texto = sys.stdin.read() if args.append == "-" else args.append
        try:
            entrada = json.loads(texto)
        except json.JSONDecodeError as e:
            print(f"journal: JSON inválido: {e}")
            return 1
        est.registrar_paso(entrada)
        print("journal: paso registrado")
        return 0
    n = args.tail if args.tail is not None else 10
    for d in est.diario(n):
        print(json.dumps(d, ensure_ascii=False))
    return 0
