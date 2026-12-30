"""relato.py — el informe legible: pocas ideas claras, flujos contados y evidencia en vídeo.

El dashboard (`index.html`) enseña TODO lo que midió el run. Este informe enseña
lo que una persona necesita entender: qué funciona, qué no, por qué y dónde verlo.

Fuentes, todas del run:

  · `relato.json`   — la narrativa (veredicto, ideas clave, flujos, hallazgos
                      agrupados). La escribe un agente siguiendo el skill
                      `qauto-informe`; el código no inventa texto.
  · `resultados.json` o `_parcial/*.json` — fichas de los hero: vídeo y
                      `t_video` de cada paso → capítulos del reproductor.
  · `auditoria.json` — estado de refutación de cada hallazgo (fase 5).
  · `estado.json`   — fases y degradaciones.

Salida: `<RUN>/informe/` autocontenida (index.html + img/ + video/), y
`informe/artifact.html`, la misma página sin envoltorio para publicarla.

Regla 6 también aquí: si falta un dato, la página lo dice; nunca lo rellena.

`relato.json` tiene contrato (`contracts/relato.schema.json`) y se escribe
con `python -m qauto artefacto --nombre relato`. El Director lo exige en la
fase 6 y lo regenera definitivo (`provisional: false`) en la 8. Durante el run,
`python -m qauto relato --run-dir R --provisional` regenera un informe
provisional aunque todavía no haya relato: los huecos se declaran ⚪.
"""
from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
from pathlib import Path

E = lambda x: html.escape("" if x is None else str(x), quote=True)  # noqa: E731

ESTADOS = {"pasa": ("✓", "Pasa"), "aviso": ("⚠", "Con reservas"), "falla": ("✗", "Falla"),
           "pend": ("·", "Pendiente"), "no_evaluado": ("⚪", "No evaluado")}
REFUT = {"verificado": "Verificado", "inferido": "Inferido", "retirado": "Retirado",
         "sin_refutar": "Pendiente de refutar"}


def _leer(run: Path, nombre: str):
    p = run / nombre
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def _fichas(run: Path) -> dict:
    """Fichas de test por id: resultados.json manda; si no existe, los parciales."""
    out = {}
    fuentes = [run / "resultados.json"] if (run / "resultados.json").exists() \
        else sorted((run / "_parcial").glob("*.json"))
    for f in fuentes:
        try:
            for t in json.loads(f.read_text(encoding="utf-8")).get("resultados", []):
                out[t["test"]] = t
        except (ValueError, KeyError):
            continue
    return out


def _refutaciones(run: Path) -> dict:
    aud = _leer(run, "auditoria.json") or {}
    return {h["id"]: h.get("refutacion") or {} for h in aud.get("hallazgos", [])}


class _Assets:
    """Copia al informe solo lo que se enseña; comprime vídeo si hay ffmpeg."""

    def __init__(self, run: Path, dest: Path):
        self.run, self.dest = run, dest
        self.ffmpeg = shutil.which("ffmpeg")
        self.publicados: list[str] = []

    def img(self, rel: str) -> str | None:
        src = self.run / rel
        if not src.exists():
            return None
        nombre = "img/" + rel.replace("/", "__")
        (self.dest / "img").mkdir(parents=True, exist_ok=True)
        if not (self.dest / nombre).exists():
            shutil.copy(src, self.dest / nombre)
        self.publicados.append(nombre)
        return nombre

    def video(self, rel: str) -> str | None:
        src = self.run / rel
        if not src.exists():
            return None
        (self.dest / "video").mkdir(parents=True, exist_ok=True)
        if self.ffmpeg:
            nombre = "video/" + src.stem + ".mp4"
            out = self.dest / nombre
            if not out.exists():
                subprocess.run([self.ffmpeg, "-loglevel", "error", "-y", "-i", str(src),
                                "-vf", "scale=1280:-2,fps=12", "-c:v", "libx264",
                                "-preset", "veryfast", "-crf", "34", "-an",
                                "-movflags", "+faststart", str(out)], check=True)
        else:
            nombre = "video/" + src.name
            if not (self.dest / nombre).exists():
                shutil.copy(src, self.dest / nombre)
        self.publicados.append(nombre)
        return nombre


def _chip(estado: str, texto: bool = False) -> str:
    ico, nombre = ESTADOS.get(estado, ESTADOS["pend"])
    return f'<span class="chip {E(estado)}" title="{E(nombre)}">{ico}{" " + E(nombre) if texto else ""}</span>'


def _pasos_de(ficha: dict) -> dict:
    """Agrupa la evidencia por número de paso ('3. …') → capítulo y capturas."""
    pasos: dict[str, dict] = {}
    for ev in ficha.get("evidencia", []):
        m = re.match(r"\s*(\d+)\.", ev.get("paso", ""))
        if not m:
            continue
        p = pasos.setdefault(m.group(1), {"t": ev.get("t_video"), "capturas": []})
        if p["t"] is None:
            p["t"] = ev.get("t_video")
        p["capturas"].append((ev.get("captura"), re.sub(r"^\s*\d+\.\s*", "", ev.get("paso", ""))))
    return pasos


def _miniaturas(assets: _Assets, capturas, maximo=4) -> str:
    out = []
    for rel, pie in capturas[-maximo:]:
        src = assets.img(rel) if rel else None
        if src:
            out.append(f'<figure><button class="zoom" data-src="{E(src)}" aria-label="Ampliar: {E(pie)}">'
                       f'<img src="{E(src)}" alt="{E(pie)}" loading="lazy"></button><figcaption>{E(pie)}</figcaption></figure>')
    return f'<div class="minis">{"".join(out)}</div>' if out else ""


def _tab_resumen(r: dict, fichas: dict) -> str:
    v = r.get("veredicto", {})
    ideas = "".join(
        f'<article class="idea {E(i.get("estado"))}"><h3>{_chip(i.get("estado"))} {E(i["titulo"])}</h3><p>{E(i["texto"])}</p></article>'
        for i in r.get("ideas_clave", []))
    heros = [f for f in r.get("flujos", [])]
    cuenta = {k: 0 for k in ESTADOS}
    for f in heros:
        cuenta[_estado_flujo(f)] += 1
    parr = "".join(f"<p>{E(p)}</p>" for p in v.get("parrafos", []))
    return f"""
<section class="veredicto {E(v.get('estado'))}">
  <p class="eyebrow">Veredicto</p>
  <h2>{E(v.get('frase'))}</h2>
  {parr}
  <p class="cifras"><b>{len(heros)}</b> flujos completos probados · <b>{cuenta['falla']}</b> fallan · <b>{cuenta['aviso']}</b> con reservas · <b>{cuenta['pasa']}</b> pasan</p>
</section>
<h2 class="sec">Ideas clave</h2>
<div class="ideas">{ideas}</div>"""


def _estado_flujo(f: dict) -> str:
    est = [p.get("estado") for p in f.get("pasos", {}).values()]
    return "falla" if "falla" in est else "aviso" if "aviso" in est else "pasa" if est else "pend"


def _tab_flujos(r: dict, fichas: dict, assets: _Assets) -> str:
    nombres = r.get("pasos_hero", {})
    flujos = r.get("flujos", [])
    # Matriz URL × paso: dónde cae cada flujo, de un vistazo.
    cab = "".join(f"<th>{E(n)}</th>" for n in nombres.values())
    filas = ""
    for f in flujos:
        celdas = "".join(f'<td>{_chip(f["pasos"].get(k, {}).get("estado", "pend"))}</td>' for k in nombres)
        filas += f'<tr><th scope="row"><a href="#f-{E(f["test"])}" class="ir" data-flujo="{E(f["test"])}">{E(f["nombre"])}</a></th>{celdas}</tr>'
    matriz = f'<div class="tw"><table class="matriz"><thead><tr><th></th>{cab}</tr></thead><tbody>{filas}</tbody></table></div>'

    selector = "".join(
        f'<button class="pill" data-flujo="{E(f["test"])}">{_chip(_estado_flujo(f))} {E(f["nombre"])}</button>' for f in flujos)
    bloques = ""
    for i, f in enumerate(flujos):
        ficha = fichas.get(f["test"], {})
        evid = _pasos_de(ficha)
        vid = assets.video(ficha["video"]) if ficha.get("video") else None
        caps = ""
        pasos_html = ""
        for k, nombre in nombres.items():
            p = f["pasos"].get(k, {})
            ev = evid.get(k, {})
            t = ev.get("t")
            boton = (f'<button class="cap" data-t="{t}" aria-label="Ver en el vídeo">▶ {int(t)//60}:{int(t)%60:02d}</button>'
                     if (vid and t is not None) else "")
            if vid and t is not None:
                caps += f'<li><button class="cap" data-t="{t}">{int(t)//60}:{int(t)%60:02d}</button> {E(nombre)}</li>'
            det = p.get("detalle")
            minis = _miniaturas(assets, ev.get("capturas", []))
            cuerpo = (f"<p>{E(det)}</p>" if det else "") + minis
            plegable = f'<details><summary>Detalle y capturas</summary>{cuerpo}</details>' if cuerpo else ""
            pasos_html += f"""<li class="paso {E(p.get('estado', 'pend'))}">
  <div class="paso-cab">{_chip(p.get('estado', 'pend'))}<h4><span class="num">{E(k)}</span> {E(nombre)}</h4>{boton}</div>
  <p class="idea-paso">{E(p.get('idea', 'Sin datos de este paso.'))}</p>{plegable}</li>"""
        video = (f'<video controls preload="metadata" src="{E(vid)}"></video><ol class="capitulos">{caps}</ol>'
                 if vid else '<p class="hueco">⚪ Este flujo no tiene vídeo en el run.</p>')
        bloques += f"""
<article class="flujo" id="f-{E(f['test'])}" data-flujo="{E(f['test'])}" {'hidden' if i else ''}>
  <header><h3>{_chip(_estado_flujo(f), True)} {E(f['nombre'])}</h3>
  <p class="url">{E(f.get('url'))}</p><p class="resumen">{E(f.get('resumen'))}</p></header>
  <div class="flujo-cuerpo"><div class="reproductor">{video}</div><ol class="pasos">{pasos_html}</ol></div>
</article>"""
    return f"""
<h2 class="sec">Dónde cae cada flujo</h2>
<p class="lead">Cada fila es una URL recorrida de principio a fin. Pulsa una para ver el flujo contado paso a paso, con su vídeo.</p>
{matriz}
<h2 class="sec">Flujos paso a paso</h2>
<div class="pills" role="tablist">{selector}</div>
{bloques}"""


def _tab_hallazgos(r: dict, refut: dict, assets: _Assets) -> str:
    out = ""
    orden = {"critica": 0, "alta": 1, "media": 2, "baja": 3}
    for g in r.get("grupos_hallazgos", []):
        items = ""
        for h in sorted(g.get("items", []), key=lambda x: orden.get(x.get("severidad"), 9)):
            rf = refut.get(h["id"], {})
            est = rf.get("estado") or "sin_refutar"
            imgs = [(rel, rel.split("/")[-1]) for rel in h.get("evidencia", [])
                    if rel.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))]
            ev_html = _miniaturas(assets, imgs, 6) + "".join(
                f'<p class="ruta">📎 {E(rel)}</p>' for rel in h.get("evidencia", [])
                if not rel.lower().endswith((".png", ".jpg", ".jpeg", ".webp")))
            votos = "".join(
                f'<li><b>{E(v.get("lente"))}</b> · {"refuta" if v.get("refuta") else "sostiene"} — {E(v.get("argumento"))}</li>'
                for v in rf.get("refutadores", []))
            votos_html = f'<h5>Qué dijo el Abogado del Diablo</h5><ul class="votos">{votos}</ul>' if votos else ""
            motivo = f'<p class="motivo">Motivo de retirada: {E(rf.get("motivo_de_retirada"))}</p>' if rf.get("motivo_de_retirada") else ""
            items += f"""<details class="hallazgo {E(est)}">
  <summary><span class="sev {E(h.get('severidad'))}">{E(h.get('severidad'))}</span>
  <span class="h-tit"><b>{E(h['titulo'])}</b><span>{E(h.get('idea'))}</span></span>
  <span class="refut {E(est)}">{E(REFUT.get(est, est))}</span></summary>
  <div class="h-cuerpo">{f"<p>{E(h['detalle'])}</p>" if h.get('detalle') else ''}{ev_html}{votos_html}{motivo}</div></details>"""
        out += f'<section class="grupo"><h2 class="sec">{E(g["tema"])}</h2><p class="lead">{E(g.get("idea"))}</p>{items}</section>'
    return out or '<p class="hueco">⚪ Todavía no hay hallazgos agrupados.</p>'


def _degradaciones(est: dict) -> list[str]:
    """Las degradaciones del run: las vivas y las de cada fase, sin repetir.

    antes se leía una clave `degradaciones` que estado.json nunca tuvo (se llama
    `degradaciones_vivas`), así que la lista salía siempre vacía.
    """
    out: list[str] = []
    for d in list(est.get("degradaciones_vivas") or []) + list(est.get("degradaciones") or []):
        if d and d not in out:
            out.append(d)
    for k, f in (est.get("fases") or {}).items():
        for d in ((f.get("degradaciones") or []) if isinstance(f, dict) else []):
            t = f"Fase {k}: {d}"
            if t not in out:
                out.append(t)
    return out


def _tab_cobertura(run: Path, fichas: dict) -> str:
    est = _leer(run, "estado.json") or {}
    cuenta = {"pasa": 0, "falla": 0, "no_evaluado": 0}
    for t in fichas.values():
        cuenta[t.get("veredicto", "no_evaluado")] = cuenta.get(t.get("veredicto", "no_evaluado"), 0) + 1
    fases = ""
    for k, f in (est.get("fases") or {}).items():
        e = f.get("estado", "pendiente") if isinstance(f, dict) else f
        mapa = {"completada": "pasa", "fallida": "falla", "en_curso": "aviso"}
        fases += f'<li>{_chip(mapa.get(e, "pend"))} Fase {E(k)} <span class="m">{E(e)}</span></li>'
    degr = "".join(f"<li>⚪ {E(d)}</li>" for d in _degradaciones(est))
    total = sum(cuenta.values())
    return f"""
<h2 class="sec">Qué se probó</h2>
<p class="lead">{total} pruebas con vídeo: <b>{cuenta['pasa']}</b> pasan, <b>{cuenta['falla']}</b> fallan, <b>{cuenta.get('no_evaluado', 0)}</b> sin evaluar. Cada fallo se repitió antes de darlo por bueno.</p>
<div class="dos"><div><h3>Fases del run</h3><ul class="fases">{fases or '<li class="m">Sin estado.json</li>'}</ul></div>
<div><h3>Lo que no se pudo medir</h3><ul class="fases">{degr or '<li class="m">Ninguna degradación declarada.</li>'}</ul>
<h3>Cómo leer las etiquetas</h3><p><span class="refut verificado">Verificado</span> nadie lo pudo tumbar · <span class="refut inferido">Inferido</span> se sostiene con reservas · <span class="refut retirado">Retirado</span> se cayó y no puntúa · <span class="refut sin_refutar">Pendiente de refutar</span> aún sin revisar.</p></div></div>"""


CSS = """
:root{--bg:#f4f5f9;--fg:#141735;--card:#ffffff;--soft:#eceef6;--ac:#1d2a9c;--m:#5d6278;--line:#dfe2ee;
--ok:#1b7a43;--warn:#a96500;--fail:#bf1f2c;--pend:#9095aa;
--disp:'Archivo',system-ui,sans-serif;--body:'IBM Plex Sans',system-ui,sans-serif;--mono:'IBM Plex Mono',ui-monospace,monospace}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#0e1124;--fg:#e6e8f5;--card:#171b36;--soft:#1f2447;--ac:#9fb0ff;--m:#a0a6bf;--line:#2b3160;--ok:#4cc27e;--warn:#f0a53a;--fail:#ff6b74;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#0e1124;--fg:#e6e8f5;--card:#171b36;--soft:#1f2447;--ac:#9fb0ff;--m:#a0a6bf;--line:#2b3160;--ok:#4cc27e;--warn:#f0a53a;--fail:#ff6b74;color-scheme:dark}
:root[data-p="b"]{--ac:#d4001a}:root[data-p="c"]{--ac:#0d7f73}
*{box-sizing:border-box} [hidden]{display:none!important}
body{margin:0;font:16px/1.6 var(--body);background:var(--bg);color:var(--fg)}
.wrap{max-width:1180px;margin:0 auto;padding-block:20px 60px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
h1,h2,h3,h4{font-family:var(--disp);text-wrap:balance;line-height:1.25;margin:0}
.top{display:flex;justify-content:space-between;align-items:flex-end;gap:16px;flex-wrap:wrap;margin-bottom:18px}
.top h1{font-size:clamp(1.6rem,3vw,2.2rem);color:var(--ac)} .m,.sub{color:var(--m)} .sub{margin:4px 0 0}
.prov{display:inline-block;background:var(--warn);color:#fff;border-radius:999px;padding:1px 10px;font-size:.75rem;letter-spacing:.06em;text-transform:uppercase;margin-left:6px;vertical-align:middle}
.ctl{display:flex;gap:6px;align-items:center;font-size:.85rem;color:var(--m)}
button{font:inherit;color:inherit;cursor:pointer}
.ctl button,.pill{border:1px solid var(--line);background:var(--card);border-radius:8px;padding:4px 10px}
button:focus-visible,summary:focus-visible,a:focus-visible{outline:3px solid var(--ac);outline-offset:2px}
nav.tabs{display:flex;gap:4px;border-bottom:2px solid var(--line);margin-bottom:24px;overflow-x:auto;position:sticky;top:env(safe-area-inset-top,0px);background:var(--bg);z-index:5}
nav.tabs a{padding:10px 16px;text-decoration:none;color:var(--m);font-family:var(--disp);font-weight:600;border-bottom:3px solid transparent;margin-bottom:-2px;white-space:nowrap}
nav.tabs a[aria-selected="true"]{color:var(--ac);border-color:var(--ac)}
.sec{font-size:1.3rem;margin:34px 0 8px} .lead{margin:0 0 16px;color:var(--m);max-width:70ch}
.eyebrow{text-transform:uppercase;letter-spacing:.1em;font-size:.75rem;color:var(--m);margin:0 0 6px}
.veredicto{background:var(--card);border:1px solid var(--line);border-left:6px solid var(--pend);border-radius:12px;padding:22px 26px}
.veredicto.falla{border-left-color:var(--fail)}.veredicto.aviso{border-left-color:var(--warn)}.veredicto.pasa{border-left-color:var(--ok)}
.veredicto h2{font-size:clamp(1.25rem,2.4vw,1.6rem);margin-bottom:10px} .veredicto p{max-width:72ch;margin:8px 0}
.cifras{color:var(--m);font-variant-numeric:tabular-nums}
.ideas{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:14px}
.idea{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px 18px}
.idea h3{font-size:1.02rem;display:flex;gap:8px;align-items:flex-start} .idea p{margin:8px 0 0;color:var(--fg)}
.chip{display:inline-flex;align-items:center;justify-content:center;min-width:24px;height:24px;padding:0 6px;border-radius:7px;font-weight:700;font-size:.85rem;color:#fff;flex:none;background:var(--pend)}
.chip.pasa{background:var(--ok)}.chip.aviso{background:var(--warn)}.chip.falla{background:var(--fail)}
.tw{overflow-x:auto;background:var(--card);border:1px solid var(--line);border-radius:12px}
table.matriz{border-collapse:collapse;width:100%;font-size:.9rem}
.matriz th,.matriz td{padding:10px 8px;border-bottom:1px solid var(--line);text-align:center}
.matriz thead th{font-family:var(--disp);font-size:.78rem;color:var(--m);font-weight:600;vertical-align:bottom}
.matriz tbody th{text-align:left;white-space:nowrap} .matriz a{color:var(--ac);text-decoration:none;font-weight:600}
.pills{display:flex;gap:8px;flex-wrap:wrap;margin:6px 0 18px}
.pill{display:inline-flex;gap:8px;align-items:center;padding:7px 12px}
.pill[aria-pressed="true"]{border-color:var(--ac);box-shadow:inset 0 0 0 1px var(--ac);color:var(--ac);font-weight:600}
.flujo>header{margin-bottom:16px} .flujo h3{font-size:1.35rem;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.url{font-family:var(--mono);font-size:.82rem;color:var(--m);word-break:break-all;margin:6px 0}
.resumen{max-width:72ch;margin:6px 0 0}
.flujo-cuerpo{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:22px;align-items:start}
@media (max-width:900px){.flujo-cuerpo{grid-template-columns:1fr}}
.reproductor{position:sticky;top:60px;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:10px}
@media (max-width:900px){.reproductor{position:static}}
video{width:100%;border-radius:8px;background:#000;display:block}
.capitulos{list-style:none;margin:10px 0 0;padding:0;display:grid;gap:2px;font-size:.88rem}
.capitulos li{display:flex;gap:8px;align-items:center}
.cap{border:1px solid var(--line);background:var(--soft);border-radius:6px;padding:1px 8px;font-family:var(--mono);font-size:.8rem;font-variant-numeric:tabular-nums}
.pasos{list-style:none;margin:0;padding:0;display:grid;gap:10px}
.paso{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 14px}
.paso.falla{border-color:color-mix(in srgb,var(--fail) 45%,var(--line))}
.paso-cab{display:flex;gap:10px;align-items:center} .paso-cab h4{font-size:1rem;flex:1;min-width:0}
.num{color:var(--m);font-family:var(--mono);font-weight:400;margin-right:4px}
.idea-paso{margin:6px 0 0}
details summary{cursor:pointer;color:var(--ac);font-size:.9rem;margin-top:6px}
details p{margin:8px 0;max-width:70ch}
.minis{display:grid;grid-template-columns:repeat(auto-fill,minmax(140px,1fr));gap:8px;margin-top:8px}
.minis figure{margin:0} .minis figcaption{font-size:.75rem;color:var(--m);margin-top:3px}
.zoom{padding:0;border:1px solid var(--line);border-radius:8px;background:var(--soft);display:block;width:100%}
.zoom img{display:block;width:100%;height:110px;object-fit:cover;object-position:top;border-radius:7px}
.grupo{margin-bottom:10px}
.hallazgo{background:var(--card);border:1px solid var(--line);border-radius:12px;margin:10px 0;padding:0}
.hallazgo summary{display:flex;gap:12px;align-items:center;padding:14px 16px;color:var(--fg);margin:0;list-style:none}
.hallazgo summary::-webkit-details-marker{display:none}
.hallazgo summary::after{content:"▸";color:var(--m);margin-left:4px;transition:transform .15s}
.hallazgo[open] summary::after{transform:rotate(90deg)}
.h-tit{flex:1;min-width:0;display:grid} .h-tit span{color:var(--m);font-size:.92rem}
.h-cuerpo{padding:0 16px 14px 16px;border-top:1px solid var(--line)}
.sev{font-size:.72rem;text-transform:uppercase;letter-spacing:.06em;border-radius:999px;padding:2px 9px;color:#fff;background:var(--pend);flex:none}
.sev.critica,.sev.alta{background:var(--fail)}.sev.media{background:var(--warn)}
.refut{font-size:.75rem;border-radius:999px;padding:2px 9px;border:1px solid var(--line);color:var(--m);white-space:nowrap;flex:none}
.refut.verificado{border-color:var(--ok);color:var(--ok)}.refut.inferido{border-color:var(--warn);color:var(--warn)}.refut.retirado{text-decoration:line-through}
.hallazgo.retirado{opacity:.7}
.votos{padding-left:18px;font-size:.9rem} .votos li{margin:4px 0} h5{margin:12px 0 4px;font-family:var(--disp)}
.ruta{font-family:var(--mono);font-size:.8rem;color:var(--m);margin:6px 0;word-break:break-all}
.dos{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr));gap:24px}
.dos h3{font-size:1.05rem;margin:10px 0 6px} .fases{list-style:none;padding:0;margin:0} .fases li{padding:6px 0;border-bottom:1px solid var(--line)}
.hueco{background:var(--soft);border-radius:8px;padding:10px 14px;color:var(--m)}
#lb{position:fixed;inset:0;background:rgba(5,7,20,.86);display:flex;align-items:center;justify-content:center;padding:max(16px,env(safe-area-inset-top,0px)) max(16px,env(safe-area-inset-right,0px)) max(16px,env(safe-area-inset-bottom,0px)) max(16px,env(safe-area-inset-left,0px));z-index:20}
#lb img{max-width:100%;max-height:100%;border-radius:8px;background:#fff}
#lb button{position:absolute;top:calc(12px + env(safe-area-inset-top,0px));right:calc(12px + env(safe-area-inset-right,0px));background:#fff;color:#000;border:0;border-radius:8px;padding:6px 12px}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
"""

JS = """
(function(){
var tabs=[].slice.call(document.querySelectorAll('nav.tabs a'));
function abrir(id){var ok=tabs.some(function(a){return a.dataset.tab===id});if(!ok)id=tabs[0].dataset.tab;
 tabs.forEach(function(a){var on=a.dataset.tab===id;a.setAttribute('aria-selected',on);document.getElementById('t-'+a.dataset.tab).hidden=!on;});}
tabs.forEach(function(a){a.addEventListener('click',function(e){e.preventDefault();abrir(a.dataset.tab);try{history.replaceState(null,'','#'+a.dataset.tab)}catch(_){}});});
abrir((location.hash||'').slice(1));
var pills=[].slice.call(document.querySelectorAll('.pill'));
function flujo(id){pills.forEach(function(p){p.setAttribute('aria-pressed',p.dataset.flujo===id)});
 document.querySelectorAll('article.flujo').forEach(function(f){var on=f.dataset.flujo===id;f.hidden=!on;if(!on){var v=f.querySelector('video');if(v)v.pause();}});}
pills.forEach(function(p){p.addEventListener('click',function(){flujo(p.dataset.flujo)})});
if(pills[0])flujo(pills[0].dataset.flujo);
document.querySelectorAll('a.ir').forEach(function(a){a.addEventListener('click',function(e){e.preventDefault();flujo(a.dataset.flujo);document.getElementById('f-'+a.dataset.flujo).scrollIntoView({behavior:'smooth'});});});
document.addEventListener('click',function(e){var b=e.target.closest('.cap');if(b){var v=b.closest('article.flujo').querySelector('video');if(v){v.currentTime=parseFloat(b.dataset.t)||0;v.play();v.scrollIntoView({block:'nearest',behavior:'smooth'});}}
 var z=e.target.closest('.zoom');if(z){var lb=document.getElementById('lb');lb.querySelector('img').src=z.dataset.src;lb.hidden=false;}});
var lb=document.getElementById('lb');lb.addEventListener('click',function(e){if(e.target.tagName!=='IMG')lb.hidden=true});
document.addEventListener('keydown',function(e){if(e.key==='Escape')lb.hidden=true});
window.pal=function(x){if(x)document.documentElement.dataset.p=x;else delete document.documentElement.dataset.p;try{localStorage.qp=x}catch(_){}};
try{pal(localStorage.qp||'')}catch(_){}
})();
"""


class SinRelato(Exception):
    """No hay relato.json y no se pidió un informe provisional."""


def relato_vacio(run: Path) -> dict:
    """El relato de un run que todavía no tiene relato: solo huecos declarados.

    Sirve para el informe provisional del minuto 0. No inventa ni una frase de
    juicio: el veredicto dice que falta y por qué.
    """
    est = _leer(run, "estado.json") or {}
    obj = est.get("objetivo") or ""
    return {"esquema": 1, "titulo": f"Auditoría en curso · {obj}".strip(" ·"),
            "titulo_corto": "QAuto · en curso", "subtitulo": "Informe provisional",
            "objetivo": obj or None, "provisional": True,
            "veredicto": {"estado": "pend",
                          "frase": "⚪ Todavía no hay relato: el veredicto se escribe en la fase 6.",
                          "parrafos": ["Mientras tanto, la pestaña «Cobertura y método» "
                                       "enseña lo que ya se ha probado."]},
            "ideas_clave": [], "pasos_hero": {}, "flujos": [], "grupos_hallazgos": []}


def titulo_de(r: dict) -> str:
    """El texto del <title>: `titulo_corto` si lo hay; si no, `titulo`."""
    return (r.get("titulo_corto") or r.get("titulo") or "Informe QAuto").strip()


# Lo que delata jerga técnica en un campo `idea` (su sitio es `detalle`).
_JERGA = re.compile(
    r"(/api/|https?://|\bHTTP\s?\d{3}\b|\b(?:error|código|status)\s+[45]\d\d\b|"
    r"\b(?:endpoint|selector|querySelector|stack ?trace|CSP|CORS|DOM|XHR|JSON|iframe)\b|"
    r"\[data-[\w-]+|\b\w+\(\))", re.I)
_FRASES = re.compile(r"[.!?](?:\s|$)")


def revisar_redaccion(r: dict) -> list[str]:
    """Avisos de estilo que el esquema no puede expresar (skill qauto-informe).

    No bloquean: lo estructural ya lo bloqueó el contrato. Esto señala lo que
    un lector mixto no entendería: títulos largos y jerga fuera de `detalle`.
    """
    avisos = []
    v = r.get("veredicto") or {}
    if len(_FRASES.findall((v.get("frase") or "").strip())) > 1:
        avisos.append("veredicto.frase: más de una frase")
    for i, idea in enumerate(r.get("ideas_clave") or []):
        n = len((idea.get("titulo") or "").split())
        if n >= 8:
            avisos.append(f"ideas_clave[{i}].titulo: {n} palabras (máx. 7)")
        if len(_FRASES.findall((idea.get("texto") or "").strip())) > 2:
            avisos.append(f"ideas_clave[{i}].texto: más de 2 frases")
        if _JERGA.search(idea.get("texto") or ""):
            avisos.append(f"ideas_clave[{i}].texto: jerga técnica (muévela a un detalle)")
    for f in r.get("flujos") or []:
        for k, p in (f.get("pasos") or {}).items():
            if _JERGA.search(p.get("idea") or ""):
                avisos.append(f"flujo {f.get('test')} paso {k}.idea: jerga técnica (va en detalle)")
    for g in r.get("grupos_hallazgos") or []:
        if _JERGA.search(g.get("idea") or ""):
            avisos.append(f"grupo «{g.get('tema')}».idea: jerga técnica")
        for h in g.get("items") or []:
            if _JERGA.search(h.get("idea") or ""):
                avisos.append(f"hallazgo {h.get('id')}.idea: jerga técnica (va en detalle)")
    return avisos


def componer(run: Path, dest: Path, provisional: bool | None = None,
             r: dict | None = None) -> tuple[str, list[str]]:
    """Compone la página. `provisional` anula lo que diga el relato (None = respetarlo)."""
    if r is None:
        r = _leer(run, "relato.json")
    if r is None:
        if not provisional:
            raise SinRelato("⚪ No hay relato.json en el run: escríbelo siguiendo la skill "
                            "qauto-informe (o genera uno provisional con --provisional).")
        r = relato_vacio(run)
    if provisional is not None:
        r = {**r, "provisional": provisional}
    assets = _Assets(run, dest)
    fichas = _fichas(run)
    refut = _refutaciones(run)
    t_res = _tab_resumen(r, fichas)
    t_flu = _tab_flujos(r, fichas, assets)
    t_hal = _tab_hallazgos(r, refut, assets)
    t_cob = _tab_cobertura(run, fichas)
    prov = '<span class="prov">Provisional</span>' if r.get("provisional") else ""
    head = (f'<title>{E(titulo_de(r))}</title>'
            '<meta name="claude:viewport-fit-sides" content="cover">'
            '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wght@600;800'
            '&family=IBM+Plex+Mono&family=IBM+Plex+Sans:wght@400;600&display=swap">'
            f"<style>{CSS}</style>")
    cuerpo = f"""<div class="wrap">
<div class="top"><div><h1>{E(r.get('titulo'))}{prov}</h1><p class="sub">{E(r.get('subtitulo'))}</p></div>
<div class="ctl">Paleta <button onclick="pal('')">A</button><button onclick="pal('b')">B</button><button onclick="pal('c')">C</button></div></div>
<nav class="tabs" role="tablist">
<a href="#resumen" data-tab="resumen" role="tab">Resumen</a>
<a href="#flujos" data-tab="flujos" role="tab">Flujos completos</a>
<a href="#hallazgos" data-tab="hallazgos" role="tab">Hallazgos</a>
<a href="#cobertura" data-tab="cobertura" role="tab">Cobertura y método</a></nav>
<section id="t-resumen">{t_res}</section>
<section id="t-flujos" hidden>{t_flu}</section>
<section id="t-hallazgos" hidden>{t_hal}</section>
<section id="t-cobertura" hidden>{t_cob}</section>
</div>
<div id="lb" hidden><img alt="Captura ampliada"><button type="button">Cerrar ✕</button></div>
<script>{JS}</script>"""
    return head + cuerpo, sorted(set(assets.publicados))


def generar(run_dir, provisional: bool | None = None) -> Path:
    run = Path(run_dir)
    dest = run / "informe"
    dest.mkdir(exist_ok=True)
    fragmento, assets = componer(run, dest, provisional=provisional)
    (dest / "artifact.html").write_text(fragmento, encoding="utf-8")
    (dest / "index.html").write_text(
        '<!doctype html><html lang="es"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
        + fragmento.replace("</style>", "</style>", 1).split("<div class=\"wrap\">")[0]
        + "</head><body><div class=\"wrap\">" + fragmento.split("<div class=\"wrap\">", 1)[1]
        + "</body></html>", encoding="utf-8")
    (dest / "assets.json").write_text(json.dumps(assets, ensure_ascii=False, indent=1), encoding="utf-8")
    return dest / "index.html"


def marcar_definitivo(run_dir) -> Path:
    """Fase 8: reescribe relato.json con `provisional: false` (validado) y regenera.

    Pasa por `artefacto.escribir` como cualquier otro artefacto (regla 4).
    """
    from . import artefacto
    run = Path(run_dir)
    r = _leer(run, "relato.json")
    if r is None:
        raise SinRelato("⚪ No hay relato.json: la fase 6 debió dejarlo escrito.")
    r["provisional"] = False
    codigo, msg = artefacto.escribir(run, "relato", json.dumps(r, ensure_ascii=False))
    if codigo:
        raise ValueError(msg)
    return generar(run, provisional=False)


def construir_parser(sub):
    p = sub.add_parser("relato", help="informe legible por pestañas (relato.json + vídeos con capítulos)")
    p.add_argument("--run-dir", required=True)
    g = p.add_mutually_exclusive_group()
    g.add_argument("--provisional", action="store_true",
                   help="marca el informe como provisional; sin relato.json declara los huecos")
    g.add_argument("--definitivo", action="store_true",
                   help="reescribe relato.json con provisional:false (validado) y regenera")
    p.set_defaults(func=main)
    return p


def main(args) -> int:
    from . import contratos
    run = Path(args.run_dir)
    r = _leer(run, "relato.json")
    if r is not None:
        errores = contratos.validar_artefacto("relato", r)
        if errores:
            print("relato.json inválido, no se genera: " + "; ".join(errores[:3]))
            return 1
        for a in revisar_redaccion(r):
            print(f"  aviso de redacción · {a}")
    try:
        if args.definitivo:
            out = marcar_definitivo(run)
        else:
            out = generar(run, provisional=True if args.provisional else None)
    except SinRelato as e:
        print(str(e))
        return 1
    print(f"Informe legible → {out}")
    return 0
