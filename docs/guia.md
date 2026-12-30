# Guía de QAuto

[▶ Tutorial de un minuto](https://cdn.jsdelivr.net/gh/sepeto/QAUTO@v11.2/docs/tutorial.mp4) · [Volver al inicio](../README.md)

**En breve:** descarga, abre `iniciar`, rellena, pulsa **Revisar** y **Arrancar**, y lee el informe.
Los pasos justos están en [Empieza aquí](../README.md#empieza-aquí). Esta guía explica cada uno.

- [Instalar](#instalar)
- [Tu primera auditoría](#tu-primera-auditoría)
- [Qué recibes](#qué-recibes)
- [Cómo trabaja](#cómo-trabaja)
- [Cuánto cuesta y cuánto tarda](#cuánto-cuesta-y-cuánto-tarda)
- [Seguridad y privacidad](#seguridad-y-privacidad)
- [Cambiar el aspecto](#cambiar-el-aspecto)
- [Usarlo desde el terminal](#usarlo-desde-el-terminal)
- [Si algo va mal](#si-algo-va-mal)
- [Con otros agentes](#con-otros-agentes)
- [Por dentro](#por-dentro)

## Instalar

| Necesitas | Para qué |
|---|---|
| [Claude Code](https://code.claude.com/docs), con la sesión iniciada | Hace la auditoría |
| Python 3.10 o superior | Mueve el panel y las pruebas |
| Google Chrome y Node.js | Miden la velocidad. Sin ellos, sale «Sin medir» |

Abre `iniciar`: instala lo que falta y abre el panel. Si prefieres hacerlo a mano, los pasos están en el [README](../README.md#instalación-manual). Para comprobar el entorno en cualquier
momento, desde `runtime/`: `python -m qauto doctor`.

## Tu primera auditoría

Abre el panel con `iniciar` (o `python -m qauto panel`, desde `runtime/`) y rellena las cuatro partes:

1. **La web.** La dirección y el tipo: captación, panel de gestión, tienda o empresa. Si pide
   contraseña, hay un apartado para ella.
2. **Qué probar.** Ordenador, móvil o los dos. Si tienes claro lo esencial («comprar»,
   «pedir una devolución»), escríbelo: será lo que salga en vídeo.
3. **Hasta dónde.** El nivel, lo que puede hacer y lo que no debe tocar.
4. **Claude Code.** Modelo, esfuerzo y límite de gasto.

Pulsa **Revisar**, comprueba el resumen y pulsa **Arrancar**. Puedes cerrar la página y también
el panel: la auditoría sigue. El ordenador tiene que quedarse encendido.

| Nivel | Qué hace |
|---|---|
| Estándar | Vistazo general y recorridos principales |
| Profundo | Prueba todas las secciones |
| Exhaustivo | Casi todas las pantallas. Puede llevar horas |

| Permiso | Qué hace |
|---|---|
| Solo mirar | Navega y lee. Las pruebas cortan los envíos de formularios. Lo que no se pueda comprobar así sale «Sin evaluar» |
| Probar de verdad | Rellena, guarda y crea datos de prueba. Úsalo en un entorno de pruebas siempre que puedas |

Para la primera vez, pulsa **Prueba rápida**: marca ordenador, nivel **Estándar**, **Solo mirar** y un
límite de 5 $. No arranca nada.

## Qué recibes

Cada auditoría queda en `qauto-pruebas/<web>/<fecha>/`. El informe es `informe/index.html` y se
abre con doble clic, sin el panel.

| Parte | Qué encuentras |
|---|---|
| Resumen | La nota, el veredicto y las ideas clave |
| Flujos | Los esenciales en vídeo y todos los recorridos, paso a paso |
| Hallazgos | Cada fallo: qué pasa, cómo repetirlo, cómo arreglarlo y quién intentó tumbarlo |
| Jueces | Las notas y por qué |
| Fases | Qué se hizo y cuánto duró cada parte |
| Tripas | Todos los ficheros, y el consumo de tokens tarea a tarea |

**Para compartirlo, envía la carpeta entera**: el informe enlaza las capturas y los vídeos.
Mira antes el apartado de [privacidad](#seguridad-y-privacidad).

## Cómo trabaja

| Fase | Qué ocurre |
|---|---|
| 1. Preparativos | Comprueba el entorno y fija el nivel |
| 2. Mapa | Recorre la web y hace una captura de cada pantalla |
| 3. Recorridos | Elige lo que importa y escribe, **antes de probar**, qué significa que funcione |
| 4.1. Pruebas | Prueba cada recorrido en un navegador, con pantallazos y vídeo |
| 4.2. Medidas | Mide velocidad, accesibilidad, seguridad básica y buscadores |
| 5. Debate | Otro agente intenta tumbar los fallos graves. Lo que no aguanta se corrige o se retira |
| 6. Notas e informe | Los jueces puntúan y se redacta el informe |
| 7. Examen a ciegas | Un agente que no ha leído el informe usa la web y contesta preguntas. Se comparan |
| 8. Cierre | Anota qué falló y qué repetir la próxima vez |

El orden lo lleva un programa, no la IA: una fase no se cierra si faltan sus pruebas. Y lo que
no se ha podido medir se dice; nunca se inventa una cifra.

## Cuánto cuesta y cuánto tarda

QAuto es gratis. Lo que consume es Claude Code. Dos casos reales, a precio de API:

| Web | Nivel y modelo | Tiempo | Coste |
|---|---|---|---|
| Una página sencilla | Estándar, Sonnet | 6 minutos | 1,32 $ |
| Un CRM con 17 pantallas | Profundo, Opus | 44 minutos | 19,69 $ |

Con suscripción no es un cargo aparte, pero sí gasta de tu plan. Al llegar al límite que
pongas, se para; con **Continuar** sigue por donde iba.

## Seguridad y privacidad

- **Permiso.** Audita solo webs tuyas o de quien te haya autorizado.
- **No es un entorno aislado.** Claude Code escribe y ejecuta Python en tu ordenador sin
  preguntarte a cada paso. Lleva una lista cerrada de herramientas y ningún servidor MCP tuyo.
  Para una web que no sea de confianza, usa una máquina virtual.
- **Contraseñas.** Escríbelas en el panel, nunca en el chat. No se guardan. Mejor con un usuario
  de pruebas.
- **Qué sale de tu ordenador.** Lo que lee Claude Code, incluidos textos y pantallazos de la
  web, va a Anthropic, como en cualquier otro uso. QAuto no envía nada más.
- **Antes de compartir un informe**, míralo. Se tapan teléfonos y correos, pero no nombres ni
  otros datos. Si la web pedía contraseña, borra `tests/state.json`: es una sesión abierta.
- **Git** ignora `qauto-pruebas/`: tus auditorías no se suben.

## Cambiar el aspecto

Arriba a la derecha, en **Estilo**, hay diez: Aurora, Obsidiana, Gaceta, Suizo, Terminal, Neón,
Plano, Arcilla, Brutal y Esmeralda. Valen para el panel y los informes, y se recuerdan en ese
navegador.

## Usarlo desde el terminal

Abre `claude` en la carpeta del proyecto y escribe `/qauto-run https://mi-web.com`. Te
preguntará lo que falte antes de empezar. Si pide contraseña, ponla en la variable
`QAUTO_SECRETO` antes de abrir `claude`.

El consumo de tokens solo se anota si arrancas desde el panel.

## Si algo va mal

- **«No encuentro Claude Code».** Comprueba que `claude` funciona en ese mismo terminal y
  vuelve a abrir el panel.
- **«No module named playwright».** Activa el entorno de Python y vuelve a abrirlo.
- **«Se interrumpió».** Pulsa **Continuar**.
- **«Sin medir».** El informe dice por qué. Suele faltar Chrome o Node.js.

## Con otros agentes

Está hecho y probado con Claude Code. `AGENTS.md` explica a otros cómo seguirlo, pero **con
estos no se ha probado una auditoría completa**:

| | A favor | En contra |
|---|---|---|
| **Cursor** | Según su documentación, lee `.claude/skills` y `.claude/agents` | Los comandos `/qauto-*` pueden no aparecer |
| **Codex** | Lee `AGENTS.md` | No usa los especialistas tal cual: va más lento y los jueces son menos independientes |
| **Devin** | Lee `AGENTS.md` y trabaja en la nube | No llega a tu `localhost` ni a webs internas sin VPN |

En los tres, el botón **Arrancar** no sirve. Pulsa **Revisar** y luego **Copiar la orden**, y
pégala con «Lee AGENTS.md» delante. Si tampoco tienes Claude Code instalado, funciona igual.

## Por dentro

```
.claude/agents/      los nueve especialistas
.claude/commands/    /qauto-run · /qauto-panel · /qauto-doctor
.claude/skills/      el método, los tipos de web y cómo se redacta
runtime/qauto/       el motor, el informe y el panel
runtime/contracts/   el formato de cada fichero
runtime/tests/       los tests de QAuto
ejemplo/             un análisis con datos inventados
docs/                esta guía y el tutorial
iniciar.bat          abre el panel en Windows; iniciar.command, en Mac y Linux
verificar.py         comprueba que todo encaja
```

El panel habla con quien conduce a través de un solo fichero, `runtime/qauto/motor.py`. Está
separado para poder añadir otro motor, como el SDK de Anthropic en la nube, sin tocar las
pantallas. `CLAUDE.md` cuenta el resto.
