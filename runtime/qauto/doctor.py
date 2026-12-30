"""doctor.py — el semáforo de entorno (RNF-03). Degradación declarada, nunca estimada.

`python -m qauto doctor --json` lista qué motores hay y cuáles faltan, para que
el informe pueda declarar sus ⚪ antes de arrancar.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent.parent / ".claude" / "skills" / "qauto" / "assets"


def _hay_miniaturas() -> bool:
    """Pillow es un motor opcional, como Lighthouse o k6."""
    from . import miniaturas
    return miniaturas.HAY_MOTOR


def _hay(cmd: str) -> bool:
    return shutil.which(cmd) is not None


def _hay_chrome() -> bool:
    """Chrome no suele estar en el PATH en Windows ni en macOS."""
    if any(_hay(c) for c in ("chrome", "google-chrome", "google-chrome-stable")):
        return True
    rutas = [Path("/Applications/Google Chrome.app")]
    for var in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        if os.environ.get(var):
            rutas.append(Path(os.environ[var]) / "Google/Chrome/Application/chrome.exe")
    return any(r.exists() for r in rutas)


def _hay_playwright() -> bool:
    """El paquete de Python Y su Chromium descargado: uno sin otro no prueba nada."""
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            return Path(p.chromium.executable_path).exists()
    except Exception:  # noqa: BLE001 — sin motor se declara, no se revienta
        return False


def diagnostico() -> dict:
    axe = (ASSETS / "axe" / "axe.min.js").exists()
    checks = {
        "python": True,
        "node": _hay("node"),
        "npx": _hay("npx"),
        "lighthouse": _hay("lighthouse") or _hay("npx"),
        "k6": _hay("k6"),
        "playwright": _hay_playwright(),
        "axe_vendorizado": axe,
        "miniaturas": _hay_miniaturas(),
        "chrome": _hay_chrome(),
    }
    degradaciones = []
    if not checks["node"]:
        degradaciones.append("Sin Node: Lighthouse y axe no se ejecutan; ejes de carga/a11y ⚪")
    if not checks["chrome"]:
        degradaciones.append("Sin Chrome: no se puede mapear ni explorar la web. Instálalo antes de lanzar un run")
    if not checks["playwright"]:
        degradaciones.append(
            "Sin Playwright: no hay pruebas E2E ni vídeo. Se instala con: "
            "pip install -r requirements.txt && python -m playwright install chromium")
    if not checks["miniaturas"]:
        degradaciones.append(
            "Sin Pillow: la consola sirve las capturas a tamaño completo. "
            "Funciona igual, pero pesa más y tarda más en pintar. No afecta al "
            "informe, que siempre las lleva a tamaño completo.")
    if not checks["axe_vendorizado"]:
        degradaciones.append("Falta axe.min.js vendorizado: accesibilidad por axe ⚪")
    if not checks["k6"]:
        degradaciones.append("Sin k6: multiusuario ⚪ (además opcional, D-08)")
    semaforo = ("verde" if all(checks[c] for c in ("node", "chrome", "playwright"))
                else "ambar")
    return {"semaforo": semaforo, "checks": checks, "degradaciones": degradaciones}


def construir_parser(sub):
    p = sub.add_parser("doctor", help="semáforo de entorno")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=main)
    return p


def main(args) -> int:
    d = diagnostico()
    if args.json:
        print(json.dumps(d, ensure_ascii=False, indent=2))
    else:
        print(f"Semáforo: {d['semaforo']}")
        for k, v in d["checks"].items():
            print(f"  [{'ok' if v else '--'}] {k}")
        for deg in d["degradaciones"]:
            print(f"  ⚪ {deg}")
    return 0
