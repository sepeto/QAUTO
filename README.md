![QAuto](docs/panel.webp)

# QAuto

Auditoría de webs dirigida por un agente de IA. Le das una dirección y te devuelve un
informe con **qué funciona, qué falla y cuánto te puedes fiar de cada resultado**.

- Descubre las pantallas y elige los recorridos que importan.
- Los prueba paso a paso: qué se esperaba, qué ocurrió y el pantallazo de cada paso.
- Graba en **vídeo guiado** de 1 a 4 recorridos esenciales, los que explican para qué sirve la web.
- Mide velocidad, accesibilidad, seguridad básica y buscadores.
- Intenta **tumbar los fallos** antes de publicarlos.
- Unos jueces independientes puntúan la web y las propias pruebas, y explican por qué.
- Guarda cada auditoría y dice **qué se ha arreglado** desde la anterior.

> Audita solo webs tuyas o con permiso. Puede crear datos de prueba: usa un entorno de
> pruebas siempre que puedas.

## Mira lo que vas a recibir

En `ejemplo/` hay un análisis completo con **datos inventados**: el informe, sus fallos, las
notas de los jueces y un recorrido en vídeo. Descarga el repositorio y abre
`ejemplo/norte-crm/2026-12-30_100000_profundo/informe/index.html` con doble clic. También
sale en el panel. Para que pese poco, repite un solo pantallazo; en uno real, cada paso
tiene el suyo.

![Un informe de ejemplo](docs/informe.webp)

## Instalar

Necesitas [Claude Code](https://code.claude.com/docs) con la sesión iniciada, Python 3.10
o superior, y Node.js con Google Chrome para medir la velocidad.

**Con Claude Code.** Abre `claude` donde quieras tener la carpeta y pega esto:

> Clona https://github.com/sepeto/QAUTO.git en la carpeta `qauto`, sigue la instalación
> manual de su README y ejecuta `verificar.py`. Dime si algo falla.

**A mano.** macOS y Linux:

```bash
git clone https://github.com/sepeto/QAUTO.git qauto
cd qauto
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium
python verificar.py
```

En Windows (PowerShell) cambian dos líneas: `python -m venv .venv` y
`.venv\Scripts\Activate.ps1`. Si bloquea el script, ejecuta antes
`Set-ExecutionPolicy -Scope Process RemoteSigned`.

`verificar.py` tiene que terminar en `OK`.

## Usar

Con el entorno de Python activado:

```bash
cd runtime
python -m qauto panel
```

Se abre `http://127.0.0.1:8765/`. Nada viene elegido y nada empieza solo:

1. **La web**: dirección, tipo y, si hace falta, contraseña.
2. **Qué probar**: ordenador, móvil o los dos; lo esencial, que irá en vídeo; lo que te preocupa.
3. **Hasta dónde**: el nivel, si puede crear datos de prueba o solo mirar, y qué no debe tocar.
4. **Claude Code**: modelo, esfuerzo y límite de gasto.

Pulsa **Revisar**, comprueba el resumen y pulsa **Arrancar**. Claude Code hace las ocho fases
seguidas. Puedes cerrar la página y también el panel: la auditoría sigue.

| Nivel | Qué hace |
|---|---|
| Estándar | Vistazo general y recorridos principales |
| Profundo | Prueba todas las secciones |
| Exhaustivo | Casi todas las pantallas. Puede llevar horas |

¿Prefieres el terminal? Abre `claude` en la carpeta del proyecto y escribe
`/qauto-run https://mi-web.com`. Te preguntará lo que falte antes de empezar.

### Diez estilos

Arriba a la derecha, en **Estilo**, eliges el aspecto del panel y de los informes: Aurora,
Obsidiana, Gaceta, Suizo, Terminal, Neón, Plano, Arcilla, Brutal o Esmeralda. Se recuerda
en ese navegador.

![Los diez estilos](docs/estilos.webp)

### Qué hace el botón

Arranca Claude Code en tu ordenador, **sin pedirte permiso en cada paso**. Lleva una lista
cerrada de herramientas, el límite de gasto que pongas y ningún servidor MCP tuyo. Aun
así, escribe y ejecuta Python: **no es un entorno aislado**. Para una web que no sea de
confianza, úsalo en una máquina virtual.

El límite se mide a precio de API. Si usas una suscripción, no es un cargo, pero sí gasta
de tu plan.

### Si la web pide contraseña

Escríbela en el panel, en «La web pide contraseña». No se guarda: solo la recibe Claude
Code mientras trabaja. En el terminal, ponla en la variable `QAUTO_SECRETO` antes de abrir
`claude`; nunca en el chat.

Mejor con un usuario de pruebas. Las capturas y los vídeos tapan teléfonos y correos, pero no
nombres ni otros datos: míralos antes de compartirlos.

### El informe

Cada auditoría queda en `qauto-pruebas/<web>/<fecha>/`. El informe es
`informe/index.html` y se abre con doble clic, sin el panel. Tiene seis partes:
**Resumen**, **Flujos** (con los vídeos esenciales), **Hallazgos**, **Jueces**, **Fases** y
**Tripas** (cada fichero, dibujado, con su original). En Tripas está el **consumo**: tokens y
coste de cada tarea a precio de API, y la configuración elegida. Solo si lo lanzó el panel.

Para compartirlo, envía **la carpeta entera** de esa auditoría: el informe enlaza las
capturas y los vídeos. Si la web pedía contraseña, borra antes `tests/state.json`: es una
sesión abierta. Git ignora `qauto-pruebas/`.

## Con otros agentes

Está hecho y probado con Claude Code. `AGENTS.md` explica a otros cómo seguirlo, pero
**con estos no se ha probado una auditoría completa**:

| | A favor | En contra |
|---|---|---|
| **Cursor** | Según su documentación, lee `.claude/skills` y `.claude/agents` | Los comandos `/qauto-*` pueden no aparecer |
| **Codex** | Lee `AGENTS.md` | No usa los especialistas tal cual: va más lento y los jueces son menos independientes |
| **Devin** | Lee `AGENTS.md` y trabaja en la nube | No llega a tu `localhost` ni a webs internas sin VPN |

En los tres, el botón **Arrancar** no sirve. En el panel, pulsa **Copiar la orden** y pégala
con «Lee AGENTS.md» delante.

## Si algo va mal

- **«No encuentro Claude Code»**: comprueba que `claude` funciona en ese mismo terminal y
  vuelve a abrir el panel.
- **«No module named playwright»**: activa el entorno de Python y vuelve a abrirlo.
- **«Se interrumpió»**: pulsa **Continuar** y sigue por donde iba.
- **Algo sale «Sin medir»**: el informe dice por qué. QAuto no rellena huecos.

## Por dentro

```
.claude/agents/      los nueve especialistas
.claude/commands/    /qauto-run · /qauto-panel · /qauto-doctor
.claude/skills/      el método, los tipos de web y cómo se redacta
runtime/qauto/       el motor, el informe y el panel
runtime/contracts/   el formato de cada fichero
runtime/tests/       los tests de QAuto
ejemplo/             un análisis con datos inventados
verificar.py         comprueba que todo encaja
```

El panel habla con quien conduce a través de un solo fichero, `runtime/qauto/motor.py`.
Hoy es Claude Code en tu ordenador; está separado para poder añadir más adelante otro
motor, como el SDK de Anthropic en la nube, sin cambiar las pantallas.
