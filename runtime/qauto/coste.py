"""coste.py — el consumo real del run, medido y no estimado.

Durante dos versiones este sistema declaró `coste_eur: null` con un motivo
escrito: «este harness no expone de forma fiable el consumo a una skill». Era
verdad para lo que se intentó entonces —preguntarle al harness en caliente— y
sigue siéndolo. Pero el consumo **sí está escrito**, después, en el transcript
de la sesión de Claude Code: un `.jsonl` por sesión donde cada respuesta del
modelo lleva su bloque `usage`.

Así que esto no es una estimación con otro nombre. Es leer un registro.

## Por qué cada concepto va por separado

La factura de un run agéntico no se parece a lo que la intuición dice. Medido
sobre una sesión real de este mismo proyecto:

    lectura de caché   22,9 M tokens →  49 % del coste
    salida                254 K      →  27 %
    escritura de caché    565 K      →  24 %
    entrada fresca            304    →   0 %

El grueso no es generar texto: es **volver a leer la conversación entera** en
cada turno. Un total agregado de «tokens» escondería justo eso, que es la
palanca. Por eso `tokens` tiene un campo por concepto y cada uno su precio.

Los tokens de razonamiento son un **subconjunto** de la salida (van en
`output_tokens_details`), no un extra: sumarlos aparte duplicaría la factura.
Se declaran igualmente porque son la parte que el nivel de esfuerzo mueve.

## Cómo se reparte por fase

Por ventana de tiempo. Cada fase escribe `abierta_en` y `cerrada_en`; una
petición del transcript cae en la fase cuya ventana la contiene. Las que no
caen en ninguna **no se reparten**: se cuentan en `sin_atribuir` y se dicen.
Inventar un prorrateo sería exactamente la cifra de relleno que prohíbe la
regla 6.

  python -m qauto coste --run-dir <RUN> [--transcript <fichero.jsonl>]
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import datetime
from pathlib import Path

from .estado import FASES, NOMBRES

# ── Tarifa ───────────────────────────────────────────────────────────────────
# Precios base por millón de tokens. Los multiplicadores de caché son los
# documentados por Anthropic: lectura 0,1x la entrada; escritura 1,25x con TTL
# de 5 minutos y 2x con TTL de 1 hora.
TARIFAS = {
    "claude-opus-5":     {"entrada": 5.0, "salida": 25.0},
    "claude-opus-4-8":   {"entrada": 5.0, "salida": 25.0},
    "claude-fable-5":    {"entrada": 10.0, "salida": 50.0},
    "claude-sonnet-5":   {"entrada": 2.0, "salida": 10.0},
    "claude-haiku-4-5":  {"entrada": 1.0, "salida": 5.0},
}
MODELO_POR_DEFECTO = "claude-opus-5"
MULT_CACHE_LECTURA = 0.1
MULT_CACHE_5M = 1.25
MULT_CACHE_1H = 2.0
USD_EUR = 0.92
FUENTE_TARIFA = "Tabla de precios de la API de Anthropic (skill claude-api)"
FECHA_TARIFA = "2026-06-24"

# Naturaleza de cada fase: dónde se puede gastar un token y dónde no.
NATURALEZA = {
    "1": "determinista", "2": "orquestacion", "3": "orquestacion",
    "4.1": "mixta", "4.2": "mixta", "5": "orquestacion",
    "6": "mixta", "7": "orquestacion", "8": "orquestacion",
}


def tarifa_de(modelo: str) -> dict:
    """Precios por millón de tokens, concepto a concepto."""
    base = TARIFAS.get(modelo) or TARIFAS[MODELO_POR_DEFECTO]
    return {
        "modelo": modelo,
        "entrada_usd_mtok": base["entrada"],
        "salida_usd_mtok": base["salida"],
        "cache_lectura_usd_mtok": round(base["entrada"] * MULT_CACHE_LECTURA, 4),
        "cache_escritura_5m_usd_mtok": round(base["entrada"] * MULT_CACHE_5M, 4),
        "cache_escritura_1h_usd_mtok": round(base["entrada"] * MULT_CACHE_1H, 4),
        "usd_eur": USD_EUR,
        "fuente": FUENTE_TARIFA,
        "fecha_tarifa": FECHA_TARIFA,
    }


def _vacio() -> dict:
    return {"entrada": 0, "cache_escritura_5m": 0, "cache_escritura_1h": 0,
            "cache_lectura": 0, "salida": 0, "razonamiento": 0,
            "busquedas_web": 0, "fetch_web": 0,
            "_peticiones": 0, "_subagente": 0}


def precio(tok: dict, tarifa: dict) -> float:
    """Dólares de un paquete de tokens. Razonamiento NO se suma: ya va en salida."""
    m = 1_000_000
    return round(
        tok.get("entrada", 0) / m * tarifa["entrada_usd_mtok"]
        + tok.get("cache_escritura_5m", 0) / m * tarifa["cache_escritura_5m_usd_mtok"]
        + tok.get("cache_escritura_1h", 0) / m * tarifa["cache_escritura_1h_usd_mtok"]
        + tok.get("cache_lectura", 0) / m * tarifa["cache_lectura_usd_mtok"]
        + tok.get("salida", 0) / m * tarifa["salida_usd_mtok"], 6)


def _acumular(dest: dict, u: dict, sidechain: bool):
    cc = u.get("cache_creation") or {}
    dest["entrada"] += u.get("input_tokens", 0) or 0
    dest["cache_escritura_1h"] += cc.get("ephemeral_1h_input_tokens", 0) or 0
    dest["cache_escritura_5m"] += cc.get("ephemeral_5m_input_tokens", 0) or 0
    dest["cache_lectura"] += u.get("cache_read_input_tokens", 0) or 0
    dest["salida"] += u.get("output_tokens", 0) or 0
    dest["razonamiento"] += (u.get("output_tokens_details") or {}).get("thinking_tokens", 0) or 0
    st = u.get("server_tool_use") or {}
    dest["busquedas_web"] += st.get("web_search_requests", 0) or 0
    dest["fetch_web"] += st.get("web_fetch_requests", 0) or 0
    dest["_peticiones"] += 1
    dest["_subagente"] += 1 if sidechain else 0


def _cuando(iso: str | None):
    """ISO-8601 → datetime comparable, o None. Tolera 'Z' y la falta de zona."""
    if not iso:
        return None
    try:
        d = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=__import__("datetime").timezone.utc)


def peticiones_del_transcript(ruta) -> list[dict]:
    """Cada respuesta del modelo con su hora, su uso y si fue de un subagente.

    Una línea ilegible se salta en silencio: un transcript se escribe mientras
    la sesión corre y la última línea puede estar a medio escribir.
    """
    salida = []
    p = Path(ruta)
    if not p.exists():
        return salida
    with p.open(encoding="utf-8", errors="ignore") as f:
        for linea in f:
            linea = linea.strip()
            if not linea:
                continue
            try:
                d = json.loads(linea)
            except json.JSONDecodeError:
                continue
            msg = d.get("message") or {}
            u = msg.get("usage")
            if not u:
                continue
            salida.append({
                "en": _cuando(d.get("timestamp")),
                "modelo": msg.get("model") or MODELO_POR_DEFECTO,
                "usage": u,
                "sidechain": bool(d.get("isSidechain")),
                "sesion": d.get("sessionId"),
            })
    return salida


def transcripts_del_proyecto(cwd=None) -> list[Path]:
    """Los .jsonl de la carpeta de proyecto de Claude Code, del más reciente al

    más antiguo. El nombre de la carpeta es el cwd con los separadores
    convertidos en guiones, que es como los guarda el propio harness.
    """
    cwd = Path(cwd or os.getcwd()).resolve()
    slug = str(cwd).replace("\\", "-").replace("/", "-").replace(":", "-")
    base = Path.home() / ".claude" / "projects"
    if not base.exists():
        return []
    candidatas = [base / slug]
    # El cwd del run suele colgar por debajo del proyecto: se prueba hacia arriba.
    for padre in cwd.parents:
        s = str(padre).replace("\\", "-").replace("/", "-").replace(":", "-")
        candidatas.append(base / s)
    vistos, salida = set(), []
    for c in candidatas:
        if c.exists() and c.is_dir() and c not in vistos:
            vistos.add(c)
            salida += sorted(c.glob("*.jsonl"), key=lambda x: x.stat().st_mtime, reverse=True)
    return salida


def ventanas(estado: dict) -> list[tuple]:
    """(fase, inicio, fin) del intervalo en que de verdad se trabajó en cada fase.

    El primer intento usaba `abierta_en` como inicio, y no servía para nada: el
    Director abre y cierra la fase **en la misma llamada**, porque el agente
    hace todo el trabajo ANTES de invocar `ejecutar --fase N`. Medido sobre tres
    runs reales: las 9 fases duraban 0,0 s y el reparto de coste no atribuía
    nada. Lo encontró un juez adversarial leyendo la retrospectiva.

    El trabajo de una fase ocurre entre que se cerró la anterior y que se cierra
    ella. Eso sí es una ventana real, y no exige cambiar el protocolo.
    """
    cierres = []
    for f in FASES:
        d = (estado.get("fases") or {}).get(f) or {}
        cierres.append((f, _cuando(d.get("abierta_en")), _cuando(d.get("cerrada_en"))))

    out, anterior = [], None
    for f, abierta, cerrada in cierres:
        if cerrada is None:
            continue
        # El inicio real es el cierre de la fase anterior; si no lo hay (primera
        # fase del run), se cae a `abierta_en`, que al menos acota por arriba.
        ini = anterior or abierta
        if ini and ini <= cerrada:
            out.append((f, ini, cerrada))
        anterior = cerrada
    return out


def medir(run_dir, transcript=None, cwd=None) -> dict:
    """El artefacto de coste del run. Medición si hay transcript; si no, lo dice."""
    run_dir = Path(run_dir)
    est_p = run_dir / "estado.json"
    estado = json.loads(est_p.read_text(encoding="utf-8")) if est_p.exists() else {}

    rutas = [Path(transcript)] if transcript else transcripts_del_proyecto(cwd)
    peticiones, usadas = [], []
    for r in rutas:
        ps = peticiones_del_transcript(r)
        if ps:
            peticiones += ps
            usadas.append(r)
        if transcript:
            break

    vs = ventanas(estado)
    if not peticiones:
        return _sin_transcript(estado, vs, bool(rutas))

    modelo = peticiones[0]["modelo"]
    tarifa = tarifa_de(modelo)

    # Si NINGUNA fase declaró horas, no hay forma de saber qué parte del
    # transcript es de este run. Publicar el total de la sesión como si fuera
    # el coste del run es peor que no publicar nada: parece medido y no lo es.
    if not vs:
        return _sin_ventanas(estado, rutas)

    por_fase = {f: _vacio() for f, _, _ in vs}
    total, sin_atribuir = _vacio(), 0
    for p in peticiones:
        _acumular(total, p["usage"], p["sidechain"])
        destino = None
        for f, ini, fin in vs:
            if p["en"] and p["en"] >= ini and (fin is None or p["en"] <= fin):
                destino = f
                break
        if destino:
            _acumular(por_fase[destino], p["usage"], p["sidechain"])
        else:
            sin_atribuir += 1

    fases = []
    for f in FASES:
        d = (estado.get("fases") or {}).get(f) or {}
        nat = NATURALEZA.get(f, "orquestacion")
        if d.get("estado") in (None, "pendiente", "omitida"):
            nat = "no_ejecutada"
        tok = por_fase.get(f)
        ini, fin = _cuando(d.get("abierta_en")), _cuando(d.get("cerrada_en"))
        seg = round((fin - ini).total_seconds(), 1) if ini and fin else None
        entrada = {"fase": f, "nombre": NOMBRES[f], "naturaleza": nat}
        if tok and tok["_peticiones"]:
            entrada["medido"] = {
                "segundos": seg, "peticiones": tok["_peticiones"],
                "peticiones_subagente": tok["_subagente"],
                "tokens_entrada": tok["entrada"],
                "tokens_cache_escritura": tok["cache_escritura_5m"] + tok["cache_escritura_1h"],
                "tokens_cache_lectura": tok["cache_lectura"],
                "tokens_salida": tok["salida"],
                "tokens_razonamiento": tok["razonamiento"],
                "usd": precio(tok, tarifa),
            }
            entrada["confianza"] = "alta"
        else:
            entrada["medido"] = {"segundos": seg, "peticiones": 0, "usd": 0.0}
            entrada["confianza"] = "alta" if nat == "determinista" else "ninguna"
            entrada["nota"] = ("Fase determinista: es código, no pasa por el modelo."
                               if nat == "determinista" else
                               "Sin peticiones dentro de su ventana. Si la fase se "
                               "condujo desde otra sesión, su consumo está en el "
                               "transcript de aquella, no en este.")
        fases.append(entrada)

    # Hay ventanas pero ninguna petición cayó dentro: el run se condujo en otra
    # sesión, u otro día. Mismo criterio que arriba — no se publica un total.
    if sin_atribuir == total["_peticiones"]:
        return _sin_ventanas(estado, rutas, ventana=_intervalo(peticiones),
                             solapamiento=False)

    usd = precio(total, tarifa)
    return {
        "esquema": 2,
        "es_estimacion": False,
        "metodo": (
            "Medición, no estimación. Se lee el bloque `usage` de cada respuesta "
            "del modelo en el transcript de la sesión de Claude Code y se valora "
            "con la tarifa publicada. Cada concepto va con su precio: la lectura "
            "de caché cuesta 0,1x la entrada, la escritura 1,25x (TTL 5 min) o 2x "
            "(TTL 1 h). Los tokens de razonamiento son un subconjunto de la salida "
            "y no se suman aparte. El reparto por fase se hace por ventana de "
            "tiempo (`abierta_en`/`cerrada_en`); lo que no cae en ninguna ventana "
            "no se prorratea, se declara en `procedencia.sin_atribuir`."),
        "supuestos": [
            f"Cambio USD→EUR fijo a {USD_EUR}. No es una cotización del día.",
            "Se contabiliza toda la sesión que solapa con el run: si en la misma "
            "sesión se hizo otra cosa entre fases, ese consumo cae dentro de la "
            "ventana de una fase y se le atribuye.",
            "El transcript es local. Si el run se condujo desde varias máquinas o "
            "sesiones, solo se ve la parte de las que estén en este disco.",
        ],
        "procedencia": {
            "transcript": str(usadas[0]) if usadas else None,
            "sesiones": sorted({p["sesion"] for p in peticiones if p.get("sesion")}),
            "peticiones": total["_peticiones"],
            "peticiones_subagente": total["_subagente"],
            "ventana": _intervalo(peticiones),
            "sin_atribuir": sin_atribuir,
        },
        "tarifa": tarifa,
        "tokens": {k: v for k, v in total.items() if not k.startswith("_")},
        "fases": fases,
        "total_usd": usd,
        "total_eur": round(usd * USD_EUR, 4),
        "aviso": (
            f"{sin_atribuir} petición(es) fuera de toda ventana de fase: cuentan en "
            f"el total y no en ninguna fase." if sin_atribuir else
            "Todas las peticiones caen dentro de la ventana de alguna fase."),
    }


def _intervalo(peticiones) -> str | None:
    horas = [p["en"] for p in peticiones if p["en"]]
    if not horas:
        return None
    return f"{min(horas).isoformat()}/{max(horas).isoformat()}"


def _sin_ventanas(estado, rutas, ventana=None, solapamiento=True) -> dict:
    """Hay transcript, pero no se puede saber qué parte pertenece a este run.

    Pasa con los runs anteriores a que las fases guardaran hora, y con los que
    se condujeron desde otra sesión. Es un hueco declarado, no un cero.
    """
    if solapamiento:
        motivo = ("Ninguna fase de este run declaró `abierta_en`. Es un run "
                  "anterior a que el sistema guardara la hora de cada fase, así "
                  "que no hay forma de separar su consumo del de la sesión.")
    else:
        motivo = (f"El transcript disponible cubre {ventana}, que no solapa con "
                  "ninguna ventana de fase de este run. El run se condujo desde "
                  "otra sesión, cuyo transcript no está en este disco.")
    art = _sin_transcript(estado, ventanas(estado), bool(rutas))
    art["metodo"] = ("Sin medición atribuible. " + motivo + " Se prefiere declarar "
                     "el hueco antes que publicar el total de la sesión como si "
                     "fuera el coste del run: parecería medido sin serlo.")
    art["aviso"] = "⚪ Coste no atribuible a este run. " + motivo
    return art


def _sin_transcript(estado, vs, habia_rutas) -> dict:
    """Sin transcript no se inventa una cifra: se declara el hueco (regla 6)."""
    motivo = ("No se encontró ningún transcript de sesión en ~/.claude/projects/."
              if not habia_rutas else
              "Se encontró el transcript pero ninguna respuesta del modelo llevaba "
              "bloque `usage`.")
    fases = []
    for f in FASES:
        d = (estado.get("fases") or {}).get(f) or {}
        nat = NATURALEZA.get(f, "orquestacion")
        if d.get("estado") in (None, "pendiente", "omitida"):
            nat = "no_ejecutada"
        ini, fin = _cuando(d.get("abierta_en")), _cuando(d.get("cerrada_en"))
        fases.append({
            "fase": f, "nombre": NOMBRES[f], "naturaleza": nat,
            "medido": {"segundos": round((fin - ini).total_seconds(), 1)
                       if ini and fin else None},
            "estimado": {"tokens_entrada": None, "tokens_salida": None, "usd": None},
            "confianza": "alta" if nat == "determinista" else "ninguna",
            "nota": motivo if nat != "determinista" else
                    "Fase determinista: es código, no pasa por el modelo.",
        })
    return {
        "esquema": 2, "es_estimacion": True,
        "metodo": ("Sin medición. " + motivo + " Los tiempos por fase sí son "
                   "reales (salen de estado.json); el consumo no se estima a "
                   "ojo: se deja en null y se dice por qué."),
        "procedencia": None,
        "tarifa": tarifa_de(MODELO_POR_DEFECTO),
        "tokens": None, "fases": fases,
        "total_usd": None, "total_eur": None,
        "aviso": "⚪ Coste no medido. " + motivo,
    }


def construir_parser(sub):
    p = sub.add_parser("coste", help="mide el consumo real del run desde el transcript")
    p.add_argument("--run-dir", required=True)
    p.add_argument("--transcript", help="fichero .jsonl concreto (por defecto se busca)")
    p.add_argument("--json", action="store_true", help="vuelca el artefacto por pantalla")
    p.set_defaults(func=main)
    return p


def main(args) -> int:
    from . import contratos
    art = medir(args.run_dir, transcript=getattr(args, "transcript", None))
    errores = contratos.validar_artefacto("coste", art)
    if errores:
        print("coste: el artefacto no cumple su contrato: " + "; ".join(errores[:3]))
        return 1
    destino = Path(args.run_dir) / "coste.json"
    destino.write_text(json.dumps(art, ensure_ascii=False, indent=2), encoding="utf-8")
    if getattr(args, "json", False):
        print(json.dumps(art, ensure_ascii=False, indent=2))
        return 0
    if art["es_estimacion"]:
        print(f"coste: {art['aviso']}")
        return 0
    t, pr = art["tokens"], art["procedencia"]
    print(f"coste: {art['total_usd']:.4f} USD ({art['total_eur']:.4f} EUR) · "
          f"{pr['peticiones']} peticiones ({pr['peticiones_subagente']} de subagente)")
    print(f"  entrada fresca      {t['entrada']:>12,}")
    print(f"  escritura de cache  {t['cache_escritura_5m'] + t['cache_escritura_1h']:>12,}")
    print(f"  lectura de cache    {t['cache_lectura']:>12,}")
    print(f"  salida              {t['salida']:>12,}  (razonamiento {t['razonamiento']:,})")
    print(f"  escrito en {destino}")
    return 0
