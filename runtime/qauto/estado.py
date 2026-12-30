"""estado.py — el torno de fases y la única fuente de verdad del run.

Reglas 3, 5, 6, 8 y 9 de la casa: el orden de fases es determinista, el
estado vive en un solo sitio (estado.json), y el coste es real. Corrige el
bug de v3: un segundo cierre de una fase NO borra su medición.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from . import contratos


def ahora() -> str:
    """Instante actual en ISO-8601 con zona. Es la llave del reparto de coste.

    Sin una hora de apertura y otra de cierre por fase, el consumo del
    transcript no se puede atribuir a nadie: se sabe lo que costó el run
    entero y nada más. Una sola función para que todas las marcas del
    sistema salgan del mismo reloj y en el mismo formato.
    """
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

# Numeración única (regla 1). 4.1 y 4.2 corren en paralelo; se permite además
# solapes explícitos y registrados (ver director.SOLAPES).
FASES = ["1", "2", "3", "4.1", "4.2", "5", "6", "7", "8"]
NOMBRES = {
    "1": "Preparativos", "2": "Cartógrafo", "3": "Explorador",
    "4.1": "Probador", "4.2": "Auditoría", "5": "Abogado del Diablo",
    "6": "Notas e Informe", "7": "Examen a Ciegas", "8": "Cronista",
}
# Una fase fallida NO es terminal: bloquea a las siguientes y el cierre del run.
TERMINALES = {"completada", "omitida"}


def _tokens_cero() -> dict:
    return {"in": 0, "out": 0, "cache_r": 0, "cache_w": 0}


class Estado:
    def __init__(self, run_dir: Path, datos: dict):
        self.run_dir = Path(run_dir)
        self.datos = datos

    # ---- creación / carga -------------------------------------------------
    @classmethod
    def crear(cls, run_dir, objetivo, preset=None, idioma="es",
              tipo_run="linea_base", presupuesto_eur=5.0,
              profundidad="estandar") -> "Estado":
        run_dir = Path(run_dir)
        run_dir.mkdir(parents=True, exist_ok=True)
        datos = {
            "esquema": 4, "run": run_dir.name, "objetivo": objetivo,
            "preset": preset, "idioma": idioma, "tipo_run": tipo_run,
            "profundidad": profundidad,
            "presupuesto_eur": presupuesto_eur, "degradaciones_vivas": [],
            "fases": {f: {"estado": "pendiente", "artefactos": [],
                          "tokens": None, "coste_eur": None,
                          "medido": False, "motivo": None, "degradaciones": [],
                          "abierta_en": None, "cerrada_en": None}
                      for f in FASES},
        }
        est = cls(run_dir, datos)
        est.guardar()
        if preset:
            from . import juicio        # la escala del juez, compuesta por código
            juicio.calibrar(run_dir, preset)
        return est

    # ---- diario compartido (RF-102, anti-amnesia) ------------------------
    def registrar_paso(self, entrada: dict):
        """Añade una línea al diario append-only del run, siempre con hora."""
        entrada = {"en": ahora(), **entrada}
        linea = json.dumps(entrada, ensure_ascii=False)
        with (self.run_dir / "journal.jsonl").open("a", encoding="utf-8") as f:
            f.write(linea + "\n")

    def diario(self, ultimos: int = 8) -> list[dict]:
        p = self.run_dir / "journal.jsonl"
        if not p.exists():
            return []
        lineas = [l for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
        salida = []
        for l in lineas[-ultimos:]:
            try:
                salida.append(json.loads(l))
            except json.JSONDecodeError:
                pass
        return salida

    def profundidad(self) -> str:
        return self.datos.get("profundidad", "estandar")

    @classmethod
    def cargar(cls, run_dir) -> "Estado":
        run_dir = Path(run_dir)
        datos = json.loads((run_dir / "estado.json").read_text(encoding="utf-8"))
        return cls(run_dir, datos)

    # ---- persistencia -----------------------------------------------------
    def guardar(self):
        errores = contratos.validar_artefacto("estado", self.datos)
        if errores:
            raise ValueError("estado.json inválido: " + "; ".join(errores))
        (self.run_dir / "estado.json").write_text(
            json.dumps(self.datos, ensure_ascii=False, indent=2), encoding="utf-8")

    def _fase(self, n: str) -> dict:
        if n not in self.datos["fases"]:
            raise KeyError(f"Fase desconocida: {n}")
        return self.datos["fases"][n]

    # ---- torno ------------------------------------------------------------
    def _anteriores(self, n: str) -> list[str]:
        return FASES[:FASES.index(n)]

    def abrir(self, n: str, forzar=False, no_espera=()):
        """Abre la fase n. `no_espera` (solape) son anteriores que pueden
        seguir abiertas: solo el Director lo pasa, desde su tabla SOLAPES."""
        pendientes = [a for a in self._anteriores(n)
                      if self._fase(a)["estado"] not in TERMINALES and a not in no_espera]
        if pendientes and not forzar:
            raise RuntimeError(
                f"No se puede abrir la fase {n}: anteriores sin cerrar: {pendientes}")
        if pendientes and forzar:
            self.datos["fases"][n].setdefault("degradaciones", []).append(
                f"abierta con --forzar, pendientes: {pendientes}")
        f = self._fase(n)
        f["estado"] = "en_curso"
        f["motivo"] = None
        # Solo la primera apertura fija el inicio: reabrir con --forzar no
        # debe mover la ventana y regalarle a esta fase el coste de la anterior.
        f.setdefault("abierta_en", None)
        if not f.get("abierta_en"):
            f["abierta_en"] = ahora()
        self.guardar()

    def cerrar(self, n: str, artefactos=None, tokens=None, coste_eur=None):
        """coste_eur=None y tokens=None significan «no instrumentado», no
        «cero» (regla 6): este harness no expone de forma fiable el consumo real de tokens a una
        skill/agente. Un `_tokens_cero()` aquí sería un dato inventado que
        parece medido, no declarado — regla 6 de la casa. Si en el futuro una
        fuente fiable pasa un valor real, se registra tal cual.
        """
        f = self._fase(n)
        if f["estado"] == "completada":
            # Regla 9: un segundo cierre NO borra la medición ya registrada.
            raise RuntimeError(f"La fase {n} ya está completada; no se recierra")
        f["estado"] = "completada"
        f["artefactos"] = list(artefactos or [])
        f["tokens"] = tokens if tokens is not None else f.get("tokens")
        f["coste_eur"] = float(coste_eur) if coste_eur is not None else None
        f["medido"] = True
        f["cerrada_en"] = ahora()
        self.guardar()

    def fallar(self, n: str, motivo: str):
        f = self._fase(n)
        f["estado"] = "fallida"
        f["motivo"] = motivo
        self.guardar()

    def omitir(self, n: str, motivo: str):
        if not motivo:
            raise ValueError("omitir exige --motivo")
        f = self._fase(n)
        f["estado"] = "omitida"
        f["motivo"] = motivo
        self.guardar()

    def cerrar_run(self):
        abiertas = [n for n, f in self.datos["fases"].items()
                    if f["estado"] not in TERMINALES]
        if abiertas:
            raise RuntimeError(f"No se puede cerrar el run: fases sin completar: {abiertas}")
        return True

    def registrar_degradacion(self, texto: str):
        if texto not in self.datos["degradaciones_vivas"]:
            self.datos["degradaciones_vivas"].append(texto)
            self.guardar()

    # ---- contexto para agentes (RF-05, < 2 KB) ----------------------------
    def contexto(self, n: str) -> dict:
        f = self._fase(n)
        diario = [{"fase": d.get("fase"), "agente": d.get("agente"),
                   "resumen": (d.get("salida") or d.get("resumen") or "")[:70]}
                  for d in self.diario(3)]
        return {
            "objetivo": self.datos["objetivo"],
            "preset": self.datos.get("preset"),
            "idioma": self.datos.get("idioma"),
            "profundidad": self.datos.get("profundidad", "estandar"),
            "fase": n, "nombre_fase": NOMBRES.get(n),
            "estado_fase": f["estado"],
            "artefactos_escritos": [a for ff in self.datos["fases"].values()
                                    for a in ff.get("artefactos", [])],
            "degradaciones_vivas": self.datos["degradaciones_vivas"],
            "presupuesto_eur": self.datos.get("presupuesto_eur"),
            "diario_reciente": diario,
        }


# ---- CLI: python -m qauto estado ... --------------------------------------
def construir_parser(sub):
    p = sub.add_parser("estado", help="torno de fases y estado del run")
    p.add_argument("accion", choices=["crear", "abrir", "cerrar", "omitir",
                                      "fallar", "cerrar-run", "mostrar"])
    p.add_argument("--run-dir", required=True)
    p.add_argument("--fase")
    p.add_argument("--objetivo")
    p.add_argument("--preset")
    p.add_argument("--motivo")
    p.add_argument("--profundidad", choices=["estandar", "profundo", "exhaustivo"],
                   default="estandar")
    p.add_argument("--presupuesto", type=float, help="límite de gasto, solo informativo aquí")
    p.add_argument("--forzar", action="store_true")
    p.set_defaults(func=main)
    return p


def main(args) -> int:
    if args.accion == "crear":
        Estado.crear(args.run_dir, args.objetivo or "sin-objetivo", preset=args.preset,
                     profundidad=getattr(args, "profundidad", "estandar"),
                     presupuesto_eur=args.presupuesto or 5.0)
        print(f"Run creado en {args.run_dir} (profundidad: {getattr(args,'profundidad','estandar')})")
        return 0
    est = Estado.cargar(args.run_dir)
    if args.accion == "abrir":
        est.abrir(args.fase, forzar=args.forzar)
    elif args.accion == "cerrar":
        est.cerrar(args.fase)
    elif args.accion == "omitir":
        est.omitir(args.fase, args.motivo)
    elif args.accion == "fallar":
        est.fallar(args.fase, args.motivo or "sin motivo")
    elif args.accion == "cerrar-run":
        est.cerrar_run()
        print("Run cerrado: todas las fases en estado terminal")
    elif args.accion == "mostrar":
        print(json.dumps(est.datos["fases"], ensure_ascii=False, indent=2))
    return 0
