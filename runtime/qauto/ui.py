"""ui.py — la ventana viva + wizard + puente bidireccional (capa visual, RF-24).

Servidor local (biblioteca estándar) sobre la carpeta de pruebas. Muestra:
- el **wizard** de preparación (URL, casillas de ejes, nivel, sector/objetivo);
- el **mapa vivo** de las 8 fases del run activo, que se refresca solo;
- el **informe** en un iframe cuando existe.
La web no ejecuta el orquestador (es LLM): al **Lanzar**, crea el run y escribe un
**pedido** en la cola; la terminal (Claude Code) lo recoge y conduce. Es una ventana:
si se cae, el run sigue.

  python -m qauto ui --base-dir qauto-pruebas [--puerto 8765]
"""
from __future__ import annotations

import argparse
import json
import re
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote

from . import cola, indice as mod_indice, miniaturas, tema, vista
from .estado import FASES, NOMBRES, Estado
from .vista import alcance as v_alcance
from .vista import coste as v_coste
from .vista import evaluacion as v_evaluacion
from .vista import evolucion as v_evolucion
from .vista import chat as v_chat
from .vista import vivo as v_vivo
from .vista import evidencia as v_evidencia
from .vista import hallazgos as v_hallazgos
from .vista import mapa as v_mapa
from .vista import plan as v_plan
from .vista import proyectos as v_proyectos
from .vista import recorridos as v_recorridos
from .vista import relato as v_relato

# El registro de secciones construidas. Cada fase del plan anade la suya aqui;
# lo que no este en el registro se pinta como "todavia no construida", que es
# distinto de "sin datos" y hay que poder distinguirlo.
SECCIONES_VIVAS = {
    "mapa":       (v_mapa.seccion,       "mapa.json"),
    "recorridos": (v_recorridos.seccion, "journeys.json"),
    "evidencia":  (v_evidencia.seccion,  "resultados.json"),
    "hallazgos":  (v_hallazgos.seccion,  "auditoria.json"),
    "plan":       (v_plan.seccion,       "plan.json"),
    "alcance":    (v_alcance.seccion,    "auditoria.json"),
    "coste":      (v_coste.seccion,      "coste.json"),
    "vivo":       (v_vivo.seccion,       "estado.json"),
    "chat":       (v_chat.seccion,       None),
    "evaluacion": (v_evaluacion.seccion, "evaluacion.json"),
    "relato":     (v_relato.seccion,     "relato.json"),
}

EJES = ["QA funcional", "SEO", "Seguridad", "Carga", "Accesibilidad", "Multiusuario"]


_MIMES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
          ".gif": "image/gif", ".webp": "image/webp", ".avif": "image/avif", ".svg": "image/svg+xml", ".webm": "video/webm",
          ".mp4": "video/mp4", ".html": "text/html; charset=utf-8", ".json": "application/json", ".md": "text/plain"}


def _mime_de(sufijo: str) -> str:
    return _MIMES.get(sufijo.lower(), "application/octet-stream") + "; charset=utf-8" \
        if sufijo.lower() in (".json", ".md", ".svg") else _MIMES.get(sufijo.lower(), "application/octet-stream")


def _dentro(ruta: Path, raiz: Path) -> bool:
    """¿`ruta` cae DENTRO de `raiz`? Contención real, no prefijo de cadena.

    `str(x).startswith(str(base))` da por bueno /datos-privado cuando la base
    es /datos. `is_relative_to` compara por componentes de ruta, que es lo que
    de verdad se quiere saber.
    """
    try:
        return ruta.resolve().is_relative_to(raiz.resolve())
    except (ValueError, OSError):
        return False


def _host_local(headers) -> bool:
    """Solo se atiende a quien pide por localhost.

    Sin esto, cualquier web que el usuario visite puede apuntar peticiones al
    127.0.0.1 de su máquina (DNS rebinding) y hablar con esta consola.
    """
    host = (headers.get("Host") or "").split(":")[0].strip().lower()
    return host in ("127.0.0.1", "localhost", "[::1]", "::1", "")


def _slug(url: str) -> str:
    s = re.sub(r"^https?://", "", url or "objetivo").strip("/")
    return re.sub(r"[^a-z0-9.-]+", "-", s.lower())[:40] or "objetivo"


def estado_vivo(run_dir) -> dict:
    """Estado serializable de UN run para la ventana. Testeable."""
    run_dir = Path(run_dir)
    est_p = run_dir / "estado.json"
    if not est_p.exists():
        return {"error": "sin estado.json"}
    est = json.loads(est_p.read_text(encoding="utf-8"))
    diario = []
    jp = run_dir / "journal.jsonl"
    if jp.exists():
        for l in jp.read_text(encoding="utf-8").splitlines()[-5:]:
            if l.strip():
                try:
                    diario.append(json.loads(l))
                except json.JSONDecodeError:
                    pass
    accion = diario[-1].get("salida", "") if diario else "esperando al orquestador…"
    fases = [{"id": f, "nombre": NOMBRES[f],
              "estado": est.get("fases", {}).get(f, {}).get("estado", "pendiente")}
             for f in FASES]
    return {"objetivo": est.get("objetivo"), "run": est.get("run"),
            "profundidad": est.get("profundidad"), "fases": fases, "accion": accion,
            "informe": (run_dir / "index.html").exists(),
            "parar_pedido": (run_dir / "_control_stop").exists(),
            "run_dir": str(run_dir)}


def _activo(base_dir) -> Path | None:
    ptr = Path(base_dir) / "_cola" / "_activo.txt"
    if ptr.exists():
        p = Path(ptr.read_text(encoding="utf-8").strip())
        if (p / "estado.json").exists():
            return p
    return None


def panel_estado(base_dir) -> dict:
    base_dir = Path(base_dir)
    act = _activo(base_dir)
    return {"activo": estado_vivo(act) if act else None,
            "pendientes": [p.name for p in cola.pendientes(base_dir)]}


def lanzar(base_dir, pedido: dict) -> dict:
    """Crea el run y encola el pedido para que la terminal lo conduzca."""
    base_dir = Path(base_dir)
    url = pedido.get("url", "").strip()
    prof = pedido.get("profundidad", "estandar")
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    run_dir = base_dir / _slug(url) / f"{stamp}_{prof}_web"
    Estado.crear(run_dir, objetivo=url or "sin-objetivo",
                 preset=pedido.get("preset"), profundidad=prof)
    est = Estado.cargar(run_dir)
    est.registrar_paso({"fase": "0", "agente": "web-wizard",
                        "salida": f"pedido creado desde la web · nivel {prof}"})
    pedido = {**pedido, "id": stamp, "run_dir": str(run_dir)}
    cola.encolar(base_dir, pedido)
    (base_dir / "_cola" / "_activo.txt").write_text(str(run_dir), encoding="utf-8")
    return {"run": run_dir.name, "run_dir": str(run_dir)}


def parar(base_dir) -> dict:
    act = _activo(base_dir)
    if act:
        (act / "_control_stop").write_text("stop solicitado desde la web", encoding="utf-8")
        return {"parado": True}
    return {"parado": False}


PAGINA = r"""<!doctype html><html lang="es" data-modo="profundo"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>QAuto · consola</title>
<style>__CSS__
body{padding:0}.viv{max-width:1180px;margin:0 auto;padding:20px 20px 60px}
.cab{display:flex;align-items:center;gap:12px;margin-bottom:10px}.dot{width:9px;height:9px;border-radius:50%;background:var(--acento);display:inline-block;animation:lat 1.1s infinite}
.wz{background:var(--sup);border:1px solid var(--borde);border-radius:14px;padding:18px 20px;margin-bottom:16px}
.wz h3{margin:0 0 12px}.wz .fila{display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin-bottom:12px}
.wz input[type=text],.wz select{font:inherit;padding:9px 12px;border-radius:9px;border:1px solid var(--borde);background:var(--sup-2);color:var(--tinta);flex:1;min-width:200px}
.wz .checks{display:flex;flex-wrap:wrap;gap:8px}
.wz label.ck{display:inline-flex;align-items:center;gap:6px;padding:6px 11px;border:1px solid var(--borde);border-radius:999px;cursor:pointer;font-size:13px}
.wz label.ck input{accent-color:var(--acento)}
.wz .lz{font:inherit;font-weight:700;padding:10px 22px;border-radius:999px;border:0;background:var(--acento);color:var(--acento-tinta);cursor:pointer}
.wz .lz:hover{filter:brightness(1.08)}
.barra{display:flex;gap:8px;align-items:center;margin-bottom:10px}
.barra button{font:inherit;font-size:13px;padding:7px 14px;border-radius:999px;border:1px solid var(--borde);background:var(--sup);color:var(--tinta-2);cursor:pointer}
.mapa{display:flex;flex-wrap:wrap;gap:6px;margin:12px 0}
.nodo{flex:1 1 92px;min-width:92px;background:var(--sup);border:1px solid var(--borde);border-radius:12px;padding:12px 8px;text-align:center;transition:.3s}
.nodo .n{font-size:11px;color:var(--tinta-3);font-weight:700}.nodo .nm{font-size:12px;font-weight:600;margin-top:3px}
.nodo.completada{border-color:var(--estado-bien);box-shadow:0 0 0 1px var(--estado-bien) inset}.nodo.completada .n{color:var(--estado-bien)}
.nodo.en_curso{border-color:var(--acento);animation:lat 1.1s infinite}.nodo.fallida{border-color:var(--estado-critico)}.nodo.omitida{opacity:.5}
.fl{align-self:center;color:var(--tinta-3)}
@keyframes lat{0%,100%{box-shadow:0 0 0 0 color-mix(in srgb,var(--acento) 55%,transparent)}50%{box-shadow:0 0 0 7px transparent}}
.accion{background:var(--sup);border:1px solid var(--borde);border-radius:12px;padding:12px 16px;margin:8px 0 16px}
.accion .et{font-size:11px;text-transform:uppercase;letter-spacing:.08em;color:var(--tinta-3);font-weight:700}
iframe{width:100%;height:74vh;border:1px solid var(--borde);border-radius:14px;background:#fff}
.oculto{display:none}
</style></head><body><div class="viv">
<div class="cab"><span class="dot"></span><strong id="run">QAuto · consola</strong><span class="mut" id="obj" style="color:var(--tinta-3)"></span></div>

<div class="wz" id="wizard">
 <h3>Nuevo análisis</h3>
 <div class="fila"><input type="text" id="url" placeholder="https://tu-web.com"></div>
 <div class="fila checks" id="checks"></div>
 <div class="fila">
   <select id="prof"><option value="estandar">Estándar</option><option value="profundo">Profundo</option><option value="exhaustivo">Exhaustivo</option></select>
   <input type="text" id="sector" placeholder="Sector / tipo de web (opcional)">
 </div>
 <div class="fila"><input type="text" id="objetivo" placeholder="Objetivo del análisis (opcional)"></div>
 <div class="fila"><button class="lz" onclick="lanzar()">▶ Lanzar análisis</button>
   <span class="mut" id="aviso" style="color:var(--tinta-3)"></span></div>
</div>

<div id="vivo" class="oculto">
 <div class="barra"><button onclick="nuevo()">＋ Nuevo</button><button onclick="parar()">■ Parar</button></div>
 <div class="mapa" id="mapa"></div>
 <div class="accion"><div class="et">Acción actual</div><div id="accion">…</div></div>
 <div id="informe"></div>
</div>

<script>
const EJES=__EJES__;
const cont=document.getElementById('checks');
EJES.forEach((e,i)=>{const l=document.createElement('label');l.className='ck';
 l.innerHTML='<input type="checkbox" value="'+e+'"'+(e!=='Multiusuario'?' checked':'')+'>'+e;cont.appendChild(l);});
async function lanzar(){
 const url=document.getElementById('url').value.trim();
 if(!url){document.getElementById('aviso').textContent='pon una URL';return;}
 const checks=[...document.querySelectorAll('#checks input:checked')].map(c=>c.value);
 const body={url,checks,profundidad:document.getElementById('prof').value,
  sector:document.getElementById('sector').value,objetivo:document.getElementById('objetivo').value};
 document.getElementById('aviso').textContent='creando run…';
 const r=await fetch('/lanzar',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
 const d=await r.json();document.getElementById('aviso').textContent='pedido en cola: '+d.run+' — la terminal lo recogerá';
 tick();
}
function nuevo(){document.getElementById('wizard').classList.remove('oculto');document.getElementById('vivo').classList.add('oculto');}
async function parar(){await fetch('/parar',{method:'POST'});}
async function tick(){
 try{const d=await (await fetch('/estado')).json();const a=d.activo;
  if(!a){return;}
  document.getElementById('wizard').classList.add('oculto');document.getElementById('vivo').classList.remove('oculto');
  document.getElementById('run').textContent='QAuto · '+(a.run||'');
  document.getElementById('obj').textContent=(a.objetivo||'')+' · '+(a.profundidad||'');
  const m=document.getElementById('mapa');m.innerHTML='';
  a.fases.forEach((f,i)=>{const n=document.createElement('div');n.className='nodo '+f.estado;
   n.innerHTML='<div class="n">'+f.id+'</div><div class="nm">'+f.nombre+'</div>';m.appendChild(n);
   if(i<a.fases.length-1){const x=document.createElement('div');x.className='fl';x.textContent='▸';m.appendChild(x);}});
  document.getElementById('accion').textContent=a.accion||'…';
  const inf=document.getElementById('informe');
  if(a.informe && !inf.querySelector('iframe')){inf.innerHTML='<iframe src="/informe"></iframe>';}
 }catch(e){}
}
tick();setInterval(tick,2000);
</script></div></body></html>"""


def _web_del_indice(indice: dict, slug: str) -> dict | None:
    return next((w for w in indice.get("webs", []) if w["slug"] == slug), None)


def _resumen_del_indice(indice: dict, slug: str, run: str) -> dict | None:
    w = _web_del_indice(indice, slug)
    if not w:
        return None
    return next((a for a in w.get("analisis", []) if a["run"] == run), None)


def _contexto(base_dir, slug: str, run: str) -> vista.Contexto:
    """El contexto de render de un run: dónde vive y en qué estado está."""
    run_dir = Path(base_dir) / slug / run
    return vista.Contexto(
        run_dir=run_dir, base_dir=Path(base_dir), slug=slug, run=run,
        modo_assets="disco",
        estado=vista.leer_artefacto(run_dir, "estado.json"),
    )


def _miga(*trozos) -> str:
    """La miga de pan: (texto, enlace) o (texto, None) para el último."""
    partes = []
    for i, (texto, enlace) in enumerate(trozos):
        if i:
            partes.append('<span>›</span>')
        if enlace:
            partes.append(f'<a href="{enlace}">{vista.esc(texto)}</a>')
        else:
            partes.append(f"<b>{vista.esc(texto)}</b>")
    return "".join(partes)


def pagina_consola(base_dir, ruta: str) -> tuple[str, int]:
    """Enruta una ruta de la consola. Devuelve (html, codigo)."""
    partes = [p for p in ruta.split("?")[0].strip("/").split("/") if p]
    indice = mod_indice.cargar(base_dir)

    # /  → las webs
    if not partes:
        cuerpo = v_proyectos.lista_webs(indice)
        return vista.pagina_raiz("Sus webs", cuerpo, indice,
                                 miga=_miga(("Espacio de trabajo", None))), 200

    # /web/<slug>  → los análisis de una web
    if partes[0] == "web" and len(partes) >= 2:
        w = _web_del_indice(indice, partes[1])
        cuerpo = v_proyectos.analisis_de_web(w)
        return vista.pagina_raiz(partes[1], cuerpo, indice, activo="webs",
                                 miga=_miga(("Webs", "/"), (partes[1], None))), (200 if w else 404)

    # /analisis  → todos los análisis, de todas las webs
    if partes[0] == "analisis":
        filas = []
        for w in indice.get("webs", []):
            for a in w.get("analisis", []):
                filas.append((a.get("fecha") or "", w["slug"], a))
        # solo por fecha y web: los dicts no se pueden comparar entre si
        filas.sort(key=lambda f: (f[0], f[1]), reverse=True)
        cuerpo = v_proyectos.tabla_de_analisis(filas)
        return vista.pagina_raiz("Análisis", cuerpo, indice, activo="analisis",
                                 miga=_miga(("Análisis", None))), 200

    # /run/<slug>/<run>/<seccion>
    if partes[0] == "run" and len(partes) >= 3:
        slug, run = partes[1], partes[2]
        seccion = partes[3] if len(partes) > 3 else "resumen"
        ctx = _contexto(base_dir, slug, run)
        resumen = _resumen_del_indice(indice, slug, run)
        miga = _miga(("Webs", "/"), (slug, f"/web/{slug}"),
                     ((resumen or {}).get("fecha") or run, f"/run/{slug}/{run}/"),
                     (dict((s[0], s[1]) for s in vista.SECCIONES).get(seccion, seccion), None))

        if seccion in ("", "resumen"):
            cuerpo = v_proyectos.resumen_run(resumen, ctx)
        else:
            entrada = next((s for s in vista.SECCIONES if s[0] == seccion), None)
            if entrada is None:
                cuerpo = vista.hueco("Esa sección no existe",
                                     f"«{seccion}» no es una sección de un análisis.")
            elif seccion == "evolucion":
                # No sale del run sino del indice: es la unica que mira fuera.
                cuerpo = v_evolucion.seccion(indice, ctx)
            elif seccion == "informe":
                idx = ctx.run_dir / "index.html"
                if idx.exists():
                    cuerpo = (vista.encabezado(
                        "Informe", f"{idx.stat().st_size / 1024 / 1024:.1f} MB · "
                        "se abre sin conexión",
                        "«index.html» — el informe completo. Enlaza las capturas y "
                        "los vídeos: para compartirlo, envía la carpeta del run.")
                        + f'<p><a class="p e-bien" style="text-decoration:none;'
                          f'padding:8px 16px" href="{ctx.url("informe")}/abrir" '
                          f'target="_blank" rel="noopener">Abrir el informe '
                          f'completo</a></p>'
                          f'<iframe src="{ctx.url("informe")}/abrir" '
                          f'style="width:100%;height:70vh;border:1px solid '
                          f'var(--borde);border-radius:12px;margin-top:14px;'
                          f'background:#fff"></iframe>')
                else:
                    cuerpo = vista.hueco(
                        "Todavía no hay informe",
                        vista.motivo_de_espera("informe", ctx),
                        "El informe completo se genera al final, con "
                        "python -m qauto dashboard --run-dir <RUN>.")
            elif seccion in SECCIONES_VIVAS:
                pintar, artefacto = SECCIONES_VIVAS[seccion]
                if artefacto is None:
                    cuerpo = pintar(None, ctx)
                    return vista.pagina_run(
                        entrada[1], cuerpo, ctx, indice,
                        activo=seccion, miga=miga), 200
                # El contrato: la sección recibe el artefacto O None. Nunca falla
                # por no tenerlo — devuelve su hueco declarado (regla 6).
                cuerpo = pintar(vista.leer_artefacto(ctx.run_dir, artefacto), ctx)
            else:
                titulo_sec = entrada[1]
                hay_dato = vista.estado_de_seccion(seccion, ctx)[0] == "con_dato"
                motivo = (
                    "El dato ya está en disco, esperando a esta pantalla. "
                    "La construye una fase posterior del plan."
                    if hay_dato else vista.motivo_de_espera(seccion, ctx)
                )
                cuerpo = (
                    f"<h1>{vista.esc(titulo_sec)}</h1>"
                    f'<p class="baja">{vista.esc(slug)} · {vista.esc(run)}</p>'
                    + vista.hueco(f"«{titulo_sec}» todavía no está construida",
                                  motivo,
                                  "La consola no tiene pantalla para esta sección.")
                )
        titulo = ("Resumen" if seccion in ("", "resumen")
                  else (entrada[1] if entrada else seccion))
        return vista.pagina_run(titulo, cuerpo, ctx, indice,
                                activo=seccion, miga=miga), 200

    return vista.armazon("No encontrado",
                         vista.hueco("Ruta desconocida", f"«{ruta}» no lleva a ninguna parte."),
                         suelta=True), 404


def _handler(base_dir):
    base_dir = Path(base_dir)

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, cuerpo, tipo="text/html; charset=utf-8", codigo=200):
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.end_headers()
            self.wfile.write(cuerpo if isinstance(cuerpo, bytes) else cuerpo.encode("utf-8"))

        def _al_informe(self, run_dir):
            """Redirige al index.html servido por /assets/: así resuelven sus
            rutas relativas a capturas y vídeos."""
            raiz = Path(base_dir).resolve()
            idx = (Path(run_dir) / "index.html").resolve() if run_dir else None
            if not idx or not _dentro(idx, raiz) or not idx.exists():
                self._send("<p>El informe aún no existe.</p>", codigo=404)
                return
            self.send_response(302)
            self.send_header("Location", "/assets/" + quote(idx.relative_to(raiz).as_posix()))
            self.end_headers()

        def _fichero(self, fichero):
            """Sirve un fichero. Atiende `Range`: sin él, el navegador no puede
            saltar al segundo de un vídeo."""
            total = fichero.stat().st_size
            ini, fin, codigo = 0, total - 1, 200
            m = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range") or "")
            if m and (m[1] or m[2]) and total:
                if m[1]:
                    ini, fin = int(m[1]), min(int(m[2] or fin), fin)
                else:
                    ini = max(0, total - int(m[2]))
                if ini > fin:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{total}")
                    self.end_headers()
                    return
                codigo = 206
            self.send_response(codigo)
            self.send_header("Content-Type", _mime_de(fichero.suffix))
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(fin - ini + 1))
            if codigo == 206:
                self.send_header("Content-Range", f"bytes {ini}-{fin}/{total}")
            self.end_headers()
            with fichero.open("rb") as f:
                f.seek(ini)
                falta = fin - ini + 1
                while falta > 0 and (trozo := f.read(min(65536, falta))):
                    try:
                        self.wfile.write(trozo)
                    except ConnectionError:      # el navegador cortó: es normal
                        return
                    falta -= len(trozo)

        def _cuerpo_json(self):
            n = int(self.headers.get("Content-Length", 0))
            try:
                return json.loads(self.rfile.read(n).decode("utf-8")) if n else {}
            except json.JSONDecodeError:
                return {}

        def do_GET(self):
            if not _host_local(self.headers):
                self._send("no", codigo=421)
                return
            if self.path.startswith("/estado"):
                self._send(json.dumps(panel_estado(base_dir), ensure_ascii=False),
                           "application/json; charset=utf-8")
            elif self.path.startswith("/informe"):
                act = _activo(base_dir)
                self._al_informe(act)
            elif self.path.startswith("/consola-viva"):
                pagina = (PAGINA.replace("__CSS__", tema.css("profundo"))
                          .replace("__EJES__", json.dumps(EJES, ensure_ascii=False)))
                self._send(pagina)
            elif self.path.endswith("/informe/abrir"):
                trozos = self.path.split("?")[0].split("/")
                self._al_informe(base_dir / trozos[2] / trozos[3]
                                 if len(trozos) > 4 else None)
            elif self.path.startswith("/assets/"):
                # capturas y vídeos de un run: /assets/<slug>/<run>/<ruta>
                trozos = unquote(self.path.split("?")[0]).split("/")[2:]
                if len(trozos) < 3:
                    self._send("no", codigo=404)
                    return
                trozos[-1] = trozos[-1].split("?")[0]
                # La comprobación de antes era inútil: construía `destino` con
                # los mismos trozos de la URL y luego comprobaba que el fichero
                # empezara por él, así que siempre se daba la razón. Con
                # /assets/../../x se salía de base_dir y se servía cualquier
                # fichero del disco. Ahora la base es FIJA y se comprueba
                # contención real, no prefijo de cadena.
                raiz = Path(base_dir).resolve()
                destino = (raiz / trozos[0] / trozos[1]).resolve()
                rel = "/".join(trozos[2:])
                fichero = (destino / rel).resolve()
                if not _dentro(fichero, raiz) or not fichero.exists() or not fichero.is_file():
                    self._send("no", codigo=404)
                    return
                # ?mini=1 -> la version ligera, si hay motor. Si no lo hay, el
                # original: la consola pesa mas, pero no deja de funcionar.
                if "mini=1" in self.path:
                    peque, _motivo = miniaturas.obtener(destino, rel)
                    if peque:
                        self._send(peque.read_bytes(), "image/jpeg")
                        return
                self._fichero(fichero)
            else:
                cuerpo, codigo = pagina_consola(base_dir, self.path)
                self._send(cuerpo, codigo=codigo)

        def do_POST(self):
            if not _host_local(self.headers):
                self._send("{}", "application/json", 421)
                return
            if self.path.startswith("/lanzar"):
                self._send(json.dumps(lanzar(base_dir, self._cuerpo_json()), ensure_ascii=False),
                           "application/json; charset=utf-8")
            elif self.path.startswith("/peticion"):
                import urllib.parse
                n = int(self.headers.get("Content-Length", 0))
                datos = urllib.parse.parse_qs(
                    self.rfile.read(n).decode("utf-8")) if n else {}
                slug = (datos.get("slug") or [""])[0]
                run = (datos.get("run") or [""])[0]
                texto = (datos.get("texto") or [""])[0]
                punto = (datos.get("punto") or ["entre_fases"])[0]
                destino = Path(base_dir) / slug / run
                try:
                    cola.encolar_peticion(destino, texto, punto)
                    codigo = 303
                except (ValueError, OSError):
                    codigo = 303
                self.send_response(codigo)
                self.send_header("Location", f"/run/{slug}/{run}/chat")
                self.end_headers()
            elif self.path.startswith("/parar"):
                self._send(json.dumps(parar(base_dir), ensure_ascii=False),
                           "application/json; charset=utf-8")
            else:
                self._send("{}", "application/json", 404)
    return H


def construir_parser(sub):
    p = sub.add_parser("ui", help="ventana viva + wizard (servidor local)")
    p.add_argument("--base-dir", default="qauto-pruebas")
    p.add_argument("--run-dir", help="(compat) fija un run como activo")
    p.add_argument("--puerto", type=int, default=8765)
    p.set_defaults(func=main)
    return p


def main(args) -> int:
    base = Path(args.base_dir)
    base.mkdir(parents=True, exist_ok=True)
    if getattr(args, "run_dir", None):
        (base / "_cola").mkdir(parents=True, exist_ok=True)
        (base / "_cola" / "_activo.txt").write_text(str(Path(args.run_dir)), encoding="utf-8")
    # ThreadingHTTPServer y no HTTPServer: un navegador abre varias conexiones
    # persistentes a la vez y un servidor de un solo hilo se queda bloqueado.
    servidor = ThreadingHTTPServer(("127.0.0.1", args.puerto), _handler(base))
    print(f"QAuto · consola web en http://127.0.0.1:{args.puerto}  (Ctrl+C para parar)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nconsola cerrada; los runs no se ven afectados")
    return 0
