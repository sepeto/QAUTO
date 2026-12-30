"""panel.py — la biblioteca y el lanzador, en http://127.0.0.1:8765/.

Un servidor pequeño y solo local. No sabe auditar: lee lo que hay en disco y le
pide a `motor` que arranque o pare. Si se cierra, los informes siguen abriéndose
con doble clic.
"""
from __future__ import annotations

import argparse
import json
import re
import secrets
import threading
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from . import indice, informe, juicio, motor
from .estado import Estado
from .informe import NOMBRES

NIVELES = ("estandar", "profundo", "exhaustivo")
MIMES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif",
         ".webp": "image/webp", ".webm": "video/webm", ".mp4": "video/mp4"}
CSP = ("default-src 'none'; img-src 'self' data:; media-src 'self'; font-src data:; style-src 'unsafe-inline'; "
       "script-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


def dentro(ruta: Path, raiz: Path) -> bool:
    try:
        return ruta.resolve().is_relative_to(raiz.resolve())
    except (ValueError, OSError):
        return False


def slug(url: str) -> str:
    s = re.sub(r"^https?://", "", url).strip("/").lower()
    return re.sub(r"[^a-z0-9.-]+", "-", s).strip("-.")[:60] or "web"


def presets() -> list[dict]:
    out = []
    for p in juicio.presets():
        d = json.loads((juicio.RUBRICA.parent / f"preset-{p}.anclajes.json").read_text(encoding="utf-8"))
        out.append({"id": p, "nombre": d.get("nombre") or p})
    return out


def revisar_pedido(d: dict) -> dict:
    """El pedido limpio, o ValueError con un motivo que se pueda leer."""
    url = str(d.get("url") or "").strip()
    try:
        p = urlsplit(url)
        p.port  # noqa: B018 — valida el puerto
    except ValueError:
        raise ValueError("La dirección no es válida.") from None
    if p.scheme not in ("http", "https") or not p.hostname or re.search(r"\s", url):
        raise ValueError("Escribe una dirección completa, con https:// delante.")
    if p.username or p.password:
        raise ValueError("Quita el usuario y la contraseña de la dirección: van en su propio campo.")
    if d.get("profundidad") not in NIVELES:
        raise ValueError("Elige un nivel.")
    if d.get("preset") not in [x["id"] for x in presets()]:
        raise ValueError("Elige el tipo de web.")
    if d.get("permiso") is not True:
        raise ValueError("Confirma que tienes permiso para auditar esta web.")
    disp = d.get("dispositivos")
    if not isinstance(disp, list) or not disp or set(map(str, disp)) - {"ordenador", "movil"}:
        raise ValueError("Elige dónde se usa: ordenador, móvil o los dos.")
    if d.get("permitido") not in motor.PERMITIDO:
        raise ValueError("Elige qué puede hacer: solo mirar o probar de verdad.")
    esenciales = [x.strip() for x in str(d.get("esenciales") or "")[:800].splitlines() if x.strip()]
    if len(esenciales) > 4:
        raise ValueError("Pon como mucho cuatro recorridos esenciales.")
    if (d.get("modelo") or "") not in motor.MODELOS or (d.get("esfuerzo") or "") not in motor.ESFUERZOS:
        raise ValueError("Ese modelo o ese esfuerzo no están en la lista.")
    return {"url": url, "profundidad": d["profundidad"], "preset": d["preset"],
            "dispositivos": [x for x in ("ordenador", "movil") if x in disp], "permitido": d["permitido"],
            "esenciales": esenciales, "evitar": str(d.get("evitar") or "")[:800],
            "modelo": d.get("modelo") or "", "esfuerzo": d.get("esfuerzo") or "",
            "estilo": re.sub(r"[^a-z]", "", str(d.get("estilo") or ""))[:20],
            "foco": str(d.get("foco") or "")[:1500], "usuario": str(d.get("usuario") or "")[:200]}


def crear(base: Path, pedido: dict, limite: float) -> Path:
    run = base / slug(pedido["url"]) / f"{datetime.now():%Y-%m-%d_%H%M%S}_{pedido['profundidad']}"
    Estado.crear(run, objetivo=pedido["url"], preset=pedido["preset"], profundidad=pedido["profundidad"],
                 presupuesto_eur=limite).registrar_paso(
        {"fase": "0", "agente": "panel", "salida": f"pedido desde el panel · nivel {pedido['profundidad']}"})
    return run


EJEMPLO = Path(__file__).resolve().parents[2] / "ejemplo"      # un análisis inventado, para ver qué se va a encontrar


def biblioteca(base: Path) -> dict:
    d = indice.construir(base)
    for w in d["webs"]:
        for a in w["analisis"]:
            run = base / w["slug"] / a["run"]
            a["motor"] = {k: v for k, v in motor.estado(run).items() if k not in ("pedido", "pid")}
            if a["motor"].get("estado") in ("trabajando", "interrumpido", "parado") or a["estado"] != "cerrado":
                f = Estado.cargar(run).datos["fases"]
                a["fases"] = [{"id": k, "nombre": NOMBRES[k], "estado": v["estado"]} for k, v in f.items()]
    ejemplo = [{**w, "ejemplo": True} for w in indice.construir(EJEMPLO)["webs"]] if EJEMPLO.is_dir() else []
    return {"webs": d["webs"], "ejemplo": ejemplo, "presets": presets(), "claude": motor.disponible()}


def manejador(base: Path):
    base = Path(base).resolve()
    ficha = secrets.token_urlsafe(24)
    candado = threading.Lock()

    class H(BaseHTTPRequestHandler):
        server_version, sys_version = "QAuto", ""

        def log_message(self, *a):
            pass

        def _manda(self, cuerpo, tipo="application/json; charset=utf-8", codigo=200):
            b = cuerpo if isinstance(cuerpo, bytes) else (
                cuerpo if isinstance(cuerpo, str) else json.dumps(cuerpo, ensure_ascii=False)).encode("utf-8")
            self.send_response(codigo)
            for k, v in {"Content-Type": tipo, "Content-Length": str(len(b)), "Cache-Control": "no-store",
                         "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
                         "Content-Security-Policy": CSP}.items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(b)

        def _local(self) -> bool:
            """Host local (evita DNS rebinding) y, si hay Origin, que sea este mismo."""
            puerto = self.server.server_port
            validos = {f"127.0.0.1:{puerto}", f"localhost:{puerto}"}
            origen = self.headers.get("Origin")
            return self.headers.get("Host") in validos and (
                origen is None or origen in {f"http://{v}" for v in validos})

        def _run(self, s, r, ejemplo=False) -> Path:
            for raiz in (base, *([EJEMPLO] if ejemplo else [])):
                run = raiz / str(s) / str(r)
                if (dentro(run, raiz) and run.resolve().parent.parent == raiz.resolve()
                        and (run / "estado.json").is_file()):
                    return run.resolve()
            raise ValueError("No encuentro esa auditoría.")

        def _fichero(self, f: Path):
            total = f.stat().st_size
            ini, fin, codigo = 0, total - 1, 200
            m = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range") or "")
            if m and (m[1] or m[2]) and total:
                ini, fin = (int(m[1]), min(int(m[2] or fin), fin)) if m[1] else (max(0, total - int(m[2])), fin)
                if ini > fin:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{total}")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                codigo = 206
            self.send_response(codigo)
            # Lo que no es imagen ni vídeo se enseña como texto: nada de la web auditada se ejecuta aquí.
            self.send_header("Content-Type", MIMES.get(f.suffix.lower(), "text/plain; charset=utf-8"))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "sandbox; default-src 'none'")
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(fin - ini + 1))
            if codigo == 206:
                self.send_header("Content-Range", f"bytes {ini}-{fin}/{total}")
            self.end_headers()
            with f.open("rb") as h:
                h.seek(ini)
                falta = fin - ini + 1
                while falta > 0 and (t := h.read(min(65536, falta))):
                    try:
                        self.wfile.write(t)
                    except ConnectionError:
                        return
                    falta -= len(t)

        def do_GET(self):
            if not self._local():
                return self._manda({"error": "Solo se atiende desde este ordenador."}, codigo=403)
            u = urlsplit(self.path)
            t = unquote(u.path).split("/")[1:]
            try:
                if u.path == "/":
                    return self._manda(informe.pagina("QAuto", "panel.js", {"ficha": ficha}), "text/html; charset=utf-8")
                if u.path == "/api/biblioteca":
                    return self._manda(biblioteca(base))
                if u.path == "/api/comparar":
                    q = {k: v[0] for k, v in parse_qs(u.query).items()}
                    a, b = sorted((q.get("a", ""), q.get("b", "")))
                    return self._manda(indice.comparar(self._run(q.get("web"), a), self._run(q.get("web"), b)))
                if t[0] == "r" and len(t) >= 4:
                    run = self._run(t[1], t[2], ejemplo=True)       # el ejemplo solo se lee
                    f = (run / "/".join(t[3:])).resolve()
                    if not dentro(f, run) or not f.is_file() or informe.RESERVADO.search(f.relative_to(run).as_posix()):
                        raise ValueError("No encuentro ese archivo.")
                    if f == run / "informe" / "index.html":
                        return self._manda(f.read_bytes(), "text/html; charset=utf-8")
                    return self._fichero(f)
            except ValueError as e:
                return self._manda({"error": str(e)}, codigo=404)
            self._manda({"error": "Esa página no existe."}, codigo=404)

        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            if (not self._local() or not secrets.compare_digest(self.headers.get("X-QAuto") or "", ficha)
                    or "application/json" not in (self.headers.get("Content-Type") or "") or n > 100_000):
                return self._manda({"error": "Petición no permitida. Recarga la página."}, codigo=403)
            try:
                d = json.loads(self.rfile.read(n) or b"{}")
                if self.path == "/api/orden":
                    return self._manda({"orden": motor.orden(revisar_pedido(d))})
                if self.path == "/api/arrancar":
                    pedido, limite = revisar_pedido(d), float(d.get("limite") or 0)
                    if not motor.LIMITE_USD[0] <= limite <= motor.LIMITE_USD[1]:
                        raise ValueError("Pon un límite de gasto entre 1 y 200 $.")
                    with candado:
                        self._uno_a_la_vez()
                        run = crear(base, pedido, limite)
                        motor.arrancar(run, pedido, limite, secreto=str(d.get("secreto") or "") or None)
                    return self._manda({"web": run.parent.name, "run": run.name})
                if self.path in ("/api/parar", "/api/continuar"):
                    run = self._run(d.get("web"), d.get("run"))
                    if self.path == "/api/parar":
                        return self._manda({"estado": motor.parar(run).get("estado")})
                    with candado:
                        self._uno_a_la_vez()
                        previo = motor.leer(run)
                        if not previo.get("pedido"):
                            raise ValueError("Esta auditoría no se arrancó desde el panel.")
                        if previo["pedido"].get("con_secreto") and not d.get("secreto"):
                            raise ValueError("Escribe otra vez la contraseña, abajo en «La web pide contraseña», y pulsa Continuar.")
                        motor.arrancar(run, previo["pedido"], float(d.get("limite") or previo["limite_usd"]),
                                       secreto=str(d.get("secreto") or "") or None, continuar=True)
                    return self._manda({"web": run.parent.name, "run": run.name})
            except (ValueError, RuntimeError, TypeError, AttributeError) as e:
                return self._manda({"error": str(e) or "No se ha podido hacer."}, codigo=400)
            self._manda({"error": "Esa acción no existe."}, codigo=404)

        def _uno_a_la_vez(self):
            for w in indice.construir(base)["webs"]:
                for a in w["analisis"]:
                    if motor.estado(base / w["slug"] / a["run"]).get("estado") == "trabajando":
                        raise ValueError("Ya hay una auditoría en marcha. Espera a que termine o párala.")
    return H


def servidor(base, puerto=8765) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", puerto), manejador(Path(base)))


def construir_parser(sub):
    p = sub.add_parser("panel", help="la biblioteca y el lanzador, en el navegador")
    p.add_argument("--base-dir", default=str(motor.RAIZ / "qauto-pruebas"))
    p.add_argument("--puerto", type=int, default=8765)
    p.add_argument("--no-abrir", action="store_true", help="no abre el navegador")
    p.set_defaults(func=main)
    return p


def main(args) -> int:
    Path(args.base_dir).mkdir(parents=True, exist_ok=True)
    try:
        s = servidor(args.base_dir, args.puerto)
    except OSError:
        print(f"panel: el puerto {args.puerto} está ocupado. Quizá ya está abierto; si no, prueba --puerto 8766")
        return 1
    url = f"http://127.0.0.1:{args.puerto}/"
    print(f"QAuto · {url}  (Ctrl+C para cerrarlo)", flush=True)
    if not args.no_abrir:
        webbrowser.open(url)
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        print("Panel cerrado. Si había una auditoría en marcha, sigue trabajando.")
    return 0
