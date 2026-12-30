---
name: qauto-web
description: Abre la consola web de QAuto (wizard + ventana viva) y conecta el puente bidireccional web↔terminal. Úsalo cuando el usuario quiera manejar QAuto desde el navegador.
---

# Consola web de QAuto (bidireccional)

La web es una **ventana** al orquestador, no un segundo cerebro. No ejecuta agentes
LLM: cuando pulsas «Lanzar», escribe un **pedido** en la cola, y la terminal (esta
sesión de Claude Code) lo recoge y conduce el run. Si la web se cae, el run sigue.

## Levantar la consola
```
cd runtime
python -m qauto ui --base-dir ../qauto-pruebas --puerto 8765
```
Abre http://127.0.0.1:8765/ — verás el **wizard** (URL, casillas de ejes, nivel de
profundidad, sector/objetivo) y, cuando haya un run activo, el **mapa vivo** de las
8 fases y el **informe en iframe**.

## El puente (lo que hace la terminal)
Vigila la cola y, por cada pedido, lanza el orquestador con ese contexto limpio:
```
python -m qauto cola --base-dir ../qauto-pruebas --siguiente
```
- Si devuelve un pedido `{url, profundidad, checks, run_dir, ...}`, **despacha el
  orquestador** (comando `/qauto-run`) con esos parámetros y ese `run_dir` ya creado
  (fase 1 ya inicializada por la web). El run actualiza `estado.json` + `journal.jsonl`,
  y la web lo refleja sola cada 2 s.
- Puedes vigilar en bucle con `/loop` (p.ej. cada 15 s) para recoger pedidos según lleguen.

## Parar
El botón «Parar» de la web escribe `_control_stop` en el run activo; el orquestador
debe comprobar ese flag entre fases y detenerse limpiamente si aparece.
