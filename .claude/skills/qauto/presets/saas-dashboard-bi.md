---
name: saas-dashboard-bi
description: Preset para SaaS de dashboard/BI con login. Aporta las dos métricas libres del juicio y ajusta el foco de la auditoría.
---

# Preset · SaaS dashboard / BI

Para aplicaciones de panel tras login (analítica, BI, back-office). El valor vive
**tras la sesión**, así que el mapeo y las pruebas se centran ahí.

## Foco de la auditoría
- Recorridos clave: entrar, ver el panel principal, filtrar/segmentar, exportar,
  gestionar cuenta.
- Seguridad: sesión, cookies (`Secure`/`HttpOnly`/`SameSite`), cabeceras.
- Rendimiento: carga del panel con datos, no solo la portada.

## Las dos métricas libres del juicio (además de credibilidad/impacto/claridad)

- **cobertura_tras_la_sesion** — ¿el hallazgo cubre lo que solo se ve con sesión?
- **aislamiento_entre_cuentas** — ¿toca la garantía de que una cuenta no ve datos
  de otra?

`estado crear --preset saas-dashboard-bi` ya compone la escala del juez con ellas.
Si una no aplica (por ejemplo, una herramienta de un solo usuario), el juez la omite
y lo dice en `metodo`; no la puntúa con un cero.

## Multiusuario
Opcional y ⚪ por defecto: la carga sobre un SaaS en producción exige autorización
expresa del propietario (D-08).
