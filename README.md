# QAuto

Auditoría de webs dirigida por un agente de IA. Le das una URL y te devuelve un
informe con **qué funciona, qué falla y cuánto te puedes fiar de cada resultado**.

- Descubre las pantallas y elige los recorridos que importan.
- Los prueba de principio a fin, con pasos BDD (Dado / Cuando / Entonces),
  capturas y vídeo.
- Mide seguridad básica, SEO, accesibilidad y velocidad de carga.
- Intenta **rebatir cada fallo grave** antes de publicarlo.
- Entrega un informe legible para negocio y otro completo para el equipo técnico.

> Audita solo webs tuyas o con permiso del propietario. En el nivel `exhaustivo`
> puede crear datos de prueba: usa un entorno de pruebas siempre que puedas.

## Instalación

Necesitas:

| Qué | Para qué |
|---|---|
| [Claude Code](https://code.claude.com/docs) con sesión iniciada | Dirige la auditoría |
| Python 3.10 o superior | Motor de QAuto |
| Node.js LTS | Conexión con el navegador y medida de carga |
| Google Chrome | Recorrer la web |
| ffmpeg (opcional) | Vídeos más ligeros en el informe |

**1. Descarga el proyecto y entra en su carpeta**

```bash
git clone https://github.com/sepeto/QAUTO.git qauto
cd qauto
```

**2. Crea el entorno de Python**

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Si PowerShell bloquea el script, ejecuta antes
`Set-ExecutionPolicy -Scope Process RemoteSigned`.

**3. Instala las dependencias**

```bash
python -m pip install -r requirements.txt
python -m playwright install chromium
```

**4. Comprueba que todo está listo**

```bash
python verificar.py
cd runtime
python -m qauto doctor
cd ..
```

`verificar.py` tiene que terminar en `OK` y `doctor` en `Semáforo: verde`. Si falta
algo, `doctor` dice qué es y qué parte de la auditoría se pierde. `k6` es opcional.

## Uso con Claude Code

Con el entorno de Python activado, abre Claude Code **dentro de esta carpeta**:

```bash
claude
```

La primera vez te pedirá permiso para usar el servidor `chrome-devtools`: acéptalo,
es lo que le permite manejar el navegador. Después:

```
/qauto-run https://mi-web.com
```

Te preguntará el nivel:

| Nivel | Qué hace |
|---|---|
| `estandar` | Vistazo general y recorridos principales |
| `profundo` | Prueba cada sección. Recomendado |
| `exhaustivo` | Casi todas las pantallas, incluidas escrituras. Puede llevar horas |

Empieza por `estandar`: un run lanza muchos subagentes y consume bastante de tu
plan. Como referencia, un `exhaustivo` de una aplicación de 74 pantallas tardó
2 h 40.

### Si la web pide contraseña

No la escribas en el chat. Ponla en una variable **antes** de abrir Claude Code, en
la misma terminal:

```bash
export QAUTO_SECRETO='tu-contraseña'      # macOS / Linux
$env:QAUTO_SECRETO = 'tu-contraseña'      # Windows (PowerShell)
```

Dile a Claude el usuario y que la contraseña está en `QAUTO_SECRETO`. Al terminar,
QAuto busca la contraseña en los ficheros de texto del run. Las capturas y los
vídeos no se revisan: míralos antes de compartirlos.

### Los resultados

Cada auditoría queda en `qauto-pruebas/<web>/<fecha>/`:

| Fichero | Para quién |
|---|---|
| `informe/index.html` | Negocio: veredicto, ideas clave y recorridos con vídeo |
| `index.html` | Equipo técnico: todas las pruebas y medidas |
| `capturas/`, `videos/` | La evidencia, enlazada desde los informes |

Para compartir un informe, comprime **la carpeta entera** del run: el HTML enlaza
las capturas y los vídeos. Git ignora `qauto-pruebas/`, así que los datos de las
webs auditadas no se suben al repositorio.

### Consola web (opcional)

Escribe `/qauto-web` en Claude Code y abre `http://127.0.0.1:8765/`. Sirve para
lanzar auditorías con un formulario, seguirlas en directo y comparar las de una
misma web. Claude Code tiene que seguir abierto: es quien hace el trabajo.

## Otros agentes

QAuto está hecho y probado con **Claude Code**. El motor es Python normal y
`AGENTS.md` explica a otros agentes cómo seguirlo, pero **con estos no se ha
probado un run completo**:

| | Qué aprovecha | Qué tienes que hacer | Qué pierdes |
|---|---|---|---|
| **Cursor** | Según su documentación, lee `.claude/skills` y `.claude/agents` | Copiar `.mcp.json` a `.cursor/mcp.json` | Los comandos `/qauto-*` pueden no aparecer: pídele que siga `AGENTS.md` |
| **Codex** | `AGENTS.md` | Añadir el navegador (abajo) | No usa los especialistas tal cual: su formato es otro (`.codex/agents/*.toml`). En serie tarda más y los jueces son menos independientes |
| **Devin** | `AGENTS.md` y `.claude/skills` | Añadir el servidor MCP en su configuración | En la nube no llega a tu `localhost` ni a webs internas sin VPN. La contraseña va en su gestor de secretos |

Para Codex, en `.codex/config.toml`:

```toml
[mcp_servers.chrome-devtools]
command = "npx"
args = ["-y", "chrome-devtools-mcp@latest", "--isolated", "--no-usage-statistics"]
```

En cualquiera de ellos, empieza con: *«Lee AGENTS.md y audita https://mi-web.com en
nivel estandar»*.

## Si algo va mal

- **No aparece `/qauto-run`** — abre `claude` dentro de esta carpeta, no en una
  superior.
- **No maneja el navegador** — escribe `/mcp` y comprueba que `chrome-devtools` está
  conectado. En Windows, si dice «Connection closed», cambia en `.mcp.json` el
  `command` a `"cmd"` y añade `"/c", "npx"` al principio de `args`.
- **«No module named playwright»** — el entorno de Python no estaba activado al abrir
  Claude Code. Ciérralo, actívalo y vuelve a abrirlo.
- **Una parte sale con ⚪** — no se pudo medir y el informe dice por qué. QAuto no
  rellena huecos con estimaciones.

## Cómo está organizado

```
.claude/agents/      los nueve especialistas
.claude/commands/    /qauto-run · /qauto-web · /qauto-doctor
.claude/skills/      el método y cómo se redacta el informe
.mcp.json            conexión con el navegador
runtime/qauto/       el motor: fases, validación, informes y consola
runtime/contracts/   el formato de cada fichero de resultados
runtime/tests/       los tests de QAuto
verificar.py         comprueba que todo encaja
```

Si cambias código, ejecuta `python verificar.py` antes de confirmar.
