<p align="center">
  <a href="https://cdn.jsdelivr.net/gh/sepeto/QAUTO@v11.1/docs/tutorial.mp4"><img src="docs/tutorial.webp" width="860" alt="Vídeo de un minuto: cómo se usa QAuto"></a>
</p>
<p align="center"><b><a href="https://cdn.jsdelivr.net/gh/sepeto/QAUTO@v11.1/docs/tutorial.mp4">▶ Ver el tutorial con voz (1 minuto)</a></b> · <a href="docs/guia.md">Guía completa</a> · <a href="LICENSE">Licencia MIT</a></p>

# QAuto

Le das una web y te devuelve un informe con **qué funciona, qué falla y cuánto te lo puedes
creer**. El trabajo lo hace Claude Code en tu ordenador.

## Empieza aquí

📦 **Necesitas** [Claude Code](https://code.claude.com/docs) con la sesión iniciada y Python 3.10 o superior.
Google Chrome y Node.js, solo para medir la velocidad.

⬇️ **Descarga.** Botón verde **Code → Download ZIP** y descomprime. O con git:
`git clone https://github.com/sepeto/QAUTO.git qauto`

▶️ **Abre `iniciar`** con doble clic: `iniciar.bat` en Windows, `iniciar.command` en Mac. En Linux,
`./iniciar.command`. La primera vez instala lo que falta y tarda unos minutos.

🖥️ **Se abre el panel** en tu navegador. Solo funciona en ese ordenador.

✍️ **Rellena** la web, qué probar, hasta dónde y el límite de gasto. Para estrenarlo: Estándar, Solo mirar y 5 $.

🚀 **Lanza.** Marca que tienes permiso, pulsa **Revisar** y luego **Arrancar**.

⏳ **Espera** desde unos 6 minutos, en una web sencilla. No apagues el ordenador.

📊 **Lee el informe** en la Biblioteca del panel: notas, fallos y vídeos.

## Qué hace

- Prueba los recorridos que importan, paso a paso, con un pantallazo de cada uno.
- Graba en **vídeo** los esenciales.
- Mide velocidad, accesibilidad, seguridad básica y buscadores.
- Otro agente **intenta tumbar** los fallos graves antes de enseñártelos.
- Unos jueces puntúan la web y las propias pruebas, y explican por qué.
- Si repites la auditoría, te dice **qué se ha arreglado**.

![Un informe de ejemplo](docs/informe.webp)

## Si `iniciar` no se abre

- **Windows dice que protegió el equipo.** Pulsa **Más información** y **Ejecutar de todas formas**.
- **El Mac lo bloquea.** Pasa con el ZIP. Abre el Terminal en la carpeta y escribe `sh iniciar.command`.
- **Prefieres que lo haga Claude Code.** Abre `claude` y pega: «Clona
  https://github.com/sepeto/QAUTO.git en la carpeta `qauto` y ejecuta su fichero `iniciar` en segundo
  plano. Dime si algo falla».

## Instalación manual

macOS y Linux:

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

## Abrir el panel otro día

Vuelve a abrir `iniciar`. O, con el entorno de Python activado:

```bash
cd runtime
python -m qauto panel
```

Se abre `http://127.0.0.1:8765/`. Nada viene elegido y nada empieza solo: eliges la web, qué
probar, hasta dónde y el límite de gasto; repasas el resumen y pulsas **Arrancar**.

> Audita solo webs tuyas o con permiso. QAuto escribe y ejecuta código en tu ordenador
> **sin pedirte permiso en cada paso**. Lee [Seguridad y privacidad](docs/guia.md#seguridad-y-privacidad)
> antes de la primera.

**¿Quieres ver un resultado antes?** En el panel hay un análisis de ejemplo con datos
inventados. También se abre con doble clic:
`ejemplo/norte-crm/2026-12-30_100000_profundo/informe/index.html`.

## Diez estilos

![Los diez estilos](docs/estilos.webp)

## Más

- [Guía completa](docs/guia.md): niveles, coste, informe, seguridad, problemas y otros agentes.
  Descargada, se ve mejor en `docs/index.html`.
- [Cómo está hecho](CLAUDE.md), para quien quiera cambiarlo.

## Licencia

[MIT](LICENSE): gratis, también para uso comercial. Puedes copiarlo y cambiarlo si conservas
el aviso de autoría. Incluye [axe-core](https://github.com/dequelabs/axe-core) (MPL 2.0) y
letras con licencia OFL, cuyos textos están en `runtime/qauto/web/fuentes/`. Claude Code va
aparte, con su propia cuenta y su coste.
