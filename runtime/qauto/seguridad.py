"""seguridad.py — barrido de secretos (RF-09). Entra antes que el login.

Comprueba que una credencial no aparece en NINGÚN artefacto del run (ni logs, ni
capturas de texto, ni config). `python -m qauto secretos --run-dir R --valor X`.
Por defecto toma el valor de la variable de entorno QAUTO_SECRETO para no pasarlo
en claro por línea de comandos.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path

EXTS_TEXTO = {".json", ".md", ".txt", ".html", ".log", ".jsonl", ".csv", ".yaml", ".yml",
              ".py", ".js", ".ts", ".har", ".xml", ".feature"}


def barrido(run_dir, secreto: str) -> list[str]:
    """Devuelve la lista de ficheros donde aparece el secreto (debería ser vacía)."""
    if not secreto:
        return []
    encontrados = []
    for ruta in Path(run_dir).rglob("*"):
        if ruta.is_file() and ruta.suffix.lower() in EXTS_TEXTO:
            try:
                if secreto in ruta.read_text(encoding="utf-8", errors="ignore"):
                    encontrados.append(str(ruta))
            except OSError:
                pass
    return encontrados


def construir_parser(sub):
    p = sub.add_parser("secretos", help="barrido de una credencial sobre el run")
    p.add_argument("--run-dir", required=True)
    p.add_argument("--valor", help="por defecto, variable de entorno QAUTO_SECRETO")
    p.set_defaults(func=main)
    return p


def main(args) -> int:
    secreto = args.valor or os.environ.get("QAUTO_SECRETO", "")
    if not secreto:
        print("secretos: no se dio ningún valor (ni QAUTO_SECRETO); nada que comprobar")
        return 0
    hits = barrido(args.run_dir, secreto)
    if hits:
        print("FUGA DETECTADA — el secreto aparece en:")
        for h in hits:
            print(f"  - {h}")
        return 1
    print("secretos: OK, la credencial no aparece en ningún artefacto del run")
    return 0
