# QAuto con un agente que no es Claude Code

Lee primero `CLAUDE.md`: las reglas valen igual para ti. Después sigue
`.claude/commands/qauto-run.md` como si fuera tu instrucción principal.

- **Especialistas.** Cada fichero de `.claude/agents/` es un rol. Si puedes lanzar
  subagentes, pásale a cada uno el suyo. Si no, haz los roles **uno detrás de otro** y no
  uses `--solapar`.
- **Independencia.** Sin subagentes, quien juzga es quien ha probado. Decláralo en
  `auditoria.json` (campo `degradaciones`): la refutación y el examen pierden valor.
- **Navegador.** Playwright desde Python. No hace falta nada más.
- **Panel.** `python -m qauto panel` enseña la biblioteca igual. El botón «Arrancar» solo
  funciona con Claude Code.
