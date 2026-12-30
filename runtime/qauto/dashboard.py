"""dashboard.py — informe completo del run, autoexplicativo.

enlace arriba al informe legible (informe/index.html).
Cambios v4.1 (RF-115..118): estado breve + icono por test sin abrir; evidencia
INLINE en cada test (no galería suelta); accesibilidad DENTRO de Auditoría;
Resumen con nº de pruebas superadas + evaluación holística. Las capturas y los
vídeos se enlazan (rutas relativas a la carpeta del run).
"""
from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
from urllib.parse import quote

from . import tema

ICONO = {"pasa": ("✓", "#1a7f37"), "falla": ("✗", "#b42318"),
         "no_evaluado": ("⚪", "#6b7280"), "aviso": ("⚠", "#9a6700")}
SEV_TAG = {"critica": "critico", "alta": "alto", "media": "medio", "baja": "bajo"}
INSIGNIA = {"verificado": ("ok", "✓ verificado"), "inferido": ("medio", "~ inferido"),
            "retirado": ("critico", "✕ retirado"), "sin_refutar": ("bajo", "· sin refutar")}
IMP = {"critical": "critico", "serious": "alto", "moderate": "medio", "minor": "bajo"}


def _esc(x):
    return html.escape(str(x))


def _conducido_por(run_dir) -> dict:
    """Quién condujo el run, leído de estado.json. {} si no consta."""
    try:
        d = json.loads((Path(run_dir) / "estado.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return d.get("conducido_por") or {}


def _coste_del_run(run_dir) -> dict:
    try:
        return json.loads((Path(run_dir) / "coste.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _pastilla_conductor(run_dir) -> str:
    """Un informe sin decir quién lo hizo no se puede comparar con otro.

    Dos auditorías de la misma web pueden diferir en 70 puntos de fiabilidad
    solo por el conductor. Ponerlas una al lado de la otra sin este dato
    engaña, así que va en la cabecera y no escondido en un pie.
    """
    c = _conducido_por(run_dir)
    if not c.get("modelo"):
        return "<span class='pill'>conductor sin declarar</span>"
    return f"<span class='pill'>conducido por {_esc(c['modelo'])}</span>"


def _texto_coste(run_dir, aud) -> str:
    """El coste, con lo medido y lo que no, sin fingir precisión."""
    c = _coste_del_run(run_dir)
    tok = (c.get("tokens") or {}).get("total_medido")
    hq = c.get("horquilla_usd") or {}
    if tok and hq:
        return (f"coste del run: <strong>{tok:,}</strong> tokens medidos".replace(",", ".")
                + f" · entre ${hq['minimo']:.2f} y ${hq['maximo']:.2f} "
                  "(el desglose entre entrada, caché y salida no se expone por "
                  "subagente, y cada uno tiene un precio distinto: publicar el "
                  "punto medio sería inventar una cifra con aspecto de medida)")
    eur = aud.get("coste_eur")
    if isinstance(eur, (int, float)):
        return "coste del run: %.4f €" % eur
    return ("coste del run: ⚪ sin medir — no se encontró el consumo de esta "
            "ejecución. Se declara el hueco, no se estima")


def _enlace(run_dir: Path, rel: str) -> str:
    """Ruta relativa a una captura o un vídeo del run; "" si no está en disco.

    La evidencia se enlaza y no se incrusta: con los vídeos en base64 un run
    exhaustivo dejaba un HTML de 800 MB que ningún navegador abre bien. Para
    entregar el informe se comparte la carpeta del run, no el fichero suelto.
    """
    if not _existe(run_dir, rel):
        return ""
    return html.escape(quote(str(rel).replace("\\", "/")), quote=True)


def _existe(run_dir, rel):
    return bool(rel) and (Path(run_dir) / rel).exists()


def _color_nota(n):
    if n is None:
        return tema.ESTADO["gris"]["color"]
    if n >= 80:
        return tema.ESTADO["bien"]["color"]
    if n >= 50:
        return tema.ESTADO["aviso"]["color"]
    if n >= 30:
        return tema.ESTADO["serio"]["color"]
    return tema.ESTADO["critico"]["color"]


def _svg_barras(items):
    h = 34 * len(items) + 10
    out = [f"<svg class='viz' viewBox='0 0 320 {h}' role='img'>"]
    for i, (lab, val, col) in enumerate(items):
        y = 10 + i * 34
        w = (val or 0) / 100 * 200
        out.append(f"<text x='0' y='{y+13}' font-size='12' fill='var(--tinta-2)'>{_esc(lab)}</text>")
        out.append(f"<rect x='96' y='{y+3}' width='200' height='14' rx='7' fill='var(--rejilla)'/>")
        if val is not None:
            out.append(f"<rect class='marca-datos' x='96' y='{y+3}' width='{w:.1f}' height='14' rx='7' fill='{col}'/>")
            out.append(f"<text x='300' y='{y+14}' font-size='12' font-weight='700' fill='var(--titular)' text-anchor='end'>{val}</text>")
        else:
            out.append(f"<text x='300' y='{y+14}' font-size='11' fill='var(--tinta-3)' text-anchor='end'>⚪</text>")
    out.append("</svg>")
    return "".join(out)


def _svg_donut(counts):
    total = sum(n for _, n, _ in counts) or 1
    out = ["<svg class='viz' viewBox='0 0 120 120' role='img' style='max-width:170px;margin:auto'>"]
    r, cx, cy, circ = 46, 60, 60, 2 * 3.14159 * 46
    off = 0.0
    for _, n, col in counts:
        dash = (n / total) * circ
        out.append(f"<circle cx='{cx}' cy='{cy}' r='{r}' fill='none' stroke='{col}' stroke-width='16' "
                   f"stroke-dasharray='{dash:.2f} {circ-dash:.2f}' stroke-dashoffset='{-off:.2f}' transform='rotate(-90 {cx} {cy})'/>")
        off += dash
    out.append(f"<text x='{cx}' y='{cy-2}' font-size='22' font-weight='700' fill='var(--titular)' text-anchor='middle'>{total}</text>")
    out.append(f"<text x='{cx}' y='{cy+15}' font-size='9' fill='var(--tinta-3)' text-anchor='middle'>HALLAZGOS</text></svg>")
    return "".join(out)


def _leyenda(counts):
    return "<div class='leyenda'>" + "".join(
        f"<span><span class='sw' style='background:{c}'></span>{_esc(l)} · {n}</span>"
        for l, n, c in counts if n) + "</div>"


def _bars_juicio(j):
    if not j:
        return "<span class='mut'>sin juicio</span>"
    out = ["<div style='display:grid;gap:6px'>"]
    for m, d in j.get("metricas", {}).items():
        v = d.get("valor", 0)
        out.append(
            f"<div><div style='display:flex;justify-content:space-between;font-size:12px'>"
            f"<span>{_esc(m.replace('_',' '))}</span><span class='num' style='font-weight:700'>{v}</span></div>"
            f"<div style='height:7px;background:var(--rejilla);border-radius:4px;overflow:hidden'>"
            f"<div class='marca-datos' style='height:100%;width:{v}%;background:{_color_nota(v)}'></div></div>"
            f"<div style='font-size:11.5px;color:var(--tinta-3);margin-top:2px'>{_esc(d.get('por_que',''))}</div></div>")
    proc = j.get("procedencia")
    out.append(f"</div><div style='margin-top:8px;font-weight:700'>Nota ponderada: "
               f"<span style='color:var(--acento)'>{j.get('nota')}</span>"
               f"{f' · juez: {_esc(proc)}' if proc else ''}</div>")
    return "".join(out)


def _tabla_checks(bruto, titulo):
    P = [f"<section><div class='sec-cab'><span class='hex'></span><h2>{_esc(titulo)}</h2></div>"]
    if not bruto or not bruto.get("checks"):
        P.append(f"<p class='mut'>Sin datos ({_esc(bruto.get('motivo') if bruto else 'no medido')}).</p></section>")
        return "".join(P)
    r = {"ok": "ok", "aviso": "medio", "fallo": "critico", "no_evaluado": "bajo"}
    P.append("<div class='scroll'><table><tr><th>Check</th><th>Resultado</th><th>Valor</th><th>Fuente</th></tr>")
    for c in bruto["checks"]:
        P.append(f"<tr><td>{_esc(c['nombre'])}</td><td><span class='tag {r.get(c['resultado'],'bajo')}'>{_esc(c['resultado'])}</span></td>"
                 f"<td>{_esc(str(c.get('valor'))[:90])}</td><td class='mut'>{_esc(c.get('fuente'))}</td></tr>")
    P.append("</table></div></section>")
    return "".join(P)


def _enlace_legible(run_dir) -> str:
    """arriba del todo, el camino al informe legible (informe/index.html).

    El dashboard enseña todo lo medido; el informe legible cuenta lo que hay que
    entender. Si todavía no existe, se dice (regla 6) en vez de dejar un enlace roto.
    """
    run_dir = Path(run_dir)
    if (run_dir / "informe" / "index.html").exists():
        return ("<div class='enlace-legible'><a href='informe/index.html'>"
                "→ Abrir el informe legible</a><span class='mut'>veredicto, ideas clave, "
                "flujos con vídeo y hallazgos por tema · para público mixto</span></div>")
    motivo = ("hay relato.json; se genera con python -m qauto relato"
              if (run_dir / "relato.json").exists() else
              "falta relato.json (fase 6, skill qauto-informe)")
    return (f"<div class='enlace-legible'><span>⚪ Informe legible sin generar</span>"
            f"<span class='mut'>{_esc(motivo)}</span></div>")


def componer(run_dir: Path, aud: dict) -> str:
    run_dir = Path(run_dir)
    def _load(name):
        p = run_dir / name
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    resultados = _load("resultados.json").get("resultados", [])
    brutos = {e: _load(f"conocimiento/_bruto/medida-{e}.json") for e in ("seguridad", "seo")}
    evalu = _load("evaluacion.json")
    lh = _load("conocimiento/_bruto/lighthouse.json")

    obj, run = _esc(aud.get("objetivo", "—")), _esc(aud.get("run", "—"))
    ejes = aud.get("ejes", [])
    hall = aud.get("hallazgos", [])
    superadas = sum(1 for r in resultados if r.get("veredicto") == "pasa")
    total = len(resultados)
    sev_counts = [(s, sum(1 for h in hall if h.get("severidad") == s), tema.ESTADO[e]["color"])
                  for s, e in (("critica", "critico"), ("alta", "serio"), ("media", "aviso"), ("baja", "gris"))]
    barras_ejes = [(e["eje"], e.get("nota"), _color_nota(e.get("nota"))) for e in ejes]

    P = [f'<!doctype html><html lang="{_esc(aud.get("idioma","es"))}" data-modo="claro"><head><meta charset="utf-8">',
         '<meta name="viewport" content="width=device-width,initial-scale=1">',
         f"<title>QAuto · {obj}</title><style>{tema.css()}</style>",
         "<style>.tabs{display:flex;gap:4px;flex-wrap:wrap;position:sticky;top:44px;z-index:19;"
         "background:color-mix(in srgb,var(--plano) 90%,transparent);backdrop-filter:blur(8px);padding:8px 0;margin-bottom:8px;border-bottom:1px solid var(--borde)}"
         ".tabs button{font:inherit;font-size:13px;font-weight:600;padding:8px 15px;border-radius:10px 10px 0 0;"
         "border:1px solid transparent;background:transparent;color:var(--tinta-2);cursor:pointer}"
         ".tabs button[aria-selected=true]{background:var(--sup);border-color:var(--borde);border-bottom-color:var(--sup);color:var(--titular)}"
         ".panel{display:none}.panel.on{display:block;animation:sube .4s both}.mut{color:var(--tinta-3)}"
         ".stat{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin-bottom:16px}"
         ".stat .b{background:var(--sup);border:1px solid var(--borde);border-radius:12px;padding:16px}"
         ".stat .b .v{font-size:28px;font-weight:800;color:var(--titular)}.stat .b .l{font-size:12px;color:var(--tinta-3)}"
         ".tsum{display:flex;align-items:center;gap:9px;flex-wrap:wrap}.tsum .ic{font-size:16px;font-weight:800}"
         ".tev img{max-width:100%;border-radius:8px;border:1px solid var(--borde);margin-top:8px}"
         ".journey video{width:100%;border-radius:10px;background:#000;margin-top:8px}"
         ".tstamp{font:inherit;font-size:12px;color:var(--acento);background:var(--sup);"
         "border:1px solid var(--borde);border-radius:999px;padding:3px 10px;cursor:pointer;margin-top:6px}"
         ".tstamp:hover{border-color:var(--acento)}.tstamp:focus-visible{outline:2px solid var(--acento);outline-offset:2px}"
         "</style></head><body>",
         "<div class='qa-wrap'>"]

    P.append("<div class='modos'><span class='et'>Estilo</span>")
    for n, c in tema.MODOS.items():
        P.append(f"<button type='button' aria-pressed='{str(n=='claro').lower()}' "
                 f"onclick=\"document.documentElement.dataset.modo='{n}';document.querySelectorAll('.modos button').forEach(b=>b.setAttribute('aria-pressed',b===this));\">{_esc(c['etiqueta'])}</button>")
    P.append("</div>")

    logo_html = f"<div class='marca-logo'>{_esc(tema.NOMBRE)}</div>"
    P.append(f"<div class='hero'>{logo_html}<h1>Auditoría <strong>{obj}</strong></h1>"
             f"<p class='lede'>Verde, rojo y <strong>cuánto te lo puedes creer</strong>. "
             f"{superadas}/{total} pruebas superadas · {len(hall)} hallazgos · preset {_esc(aud.get('preset') or '—')}.</p>"
             f"<div class='hero-meta'><span class='pill'>Run {run}</span>"
             f"<span class='pill'>profundidad {_esc(aud.get('profundidad') or '—')}</span>"
             f"{_pastilla_conductor(run_dir)}"
             f"<span class='pill'>credibilidad publicada</span></div></div>")

    P.append(_enlace_legible(run_dir))

    tabs = [("resumen", "Resumen"), ("pruebas", "Pruebas"), ("auditoria", "Auditoría"), ("hallazgos", "Hallazgos")]
    P.append("<div class='tabs' role='tablist'>")
    for i, (k, lab) in enumerate(tabs):
        P.append(f"<button role='tab' aria-selected='{str(i==0).lower()}' onclick=\"qtab('{k}',this)\">{_esc(lab)}</button>")
    P.append("</div>")

    def panel(k, on=False):
        return f"<div class='panel{' on' if on else ''}' id='p-{k}'>"

    # ── RESUMEN
    P.append(panel("resumen", True))
    nota_glob = evalu.get("nota_global")
    P.append("<div class='stat'>"
             f"<div class='b'><div class='v'>{superadas}/{total}</div><div class='l'>pruebas superadas</div></div>"
             f"<div class='b'><div class='v'>{nota_glob if nota_glob is not None else '—'}</div><div class='l'>nota global (evaluador)</div></div>"
             f"<div class='b'><div class='v'>{len(hall)}</div><div class='l'>hallazgos</div></div>"
             f"<div class='b'><div class='v'>{len([e for e in ejes if e.get('estado')=='medido'])}</div><div class='l'>ejes medidos</div></div></div>")
    P.append("<div class='kpis'>")
    for e in ejes:
        est = "bien" if (e.get("nota") or 0) >= 80 else "aviso" if (e.get("nota") or 0) >= 50 else "critico"
        if e.get("nota") is None:
            est = "gris"
        val = e.get("nota") if e.get("nota") is not None else "⚪"
        P.append(f"<div class='kpi est-{est}'><div class='et'>{_esc(e['eje'])}</div>"
                 f"<div class='val num'>{val}</div><div class='nota'>{_esc(e.get('motor') or '')}</div></div>")
    P.append("</div>")
    P.append("<div class='grid g2' style='margin-top:16px'>"
             f"<figure class='card chart'><h3>Puntuación por eje</h3>{_svg_barras(barras_ejes)}</figure>"
             f"<figure class='card chart'><h3>Hallazgos por severidad</h3>{_svg_donut(sev_counts)}{_leyenda(sev_counts)}</figure></div>")
    # Evaluación holística
    if evalu.get("scores"):
        s = evalu["scores"]
        pq = evalu.get("por_que", {})
        nombres = {"ux": "UX / facilidad", "confianza": "Confianza", "claridad": "Claridad", "adecuacion_negocio": "Adecuación al negocio"}
        P.append("<section style='margin-top:20px'><div class='sec-cab'><span class='hex'>?</span><h2>Opinión de la web (evaluador)</h2></div>")
        P.append("<div class='card' style='padding:20px'><div class='grid g2'>")
        for k, lab in nombres.items():
            v = s.get(k, 0)
            P.append(f"<div><div style='display:flex;justify-content:space-between'><strong>{_esc(lab)}</strong><span class='num' style='font-weight:800'>{v}</span></div>"
                     f"<div style='height:8px;background:var(--rejilla);border-radius:4px;overflow:hidden'><div class='marca-datos' style='height:100%;width:{v}%;background:{_color_nota(v)}'></div></div>"
                     f"<div class='mut' style='font-size:12px;margin-top:3px'>{_esc(pq.get(k,''))}</div></div>")
        P.append(f"</div><p style='margin-top:14px'>{_esc(evalu.get('opinion',''))}</p>"
                 f"<p class='mut' style='font-size:12px'>evaluador: {_esc(evalu.get('procedencia',''))}</p></div></section>")
    # No me los creería
    nmc = aud.get("no_me_los_creeria", [])
    P.append("<section style='margin-top:20px'><div class='sec-cab'><span class='hex'>!</span><h2>Pasan, pero no me los creería</h2></div>")
    justif = aud.get("justificacion_calibracion")
    if justif:
        P.append(f"<p class='mut' style='font-size:12.5px;margin-bottom:10px'>Por qué se pesó así: {_esc(justif)}</p>")
    if nmc:
        P.append("<div class='scroll'><table><tr><th>Test</th><th>Credibilidad</th><th>Nota</th></tr>")
        for t in nmc:
            P.append(f"<tr><td>{_esc(t['test'])}</td><td class='n'>{_esc(t['credibilidad'])}</td><td class='n'>{_esc(t['nota'])}</td></tr>")
        P.append("</table></div>")
    else:
        P.append("<p class='mut'>Ningún verde cae por debajo del umbral. Sección declarada y vacía: alguien miró.</p>")
    P.append("</section></div>")

    # ── PRUEBAS (autoexplicativo + evidencia inline)
    P.append(panel("pruebas"))
    for idx, r in enumerate(resultados):
        ic, col = ICONO.get(r.get("veredicto"), ("•", "#888"))
        breve = r.get("estado_breve") or f"{ic} {r.get('veredicto')}"
        vid = _enlace(run_dir, r.get("video", "")) if r.get("video") else ""
        vid_id = f"vid-{idx}"
        P.append(f"<details class='fold'><summary><span class='tsum'>"
                 f"<span class='ic' style='color:{col}'>{ic}</span> <strong>{_esc(r.get('titulo') or r.get('test'))}</strong> "
                 f"<span class='mut'>· {_esc(r.get('tipo'))}{(' · '+_esc(r.get('tipo_seccion'))) if r.get('tipo_seccion') else ''}</span> "
                 f"<span style='color:{col}'>{_esc(breve)}</span></span></summary><div class='cuerpo'>")
        if r.get("criterio_aceptacion"):
            P.append(f"<div class='criterio'><strong>Criterio de aceptación:</strong> {_esc(r['criterio_aceptacion'])}</div>")
        pasos = r.get("pasos_bdd") or []
        if pasos:
            P.append("<h4 style='margin-top:12px'>Pasos (BDD)</h4><ul class='pasos'>")
            for i, s in enumerate(pasos, 1):
                P.append(f"<li><span class='n'>{i}</span><span class='txt'>{_esc(s)}</span></li>")
            P.append("</ul>")
        # evidencia inline — si hay vídeo Y el paso trae t_video, el paso se
        # vuelve un salto directo a ese segundo (heredado de v2, RF-04). Un
        # paso sin t_video, o un test sin vídeo, se queda como antes: texto
        # plano, sin romper nada de lo demás.
        for e in (r.get("evidencia") or [])[:2]:
            img = _enlace(run_dir, e.get("captura", ""))
            t = e.get("t_video")
            if vid and isinstance(t, (int, float)):
                paso_html = (f"<button type='button' class='tstamp' "
                             f"onclick=\"qseek('{vid_id}',{t})\">▶ {_esc(e.get('paso',''))} "
                             f"<span class='num'>· {t:g}s</span></button>")
            else:
                paso_html = f"<div class='mut' style='font-size:12px'>{_esc(e.get('paso',''))}</div>"
            if img:
                P.append(f"<div class='tev'><a href='{img}' target='_blank'><img loading='lazy' src='{img}'></a>{paso_html}</div>")
            elif vid and isinstance(t, (int, float)):
                P.append(f"<div class='tev'>{paso_html}</div>")
        if vid:
            P.append(f"<div class='journey'><video id='{vid_id}' controls preload='none' src='{vid}'></video></div>")
        P.append("<h4 style='margin-top:12px'>Juicio del juez · 5 métricas ancladas</h4>")
        P.append(_bars_juicio(r.get("juicio")))
        P.append("</div></details>")
    P.append("</div>")

    # ── AUDITORÍA (con accesibilidad dentro)
    P.append(panel("auditoria"))
    P.append(_tabla_checks(brutos.get("seguridad"), "Seguridad"))
    P.append(_tabla_checks(brutos.get("seo"), "SEO"))
    carga = next((e for e in ejes if e["eje"] == "carga"), {})
    P.append("<section><div class='sec-cab'><span class='hex'></span><h2>Carga (Lighthouse)</h2></div>")
    if lh.get("audits"):
        a = lh["audits"]
        def d(k): return (a.get(k, {}) or {}).get("displayValue", "—")
        P.append("<div class='scroll'><table><tr><th>Métrica</th><th>Valor</th></tr>"
                 f"<tr><td>Performance score</td><td class='n'>{carga.get('nota','—')}</td></tr>"
                 f"<tr><td>LCP</td><td class='n'>{_esc(d('largest-contentful-paint'))}</td></tr>"
                 f"<tr><td>CLS</td><td class='n'>{_esc(d('cumulative-layout-shift'))}</td></tr>"
                 f"<tr><td>TBT</td><td class='n'>{_esc(d('total-blocking-time'))}</td></tr></table></div>")
    else:
        P.append(f"<p class='mut'>{_esc(carga.get('motivo') or 'sin datos de Lighthouse')}</p>")
    P.append("</section>")
    # Accesibilidad DENTRO de auditoría
    axe = aud.get("accesibilidad_detalle", [])
    a11y = next((e for e in ejes if e["eje"] == "accesibilidad"), {})
    P.append(f"<section><div class='sec-cab'><span class='hex'></span><h2>Accesibilidad · nota {a11y.get('nota','—')}</h2></div>"
             f"<p class='sub'>Motor: {_esc(a11y.get('motor',''))}.</p>")
    if axe:
        P.append("<div class='scroll'><table><tr><th>Regla</th><th>Impacto</th><th>Nodos</th><th>Módulos</th><th>Qué es</th></tr>")
        for a in axe:
            P.append(f"<tr><td><code>{_esc(a.get('id'))}</code></td><td><span class='tag {IMP.get(a.get('impact'),'bajo')}'>{_esc(a.get('impact'))}</span></td>"
                     f"<td class='n'>{_esc(a.get('nodos'))}</td><td class='n'>{_esc(a.get('modulos'))}</td><td class='mut'>{_esc(a.get('help'))}</td></tr>")
        P.append("</table></div>")
    else:
        P.append("<p class='mut'>Sin detalle de accesibilidad.</p>")
    P.append("</section></div>")

    # ── HALLAZGOS
    P.append(panel("hallazgos"))
    for h in hall:
        ref = h.get("refutacion", {})
        itag, ilabel = INSIGNIA.get(ref.get("estado", "sin_refutar"), INSIGNIA["sin_refutar"])
        P.append(f"<details class='fold'><summary><span class='tag {SEV_TAG.get(h.get('severidad'),'bajo')}'>{_esc(h.get('severidad'))}</span> "
                 f"<span class='tag {itag}'>{_esc(ilabel)}</span> <strong>{_esc(h.get('titulo'))}</strong> "
                 f"<span class='mut'>· {_esc(h.get('eje'))}</span></summary><div class='cuerpo'><p>{_esc(h.get('descripcion'))}</p>")
        for e in (h.get("evidencia") or []):
            if isinstance(e, str) and e.lower().endswith((".png", ".jpg", ".jpeg", ".webp")) and _existe(run_dir, e):
                img = _enlace(run_dir, e)
                P.append(f"<div class='tev'><a href='{img}' target='_blank'><img loading='lazy' src='{img}'></a></div>")
            elif isinstance(e, str):
                P.append(f"<span class='mut' style='font-size:12px'>{_esc(e)}</span> ")
        for rr in ref.get("refutadores", []):
            marca = "no tumbó" if not rr.get("refuta") else "REFUTA"
            P.append(f"<div class='criterio' style='margin-top:8px'>Lente <strong>{_esc(rr.get('lente'))}</strong> ({marca}): {_esc(rr.get('argumento'))}</div>")
        if ref.get("motivo_de_retirada"):
            P.append(f"<p class='mut'>Retirado porque: {_esc(ref['motivo_de_retirada'])}</p>")
        P.append("</div></details>")
    if not hall:
        P.append("<p class='mut'>Sin hallazgos.</p>")
    P.append("</div>")

    degs = aud.get("degradaciones", [])
    if degs:
        P.append("<div class='degradacion' style='margin-top:30px'><div><strong>Degradaciones declaradas</strong><ul>")
        for d in degs:
            P.append(f"<li>{_esc(d)}</li>")
        P.append("</ul></div></div>")
    P.append(f"<footer>QAuto v9 · informe completo · "
             f"{_texto_coste(run_dir, aud)}</footer>")
    P.append("<script>function qtab(k,btn){document.querySelectorAll('.panel').forEach(p=>p.classList.remove('on'));"
             "document.getElementById('p-'+k).classList.add('on');"
             "document.querySelectorAll('.tabs button').forEach(b=>b.setAttribute('aria-selected',b===btn));}"
             "function qseek(id,t){var v=document.getElementById(id);if(!v)return;"
             "v.currentTime=t;v.play().catch(function(){});v.scrollIntoView({behavior:'smooth',block:'center'});}</script>")
    P.append("</div></body></html>")
    return "".join(P)


def generar(run_dir) -> Path:
    run_dir = Path(run_dir)
    aud = json.loads((run_dir / "auditoria.json").read_text(encoding="utf-8"))
    salida = run_dir / "index.html"
    salida.write_text(componer(run_dir, aud), encoding="utf-8")
    return salida


def construir_parser(sub):
    p = sub.add_parser("dashboard", help="genera el informe completo")
    p.add_argument("--run-dir", required=True)
    p.set_defaults(func=main)
    return p


def main(args) -> int:
    print(f"dashboard: {generar(args.run_dir)}")
    return 0
