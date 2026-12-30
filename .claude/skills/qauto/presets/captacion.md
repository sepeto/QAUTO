---
name: captacion
description: Preset «Captación de contactos». Para páginas cuyo objetivo es que alguien deje sus datos o pida cita.
---

# Preset · Captación de contactos

Para páginas cuyo objetivo es que alguien deje sus datos o pida cita.

## Foco de la auditoría
- El formulario de principio a fin, con datos válidos e inválidos y claramente de prueba.
- Qué confirma la web y qué pasa si falla el envío.
- Consentimiento y textos legales junto al formulario.

## Las dos métricas propias del juicio
- **camino_al_contacto** — ¿La prueba cubre el camino hasta dejar los datos?
- **confianza_al_dar_datos** — ¿Se comprobó lo que da confianza para dejar los datos?

`python -m qauto estado crear --preset captacion` ya compone la escala del juez con ellas.
