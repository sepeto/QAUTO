"""fusionar.py — une los parciales de los probadores en resultados.json.

Con la 4.1 repartida en probadores por lotes, cada uno escribe su
`_parcial/<lote>.json` (mismo contrato que resultados.json) y los jueces le
añaden el `juicio` a su lote en cuanto llega. Este comando los une:

  python -m qauto fusionar --run-dir R            # falla si un id choca
  python -m qauto fusionar --run-dir R --ultimo-gana

Reglas (deterministas, sin criterio):
  · cada parcial se valida contra `resultados` ANTES de fusionar; uno inválido
    para la fusión entera y se dice cuál (regla 4: no se escribe a medias);
  · un mismo `test` en dos parciales con contenido idéntico cuenta una vez;
    con contenido distinto es un conflicto: se aborta, salvo `--ultimo-gana`
    (gana el parcial más reciente por fecha de modificación) — y se registra;
  · lo que ya estuviera en resultados.json y no venga en ningún parcial se
    conserva (los parciales mandan para sus ids);
  · se escribe con `artefacto.escribir`, es decir, validado al escribir.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import artefacto, contratos


def _cargar(f: Path):
    try:
        return json.loads(f.read_text(encoding="utf-8")), None
    except (ValueError, OSError) as e:
        return None, f"{f.name}: JSON ilegible ({e})"


def fusionar(run_dir, ultimo_gana: bool = False) -> tuple[int, str, dict]:
    run = Path(run_dir)
    carpeta = run / "_parcial"
    # `juicios-*.json` son {test: juicio} de los jueces por lote; `_*.json`, notas de
    # trabajo. Ninguno es una ficha: los juicios se aplican después, no se fusionan.
    todos = sorted(carpeta.glob("*.json"), key=lambda f: (f.stat().st_mtime, f.name)) \
        if carpeta.is_dir() else []
    parciales = [f for f in todos if not f.name.startswith(("juicios-", "_"))]
    juicios = [f for f in todos if f.name.startswith("juicios-")]
    if not parciales:
        return 1, f"fusionar: no hay parciales en {carpeta}", {}

    por_id: dict[str, dict] = {}
    origen: dict[str, str] = {}
    orden: list[str] = []
    conflictos: list[str] = []
    repetidos = 0
    esquema = 4
    for f in parciales:
        d, err = _cargar(f)
        if err:
            return 1, f"fusionar: {err}", {}
        errores = contratos.validar_artefacto("resultados", d)
        if errores:
            return 1, f"fusionar: {f.name} no cumple el contrato de resultados: {errores[0]}", {}
        esquema = d.get("esquema", esquema)
        for t in d["resultados"]:
            tid = t.get("test")
            if tid in por_id:
                if por_id[tid] == t:
                    repetidos += 1
                    continue
                conflictos.append(f"{tid} ({origen[tid]} ↔ {f.name})")
                if not ultimo_gana:
                    continue
            else:
                orden.append(tid)
            por_id[tid] = t
            origen[tid] = f.name

    if conflictos and not ultimo_gana:
        return 1, ("fusionar: ids con contenido distinto en varios parciales, NO se escribe: "
                   + "; ".join(conflictos[:5])
                   + " — resuélvelo o repite con --ultimo-gana"), {}

    conservados = []
    previo = run / "resultados.json"
    if previo.exists():
        d, err = _cargar(previo)
        if d and not contratos.validar_artefacto("resultados", d):
            conservados = [t for t in d["resultados"] if t.get("test") not in por_id]

    final = conservados + [por_id[i] for i in orden]
    aplicados = 0
    for f in juicios:
        d, err = _cargar(f)
        if err:
            return 1, f"fusionar: {err}", {}
        for t in final:
            if not t.get("juicio") and t.get("test") in d:
                t["juicio"] = d[t["test"]]
                aplicados += 1
    codigo, msg = artefacto.escribir(run, "resultados",
                                     json.dumps({"esquema": esquema, "resultados": final},
                                                ensure_ascii=False))
    resumen = {"parciales": [f.name for f in parciales], "tests": len(final),
               "de_parciales": len(orden), "conservados": len(conservados),
               "repetidos_identicos": repetidos, "conflictos": conflictos,
               "juicios_aplicados": aplicados,
               "ultimo_gana": ultimo_gana}
    if codigo:
        return 1, f"fusionar: {msg}", resumen
    _anotar(run, resumen)
    texto = (f"fusionar: {len(final)} tests en resultados.json · {len(parciales)} parcial(es) · "
             f"{repetidos} repetido(s) idéntico(s) · {len(conservados)} conservado(s) del previo")
    if conflictos:
        texto += f" · {len(conflictos)} conflicto(s) resuelto(s) por --ultimo-gana"
    return 0, texto, resumen


def _anotar(run: Path, resumen: dict):
    """Al journal, si el run tiene estado (un parcial suelto en tests no lo tiene)."""
    if not (run / "estado.json").exists():
        return
    from .estado import Estado
    Estado.cargar(run).registrar_paso({
        "fase": "4.1", "agente": "(runtime · fusionar)", "tipo": "fusion",
        "salida": f"{resumen['tests']} tests de {len(resumen['parciales'])} parciales",
        "conflictos": resumen["conflictos"][:10]})


def construir_parser(sub):
    p = sub.add_parser("fusionar", help="une _parcial/*.json en resultados.json, validado y sin ids duplicados")
    p.add_argument("--run-dir", required=True)
    p.add_argument("--ultimo-gana", action="store_true",
                   help="ante un id con contenido distinto, gana el parcial más reciente")
    p.set_defaults(func=main)
    return p


def main(args) -> int:
    codigo, mensaje, _ = fusionar(args.run_dir, ultimo_gana=args.ultimo_gana)
    print(mensaje)
    return codigo
