"""relato.py — la narrativa del informe: comprobarla, marcarla definitiva y pintarla.

El texto lo escribe el Cronista (skill qauto-informe) en relato.json. Aquí solo
se revisa la redacción y se pide la página a `informe.py`.
"""
from __future__ import annotations

import json
import re
from pathlib import Path


def _leer(run: Path, nombre: str):
    p = run / nombre
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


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
                          "parrafos": ["Mientras tanto, las pestañas Flujos y Fases "
                                       "enseñan lo que ya hay."]},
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


def generar(run_dir, provisional: bool | None = None) -> Path:
    """Regenera informe/index.html. `provisional` anula lo que diga el relato."""
    from . import informe
    if _leer(Path(run_dir), "relato.json") is None and not provisional:
        raise SinRelato("⚪ No hay relato.json en el run: escríbelo siguiendo la skill "
                        "qauto-informe (o genera uno provisional con --provisional).")
    return informe.escribir(run_dir, provisional=provisional)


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
    p = sub.add_parser("relato", help="genera el informe (informe/index.html)")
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
    print(f"Informe → {out}")
    return 0
