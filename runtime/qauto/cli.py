"""cli.py — dispatcher único `python -m qauto <subcomando>`.

MODULOS es el registro de submódulos con CLI. Un test comprueba que todo módulo
del paquete con `construir_parser` está aquí (RF-01, comprobación 2): así el
SKILL no puede documentar un comando inalcanzable.
"""
from __future__ import annotations

import argparse
import importlib

from . import configurar_salida

MODULOS = (
    "estado", "director", "artefacto", "validar", "doctor",
    "ensayo", "juicio", "medida", "dashboard", "seguridad", "contexto",
    "journal", "evaluar", "ui", "cola", "indice", "coste", "relato",
    "fusionar",
)


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="qauto", description="QAuto v9 — runtime")
    sub = parser.add_subparsers(dest="comando")
    for nombre in MODULOS:
        modulo = importlib.import_module(f".{nombre}", package="qauto")
        modulo.construir_parser(sub)
    return parser


def main(argv=None) -> int:
    configurar_salida()
    parser = construir_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "comando", None):
        parser.print_help()
        return 0
    return int(args.func(args) or 0)
