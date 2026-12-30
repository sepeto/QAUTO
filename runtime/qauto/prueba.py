"""prueba.py — el grabador: una prueba con captura en cada paso y vídeo que se explica solo.

Lo usan los scripts de `<RUN>/tests/`:

    import sys; from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "runtime"))
    from qauto.prueba import Prueba, guarda_lote

    class P(Prueba):
        RUN = Path(__file__).resolve().parents[1]
        URL = "https://ejemplo.com/"

    with P("A-01", titulo="Comprar", hero=True, pasos_bdd=[...], criterio_aceptacion="...") as p:
        p.pg.click("text=Añadir")
        p.paso("Cuando añado un producto", esperado="...", ocurrido="...", ok=True)
    guarda_lote(P.RUN, "lote-a", [p.ficha])

Qué hace por su cuenta:
- una captura por paso, con lo esperado, lo ocurrido y el segundo del vídeo en que EMPIEZA;
- graba siempre y conserva el vídeo si la prueba es hero o no pasa (`video=True` lo guarda siempre);
- en los hero añade portada, rótulo de cada paso, resultado, cursor visible y ritmo pausado. Va en
  una capa aparte (shadow DOM fuera de <body>) que no recibe clics y no sale en las capturas;
- tapa teléfonos y correos en capturas y vídeos sin tocar el texto de la página (`TAPAR = False` lo quita);
- solo deja navegar por el origen de URL y lo que diga PERMITE; VETA manda sobre PERMITE.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

SOLO_MIRAR = bool(os.environ.get("QAUTO_SOLO_MIRAR"))     # lo pone el panel: la web no recibe ningún envío
TAPA = r"""(()=>{ if(!window.Highlight||!CSS.highlights) return
const RE=/(?<![\d.])(?:\+?34[\s.-]?)?[6789]\d(?:[\s.-]?\d){7}(?!\d)|[\w.+-]+@[\w-]+\.[\w.-]+\w/g, h=new Highlight(); CSS.highlights.set('qauto-dato',h)
const s=new CSSStyleSheet(); s.replaceSync('::highlight(qauto-dato){color:transparent;background-color:#8b91a8}'); let pend=0
const mira=()=>{ pend=0; if(!document.body) return; if(!document.adoptedStyleSheets.includes(s)) document.adoptedStyleSheets=[...document.adoptedStyleSheets,s]
 h.clear(); const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT); let n
 while(n=w.nextNode()){ if(n.data.length<6) continue; for(const m of n.data.matchAll(RE)){ const r=document.createRange(); r.setStart(n,m.index); r.setEnd(n,m.index+m[0].length); h.add(r) } }
 for(const i of document.querySelectorAll('input,textarea')){ const si=(i.value||i.placeholder||'').search(RE)>=0; if(si!==!!i.__tapa){ i.__tapa=si; i.style.filter=si?'blur(6px)':'' } } }
window.__qautoTapa=mira; const pide=()=>{ pend||=requestAnimationFrame(mira) }
new MutationObserver(pide).observe(document,{childList:true,subtree:true,characterData:true}); document.addEventListener('input',pide,true); document.addEventListener('DOMContentLoaded',mira) })()"""

DATO = re.compile(r"(?<![\d.])(?:\+?34[\s.-]?)?[6789]\d(?:[\s.-]?\d){7}(?!\d)|[\w.+-]+@[\w-]+\.[\w.-]+\w")

GUIA = r"""(()=>{ if(window.top!==window) return
const CSSG=`:host{all:initial}*{box-sizing:border-box;margin:0}
.r{position:fixed;z-index:2147483646;left:50%;translate:-50% 0;bottom:18px;width:min(860px,calc(100vw - 28px));background:#0b0d1cf2;color:#fff;border-radius:16px;padding:13px 18px;font:500 17px/1.4 "Segoe UI",system-ui,sans-serif;box-shadow:0 18px 50px -12px #000c,0 0 0 1px #ffffff26;display:grid;grid-template-columns:auto 1fr;gap:3px 14px;align-items:center}
.r b{font-size:13px;font-weight:600;color:#aeb8ff;white-space:nowrap}.r p.x{grid-column:2;font-size:15px;color:#c9cde0;font-weight:400}.r.pasa{box-shadow:0 18px 50px -12px #000c,0 0 0 2px #4fe3a3}.r.falla{box-shadow:0 18px 50px -12px #000c,0 0 0 2px #ff7d90}.pasa .e{color:#4fe3a3}.falla .e{color:#ff9aa9}.e{font-weight:700}
.i{position:absolute;left:16px;right:16px;bottom:0;height:3px;border-radius:3px;background:#ffffff1f;overflow:hidden}.i i{display:block;height:100%;background:linear-gradient(90deg,#2fd6f5,#6f7dff,#b45cff);transition:width .5s}
.t{position:fixed;inset:0;z-index:2147483647;background:radial-gradient(90vmax 70vmax at 15% 0,#3a45c9,transparent 65%),radial-gradient(80vmax 60vmax at 95% 10%,#7b2cc4,transparent 60%),#070811;color:#fff;display:grid;place-content:center;gap:18px;padding:9vw;font-family:"Segoe UI",system-ui,sans-serif;transition:opacity .4s}
.t h1{font-size:clamp(28px,4.6vw,60px);line-height:1.12;letter-spacing:-.02em;max-width:18ch;text-wrap:balance}.t p{font-size:clamp(17px,1.7vw,23px);line-height:1.45;color:#dfe2f4;max-width:50ch}
.c{position:fixed;z-index:2147483647;left:-60px;top:-60px;width:26px;height:26px;margin:-13px;border-radius:50%;background:#6f7dff66;border:2.5px solid #fff;box-shadow:0 0 0 1.5px #10142e,0 4px 14px #0008;transition:left .16s,top .16s}
.o{position:fixed;z-index:2147483647;width:20px;height:20px;margin:-10px;border-radius:50%;border:4px solid #b45cff;animation:o .9s ease-out forwards}@keyframes o{to{transform:scale(5);opacity:0}}
@media(max-width:600px){.r{bottom:auto;top:8px;padding:10px 14px 12px;font-size:15px}.r p.x{font-size:13.5px}.r b{grid-column:1/-1}.r p{grid-column:1/-1!important}}`
let raiz
const monta=()=>{ if(!raiz){ const a=document.createElement('qauto-guia'); a.style.cssText='position:fixed;z-index:2147483647;pointer-events:none;inset:0 auto auto 0;width:0;height:0'; raiz=a.attachShadow({mode:'open'}); raiz.__a=a; const s=document.createElement('style'); s.textContent=CSSG; raiz.append(s); const c=document.createElement('div'); c.className='c'; raiz.append(c) } if(!raiz.__a.isConnected&&document.documentElement) document.documentElement.append(raiz.__a) }
window.__qautoGuia=g=>{ monta(); raiz.querySelectorAll('.r,.t').forEach(x=>x.remove()); if(!g) return
 if(g.portada){ const t=document.createElement('div'); t.className='t'; const h=document.createElement('h1'); h.textContent=g.titulo; const p=document.createElement('p'); p.textContent=g.criterio||''; t.append(h,p); raiz.append(t); return }
 const r=document.createElement('div'); r.className='r '+(g.estado||''); const b=document.createElement('b'); b.textContent=`${g.n} de ${g.total}`; const p=document.createElement('p'); p.textContent=g.paso; r.append(b,p)
 if(g.estado){ const x=document.createElement('p'); x.className='x'; const e=document.createElement('span'); e.className='e'; e.textContent=g.estado==='pasa'?'✓ Correcto. ':g.estado==='falla'?'✗ Falla. ':'Sin evaluar. '; x.append(e,g.texto); r.append(x) }
 const i=document.createElement('div'); i.className='i'; const j=document.createElement('i'); j.style.width=100*(g.n-(g.estado?0:1))/g.total+'%'; i.append(j); r.append(i); raiz.append(r) }
const mueve=v=>{ monta(); const c=raiz.querySelector('.c'); c.style.left=v.clientX+'px'; c.style.top=v.clientY+'px' }
addEventListener('pointermove',mueve,true); addEventListener('pointerdown',v=>{ mueve(v); const o=document.createElement('div'); o.className='o'; o.style.left=v.clientX+'px'; o.style.top=v.clientY+'px'; raiz.append(o); setTimeout(()=>o.remove(),950) },true)
const pide=()=>window.__qautoEstado().then(g=>window.__qautoGuia(g)).catch(()=>{}); document.documentElement?pide():addEventListener('DOMContentLoaded',pide); addEventListener('DOMContentLoaded',()=>raiz&&monta()) })()"""


class Prueba:
    """Una prueba de navegador. Se hereda para añadir los atajos propios de cada web."""
    RUN: Path = Path(".")
    URL = ""
    ENTRADA = r"(?!)"        # con «solo mirar», la única dirección a la que se puede enviar: la de iniciar sesión
    PERMITE = r"(?!)"        # expresión con otros orígenes permitidos (fuentes, CDN…)
    VETA = r"(?!)"           # lo que nunca se llama, aunque sea del mismo origen
    GUION = ""               # JavaScript propio que se carga antes que la página
    TAPAR = True
    PAUSA_PORTADA, PAUSA_PASO, LENTO = 2800, 2300, 260      # ms, solo en los hero

    def __init__(self, test, movil=False, video=False, tema=None, **ficha):
        self.test, self.movil, self.video, self.tema = test, movil, video, tema
        self.ficha = {"test": test, "veredicto": "no_evaluado", "tipo": "e2e", "evidencia": [], "juicio": None, **ficha}
        self.hero = bool(ficha.get("hero"))
        self.bloqueadas, self.errores, self._guia = [], [], None

    def __enter__(self):
        from playwright.sync_api import sync_playwright
        self._tmp = self.RUN / "videos" / "_tmp" / self.test
        self._pw = sync_playwright().start()
        self._b = self._pw.chromium.launch(slow_mo=self.LENTO if self.hero else 0)
        v = {"width": 390, "height": 844} if self.movil else {"width": 1440, "height": 900}
        o = {"is_mobile": True, "has_touch": True, "device_scale_factor": 2} if self.movil else {}
        if self.tema:
            o["color_scheme"] = self.tema
        # los hero, a tamaño real; el resto, más pequeño para que no pese
        tam = v if self.hero or self.movil else {"width": 960, "height": 600}
        self.ctx = self._b.new_context(locale="es-ES", timezone_id="Europe/Madrid", viewport=v,
                                       record_video_dir=str(self._tmp), record_video_size=tam, **o)
        for js in (self.GUION, TAPA if self.TAPAR else "", GUIA if self.hero else ""):
            if js:
                self.ctx.add_init_script(js)
        if self.hero:
            self._guia = {"portada": True, "titulo": self.ficha.get("titulo") or self.test,
                          "criterio": self.ficha.get("criterio_aceptacion")}
            self.ctx.expose_function("__qautoEstado", lambda: self._guia)
        self.ctx.route("**/*", self._filtro)
        self.t0 = self._t = time.time()
        self.pg = self.ctx.new_page()
        self._pg0 = self.pg
        self.pg.set_default_timeout(10000)
        self.pg.on("pageerror", lambda e: self.errores.append(str(e)))
        self.pg.on("console", lambda m: self.errores.append(m.text) if m.type == "error" else None)
        if self.hero:       # la portada ya sobre la página en blanco, para no empezar con un vacío
            self.pg.evaluate("()=>{" + GUIA + "}")
            self._pinta()
        self.abrir()
        if self.hero:
            self.pg.wait_for_timeout(self.PAUSA_PORTADA)
            self._anuncia()
        self._t = time.time()
        return self

    def _filtro(self, route):
        u = route.request.url
        o = urlsplit(self.URL)
        propio = u == f"{o.scheme}://{o.netloc}" or u.startswith((f"{o.scheme}://{o.netloc}/", "data:", "blob:", "about:"))
        envio = SOLO_MIRAR and route.request.method not in ("GET", "HEAD", "OPTIONS") and not re.search(self.ENTRADA, u)
        if envio or re.search(self.VETA, u) or not (propio or re.match(self.PERMITE, u)):
            self.bloqueadas.append(u)
            return route.abort()
        return route.continue_()

    def abrir(self):
        """Carga la web. Si necesita más espera, amplíalo en tu clase."""
        self.pg.goto(self.URL, wait_until="domcontentloaded")
        self.pg.wait_for_timeout(1200)

    # ── la guía de los vídeos hero ──
    def _pinta(self):
        if self.TAPAR and self._guia:       # el rótulo tampoco enseña el dato que se tapa en la página
            self._guia = {k: DATO.sub("•••", v) if isinstance(v, str) else v for k, v in self._guia.items()}
        self.pg.evaluate("g=>window.__qautoGuia&&window.__qautoGuia(g)", self._guia)

    def _anuncia(self):
        """Rótulo del paso que viene, para que se vea mientras ocurre."""
        L, n = self.ficha.get("pasos_bdd") or [], len(self.ficha["evidencia"])
        self._guia = {"n": n + 1, "total": len(L), "paso": L[n]} if n < len(L) else None
        self._pinta()

    def paso(self, paso, esperado, ocurrido, ok, completa=False):
        """ok: True, False o None (sin evaluar). Hace la captura y anota dónde empieza en el vídeo."""
        n = len(self.ficha["evidencia"]) + 1
        rel = f"capturas/{self.test}-{n}.png"
        (self.RUN / "capturas").mkdir(exist_ok=True)
        estado = {True: "pasa", False: "falla", None: "no_evaluado"}[ok if ok is None else bool(ok)]
        self.foto(self.RUN / rel, full_page=completa)
        self.ficha["evidencia"].append({"paso": paso, "captura": rel, "t_video": round(self._t - self.t0, 1),
                                        "esperado": esperado, "ocurrido": str(ocurrido), "estado": estado})
        print(f"[{self.test}] {({'pasa': 'OK', 'falla': 'FALLA'}).get(estado, '?')} {paso} -> {ocurrido}")
        if self.hero:
            total = max(len(self.ficha.get("pasos_bdd") or []), n)
            self._guia = {"n": n, "total": total, "paso": paso, "estado": estado, "texto": str(esperado)}
            self._pinta()
            self.pg.wait_for_timeout(self.PAUSA_PASO)
            self._t = time.time()
            self._anuncia()
            if n == len(self.ficha.get("pasos_bdd") or []) and self.pg is self._pg0:
                # el vídeo acaba en su último paso; lo que siga (limpiar, medir) va en otra pestaña
                self.pg = self.ctx.new_page()
                self.pg.set_default_timeout(10000)
                self._pg0.close()
                self.abrir()
        else:
            self._t = time.time()

    def foto(self, ruta, **k):
        """Captura sin la guía y con los datos personales tapados."""
        if self.TAPAR:
            self.pg.evaluate("()=>window.__qautoTapa&&window.__qautoTapa()")
        self.pg.screenshot(path=str(ruta), style="qauto-guia{display:none!important}", **k)

    def __exit__(self, tipo, exc, tb):
        v = self._pg0.video
        self.ctx.close()
        est = [e["estado"] for e in self.ficha["evidencia"]]
        if exc is None and est:
            self.ficha["veredicto"] = "falla" if "falla" in est else "pasa" if "pasa" in est else "no_evaluado"
        guarda = self.video or self.hero or self.ficha["veredicto"] != "pasa"
        if guarda and v:
            rel = f"videos/{self.test}.webm"
            shutil.move(v.path(), self.RUN / rel)
            self.ficha["video"] = rel
        else:
            for e in self.ficha["evidencia"]:
                e["t_video"] = None
        self._b.close()
        self._pw.stop()
        shutil.rmtree(self._tmp, ignore_errors=True)
        if self.bloqueadas:
            print("  peticiones cortadas:", sorted(set(self.bloqueadas))[:4])
        return False


def guarda_lote(run, lote, fichas):
    """Escribe `_parcial/<lote>.json` sin perder las fichas de otras ejecuciones."""
    f = Path(run) / "_parcial" / f"{lote}.json"
    f.parent.mkdir(exist_ok=True)
    d = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"esquema": 4, "resultados": []}
    nuevos = {x["test"] for x in fichas}
    d["resultados"] = [x for x in d["resultados"] if x["test"] not in nuevos] + list(fichas)
    f.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def problemas_de_evidencia(run_dir, resultados, journeys=()) -> list[str]:
    """La regla de la casa: cada paso con su captura en disco; cada hero y cada fallo, con su vídeo."""
    run, out = Path(run_dir), []
    hero = {j["id"] for j in journeys if j.get("hero")}
    for r in resultados:
        if r.get("tipo") not in ("e2e", "mixto") or r.get("veredicto") == "no_evaluado":
            continue
        ev, t = r.get("evidencia") or [], r["test"]
        faltan = [str(i) for i, e in enumerate(ev, 1) if not (e.get("captura") and (run / e["captura"]).is_file())]
        if faltan or not ev:
            out.append(f"«{t}»: sin captura en el paso {', '.join(faltan) or '1'}")
        if len(ev) < len(r.get("pasos_bdd") or []):
            out.append(f"«{t}»: {len(r['pasos_bdd'])} pasos y solo {len(ev)} con evidencia")
        es_hero = r.get("hero") or t in hero
        if es_hero or r["veredicto"] == "falla":
            por = "es hero" if es_hero else "falla"
            if not (r.get("video") and (run / r["video"]).is_file()):
                out.append(f"«{t}»: {por} y no tiene vídeo")
            elif any(e.get("t_video") is None for e in ev):
                out.append(f"«{t}»: {por} y hay pasos sin su segundo del vídeo")
    if hero - {r["test"] for r in resultados}:
        out.append(f"hero sin probar: {', '.join(sorted(hero - {r['test'] for r in resultados}))}")
    return out


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
