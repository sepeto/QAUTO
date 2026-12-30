"""medida.py — lanza motores de medida y vuelca crudo a _bruto/ (regla 7).

NO interpreta: mide y declara la fuente de cada dato. Seguridad y SEO se miden con
biblioteca estándar (urllib); Carga con Lighthouse si está disponible, si no
`no_evaluado` con motivo. Accesibilidad (axe) se inyecta desde el driver durante
el run y se vuelca aparte.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import ssl
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path

UA = "Mozilla/5.0 (compatible; QAuto/4.0; +auditoría autorizada)"


def fetch(url: str, timeout=20):
    ctx = ssl.create_default_context()
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
        cuerpo = r.read().decode("utf-8", errors="ignore")
        cabeceras = {k.lower(): v for k, v in r.headers.items()}
        return r.status, cabeceras, cuerpo, r.geturl()


def _check(nombre, resultado, valor, fuente, detalle=""):
    return {"nombre": nombre, "resultado": resultado, "valor": valor,
            "fuente": fuente, "detalle": detalle}


def medir_seguridad(url) -> dict:
    try:
        status, h, _, final = fetch(url)
    except Exception as e:  # noqa: BLE001
        return {"eje": "seguridad", "motor": "urllib", "estado": "no_evaluado",
                "motivo": f"no se pudo cargar: {e}", "bruto": None, "checks": []}
    local = (urllib.parse.urlparse(final).hostname or "") in ("127.0.0.1", "localhost", "::1")
    def presente(k):
        return "ok" if k in h else "fallo"
    checks = [
        _check("HTTPS", "no_aplica" if local else "ok" if final.startswith("https") else "fallo", final.split(":")[0], "url"),
        _check("Content-Security-Policy", presente("content-security-policy"), h.get("content-security-policy", "ausente"), "cabecera"),
        _check("Strict-Transport-Security", "no_aplica" if local else presente("strict-transport-security"), h.get("strict-transport-security", "ausente"), "cabecera"),
        _check("X-Frame-Options", presente("x-frame-options"), h.get("x-frame-options", "ausente"), "cabecera"),
        _check("X-Content-Type-Options", presente("x-content-type-options"), h.get("x-content-type-options", "ausente"), "cabecera"),
        _check("Cookie flags (Secure/HttpOnly)", "ok" if ("secure" in h.get("set-cookie", "").lower() or "set-cookie" not in h) else "aviso", h.get("set-cookie", "sin cookies en esta respuesta")[:80], "cabecera"),
        _check("Servidor expuesto", "aviso" if h.get("server") else "ok", h.get("server", "oculto"), "cabecera"),
    ]
    return {"eje": "seguridad", "motor": "urllib", "estado": "medido",
            "motivo": None, "bruto": None, "checks": checks}


def medir_seo(url) -> dict:
    try:
        status, h, body, final = fetch(url)
    except Exception as e:  # noqa: BLE001
        return {"eje": "seo", "motor": "urllib+regex", "estado": "no_evaluado",
                "motivo": f"no se pudo cargar: {e}", "bruto": None, "checks": []}
    title = re.search(r"<title[^>]*>(.*?)</title>", body, re.I | re.S)
    h1 = re.findall(r"<h1[^>]*>", body, re.I)
    canonical = re.search(r'<link[^>]+rel=["\']canonical["\'][^>]*>', body, re.I)
    metadesc = re.search(r'<meta[^>]+name=["\']description["\'][^>]*>', body, re.I)
    og = re.findall(r'<meta[^>]+property=["\']og:', body, re.I)
    jsonld = re.findall(r'application/ld\+json', body, re.I)
    lang = re.search(r'<html[^>]+lang=["\']([^"\']+)', body, re.I)
    checks = [
        _check("Título", "ok" if title else "fallo", (title.group(1).strip()[:70] if title else "ausente"), "html"),
        _check("Un único H1", "ok" if len(h1) == 1 else "aviso", len(h1), "html"),
        _check("Meta description", "ok" if metadesc else "aviso", "presente" if metadesc else "ausente", "html"),
        _check("Canonical", "ok" if canonical else "aviso", "presente" if canonical else "ausente", "html"),
        _check("Open Graph", "ok" if og else "aviso", len(og), "html"),
        _check("JSON-LD", "ok" if jsonld else "aviso", len(jsonld), "html"),
        _check("lang declarado", "ok" if lang else "fallo", (lang.group(1) if lang else "ausente"), "html"),
    ]
    return {"eje": "seo", "motor": "urllib+regex", "estado": "medido",
            "motivo": None, "bruto": None, "checks": checks}


def medir_carga(url, run_dir) -> dict:
    import tempfile
    bruto_dir = Path(run_dir) / "conocimiento" / "_bruto"
    bruto_dir.mkdir(parents=True, exist_ok=True)
    salida = bruto_dir / "lighthouse.json"
    if not shutil.which("npx") and not shutil.which("lighthouse"):
        return {"eje": "carga", "motor": "lighthouse", "estado": "no_evaluado",
                "motivo": "Lighthouse no disponible (sin npx/lighthouse en PATH)",
                "bruto": None, "checks": []}
    # RF-112: salida en ruta temporal SIN espacios (evita romper el arg de Lighthouse),
    # instancia propia de Chrome en puerto efímero, y luego se copia a _bruto.
    tmp = Path(tempfile.gettempdir()) / "qauto-lighthouse.json"
    # la URL auditada viene de fuera (quien opera QAuto la escribe);
    # antes se interpolaba en un string ejecutado con shell=True — una URL con
    # metacaracteres de shell podía inyectar comandos. Se resuelve la ruta real
    # del ejecutable (shutil.which, incluye el .CMD en Windows) y se lanza como
    # lista de argumentos con shell=False: cierra la inyección y, comprobado a
    # mano, sigue arrancando npx/lighthouse igual en Windows (una lista con solo
    # "npx" sin resolver, sin shell, SÍ falla en Windows — de ahí resolverlo primero).
    ejecutable = shutil.which("lighthouse") or shutil.which("npx")
    base = [ejecutable] if shutil.which("lighthouse") else [ejecutable, "--yes", "lighthouse"]
    cmd = base + [
        url, "--quiet", "--output=json", f"--output-path={tmp}",
        "--chrome-flags=--headless=new --no-sandbox --remote-debugging-port=0",
        "--only-categories=performance", "--max-wait-for-load=45000",
    ]
    try:
        subprocess.run(cmd, check=True, capture_output=True, timeout=200, shell=False)
    except Exception as e:  # noqa: BLE001
        return {"eje": "carga", "motor": "lighthouse", "estado": "no_evaluado",
                "motivo": f"Lighthouse falló: {str(e)[:120]}", "bruto": None, "checks": []}
    try:
        if tmp.exists():
            salida.write_text(tmp.read_text(encoding="utf-8"), encoding="utf-8")
        data = json.loads(salida.read_text(encoding="utf-8"))
        audits = data.get("audits", {})
        def m(k):
            return audits.get(k, {}).get("displayValue") or audits.get(k, {}).get("numericValue")
        def nivel(k, bien, mal):
            """Umbrales públicos de Web Vitals / Lighthouse; sin dato no hay «ok»."""
            v = audits.get(k, {}).get("numericValue")
            return "no_evaluado" if v is None else "ok" if v <= bien else "aviso" if v <= mal else "fallo"
        crudo = data.get("categories", {}).get("performance", {}).get("score")
        nota = None if crudo is None else round(crudo * 100)
        fuente = f"_bruto/{salida.name}"
        checks = [
            _check("Performance score", "no_evaluado" if nota is None else "ok" if nota >= 90
                   else "aviso" if nota >= 50 else "fallo", nota, fuente),
            _check("LCP", nivel("largest-contentful-paint", 2500, 4000), m("largest-contentful-paint"), fuente),
            _check("CLS", nivel("cumulative-layout-shift", .1, .25), m("cumulative-layout-shift"), fuente),
            _check("TBT", nivel("total-blocking-time", 200, 600), m("total-blocking-time"), fuente),
        ]
        return {"eje": "carga", "motor": "lighthouse", "estado": "medido",
                "motivo": None, "bruto": f"_bruto/{salida.name}", "checks": checks}
    except Exception as e:  # noqa: BLE001
        return {"eje": "carga", "motor": "lighthouse", "estado": "degradado",
                "motivo": f"salida ilegible: {e}", "bruto": str(salida), "checks": []}


def construir_parser(sub):
    p = sub.add_parser("medida", help="lanza un motor de medida por eje")
    p.add_argument("--url", required=True)
    p.add_argument("--eje", required=True, choices=["seguridad", "seo", "carga"])
    p.add_argument("--run-dir", required=True)
    p.set_defaults(func=main)
    return p


def main(args) -> int:
    if args.eje == "seguridad":
        d = medir_seguridad(args.url)
    elif args.eje == "seo":
        d = medir_seo(args.url)
    else:
        d = medir_carga(args.url, args.run_dir)
    bruto_dir = Path(args.run_dir) / "conocimiento" / "_bruto"
    bruto_dir.mkdir(parents=True, exist_ok=True)
    (bruto_dir / f"medida-{args.eje}.json").write_text(
        json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(d, ensure_ascii=False, indent=2))
    return 0
