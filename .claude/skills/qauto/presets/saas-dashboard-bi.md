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

Sus anclajes por banda ya existen en
`calibracion/preset-saas-dashboard-bi.anclajes.json`. Ese fichero
trae también sus propios `pesos` — cópialos junto a `metricas_libres` al
componer `conocimiento/calibracion.json`, **no** los `libre_1`/`libre_2` de
`rubrica.json` (son solo el placeholder genérico del núcleo; si se copian
tal cual, `juicio.py` no reconoce `cobertura_tras_la_sesion` ni
`aislamiento_entre_cuentas` y las pondera a peso cero en silencio). El propio
fichero de anclajes explica cómo componer el JSON final, paso a paso.

## Multiusuario
Opcional y ⚪ por defecto: la carga sobre un SaaS en producción exige autorización
expresa del propietario (D-08).
