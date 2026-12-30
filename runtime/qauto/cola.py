"""cola.py — el puente web→terminal (RF-24, bidireccional).

La web no puede ejecutar un orquestador LLM: escribe un **pedido** en la cola, y la
terminal (la sesión de Claude Code) lo recoge y lanza el run. Este módulo es lo que
la terminal consulta.

  python -m qauto cola --base-dir D --siguiente   # saca el pedido más antiguo (lo marca tomado)
  python -m qauto cola --base-dir D --listar       # lista los pendientes
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def _dir_cola(base_dir) -> Path:
    d = Path(base_dir) / "_cola"
    d.mkdir(parents=True, exist_ok=True)
    return d


def encolar(base_dir, pedido: dict) -> Path:
    """Escribe un pedido en la cola. Devuelve su ruta."""
    d = _dir_cola(base_dir)
    nombre = f"pedido-{pedido.get('id','sin-id')}.json"
    ruta = d / nombre
    ruta.write_text(json.dumps(pedido, ensure_ascii=False, indent=2), encoding="utf-8")
    return ruta


def pendientes(base_dir) -> list[Path]:
    return sorted(p for p in _dir_cola(base_dir).glob("pedido-*.json"))


def siguiente(base_dir) -> dict | None:
    """Saca el pedido más antiguo y lo marca como tomado (.taken). None si no hay."""
    ps = pendientes(base_dir)
    if not ps:
        return None
    p = ps[0]
    pedido = json.loads(p.read_text(encoding="utf-8"))
    p.rename(p.with_suffix(".json.taken"))
    return pedido


def construir_parser(sub):
    p = sub.add_parser("cola", help="puente web→terminal: pedidos de run")
    p.add_argument("--base-dir", required=True)
    p.add_argument("--siguiente", action="store_true")
    p.add_argument("--listar", action="store_true")
    p.set_defaults(func=main)
    return p


def main(args) -> int:
    if args.siguiente:
        ped = siguiente(args.base_dir)
        print(json.dumps(ped, ensure_ascii=False) if ped else "")
        return 0
    for p in pendientes(args.base_dir):
        print(p.name)
    return 0


# ═════════════════════════════════════════════════════════════════════════════
# Peticiones en caliente
#
# El mismo puente, un segundo tipo de mensaje. `pedido-*.json` dice «lanza un
# run»; `peticion-*.json` dice «añade esto al run que ya está corriendo».
#
# Las funciones de arriba NO se tocan: el camino por el que la terminal recibe
# los pedidos es el que ya está probado, y romperlo dejaría el sistema sin
# puente sin que nadie se entere hasta el siguiente run.
# ═════════════════════════════════════════════════════════════════════════════

import time
import uuid

# Dónde puede parar el Director a mirar la cola. No se inventa un punto nuevo:
# «entre fases» es donde ya comprueba `_control_stop`.
PUNTOS = {
    "entre_fases": "entre fases",
    "en_4_1": "dentro de la fase 4.1, entre recorrido y recorrido",
}


def _dir_peticiones(run_dir) -> Path:
    d = Path(run_dir) / "_peticiones"
    d.mkdir(parents=True, exist_ok=True)
    return d


def encolar_peticion(run_dir, texto: str, punto: str = "entre_fases") -> dict:
    """Escribe una petición para el run que está corriendo."""
    texto = (texto or "").strip()
    if len(texto) < 3:
        raise ValueError("la petición está vacía")
    pet = {
        "id": uuid.uuid4().hex[:12],
        "run": Path(run_dir).name,
        "texto": texto[:600],
        "escrita": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "estado": "en_cola",
        "punto_de_recogida": PUNTOS.get(punto, PUNTOS["entre_fases"]),
        "respuesta": None,
        "motivo_del_rechazo": None,
        "pruebas_anadidas": [],
    }
    ruta = _dir_peticiones(run_dir) / f"peticion-{pet['id']}.json"
    ruta.write_text(json.dumps(pet, ensure_ascii=False, indent=2), encoding="utf-8")
    return pet


def peticiones(run_dir) -> list[dict]:
    """Todas las peticiones de un run, de la más antigua a la más reciente."""
    d = Path(run_dir) / "_peticiones"
    if not d.exists():
        return []
    salidas = []
    for p in sorted(d.glob("peticion-*.json")):
        try:
            salidas.append(json.loads(p.read_text(encoding="utf-8")))
        except (json.JSONDecodeError, OSError):
            continue
    return sorted(salidas, key=lambda x: x.get("escrita", ""))


def siguiente_peticion(run_dir) -> dict | None:
    """La petición más antigua sin atender. La marca `tomada` y la devuelve.

    Es lo que llama el Director en su punto de recogida.
    """
    for p in sorted((Path(run_dir) / "_peticiones").glob("peticion-*.json")
                    if (Path(run_dir) / "_peticiones").exists() else []):
        try:
            pet = json.loads(p.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        if pet.get("estado") == "en_cola":
            pet["estado"] = "tomada"
            p.write_text(json.dumps(pet, ensure_ascii=False, indent=2),
                         encoding="utf-8")
            return pet
    return None


def resolver_peticion(run_dir, id_peticion: str, aceptada: bool,
                      respuesta: str, pruebas=None, motivo=None) -> dict | None:
    """Cierra una petición y deja constancia. La escribe el Director.

    Rechazar también deja rastro: si se pide algo fuera de alcance, el motivo
    queda escrito en el expediente del run, no se pierde en una conversación.
    """
    ruta = Path(run_dir) / "_peticiones" / f"peticion-{id_peticion}.json"
    if not ruta.exists():
        return None
    pet = json.loads(ruta.read_text(encoding="utf-8"))
    pet["estado"] = "aceptada" if aceptada else "rechazada"
    pet["respuesta"] = respuesta
    pet["pruebas_anadidas"] = list(pruebas or [])
    pet["motivo_del_rechazo"] = None if aceptada else (motivo or respuesta)
    ruta.write_text(json.dumps(pet, ensure_ascii=False, indent=2), encoding="utf-8")
    return pet
