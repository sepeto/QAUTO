"""artefacto.py — escribe validando (regla 4). Se escribe bien o no se escribe.

`python -m qauto artefacto --nombre resultados --desde - --run-dir $RUN`
Lee JSON de stdin (o de un fichero), lo valida contra su esquema y solo entonces
lo escribe. Si no cumple, no llega a disco y sale con código 1.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import contratos

NOMBRES_VALIDOS = ("mapa", "journeys", "resultados", "auditoria",
                   "plan", "coste", "evaluacion", "relato")


def escribir(run_dir, nombre: str, texto: str) -> tuple[int, str]:
    try:
        inst = json.loads(texto)
    except json.JSONDecodeError as e:
        return 1, f"JSON ilegible: {e}"
    errores = contratos.validar_artefacto(nombre, inst)
    if errores:
        return 1, f"{nombre}.json inválido, NO se escribe: " + "; ".join(errores[:3])
    ruta = Path(run_dir) / f"{nombre}.json"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(inst, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0, f"{nombre}.json escrito y validado en {ruta}"


def construir_parser(sub):
    p = sub.add_parser("artefacto", help="escribe un artefacto validándolo al escribir")
    p.add_argument("--nombre", required=True, choices=NOMBRES_VALIDOS)
    p.add_argument("--run-dir", required=True)
    p.add_argument("--desde", default="-", help="'-' para stdin, o una ruta de fichero")
    p.set_defaults(func=main)
    return p


def main(args) -> int:
    if args.desde == "-":
        texto = sys.stdin.read()
    else:
        texto = Path(args.desde).read_text(encoding="utf-8")
    codigo, mensaje = escribir(args.run_dir, args.nombre, texto)
    print(mensaje)
    return codigo
