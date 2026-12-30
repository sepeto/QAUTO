"""Validador de contratos — biblioteca estándar, sin dependencias.

Implementa el subconjunto de JSON Schema que usan los esquemas de v4:
type (str o lista), required, properties, additionalProperties (bool),
items, enum, const, minLength, minItems, maxItems. Devuelve una lista de errores
legibles; lista vacía = válido. Regla 4 de la casa: se valida al escribir.
"""
from __future__ import annotations

import json
from pathlib import Path

CONTRACTS_DIR = Path(__file__).resolve().parent.parent / "contracts"

_TIPOS = {
    "object": dict,
    "array": list,
    "string": str,
    "number": (int, float),
    "integer": int,
    "boolean": bool,
    "null": type(None),
}


def cargar_esquema(nombre: str) -> dict:
    """Carga runtime/contracts/<nombre>.schema.json."""
    ruta = CONTRACTS_DIR / f"{nombre}.schema.json"
    if not ruta.exists():
        raise FileNotFoundError(f"No existe el esquema '{nombre}' en {CONTRACTS_DIR}")
    return json.loads(ruta.read_text(encoding="utf-8"))


def _tipo_ok(valor, tipo) -> bool:
    tipos = tipo if isinstance(tipo, list) else [tipo]
    for t in tipos:
        py = _TIPOS.get(t)
        if py is None:
            continue
        # bool es subclase de int en Python: no dejar que un bool pase por integer/number
        if t in ("integer", "number") and isinstance(valor, bool):
            continue
        if isinstance(valor, py):
            return True
    return False


def _validar(inst, esquema, ruta, errores):
    if "const" in esquema and inst != esquema["const"]:
        errores.append(f"{ruta or '<raíz>'}: se esperaba constante {esquema['const']!r}, hay {inst!r}")
        return
    if "enum" in esquema and inst not in esquema["enum"]:
        errores.append(f"{ruta or '<raíz>'}: {inst!r} no está en {esquema['enum']}")
        return
    if "type" in esquema and not _tipo_ok(inst, esquema["type"]):
        errores.append(f"{ruta or '<raíz>'}: tipo inválido, se esperaba {esquema['type']}, hay {type(inst).__name__}")
        return

    if isinstance(inst, str) and "minLength" in esquema and len(inst) < esquema["minLength"]:
        errores.append(f"{ruta}: cadena más corta que minLength={esquema['minLength']}")

    if isinstance(inst, dict):
        for req in esquema.get("required", []):
            if req not in inst:
                errores.append(f"{ruta or '<raíz>'}: falta la propiedad requerida '{req}'")
        props = esquema.get("properties", {})
        for clave, subval in inst.items():
            if clave in props:
                _validar(subval, props[clave], f"{ruta}.{clave}" if ruta else clave, errores)
            elif esquema.get("additionalProperties") is False:
                errores.append(f"{ruta or '<raíz>'}: propiedad no permitida '{clave}'")
            elif isinstance(esquema.get("additionalProperties"), dict):
                _validar(subval, esquema["additionalProperties"], f"{ruta}.{clave}" if ruta else clave, errores)

    if isinstance(inst, list):
        if "minItems" in esquema and len(inst) < esquema["minItems"]:
            errores.append(f"{ruta}: lista con menos de minItems={esquema['minItems']} elementos")
        if "maxItems" in esquema and len(inst) > esquema["maxItems"]:
            errores.append(f"{ruta}: lista con más de maxItems={esquema['maxItems']} elementos ({len(inst)})")
        if "items" in esquema:
            for i, elem in enumerate(inst):
                _validar(elem, esquema["items"], f"{ruta}[{i}]", errores)


def validar(instancia, esquema: dict) -> list[str]:
    """Valida una instancia contra un esquema. Devuelve lista de errores."""
    errores: list[str] = []
    _validar(instancia, esquema, "", errores)
    return errores


def validar_artefacto(nombre: str, instancia) -> list[str]:
    """Valida contra el esquema con nombre <nombre> (sin .schema.json)."""
    return validar(instancia, cargar_esquema(nombre))
