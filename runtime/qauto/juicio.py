"""juicio.py — pondera y valida anclajes; NO puntúa (regla 3).

El juez (agente) pone las 5 métricas con su anclaje literal; este módulo
determinista comprueba que el anclaje citado coincide letra por letra con el de
su banda, pondera y calcula la nota, y avisa de desviación plana. Sin método,
juicio = null declarado (nunca 100 por construcción).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

RUBRICA = (Path(__file__).resolve().parent.parent.parent
           / ".claude" / "skills" / "qauto" / "calibracion" / "rubrica.json")


def cargar_calibracion(run_dir) -> dict:
    """Usa conocimiento/calibracion.json del run si existe; si no, la rúbrica base."""
    prop = Path(run_dir) / "conocimiento" / "calibracion.json"
    if prop.exists():
        return json.loads(prop.read_text(encoding="utf-8"))
    return json.loads(RUBRICA.read_text(encoding="utf-8"))


def presets() -> list[str]:
    return sorted(p.name[len("preset-"):-len(".anclajes.json")]
                  for p in RUBRICA.parent.glob("preset-*.anclajes.json"))


def calibrar(run_dir, preset: str) -> Path | None:
    """Compone conocimiento/calibracion.json: rúbrica base + las dos métricas del preset.

    No pisa una calibración ya escrita, y sin anclajes para ese preset no escribe
    nada: el juez usa entonces la rúbrica base.
    """
    destino = Path(run_dir) / "conocimiento" / "calibracion.json"
    anclajes = RUBRICA.parent / f"preset-{preset}.anclajes.json"
    if destino.exists() or preset not in presets():
        return destino if destino.exists() else None
    base = json.loads(RUBRICA.read_text(encoding="utf-8"))
    extra = json.loads(anclajes.read_text(encoding="utf-8"))
    pesos = {k: base["pesos_por_defecto"][k] for k in base["metricas_fijas"]} | extra["pesos"]
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps({
        "preset": preset, "escala": base.get("escala"), "metricas_fijas": base["metricas_fijas"],
        "metricas_libres": extra["metricas_libres"], "pesos": pesos,
        "umbrales": base["umbrales"], "justificacion": base.get("justificacion")},
        ensure_ascii=False, indent=2), encoding="utf-8")
    return destino


def _anclajes(calib: dict) -> dict:
    fijas = calib.get("metricas_fijas", calib.get("metricas", {}))
    libres = calib.get("metricas_libres", {})
    return {**fijas, **libres}


def validar_anclajes(juicio: dict, calib: dict) -> list[str]:
    problemas = []
    anclajes = _anclajes(calib)
    for m, datos in juicio.get("metricas", {}).items():
        banda = str(datos.get("banda"))
        esperado = anclajes.get(m, {}).get("bandas", {}).get(banda)
        if esperado is None:
            problemas.append(f"métrica '{m}' banda {banda}: no existe en la calibración")
        elif datos.get("anclaje_citado") != esperado:
            problemas.append(f"métrica '{m}': el anclaje citado no coincide literalmente con la banda {banda}")
    return problemas


def ponderar(metricas: dict, pesos: dict) -> float:
    total_peso = sum(pesos.get(m, 0) for m in metricas)
    if total_peso == 0:
        return 0.0
    acum = sum(metricas[m]["valor"] * pesos.get(m, 0) for m in metricas)
    return round(acum / total_peso, 1)


def avisos(metricas: dict, umbrales: dict) -> list[str]:
    valores = [d["valor"] for d in metricas.values()]
    avs = []
    if valores and (max(valores) - min(valores)) < umbrales.get("aviso_desviacion_plana", 15):
        avs.append("desviacion_plana")
    return avs


def evaluar_run(run_dir) -> dict:
    run_dir = Path(run_dir)
    calib = cargar_calibracion(run_dir)
    pesos = calib.get("pesos", calib.get("pesos_por_defecto", {}))
    umbrales = calib.get("umbrales", {})
    umbral_cred = umbrales.get("credibilidad_minima_para_creer_un_verde", 50)
    res_path = run_dir / "resultados.json"
    if not res_path.exists():
        return {"error": "no hay resultados.json"}
    datos = json.loads(res_path.read_text(encoding="utf-8"))
    no_creeria = []
    problemas = []
    for r in datos.get("resultados", []):
        j = r.get("juicio")
        if not j:
            continue
        problemas += [f"{r['test']}: {p}" for p in validar_anclajes(j, calib)]
        j["nota"] = ponderar(j["metricas"], pesos)
        j["pesos_de"] = "conocimiento/calibracion.json"
        j["avisos"] = avisos(j["metricas"], umbrales)
        cred = j["metricas"].get("credibilidad", {}).get("valor", 100)
        if r.get("veredicto") == "pasa" and cred < umbral_cred:
            no_creeria.append({"test": r["test"], "credibilidad": cred, "nota": j["nota"]})
    res_path.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"no_me_los_creeria": no_creeria, "problemas": problemas,
            "justificacion_calibracion": calib.get("justificacion")}


def construir_parser(sub):
    p = sub.add_parser("juicio", help="pondera las 5 métricas y valida anclajes")
    p.add_argument("--run-dir", required=True)
    p.set_defaults(func=main)
    return p


def main(args) -> int:
    r = evaluar_run(args.run_dir)
    if r.get("error"):
        print(f"juicio: {r['error']}")
        return 1
    if r["problemas"]:
        print("juicio: anclajes inválidos:")
        for p in r["problemas"]:
            print(f"  - {p}")
        return 1
    print(f"juicio: OK · {len(r['no_me_los_creeria'])} verde(s) poco creíble(s)")
    return 0
