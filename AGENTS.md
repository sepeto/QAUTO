# QAuto con un agente que no es Claude Code

Lee primero `CLAUDE.md`: las reglas y el arranque valen igual para ti. Después
sigue `.claude/commands/qauto-run.md` como si fuera tu instrucción principal.

Equivalencias:

- **Especialistas.** Cada fichero de `.claude/agents/` es un rol. Si puedes lanzar
  subagentes, pásale a cada uno su fichero como instrucciones. Si no, haz tú los
  roles **uno detrás de otro** y no uses `--solapar`.
- **Independencia.** Sin subagentes, quien juzga es quien ha probado. Decláralo
  como degradación en `auditoria.json` (campo `degradaciones`): el examen a ciegas
  y la refutación pierden valor.
- **Comandos** `/qauto-run`, `/qauto-web` y `/qauto-doctor`: si tu herramienta no
  los reconoce, abre su `.md` en `.claude/commands/` y síguelo.
- **Navegador.** Necesitas el servidor MCP `chrome-devtools`, definido en
  `.mcp.json`. Si tu herramienta no lee ese fichero, ver `README.md`.

El runtime (`python -m qauto ...`) es Python normal y funciona igual en todas.
