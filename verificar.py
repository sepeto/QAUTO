#!/usr/bin/env python3
"""verificar.py — el sistema no puede mentir sobre sí mismo (RF-01).

Seis comprobaciones en un comando (necesita pytest):
  1 · los tests del runtime pasan
  2 · todo comando documentado en .claude y README existe en el CLI
  3 · todo enlace relativo de las fichas resuelve
  4 · el informe de un run de referencia se regenera idéntico
  5 · todo `python -m qauto <sub>` en .claude/ existe en el parser
  6 · el motor no lleva escrita ninguna web auditada
Sale con código 1 si algo falla.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
RUNTIME = RAIZ / "runtime"
sys.path.insert(0, str(RUNTIME))

# En consola Windows, stdout suele venir en cp1252: los guiones tipográficos
# y flechas (·, ↔) de estos mensajes rompían con UnicodeEncodeError (v5,
# fase 7). La propia salida de este script no debería ser la razón de que
# "el sistema no puede mentir sobre sí mismo" mienta por un problema de
# terminal — forzar UTF-8 aquí es más seguro que quitar los caracteres.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8")
        except (ValueError, OSError):
            pass


def _ok(msg):
    print(f"  [ok] {msg}")


def _fail(msg, fallos):
    print(f"  [--] {msg}")
    fallos.append(msg)


def comprobacion_1_tests(fallos):
    print("1 · tests del runtime")
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "tests"], cwd=RUNTIME,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode == 0:
        _ok("la suite pasa: " + r.stdout.strip().splitlines()[-1])
    else:
        _fail("la suite falla:\n" + (r.stdout + r.stderr)[-1500:], fallos)


def comprobacion_2_comandos(fallos):
    print("2 · comandos documentados ↔ CLI")
    from qauto.cli import construir_parser
    subcomandos = {c for a in construir_parser()._subparsers._group_actions for c in (a.choices or ())}  # noqa: SLF001
    docs = list((RAIZ / ".claude").rglob("*.md")) + sorted(RAIZ.glob("*.md"))
    documentados = set()
    for d in docs:
        if d.exists():
            documentados |= set(re.findall(r"python -m qauto ([a-z][\w.\-]*)", d.read_text(encoding="utf-8")))
    faltan = {c for c in documentados if c not in subcomandos}
    if faltan:
        _fail(f"comandos documentados que no existen en el CLI: {sorted(faltan)}", fallos)
    else:
        _ok(f"{len(documentados)} comando(s) documentado(s), todos existen")


def comprobacion_3_enlaces(fallos):
    print("3 · enlaces de las fichas")
    rotos = []
    for md in [*RAIZ.glob("*.md"), *(RAIZ / ".claude").rglob("*.md")]:
        for destino in re.findall(r"\]\(([^)#]+\.md)\)", md.read_text(encoding="utf-8")):
            if destino.startswith("http"):
                continue
            if not (md.parent / destino).resolve().exists():
                rotos.append(f"{md.name} → {destino}")
    if rotos:
        _fail(f"enlaces rotos: {rotos}", fallos)
    else:
        _ok("todos los enlaces relativos resuelven")


def comprobacion_4_reproducible(fallos):
    print("4 · informe reproducible")
    from qauto import ensayo, informe
    with tempfile.TemporaryDirectory() as tmp:
        cod, _ = ensayo.correr(con_fallo=True, base_dir=tmp)
        run_dir = Path(tmp) / "ensayo-run"
        if cod != 0:
            _fail("el run de referencia (ensayo) no cerró en verde", fallos)
            return
        h1 = informe.escribir(run_dir).read_text(encoding="utf-8")
        h2 = informe.escribir(run_dir).read_text(encoding="utf-8")
        if h1 == h2 and "<title>" in h1:
            _ok("el informe se regenera idéntico desde sus artefactos")
        else:
            _fail("el informe no es reproducible", fallos)


def comprobacion_5_claude(fallos):
    print("5 · comandos de .claude ↔ parser")
    from qauto.cli import construir_parser
    parser = construir_parser()
    validos = set()
    for accion in parser._subparsers._group_actions:  # noqa: SLF001
        if hasattr(accion, "choices"):
            validos |= set(accion.choices.keys())
    invocados = set()
    for md in (RAIZ / ".claude").rglob("*.md"):
        invocados |= set(re.findall(r"python -m qauto ([a-z][\w.\-]*)", md.read_text(encoding="utf-8")))
    faltan = {c for c in invocados if c not in validos and c not in {"cerrar-run"}}
    if faltan:
        _fail(f".claude invoca comandos inexistentes: {sorted(faltan)}", fallos)
    else:
        _ok("todo comando invocado desde .claude existe en el parser")


def comprobacion_6_agnostico(fallos):
    print("6 · el runtime no conoce ninguna web concreta (agnóstico)")
    # Nombres de webs auditadas que NUNCA deben aparecer en el motor (sí en los artefactos).
    # Se comparan con los runs que tengas en qauto-pruebas/ (los slugs son sus carpetas).
    pruebas = RAIZ / "qauto-pruebas"
    prohibidos = [d.name.lower() for d in pruebas.iterdir()
                  if d.is_dir() and "." in d.name] if pruebas.is_dir() else []
    ficheros = list((RUNTIME / "qauto").rglob("*.py"))
    sucios = []
    for f in ficheros:
        texto = f.read_text(encoding="utf-8").lower()
        for p in prohibidos:
            if p in texto:
                sucios.append(f"{f.relative_to(RAIZ)} contiene '{p}'")
    if sucios:
        _fail(f"el runtime codifica una web concreta: {sucios}", fallos)
    else:
        _ok(f"ningún nombre de web auditada en {len(ficheros)} fichero(s) del runtime")


def main() -> int:
    fallos: list[str] = []
    for comp in (comprobacion_1_tests, comprobacion_2_comandos, comprobacion_3_enlaces,
                 comprobacion_4_reproducible, comprobacion_5_claude, comprobacion_6_agnostico):
        try:
            comp(fallos)
        except Exception as e:  # noqa: BLE001
            _fail(f"{comp.__name__} lanzó excepción: {e}", fallos)
    print()
    if fallos:
        print(f"verificar.py: FALLO ({len(fallos)} problema/s)")
        return 1
    print("verificar.py: OK · el sistema es coherente consigo mismo")
    return 0


if __name__ == "__main__":
    sys.exit(main())
