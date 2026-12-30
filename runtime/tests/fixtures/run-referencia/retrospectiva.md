# Retrospectiva — clinicas-demo.example, 2026-08-12_175244_estandar_web

## Coste real

`coste_eur` viene a `null` en las 9 fases de `estado.json` (1, 2, 3, 4.1, 4.2,
5, 6, 7, 8). **Coste en tokens: sin instrumentar.** No es que el run haya
costado cero — es que este harness no expone de forma fiable el consumo real
de tokens a una skill/agente (spike en
las pruebas de medición de coste).
Ningún `coste_eur` de este run debe leerse como "0 €"; léase como "no medido
todavía". Si en un futuro run algún `coste_eur` trae un número real, se debe
reportar tal cual, sin redondear.

Presupuesto declarado del run: 5.0 €. Sin dato real con el que contrastarlo.

## Resultado del run, en una línea

21 estados mapeados, 12 journeys, 12/12 tests pasan, accesibilidad 51/100,
seguridad 50/100, carga 43/100, SEO 99/100, evaluación holística 77.0/100.
Sin degradaciones vivas al cierre (`degradaciones_vivas: []` en
`estado.json`) — las degradaciones que hubo durante el run quedaron resueltas
o declaradas en el artefacto correspondiente, no arrastradas sin resolver.

## Qué falló y por qué (6 incidencias)

### 1. El Cartógrafo confundió "universo" con "URLs de sitemap" (fase 2)

Primer cálculo: `universo_estimado` = 1432, contando literalmente las URLs
del sitemap. Con 19 estados mapeados, la puerta de completitud del nivel
estándar (≥60% de cobertura) falló de forma espuria: 19/1432 = 1.3%. Tras
pedirle revisión, el Cartógrafo corrigió a `universo_estimado: 21` con
`fuente_del_universo: "declarado"` (estados/plantillas distintas, no URLs),
añadió 2 estados que faltaban (blog-articulo, glosario) y descartó
explícitamente una página que compartía plantilla con otra. La puerta pasó a
19/21 y terminó en 21/21.

**Por qué importa:** `universo_estimado` con `fuente_del_universo: "sitemap"`
es una trampa metodológica para cualquier sitio con directorios, catálogos o
blogs grandes — un marketplace como Clínicas Demo, pero también cualquier
e-commerce o blog corporativo activo. Contar URLs de sitemap cuenta
instancias de una misma plantilla como si fueran estados distintos.

**Para el próximo run:** el Cartógrafo debería partir contando
estados/plantillas distintas desde el primer intento, no como corrección
posterior. Si usa el sitemap como insumo, debe ser para *descubrir* rutas,
nunca para fijar el denominador de la puerta de completitud.

### 2. `qauto doctor` reportó Chrome ausente pese a haber uno accesible por CDP

El check `chrome` de `python -m qauto doctor` dio `false` en esta máquina,
pese a que sí había un Chrome real escuchando en el puerto 9222 (perfil
persistente `C:\chrome-mcp-profile`, el mismo Chrome canónico usado en otros
proyectos de esta cuenta). El Auditor (fase 4.2) tuvo que relanzar Lighthouse
a mano con `--port=9222` en vez de usar el lanzador propio del runtime. Esto
se declaró como degradación metodológica: Lighthouse corrió contra un perfil
con extensiones instaladas, no contra un Chrome headless limpio, lo que puede
sesgar las métricas de carga (TBT, bootup-time) al alza.

**Para el próximo run:** o bien el `doctor` aprende a detectar un Chrome vivo
por CDP en 9222 además de buscar un binario/lanzador propio, o bien esta
degradación se documenta de antemano como esperable en esta máquina para que
el Auditor no la redescubra cada vez.

### 3. Falso positivo de accesibilidad retirado por las 4 lentes del Abogado del Diablo (fase 5)

El hallazgo original del Auditor, `a11y-001` ("formularios sin etiquetas
accesibles", crítica), resultó ser un error de interpretación de la salida
cruda de axe: los nodos que disparaban la regla `label` eran un toggle de
navegación oculto y un acordeón CSS-only — no los campos reales del
formulario, que sí tenían nombre accesible vía fallback de `placeholder`.
Las 4 lentes lo retiraron por unanimidad (4/4) tras verificación en vivo.
Esto es el sistema funcionando como debe (la fase 5 existe justo para esto),
pero cuesta un ciclo completo de refutación que se habría evitado si el
Auditor hubiera inspeccionado el nodo DOM señalado por axe antes de calificar
la severidad como "crítica".

**Para el próximo run:** el Auditor debería, para hallazgos que aspiren a
severidad crítica/alta, citar el nodo/selector exacto señalado por el motor
(no solo la regla) como parte de su propia evidencia — reduciría falsos
positivos de interpretación antes de que lleguen a fase 5.

### 4. La discrepancia de cifras "250+ clínicas" vs "174 reales" se destapó en fase 7, no en fase 6, pese a que los dos datos ya estaban en `resultados.json`

El Respondedor Ciego (fase 7), cruzando la cifra de marketing de portada
("250+ clínicas verificadas") con el conteo real del listado navegable ("174
clínicas"), destapó `clin-001` — un hallazgo alta, inferido tras 4 lentes
(2/4 confirman con alcance incluso mayor vía SEO, 2/4 matizan que "About Us"
usa lenguaje más hedged). Lo relevante: **ambos números ya estaban en
`resultados.json` antes de fase 6**, y `auditoria.json` compone un campo
`no_me_los_creeria` que existe precisamente para este tipo de cruce — y se
quedó vacío ("no_me_los_creeria vacio", según el propio journal de fase 6).
Ni el Auditor, ni el Juez, ni el Evaluador cruzaron esas dos cifras estando
ambas a la vista.

**Para el próximo run:** en fase 6, el Evaluador (o el Juez, al agregar
`auditoria.json`) debería tratar `no_me_los_creeria` como una obligación
activa, no un campo opcional — específicamente, cruzar cualquier cifra de
marketing/portada contra su equivalente medible en los datos ya recogidos
(conteos de listados, fechas, totales) antes de darla por buena. La fase 7
seguirá existiendo como red de seguridad, pero no debería ser la primera vez
que se hace ese cruce.

### 5. El Evaluador escribió una afirmación fuerte en prosa sin evidencia citable (fase 6)

En su opinión holística, el Evaluador afirmó "foto con marca de agua en
turco sin traducir" sin apuntar a una ruta de captura en
`conocimiento/_bruto/`, a diferencia del resto de hallazgos del run que sí
citan su fuente. El Director tuvo que verificarlo él mismo con una captura de
pantalla en vivo antes de poder incorporarlo como hallazgo formal (`cont-001`,
severidad media, "verificado con captura propia del Director" según el
journal de fase 7).

**Para el próximo run:** el Evaluador debería exigirse a sí mismo, antes de
escribir cualquier afirmación fuerte y específica en la prosa de `opinion` o
`por_que`, tener ya una captura o ruta citable en `conocimiento/_bruto/` que
la respalde — o degradarla explícitamente a "impresión sin evidencia
capturada" en vez de presentarla como hecho verificado. La regla no es nueva
(la aplican los hallazgos formales); lo que falló es que la prosa libre del
Evaluador no estaba sujeta al mismo estándar.

### 6. Bug del arnés de pruebas: selector ambiguo en Playwright (fase 4.1)

El primer intento de grabar vídeo para el journey `j-simulador` falló porque
`getByRole('button', {name:'Male'})` también hacía match con el botón
"Female" al no usar `exact:true`. No es un defecto del producto Clínicas Demo, es
un bug de la prueba. Se corrigió y el journey terminó en verde con vídeo.

**Para el próximo run:** al escribir selectores de Playwright sobre pares de
opciones textualmente parecidas (Male/Female, Sí/No, On/Off), usar
`exact:true` por defecto en vez de como corrección reactiva.

## Qué se aprendió (para `conocimiento/`)

- **Universo del mapa:** para sitios tipo marketplace/directorio/blog, contar
  estados/plantillas desde el arranque, nunca URLs de sitemap. Guardar esto
  como regla de calibración del Cartógrafo, no como excepción de este run.
- **Chrome por CDP en esta máquina:** hay un Chrome real en el puerto 9222
  (perfil `C:\chrome-mcp-profile`) que `qauto doctor` no detecta. Cualquier
  fase que necesite Lighthouse en esta máquina debe esperar tener que
  relanzarlo manualmente con `--port=9222`, y declarar la degradación
  metodológica (perfil con extensiones, no headless limpio) sin
  redescubrirla cada vez.
- **`no_me_los_creeria` es el sitio correcto para cruces de cifras:** cifras
  de marketing (portada, meta, title) deben contrastarse contra sus
  equivalentes medibles (conteos reales de listados) en fase 6, activamente,
  no de forma pasiva esperando a que aparezca en fase 7.
- **Clínicas Demo, línea base para el próximo run sobre el mismo objetivo:** 21
  estados/21 universo declarado; ejes accesibilidad 51, seguridad 50, carga
  43, SEO 99; evaluación 77.0. Los hallazgos vivos de este run —
  `a11y-002` (selector de idioma sin nombre accesible, alta, 1 componente
  compartido), `seg-001` (sin CSP/XFO/XCTO, inferido a severidad media),
  `carga-001` (TBT/bootup-time altos aunque LCP observado real es 12-24x
  mejor que el simulado por Lighthouse), `cont-001` (marca de agua en turco)
  y `clin-001` (250+ vs 174 clínicas) — son el punto de partida esperable
  para verificar regresión o corrección en el próximo run sobre este mismo
  objetivo.
- **Selectores Playwright:** usar `exact:true` por defecto en pares de
  opciones textualmente similares.
