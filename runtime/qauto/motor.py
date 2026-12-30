"""motor.py — quién conduce la auditoría. Hoy, Claude Code en este ordenador.

El panel solo conoce esta interfaz: `orden`, `arrancar`, `parar` y `estado`. Un
motor futuro (por ejemplo, el SDK de Anthropic en la nube) implementa lo mismo y
deja los mismos ficheros en el run; las pantallas no cambian.

Claude Code trabaja solo, así que lleva una lista CERRADA de herramientas
(`PERMITIDAS`), un límite de gasto y ningún servidor MCP del usuario. Ojo: puede
ejecutar Python, que es lo que hace falta para probar webs; no es un entorno
aislado.
"""
from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import sys
import threading
from pathlib import Path

from .estado import Estado, ahora

RAIZ = Path(__file__).resolve().parent.parent.parent
PERMITIDAS = ("Read", "Write", "Edit", "Glob", "Grep", "Agent", "Skill",
              *(f"{t}({c}:*)" for t in ("Bash", "PowerShell")
                for c in ("python", "cd", "ls", "cat", "mkdir", "echo", "export", "curl", "head", "tail", "wc", "grep")))
LIMITE_USD = (1.0, 200.0)
MODELOS = ("", "opus", "sonnet", "fable")                 # vacío: el que la persona tenga puesto
ESFUERZOS = ("", "low", "medium", "high", "xhigh")
PERMITIDO = {"mirar": "Solo mirar: navega y lee. No envíes formularios ni crees, cambies o borres nada. El grabador ya "
                      "corta los envíos; lo que no se pueda comprobar así va como «no_evaluado», con su motivo",
             "probar": "Probar de verdad: puede rellenar, guardar y crear datos de prueba, que se reconozcan como tales"}
_NO_HEREDAR = {"CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_CODE_SSE_PORT", "CLAUDE_CODE_SESSION_ID", "QAUTO_SECRETO"}
_PROCESOS: dict[int, subprocess.Popen] = {}
_SECRETOS: dict[str, str] = {}      # solo en memoria, para tacharlos de la salida al acabar
_CANDADO = threading.RLock()

PROMPT = """Conduce una auditoría completa de QAuto, de la fase 1 a la 8, sin supervisión.

Lee primero CLAUDE.md, .claude/skills/qauto/SKILL.md y .claude/commands/qauto-run.md, y síguelos.

- RUN (ya creado, no crees otro): {run}
- Web: {url}
- Nivel: {nivel}
- Tipo de web (preset): {preset}
- Dónde se usa: {dispositivos}. Prueba ahí los recorridos importantes, y solo ahí
- Recorridos esenciales (los hero, en vídeo): {esenciales}
- Qué le importa a quien la pide: {foco}
- Qué puedes hacer: {permitido}
- Qué NO puedes tocar: {evitar}

Condiciones de este arranque:
1. Nadie puede contestarte. No preguntes: ante una duda elige lo más prudente y anótalo en el journal.
2. Quien la pide ha confirmado que tiene permiso para auditar esta web. Ese permiso es solo para {origen}: no pruebes otros dominios ni otros puertos.
3. No envíes mensajes ni correos, no pagues, no borres datos que no hayas creado tú.
4. Usa Playwright desde Python (`python`, ya en el PATH) para el navegador. Trabaja desde runtime/ con `python -m qauto`.
5. Los subagentes que lances deben terminar antes de que acabes. Como mucho, tres a la vez.
6. Entre fases mira si existe {run}/_control_stop. Si existe, para limpiamente.
7. No des la auditoría por hecha hasta que `python -m qauto estado cerrar-run --run-dir "{run}"` responda bien.
{extra}"""


def _binario() -> str | None:
    """El ejecutable de verdad: un .cmd de npm pasaría los argumentos por cmd.exe."""
    b = shutil.which("claude")
    if b and os.name == "nt" and not b.lower().endswith(".exe"):
        exe = Path(b).parent / "node_modules/@anthropic-ai/claude-code/bin/claude.exe"
        return str(exe) if exe.exists() else None
    return b


def disponible() -> bool:
    return _binario() is not None


def _origen(url: str) -> str:
    from urllib.parse import urlsplit
    p = urlsplit(url)
    return f"{p.scheme}://{p.netloc}"


def _aparatos(pedido: dict) -> str:
    n = {"ordenador": "ordenador", "movil": "móvil"}
    return " y ".join(n[x] for x in pedido.get("dispositivos") or n)


def prompt(run_dir, pedido: dict, continuar=False) -> str:
    una = lambda s: " ".join(str(s or "").split())  # noqa: E731
    extra = ("8. Este run ya estaba empezado: lee estado.json y journal.jsonl y sigue por donde iba, "
             "sin repetir lo que ya está hecho." if continuar else "")
    if pedido.get("con_secreto"):
        extra += ("\n9. La web pide contraseña: está en la variable de entorno QAUTO_SECRETO"
                  f" (usuario: {una(pedido.get('usuario')) or 'sin indicar'}). Léela solo desde el código, "
                  "nunca la imprimas ni la escribas en un fichero.")
    return PROMPT.format(run=run_dir, url=una(pedido["url"]), nivel=pedido["profundidad"],
                         preset=pedido.get("preset") or "sin preset", origen=_origen(pedido["url"]),
                         dispositivos=_aparatos(pedido), permitido=PERMITIDO[pedido.get("permitido") or "probar"],
                         esenciales="; ".join(map(una, pedido.get("esenciales") or [])) or "elígelos tú, de uno a cuatro",
                         evitar=una(pedido.get("evitar")) or "nada en concreto, además de las condiciones de abajo",
                         foco=una(pedido.get("foco")) or "no ha indicado nada; elige tú lo que más importe",
                         extra=extra)


def orden(pedido: dict) -> str:
    """Lo que se copia y se pega en Claude Code si no se quiere el botón."""
    una = lambda s: " ".join(str(s or "").split())  # noqa: E731
    foco = "".join(f" {t}: {una(v)}." for t, v in (
        ("Recorridos esenciales", "; ".join(pedido.get("esenciales") or [])), ("Lo que más me importa", pedido.get("foco")),
        ("No toques", pedido.get("evitar"))) if una(v))
    foco = (f" Pruébala en {_aparatos(pedido)}. "
            + ("Solo mirar: no envíes formularios ni cambies nada." if pedido.get("permitido") == "mirar"
               else "Puedes crear datos de prueba.") + foco)
    return (f"/qauto-run {una(pedido['url'])} · nivel {pedido['profundidad']} · "
            f"preset {pedido.get('preset') or 'sin preset'}. Tengo permiso para auditar esta web.{foco}")


def argumentos(limite_usd: float, modelo: str = "", esfuerzo: str = "") -> list[str]:
    return [*(("--model", modelo) if modelo else ()), *(("--effort", esfuerzo) if esfuerzo else ()),
            "-p", "--output-format", "stream-json", "--verbose",
            "--permission-mode", "dontAsk", "--setting-sources", "project", "--strict-mcp-config",
            "--max-budget-usd", f"{limite_usd:g}", "--allowedTools", ",".join(PERMITIDAS)]


def _guardar(run: Path, **cambios):
    p = run / "motor.json"
    d = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    d.update(cambios)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(p)
    return d


def leer(run_dir) -> dict:
    try:
        return json.loads((Path(run_dir) / "motor.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def arrancar(run_dir, pedido: dict, limite_usd: float, secreto: str | None = None, continuar=False) -> dict:
    """Lanza Claude Code y vuelve enseguida.

    Su salida va a un fichero y no a una tubería: así sigue trabajando aunque
    se cierre el panel. `estado` lee ese fichero.
    """
    run, b = Path(run_dir).resolve(), _binario()
    if not b:
        raise RuntimeError("No encuentro Claude Code. Instálalo o copia la orden y pégala tú.")
    if not LIMITE_USD[0] <= limite_usd <= LIMITE_USD[1]:
        raise RuntimeError(f"El límite de gasto debe estar entre {LIMITE_USD[0]:g} y {LIMITE_USD[1]:g} $.")
    (run / "_control_stop").unlink(missing_ok=True)
    (run / "_motor").mkdir(exist_ok=True)
    entorno = {k: v for k, v in os.environ.items() if k not in _NO_HEREDAR}
    entorno |= {"PYTHONUTF8": "1", "PYTHONPATH": str(RAIZ / "runtime"),
                "PATH": str(Path(sys.executable).parent) + os.pathsep + entorno.get("PATH", "")}
    if secreto:
        entorno["QAUTO_SECRETO"] = secreto
    entorno["QAUTO_SOLO_MIRAR"] = "1" if pedido.get("permitido") == "mirar" else ""
    pedido = {**pedido, "con_secreto": bool(secreto)}
    salida = run / "_motor" / "salida.jsonl"
    desde = salida.stat().st_size if salida.exists() else 0
    with salida.open("ab") as f:
        p = subprocess.Popen([b, *argumentos(limite_usd, pedido.get("modelo") or "", pedido.get("esfuerzo") or "")], cwd=RAIZ, env=entorno, stdin=subprocess.PIPE,
                             stdout=f, stderr=subprocess.STDOUT, start_new_session=os.name != "nt",
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    _PROCESOS[p.pid] = p
    p.stdin.write(prompt(run, pedido, continuar).encode("utf-8"))
    p.stdin.close()
    if secreto:
        _SECRETOS[str(run)] = secreto
    previo = leer(run).get("coste_usd") or 0
    return _guardar(run, motor="claude-code", pid=p.pid, estado="trabajando", pedido=pedido, limite_usd=limite_usd,
                    inicio=ahora(), fin=None, accion="Arrancando Claude Code", motivo=None,
                    coste_previo=previo, desde=desde)


def _accion(ev: dict) -> str | None:
    """La última cosa que hizo, contada en corto. Nunca la orden completa."""
    for c in (ev.get("message") or {}).get("content") or []:
        if not isinstance(c, dict):
            continue
        if c.get("type") == "text" and c.get("text", "").strip():
            return " ".join(c["text"].split())[:220]
        if c.get("type") == "tool_use":
            i = c.get("input") or {}
            return (i.get("description") or {"Read": "Leyendo ficheros", "Write": "Escribiendo un fichero",
                                               "Edit": "Editando un fichero"}.get(c.get("name"), "Trabajando"))[:220]
    return None


def _leer_salida(run: Path, desde: int, tope: int | None = 400_000) -> dict:
    """Lo último que cuenta Claude Code: acción, modelo, coste y error si lo hubo."""
    f, out = run / "_motor" / "salida.jsonl", {}
    if not f.exists():
        return out
    with f.open("rb") as h:
        h.seek(max(desde, f.stat().st_size - tope) if tope else desde)
        lineas = h.read().decode("utf-8", errors="replace").splitlines()
    for linea in lineas:
        try:
            ev = json.loads(linea)
        except ValueError:
            continue
        if not isinstance(ev, dict):
            continue
        if ev.get("type") == "system" and ev.get("model"):
            out["modelo"] = ev["model"]
        elif ev.get("type") == "result":
            out["coste"] = ev.get("total_cost_usd", out.get("coste"))
            out["error"] = ev.get("subtype") if ev.get("is_error") or ev.get("subtype") != "success" else None
        elif ev.get("type") == "assistant" and (a := _accion(ev)):
            out["accion"] = a
    return out


def _al_acabar(run: Path, d: dict) -> dict:
    s = _leer_salida(run, d.get("desde") or 0, tope=None)
    cerrado, parado = terminado(run), d.get("estado") == "parado"
    motivo = None if cerrado else "Lo paraste tú." if parado else {
        "error_max_budget_usd": "Se alcanzó el límite de gasto."}.get(
        s.get("error"), "Claude Code terminó antes de completar todas las fases.")
    coste = None if s.get("coste") is None else round((d.get("coste_previo") or 0) + s["coste"], 4)
    secreto = _SECRETOS.pop(str(run), None)
    if secreto:
        f = run / "_motor" / "salida.jsonl"
        f.write_text(f.read_text(encoding="utf-8", errors="replace").replace(secreto, "••••••"), encoding="utf-8")
    d = _guardar(run, estado="terminado" if cerrado else "parado" if parado else "interrumpido", pid=None, fin=ahora(),
                 modelo=s.get("modelo") or d.get("modelo"), motivo=motivo,
                 coste_usd=coste if coste is not None else d.get("coste_previo") or None)
    from . import consumo
    try:
        consumo.escribir(run)
    except (OSError, ValueError, KeyError) as e:      # el detalle es un extra: no puede tumbar el cierre
        print(f"consumo: no se pudo calcular ({e})")
    if cerrado:
        from . import informe
        informe.escribir(run)       # ya con el coste final
    return d


def terminado(run_dir) -> bool:
    try:
        return bool(Estado.cargar(run_dir).cerrar_run())
    except (RuntimeError, OSError, ValueError):
        return False


def _vivo(pid) -> bool:
    if not pid:
        return False
    if int(pid) in _PROCESOS:
        return _PROCESOS[int(pid)].poll() is None
    if os.name == "nt":
        r = subprocess.run(["tasklist", "/FI", f"PID eq {int(pid)}", "/FI", "IMAGENAME eq claude.exe", "/NH"],
                           capture_output=True, text=True, errors="replace", creationflags=0x08000000)
        return str(pid) in r.stdout
    try:
        os.kill(int(pid), 0)
        return True
    except OSError:
        return False


def parar(run_dir) -> dict:
    run, d = Path(run_dir), leer(run_dir)
    (run / "_control_stop").write_text("Parada pedida desde el panel", encoding="utf-8")
    if d.get("estado") != "trabajando" or not _vivo(d.get("pid")):
        return estado(run)
    _guardar(run, estado="parado", motivo="Lo paraste tú.")
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(int(d["pid"])), "/T", "/F"], capture_output=True, creationflags=0x08000000)
    else:
        os.killpg(int(d["pid"]), signal.SIGTERM)
    return _al_acabar(run.resolve(), leer(run))


def estado(run_dir) -> dict:
    """Lo que enseña el panel, leído de disco. Vale aunque el panel se haya reiniciado."""
    run = Path(run_dir).resolve()
    with _CANDADO:
        d = leer(run)
        if d.get("estado") != "trabajando":
            return d
        if not _vivo(d.get("pid")):
            return _al_acabar(run, d)
    s = _leer_salida(run, d.get("desde") or 0)
    return {**d, "accion": s.get("accion") or d.get("accion"), "modelo": s.get("modelo") or d.get("modelo")}


def construir_parser(sub):
    p = sub.add_parser("motor", help="estado, parada o reanudación de Claude Code en un run")
    p.add_argument("accion", choices=["estado", "parar", "orden"])
    p.add_argument("--run-dir", required=True)
    p.set_defaults(func=main)
    return p


def main(args) -> int:
    if args.accion == "orden":
        e = Estado.cargar(args.run_dir).datos
        print(orden({"url": e["objetivo"], "profundidad": e["profundidad"], "preset": e.get("preset")}))
        return 0
    d = parar(args.run_dir) if args.accion == "parar" else estado(args.run_dir)
    print(json.dumps({k: d.get(k) for k in ("estado", "accion", "coste_usd", "limite_usd", "motivo")}, ensure_ascii=False, indent=2))
    return 0


__all__ = ["arrancar", "parar", "estado", "orden", "disponible"]
