"""miniaturas.py — versiones ligeras de las capturas, para que la consola vuele.

El problema medido: 49 capturas ocupan 36 MB, con una media de 758 KB. La
pantalla de mapa carga 21 a la vez, así que pide ~16 MB para enseñar unas
miniaturas de 238 px. El navegador se atraganta y las capturas automáticas de la
propia consola llegaban a agotar el tiempo.

La solución sigue la regla 6 de la casa en vez de saltársela: **Pillow es un
motor opcional**, igual que Lighthouse o k6. Si está, se generan miniaturas y se
cachean en disco. Si no está, se sirve el original y **se declara**, en vez de
fingir que la consola es ligera cuando no lo es.

El informe no usa esto: ahí las capturas van enlazadas a tamaño
completo, porque es el entregable y tiene que servir como prueba.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ANCHO = 520          # el doble del hueco real (238 px), para pantallas densas
CALIDAD = 72
CARPETA = "_miniaturas"

try:                                    # motor opcional, como el resto
    from PIL import Image
    HAY_MOTOR = True
    MOTIVO = None
except ImportError:                     # pragma: no cover
    Image = None
    HAY_MOTOR = False
    MOTIVO = ("Pillow no está en el entorno. La consola sirve las capturas a "
              "tamaño completo: funciona igual, pero pesa más y tarda más en "
              "pintar. Se instala con: pip install Pillow")


def estado() -> dict:
    """Para el doctor: si hay motor y, si no, por qué."""
    return {"motor": "Pillow", "disponible": HAY_MOTOR, "motivo": MOTIVO}


def _destino(run_dir: Path, rel: str) -> Path:
    """Una ruta estable y plana para la miniatura, dentro del run."""
    clave = hashlib.sha1(rel.encode("utf-8")).hexdigest()[:16]
    return Path(run_dir) / CARPETA / f"{clave}.jpg"


def obtener(run_dir, rel: str) -> tuple[Path | None, str]:
    """La miniatura de una captura. Devuelve (ruta, motivo_si_no_hay).

    Nunca revienta: si algo falla, devuelve None y el motivo, y quien llama
    sirve el original. Una captura que no se puede reducir se sigue viendo.
    """
    origen = Path(run_dir) / rel
    if not origen.exists():
        return None, "el fichero original no está en disco"
    if not HAY_MOTOR:
        return None, MOTIVO

    mini = _destino(run_dir, rel)
    # se rehace solo si el original es más nuevo que la miniatura
    if mini.exists() and mini.stat().st_mtime >= origen.stat().st_mtime:
        return mini, ""

    try:
        mini.parent.mkdir(parents=True, exist_ok=True)
        with Image.open(origen) as im:
            im = im.convert("RGB")
            if im.width > ANCHO:
                alto = round(im.height * ANCHO / im.width)
                im = im.resize((ANCHO, alto), Image.LANCZOS)
            # las capturas de página completa son larguísimas: para la rejilla
            # solo interesa lo de arriba, que es lo que identifica la pantalla
            if im.height > ANCHO * 2:
                im = im.crop((0, 0, im.width, ANCHO * 2))
            im.save(mini, "JPEG", quality=CALIDAD, optimize=True)
        return mini, ""
    except Exception as e:                              # pragma: no cover
        return None, f"no se pudo reducir «{rel}»: {type(e).__name__}"


def preparar_run(run_dir) -> dict:
    """Genera las miniaturas de un run entero. Para el CLI y para medir."""
    run_dir = Path(run_dir)
    capturas = sorted(run_dir.glob("capturas/*"))
    if not capturas:
        return {"capturas": 0, "hechas": 0, "motor": HAY_MOTOR}
    bytes_antes = bytes_despues = hechas = 0
    for c in capturas:
        rel = str(c.relative_to(run_dir)).replace("\\", "/")
        mini, _motivo = obtener(run_dir, rel)
        bytes_antes += c.stat().st_size
        if mini:
            hechas += 1
            bytes_despues += mini.stat().st_size
        else:
            bytes_despues += c.stat().st_size
    return {"capturas": len(capturas), "hechas": hechas, "motor": HAY_MOTOR,
            "bytes_antes": bytes_antes, "bytes_despues": bytes_despues,
            "ahorro_pct": (round(100 * (1 - bytes_despues / bytes_antes))
                           if bytes_antes else 0)}
