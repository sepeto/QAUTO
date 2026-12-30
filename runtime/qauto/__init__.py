"""QAuto v10 — runtime determinista. Los comandos están registrados en cli.MODULOS."""
from __future__ import annotations

import sys

__version__ = "10.0.0"

def configurar_salida():
    """UTF-8 de primera clase en Windows (RNF-02).

    faltaba `sys.stdin` en esta lista. El bug de
    mojibake por cp1252 que v3 dio por corregido en su día ("artefacto --desde -"
    corrompía acentos) había vuelto a colarse en la reescritura de v4 — stdout/
    stderr se reconfiguraban, pero `artefacto`/`evaluar`/`journal` seguían
    leyendo stdin con la codificación de consola por defecto. Se detectó al
    escribir `mapa.json` de verdad contra una web real: "Portada — Available
    Examples" llegó a disco como "Portada â€” Available Examples".
    """
    for flujo in (sys.stdin, sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
