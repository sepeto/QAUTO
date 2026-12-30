---
name: qauto-panel
description: Abre el panel de QAuto en el navegador, con la biblioteca de auditorías y el botón para arrancar una nueva.
---

Arranca el panel en segundo plano y di a la persona la dirección:

```
cd runtime
python -m qauto panel
```

Si falta el entorno de Python, ejecuta en su lugar `python runtime/iniciar.py`, desde la raíz: lo prepara y
abre el panel.

Está en `http://127.0.0.1:8765/`. Solo se puede abrir desde este ordenador. La persona
elige ahí qué quiere probar, lo repasa y pulsa **Arrancar**. No rellenes ni arranques nada
por ella: esta conversación acaba al darle la dirección.
