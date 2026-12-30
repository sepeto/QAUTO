"""consumo.py — qué gastó la auditoría: tokens por tarea, modelo y coste a precio de API.

Sale de lo que Claude Code deja escrito: `_motor/salida.jsonl` (configuración y total) y sus
propios registros de sesión (el detalle de cada subagente). Nada se estima: si un dato falta
queda en null y se dice. Se guarda en `<RUN>/consumo.json` para que el informe no dependa de
ficheros de fuera.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

# $ por millón de tokens: entrada, escribir caché 5 min, escribir caché 1 h, leer caché, salida.
# Fuente: https://platform.claude.com/docs/en/about-claude/pricing
PRECIOS_DEL = "2026-12-30"
PRECIOS = {
    "claude-fable-5-2": (8, 10, 16, .20, 40), "claude-fable-5-1": (10, 12.5, 20, .25, 50),
    "claude-opus-5-6": (4, 5, 8, .20, 20), "claude-opus-5-5": (4, 5, 8, .20, 20), "claude-opus-5": (5, 6.25, 10, .5, 25),
    "claude-sonnet-5-6": (2, 2.5, 4, .10, 10), "claude-sonnet-5-5": (2, 2.5, 4, .10, 10), "claude-sonnet-5": (2, 2.5, 4, .20, 10),
    "claude-haiku-5-5": (.10, .125, .20, .01, .50), "claude-haiku-4-5": (1, 1.25, 2, .10, 5),
}
HAIKU_LARGO = (.50, .625, 1, .05, 2.50)      # Haiku 5.5 con más de 100.000 tokens de entrada
CAMPOS = ("entrada", "cache_5m", "cache_1h", "cache_leida", "salida")
FASE_DE = {"qauto-cartografo": "2", "qauto-explorador": "3", "qauto-probador": "4.1", "qauto-auditor": "4.2",
           "qauto-abogado-del-diablo": "5", "qauto-evaluador": "6", "qauto-respondedor-ciego": "7"}


def _modelo(m: str) -> str:
    return re.sub(r"(\[.*\]|-\d{8})$", "", m or "")


def precio(modelo: str, t: dict) -> float | None:
    """Coste en $ de UN mensaje (o de una suma, salvo en Haiku 5.5, que depende del tamaño de cada uno)."""
    p = PRECIOS.get(_modelo(modelo))
    if not p:
        return None
    if _modelo(modelo) == "claude-haiku-5-5" and sum(t[c] for c in CAMPOS[:4]) > 100_000:
        p = HAIKU_LARGO
    return sum(t[c] * x for c, x in zip(CAMPOS, p)) / 1e6


def _tokens(u: dict) -> dict:
    c = u.get("cache_creation") or {}
    h1 = c.get("ephemeral_1h_input_tokens") or 0
    return {"entrada": u.get("input_tokens") or 0, "cache_5m": (u.get("cache_creation_input_tokens") or 0) - h1,
            "cache_1h": h1, "cache_leida": u.get("cache_read_input_tokens") or 0, "salida": u.get("output_tokens") or 0}


def _lineas(f: Path):
    with f.open(encoding="utf-8", errors="replace") as h:
        for l in h:
            try:
                x = json.loads(l)
            except ValueError:
                continue
            if isinstance(x, dict):
                yield x


def _registro(f: Path) -> dict | None:
    """Suma un registro de sesión. Cada mensaje se cuenta una vez, con su último recuento."""
    msj, usos, horas, esfuerzo = {}, set(), [], None
    for x in _lineas(f):
        if x.get("timestamp"):
            horas.append(x["timestamp"])
        if x.get("type") == "assistant" and (x.get("message") or {}).get("usage"):
            m = x["message"]
            msj[m["id"]] = (m["model"], _tokens(m["usage"]))
            esfuerzo = x.get("effort") if isinstance(x.get("effort"), str) else esfuerzo
            usos |= {c["id"] for c in m.get("content") or [] if isinstance(c, dict) and c.get("type") == "tool_use"}
    msj = {k: v for k, v in msj.items() if not v[0].startswith("<")}      # <synthetic>: avisos, no llamadas
    if not msj:
        return None
    costes = [precio(m, t) for m, t in msj.values()]
    return {"modelos": sorted({_modelo(m) for m, _ in msj.values()}), "llamadas": len(msj), "herramientas": len(usos),
            "tokens": {c: sum(t[c] for _, t in msj.values()) for c in CAMPOS},
            "coste_usd": None if None in costes else round(sum(costes), 4), "esfuerzo": esfuerzo,
            "ini": min(horas) if horas else None, "fin": max(horas) if horas else None}


def _carpeta_claude() -> Path:
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"


def calcular(run_dir, proyectos: Path | None = None) -> dict | None:
    run = Path(run_dir)
    salida = run / "_motor" / "salida.jsonl"
    if not salida.exists():
        return None
    try:
        motor = json.loads((run / "motor.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        motor = {}
    inicios, finales, encargos, denegados = [], [], {}, 0
    for x in _lineas(salida):
        if x.get("type") == "system" and x.get("subtype") == "init":
            inicios.append(x)
        elif x.get("type") == "result":
            finales.append(x)
        elif x.get("subtype") == "permission_denied":
            denegados += 1
        elif x.get("type") == "assistant":
            for c in (x.get("message") or {}).get("content") or []:
                if isinstance(c, dict) and c.get("type") == "tool_use" and c.get("name") in ("Agent", "Task"):
                    encargos[c["id"]] = c.get("input") or {}
    if not inicios:
        return None
    proyectos = proyectos or _carpeta_claude()
    tareas, avisos = [], []
    for s in dict.fromkeys(i.get("session_id") for i in inicios if i.get("session_id")):
        principal = next(iter(proyectos.glob(f"*/{s}.jsonl")), None)
        if not principal:
            avisos.append("Claude Code ya no guarda el registro de una sesión: falta su detalle por tarea.")
            continue
        if r := _registro(principal):
            tareas.append({"tarea": "Dirigir la auditoría", "agente": "director", "fase": None, **r})
        for f in sorted((principal.with_suffix("") / "subagents").glob("*.jsonl")):
            meta = f.with_suffix(".meta.json")
            meta = json.loads(meta.read_text(encoding="utf-8")) if meta.exists() else {}
            enc = encargos.get(meta.get("toolUseId")) or {}
            ag = meta.get("agentType") or enc.get("subagent_type")
            desc = meta.get("description") or enc.get("description") or ag or "Subagente"
            fase = FASE_DE.get(ag) or (m[1] if (m := re.search(r"[Ff]ase (\d(?:\.\d)?)", enc.get("prompt") or "")) else None)
            if r := _registro(f):
                tareas.append({"tarea": desc, "agente": ag, "fase": fase, **r})
    tareas[1:] = sorted(tareas[1:], key=lambda t: t["ini"] or "")
    # El total es el que da Claude Code; las tareas tienen que sumar lo mismo.
    tot, coste, modelos = dict.fromkeys(CAMPOS, 0), 0.0, {}
    for r in finales:
        coste += r.get("total_cost_usd") or 0
        for m, u in (r.get("modelUsage") or {}).items():
            h1 = u.get("cacheCreationEphemeral1hInputTokens") or 0
            t = {"entrada": u.get("inputTokens") or 0, "cache_5m": (u.get("cacheCreationInputTokens") or 0) - h1, "cache_1h": h1,
                 "cache_leida": u.get("cacheReadInputTokens") or 0, "salida": u.get("outputTokens") or 0}
            d = modelos.setdefault(_modelo(m), {**dict.fromkeys(CAMPOS, 0), "coste_usd": 0.0})
            for c in CAMPOS:
                d[c] += t[c]
                tot[c] += t[c]
            d["coste_usd"] = round(d["coste_usd"] + (u.get("costUSD") or 0), 4)
    suma = {c: sum(t["tokens"][c] for t in tareas) for c in CAMPOS}
    partes = [t["coste_usd"] for t in tareas]
    suma_usd = round(sum(partes), 4) if partes and None not in partes else None
    if not finales:
        avisos.append("Claude Code no llegó a dar su total: solo hay detalle por tarea, y puede faltar la última.")
    cuadra = bool(finales) and suma == tot and suma_usd is not None and abs(suma_usd - coste) < .01
    if finales and tareas and not cuadra:
        avisos.append("La suma de las tareas no coincide con el total de Claude Code. Vale el total.")
    i, p = inicios[-1], motor.get("pedido") or {}
    from .motor import PERMITIDAS
    return {"esquema": 1, "total": {"tokens": tot if finales else suma, "coste_usd": round(coste, 4) if finales else suma_usd,
                                    "fuente": "Claude Code" if finales else "suma de tareas"},
            "suma_tareas": {"tokens": suma, "coste_usd": suma_usd, "cuadra": cuadra}, "tareas": tareas, "modelos": modelos,
            "tarifas": {"consultadas": PRECIOS_DEL, "por_millon": {m: dict(zip(CAMPOS, PRECIOS[m])) for m in (modelos or {i.get("model"): 0}) if m in PRECIOS}},
            "cobro": "clave_api" if i.get("apiKeySource") not in (None, "none") else "sesion_claude",
            "configuracion": {"url": p.get("url"), "nivel": p.get("profundidad"), "preset": p.get("preset"), "foco": p.get("foco"),
                              **{k: p.get(k) for k in ("dispositivos", "permitido", "esenciales", "evitar")},
                              "con_usuario": bool(p.get("usuario")), "con_contrasena": bool(p.get("con_secreto")),
                              "limite_usd": motor.get("limite_usd"), "modelo": _modelo(i.get("model")),
                              "esfuerzo": next((t["esfuerzo"] for t in tareas if t.get("esfuerzo")), None),
                              "claude_code": i.get("claude_code_version"), "permisos": i.get("permissionMode"),
                              "herramientas": list(PERMITIDAS), "mcp": [m.get("name") for m in i.get("mcp_servers") or []],
                              "ordenes_denegadas": denegados, "arranques": len(inicios),
                              "inicio": inicios[0].get("written_at") or motor.get("inicio"),
                              "fin": (finales[-1].get("written_at") if finales else None) or motor.get("fin")},
            "avisos": sorted(set(avisos))}


def escribir(run_dir, proyectos: Path | None = None) -> dict | None:
    d = calcular(run_dir, proyectos)
    if d:
        (Path(run_dir) / "consumo.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    return d


def construir_parser(sub):
    p = sub.add_parser("consumo", help="tokens por tarea, modelo y coste de un análisis")
    p.add_argument("--run-dir", required=True)
    p.set_defaults(func=main)
    return p


def main(args) -> int:
    d = escribir(args.run_dir)
    if not d:
        print("Sin datos: este análisis no lo lanzó el panel.")
        return 1
    for t in d["tareas"]:
        c = t["coste_usd"]
        print(f"{t['tarea'][:38]:<40}{sum(t['tokens'].values()):>12,}  {'sin tarifa' if c is None else f'{c:.2f} $'}")
    print(f"{'TOTAL':<40}{sum(d['total']['tokens'].values()):>12,}  {d['total']['coste_usd']} $ · cuadra: {d['suma_tareas']['cuadra']}")
    return 0
