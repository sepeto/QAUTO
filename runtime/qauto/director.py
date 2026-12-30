"""director.py — el ÚNICO orquestador (reglas 2 y 3 de la casa).

Conduce cada fase: abre, comprueba precondiciones, valida el artefacto esperado
contra su esquema y cierra. NO importa nada que hable con un modelo: el criterio
lo aportan los agentes por fuera; aquí solo vive lo determinista. Un test
comprueba que este módulo no importa clientes de LLM.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import contratos
from .estado import Estado, FASES, NOMBRES

# Artefacto que cada fase debe dejar validado (None = sin artefacto de disco).
ARTEFACTO_ESPERADO = {
    "1": None,               # Preparativos: doctor/semáforo, sin artefacto propio
    "2": "mapa",             # Cartógrafo → mapa.json
    "3": "journeys",         # Explorador → journeys.json
    "4.1": "resultados",     # Probador → resultados.json
    "4.2": None,             # Auditoría → medidas en _bruto/ + auditoria luego
    "5": None,               # Abogado del Diablo → refutación dentro de hallazgos
    "6": "auditoria",        # Notas e Informe → auditoria.json (+ index.html)
    "7": None,               # Examen a Ciegas
    "8": None,               # Cronista → retrospectiva.md
}


# Especialista que aporta el criterio de cada fase (lo despacha el orquestador).
AGENTE_POR_FASE = {
    "1": "(runtime · doctor)", "2": "qauto-cartografo", "3": "qauto-explorador",
    "4.1": "qauto-probador", "4.2": "qauto-auditor", "5": "qauto-abogado-del-diablo",
    "6": "qauto-juez + qauto-evaluador + qauto-cronista (relato)", "7": "qauto-respondedor-ciego", "8": "qauto-cronista",
}

# Artefactos que una fase exige ADEMÁS del esperado. Se validan contra su
# contrato siempre (también con --forzar): son artefactos, no puertas.
ARTEFACTOS_EXTRA = {
    "6": ["relato"],   # relato.json → informe legible (skill qauto-informe)
    "8": ["relato"],   # se vuelve definitivo: provisional=false
}

# Solape explícito. Una fase de esta tabla puede ABRIRSE con
# `ejecutar --fase N --solapar` sin esperar a las anteriores que lista
# `abre_sin`, y CERRARSE con `ejecutar --fase N` sin esperar a `cierra_sin`.
# Sigue habiendo un solo Director: el solape lo abre y lo cierra él, y queda
# en estado.json (fase.solape) y en el journal. Fuera de esta tabla, no hay solape.
SOLAPES = {
    "4.2": {"abre_sin": ["2", "3", "4.1"], "cierra_sin": ["2", "3", "4.1"],
            "graves": False,
            "por_que": "la auditoría (seguridad, SEO, carga, axe) mide la URL, no necesita el mapa"},
    "5":   {"abre_sin": ["4.1", "4.2"], "cierra_sin": [],
            "graves": True,
            "por_que": "se refuta cada hallazgo grave en cuanto aparece, sin esperar a toda la 4.1"},
}

# Documentos (no JSON) que la fase 7 y la 8 deben dejar escritos y no vacíos.
DOCUMENTOS_FASE = {
    "7": ["_ciego/respuestas.md", "examen.md"],   # respondedor ciego + juez en modo examen
    "8": ["retrospectiva.md"],                     # Cronista
}

# Factor de cobertura mínima por nivel (proporción, agnóstico de la web).
FACTOR_COBERTURA = {"estandar": 0.6, "profundo": 0.8, "exhaustivo": 0.95}


def _leer(run_dir, nombre):
    p = Path(run_dir) / nombre
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def gate(run_dir, fase: str, profundidad: str) -> tuple[bool, str]:
    """Puerta de completitud por fase+nivel (RF-103). Proporciones, no números fijos."""
    factor = FACTOR_COBERTURA.get(profundidad, 0.6)
    mapa = _leer(run_dir, "mapa.json")
    estados = mapa.get("estados", [])
    if fase == "2":
        universo = mapa.get("universo_estimado") or len(estados)
        if universo and len(estados) < max(1, int(universo * factor)):
            return False, f"cobertura de mapa {len(estados)}/{universo} < {int(factor*100)}% del nivel {profundidad}"
    if fase == "3":
        journeys = _leer(run_dir, "journeys.json").get("journeys", [])
        if not journeys:
            return False, "no hay journeys con criterio"
        if profundidad in ("profundo", "exhaustivo") and len(journeys) < max(1, int(len(estados) * 0.5)):
            return False, f"journeys {len(journeys)} < 50% de las secciones ({len(estados)}) en nivel {profundidad}"
        if any(not j.get("criterio_aceptacion") for j in journeys):
            return False, "algún journey sin criterio_aceptacion"
        n = sum(1 for j in journeys if j.get("hero"))
        if not 1 <= n <= 4:
            return False, f"hay {n} hero journeys: marca de 1 a 4, los que explican lo más importante de la web"
    if fase == "4.1":
        res = _leer(run_dir, "resultados.json").get("resultados", [])
        if not res:
            return False, "no hay pruebas ejecutadas"
        # toda prueba de UI necesita evidencia (RF-116)
        sin_ev = [r["test"] for r in res if r.get("tipo") in ("e2e", "mixto")
                  and not (r.get("evidencia") and r["evidencia"][0].get("captura"))]
        if sin_ev:
            return False, f"pruebas de UI sin evidencia: {sin_ev[:3]}"
        flojas = [r["test"] for r in res if r.get("tipo") in ("e2e", "mixto") and r["veredicto"] != "no_evaluado"
                  and any(not (e.get("esperado") and e.get("ocurrido")) for e in r["evidencia"])]
        if flojas:
            return False, f"pasos sin «esperado» y «ocurrido»: {flojas[:3]}"
        from .prueba import problemas_de_evidencia
        mal = problemas_de_evidencia(run_dir, res, _leer(run_dir, "journeys.json").get("journeys", []))
        if mal:
            return False, "faltan evidencias: " + "; ".join(mal[:3])
        if profundidad in ("profundo", "exhaustivo") and len(res) < max(1, int(len(estados) * factor)):
            return False, f"pruebas {len(res)} < {int(factor*100)}% de secciones ({len(estados)}) en nivel {profundidad}"
    if fase == "6":
        graves = [h.get("id") for h in _leer(run_dir, "auditoria.json").get("hallazgos", [])
                  if h.get("severidad") in ("critica", "alta")
                  and (h.get("refutacion") or {}).get("estado") == "sin_refutar"]
        if graves:
            return False, f"hallazgos graves sin refutar: {graves[:3]}"
        res = _leer(run_dir, "resultados.json").get("resultados", [])
        sin_juicio = [r["test"] for r in res if not r.get("juicio")]
        if sin_juicio:
            return False, f"tests sin juicio del juez: {sin_juicio[:3]}"
        sin_proc = [r["test"] for r in res if not (r.get("juicio") or {}).get("procedencia")]
        if sin_proc:
            return False, f"juicio sin sello de procedencia: {sin_proc[:3]}"
        if not (Path(run_dir) / "evaluacion.json").exists():
            return False, "falta evaluacion.json (el evaluador holístico no corrió)"
    # 7 y 8 no tienen artefacto JSON, pero sí un documento sin el que no pueden
    # cerrarse (regla 5): antes, abrirlas era cerrarlas en el acto.
    for f, docs in DOCUMENTOS_FASE.items():
        if fase == f:
            falta = [d for d in docs if not (Path(run_dir) / d).is_file()
                     or not (Path(run_dir) / d).read_text(encoding="utf-8").strip()]
            if falta:
                return False, f"falta {', '.join(falta)} ({AGENTE_POR_FASE[f]})"
    return True, ""


def hallazgos_graves(run_dir) -> list[str]:
    """Ids de lo que ya merece refutarse: tests que fallan (en resultados.json o
    en `_parcial/*.json`) y hallazgos `critica`/`alta` en auditoria.json o en un
    parcial que traiga `hallazgos`. Determinista: solo cuenta lo escrito."""
    run_dir = Path(run_dir)
    fuentes = [run_dir / "resultados.json", run_dir / "auditoria.json"]
    fuentes += sorted((run_dir / "_parcial").glob("*.json")) if (run_dir / "_parcial").is_dir() else []
    ids: list[str] = []
    for f in fuentes:
        if not f.exists():
            continue
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            continue
        for r in d.get("resultados", []) if isinstance(d, dict) else []:
            if isinstance(r, dict) and r.get("veredicto") == "falla" and r.get("test") not in ids:
                ids.append(r.get("test"))
        for h in d.get("hallazgos", []) if isinstance(d, dict) else []:
            if isinstance(h, dict) and h.get("severidad") in ("critica", "alta") and h.get("id") not in ids:
                ids.append(h.get("id"))
    return [i for i in ids if i]


def solapar(run_dir, fase: str) -> int:
    """Abre `fase` en solape (sin cerrarla). Queda registrado; la cierra
    después `ejecutar --fase N` como cualquier otra."""
    regla = SOLAPES.get(fase)
    if regla is None:
        print(f"Fase {fase}: no admite solape. Solo {sorted(SOLAPES)} (ver director.SOLAPES).")
        return 2
    est = Estado.cargar(run_dir)
    actual = est.datos["fases"][fase]["estado"]
    if actual in ("completada", "omitida"):
        print(f"Fase {fase} ya está {actual}; no hay nada que solapar.")
        return 1
    graves = hallazgos_graves(run_dir) if regla["graves"] else []
    if regla["graves"] and not graves:
        print(f"Fase {fase}: todavía no hay hallazgos graves que refutar; no se abre.")
        return 1
    pendientes = [a for a in FASES[:FASES.index(fase)]
                  if est.datos["fases"][a]["estado"] not in ("completada", "omitida")]
    try:
        est.abrir(fase, no_espera=regla["abre_sin"])
    except RuntimeError as e:
        print(f"Fase {fase}: no se puede solapar: {e}")
        return 1
    est = Estado.cargar(run_dir)
    est.datos["fases"][fase]["solape"] = {
        "con": [a for a in pendientes if a in regla["abre_sin"]],
        "graves_al_abrir": graves[:20], "por_que": regla["por_que"]}
    est.guardar()
    est.registrar_paso({"fase": fase, "tipo": "solape", "agente": AGENTE_POR_FASE.get(fase),
                        "salida": f"fase {fase} abierta en solape con {pendientes or 'ninguna'} "
                                  f"abiertas — {regla['por_que']}",
                        "graves": graves[:20]})
    extra = f" · {len(graves)} hallazgo(s) grave(s) para refutar" if graves else ""
    print(f"Fase {fase} · {NOMBRES[fase]} abierta en SOLAPE (no espera a {pendientes or 'nada'}){extra}. "
          f"Ciérrala con: python -m qauto ejecutar --fase {fase} --run-dir <RUN>")
    return 0


def _post_cierre(run_dir, fase: str) -> tuple[bool, str]:
    """Lo determinista que una fase produce al cerrar: el informe legible."""
    from . import relato
    try:
        if fase == "6":
            relato.generar(run_dir)
        elif fase == "8":
            relato.marcar_definitivo(run_dir)
    except Exception as e:  # noqa: BLE001 — se declara, no se esconde
        return False, f"no se pudo generar el informe legible: {e}"
    return True, ""


def plan_texto(run_dir=None) -> str:
    prof = "estandar"
    if run_dir and (Path(run_dir) / "estado.json").exists():
        prof = Estado.cargar(run_dir).profundidad()
    lineas = [f"Plan del run · numeración única · profundidad: {prof}"]
    for f in FASES:
        art = ARTEFACTO_ESPERADO.get(f)
        art_txt = f" → {art}.json" if art else ""
        if ARTEFACTOS_EXTRA.get(f):
            art_txt += "".join(f" + {x}.json" for x in ARTEFACTOS_EXTRA[f])
        if f in SOLAPES:
            art_txt += " · admite --solapar"
        lineas.append(f"  fase-de-run {f} · {NOMBRES[f]} · agente: {AGENTE_POR_FASE[f]}{art_txt}")
    lineas.append("\nEl orquestador despacha el agente de cada fase, escribe el artefacto")
    lineas.append("con `qauto artefacto`, y cierra con `qauto ejecutar --fase N`. La fase")
    lineas.append("FALLA si no supera su puerta de completitud para el nivel elegido.")
    lineas.append("Solape: `ejecutar --fase 4.2 --solapar` tras la 1; `ejecutar --fase 5")
    lineas.append("--solapar` en cuanto haya un hallazgo grave. Queda en el journal.")
    return "\n".join(lineas)


def ejecutar(run_dir, fase: str, forzar=False, solapar_fase=False) -> int:
    if solapar_fase:
        return solapar(run_dir, fase)
    est = Estado.cargar(run_dir)
    prof = est.profundidad()
    # Una fase abierta en solape cierra sin esperar a las que su regla dice.
    no_espera = (SOLAPES[fase]["cierra_sin"]
                 if fase in SOLAPES and est.datos["fases"][fase].get("solape") else ())
    try:
        est.abrir(fase, forzar=forzar, no_espera=no_espera)
    except RuntimeError as e:
        print(f"Fase {fase} no se puede abrir: {e}")
        return 1
    esperado = ARTEFACTO_ESPERADO.get(fase)
    if esperado:
        ruta = Path(run_dir) / f"{esperado}.json"
        if not ruta.exists():
            est.fallar(fase, f"falta el artefacto esperado {esperado}.json")
            print(f"Fase {fase} FALLIDA: no se escribió {esperado}.json")
            return 1
        inst = json.loads(ruta.read_text(encoding="utf-8"))
        errores = contratos.validar_artefacto(esperado, inst)
        if errores:
            est.fallar(fase, f"{esperado}.json inválido: {errores[0]}")
            print(f"Fase {fase} FALLIDA: {esperado}.json inválido: {errores[0]}")
            return 1
    for extra in ARTEFACTOS_EXTRA.get(fase, []):
        ruta = Path(run_dir) / f"{extra}.json"
        if not ruta.exists():
            est.fallar(fase, f"falta {extra}.json (skill qauto-informe)")
            print(f"Fase {fase} FALLIDA: falta {extra}.json — escríbelo con la skill qauto-informe "
                  f"y `python -m qauto artefacto --nombre {extra}`")
            return 1
        errores = contratos.validar_artefacto(extra, json.loads(ruta.read_text(encoding="utf-8")))
        if errores:
            est.fallar(fase, f"{extra}.json inválido: {errores[0]}")
            print(f"Fase {fase} FALLIDA: {extra}.json inválido: {errores[0]}")
            return 1
    # Puerta de completitud por nivel (RF-103)
    if not forzar:
        ok, motivo = gate(run_dir, fase, prof)
        if not ok:
            est.fallar(fase, f"puerta no superada: {motivo}")
            print(f"Fase {fase} FALLIDA en la puerta ({prof}): {motivo}")
            return 1
    ok, motivo = _post_cierre(run_dir, fase)
    if not ok:
        est.fallar(fase, motivo)
        print(f"Fase {fase} FALLIDA: {motivo}")
        return 1
    artefactos = ([f"{esperado}.json"] if esperado else []) + \
        [f"{x}.json" for x in ARTEFACTOS_EXTRA.get(fase, [])]
    if fase in ("6", "8"):
        artefactos.append("informe/index.html")
    est.cerrar(fase, artefactos=artefactos or None)
    est.registrar_paso({"fase": fase, "agente": AGENTE_POR_FASE.get(fase),
                        "salida": f"fase {fase} cerrada, puerta {prof} superada"})
    if fase in ("6", "8"):
        from . import informe
        informe.escribir(run_dir)       # otra vez, para que el informe cuente ya esta fase
    print(f"Fase {fase} · {NOMBRES[fase]} completada (puerta {prof} superada)")
    return 0


def construir_parser(sub):
    p = sub.add_parser("ejecutar", help="conduce una fase del run (único Director)")
    p.add_argument("--run-dir", required=True)
    p.add_argument("--fase", required=True, choices=FASES)
    p.add_argument("--plan", action="store_true")
    p.add_argument("--forzar", action="store_true")
    p.add_argument("--solapar", action="store_true",
                   help="abre la fase en solape (solo 4.2 y 5, ver SOLAPES); no la cierra")
    p.set_defaults(func=main)

    q = sub.add_parser("plan", help="el plan del run: fase→agente→artefacto→puerta")
    q.add_argument("--run-dir")
    q.set_defaults(func=main_plan)
    return p


def main(args) -> int:
    if args.plan:
        print(plan_texto(args.run_dir))
        return 0
    return ejecutar(args.run_dir, args.fase, forzar=args.forzar,
                    solapar_fase=getattr(args, "solapar", False))


def main_plan(args) -> int:
    print(plan_texto(getattr(args, "run_dir", None)))
    return 0
