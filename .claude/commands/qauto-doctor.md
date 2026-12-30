---
name: qauto-doctor
description: "Semáforo de entorno de QAuto: qué motores de medida hay y cuáles faltan, para declarar las degradaciones antes de arrancar."
---

Comprueba el entorno antes de una auditoría:

```
cd runtime
python -m qauto doctor --json
```

Devuelve el semáforo (verde/ámbar), qué hay (node, npx, lighthouse, playwright,
k6, axe vendorizado) y las degradaciones declaradas. Sin luz verde en lo esencial,
no se arranca; lo que falte, el informe lo declarará ⚪ con su motivo.
