"""Compone docs/index.html con los estilos y el logotipo de QAuto. Uso: python docs/genera.py

El texto vive aquí y en docs/guia.md: si cambias un dato, cámbialo en los dos."""
import re
import sys
from pathlib import Path

DOCS = Path(__file__).resolve().parent
sys.path.insert(0, str(DOCS.parent / "runtime"))
from qauto import informe  # noqa: E402

WEB = informe.WEB
lee = lambda n: (WEB / n).read_text(encoding="utf-8")  # noqa: E731
LOGO = re.search(r"let nl = 0\nconst logo = .+?\n(?=const LOGO)", lee("comun.js"), re.S)[0]
REPO = "https://github.com/sepeto/QAUTO"
FRASE = (f"Clona {REPO}.git en la carpeta «qauto» y ejecuta su fichero iniciar en segundo plano. "
         "Dime si algo falla.")
PASOS_YA = [("📦", "Necesitas", "Claude Code con la sesión iniciada y Python 3.10 o superior. Chrome y Node.js, solo para medir la velocidad."),
            ("⬇️", "Descarga", f'El <a href="{REPO}/archive/refs/heads/main.zip">ZIP de GitHub</a>, y descomprímelo.'),
            ("▶️", "Abre «iniciar»", "Doble clic en <code>iniciar.bat</code> (Windows) o <code>iniciar.command</code> (Mac). En Linux, <code>./iniciar.command</code>. La primera vez instala lo que falta y tarda unos minutos."),
            ("🖥️", "Se abre el panel", "En tu navegador. Solo funciona en ese ordenador."),
            ("✍️", "Rellena", "La web, qué probar, hasta dónde y el límite de gasto. Para estrenarlo, pulsa Prueba rápida."),
            ("🚀", "Lanza", "Marca que tienes permiso, pulsa Revisar y luego Arrancar."),
            ("⏳", "Espera", "Desde unos 6 minutos, en una web sencilla. No apagues el ordenador."),
            ("📊", "Lee el informe", "Aparece en la Biblioteca del panel, con notas, fallos y vídeos.")]
FASES = [("1", "Preparativos", "Comprueba el entorno y fija el nivel."),
         ("2", "Mapa", "Recorre la web y hace una captura de cada pantalla."),
         ("3", "Recorridos", "Elige lo que importa y escribe, antes de probar, qué significa que funcione."),
         ("4.1", "Pruebas", "Prueba cada recorrido en un navegador, con pantallazos y vídeo."),
         ("4.2", "Medidas", "Velocidad, accesibilidad, seguridad básica y buscadores."),
         ("5", "Debate", "Otro agente intenta tumbar los fallos graves. Lo que no aguanta se corrige o se retira."),
         ("6", "Notas e informe", "Los jueces puntúan y se redacta el informe."),
         ("7", "Examen a ciegas", "Un agente que no ha leído el informe usa la web y contesta preguntas. Se comparan."),
         ("8", "Cierre", "Anota qué falló y qué repetir la próxima vez.")]
PASOS = [("La web", "La dirección y el tipo: captación, panel de gestión, tienda o empresa. Si pide contraseña, tiene su apartado."),
         ("Qué probar", "Ordenador, móvil o los dos. Escribe lo esencial, como «comprar» o «pedir una devolución»: saldrá en vídeo."),
         ("Hasta dónde", "El nivel, lo que puede hacer y lo que no debe tocar."),
         ("Claude Code", "Modelo, esfuerzo y límite de gasto.")]
PARTES = [("Resumen", "La nota, el veredicto y las ideas clave."), ("Flujos", "Los esenciales en vídeo y todos los recorridos, paso a paso."),
          ("Hallazgos", "Cada fallo: qué pasa, cómo repetirlo y cómo arreglarlo."), ("Jueces", "Las notas y por qué."),
          ("Fases", "Qué se hizo y cuánto duró cada parte."), ("Tripas", "Todos los ficheros y el consumo de tokens, tarea a tarea.")]
DUDAS = [("«iniciar» no se abre", "Si Windows dice que protegió el equipo, pulsa Más información y Ejecutar de todas formas. Si el Mac lo bloquea, abre el Terminal en la carpeta y escribe <code>sh iniciar.command</code>."),
         ("«No encuentro Claude Code»", "Comprueba que <code>claude</code> funciona en ese mismo terminal y vuelve a abrir el panel."),
         ("«No module named playwright»", "Activa el entorno de Python y vuelve a abrir el panel."),
         ("«Se interrumpió»", "Pulsa Continuar: sigue por donde iba."),
         ("Algo sale «Sin medir»", "El informe dice por qué. Suele faltar Chrome o Node.js."),
         ("¿Funciona con Cursor, Codex o Devin?", "El fichero <code>AGENTS.md</code> les explica cómo seguirlo, pero no se ha probado una auditoría completa con ellos. "
          "El botón Arrancar solo funciona con Claude Code: pulsa Revisar y luego Copiar la orden."),
         ("¿Y desde el terminal?", "Abre <code>claude</code> en la carpeta y escribe <code>/qauto-run https://mi-web.com</code>. Te preguntará lo que falte.")]
CSS = """
body{font-size:17px}.sup .marca{width:112px;display:block}.sup .marca .logo{max-width:none!important}.sup nav{margin-left:auto;display:flex;gap:4px 22px;flex-wrap:wrap}.sup nav a{color:var(--tx);text-decoration:none;padding:10px 0;font-weight:500}.sup nav a:hover{color:var(--ac)}
.logo *{animation:none!important}.abre{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.75fr);gap:44px;align-items:center;padding:34px 0 20px}.abre h1{font:var(--fw) calc(clamp(32px,3.5vw,48px)*var(--fs))/1.1 var(--fd);letter-spacing:var(--le)}.abre p{margin:20px 0 26px;font-size:18.5px}
.abre video{aspect-ratio:16/9;border-radius:calc(20px*var(--k));box-shadow:var(--som)}.bot{display:flex;gap:10px;flex-wrap:wrap}.sec{margin-top:92px}.sec>.m{margin-top:12px;font-size:18px}
.muestras{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:14px;margin-top:26px}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:15px}.copia{display:grid;gap:14px;justify-items:start}.copia pre{width:100%}
.lista{list-style:none;padding:0;margin:26px 0 0;counter-reset:n}.lista li{display:grid;grid-template-columns:64px 210px minmax(0,1fr);gap:6px 20px;padding:17px 0;border-top:1px solid var(--ln);align-items:baseline}.lista li:last-child{border-bottom:1px solid var(--ln)}.lista b{font-size:18px}.lista i{font:var(--fw) calc(21px*var(--fs))/1 var(--fd);color:var(--ac)}.lista.sin li{grid-template-columns:190px minmax(0,1fr)}
.dos{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:44px;align-items:start;margin-top:26px}.dos img{width:100%;height:auto;border-radius:calc(18px*var(--k));border:var(--bw) solid var(--ln);display:block}.dos h3{margin-bottom:10px}.dos ul{margin:0;padding-left:20px}.dos li{margin:9px 0}
.cif{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px;margin-top:26px}.cif strong{display:block;font:var(--fw) calc(clamp(34px,4.6vw,58px)*var(--fs))/1.05 var(--fd);letter-spacing:var(--le);margin:8px 0 6px}.consejo{margin-top:26px;font-size:18px}footer{margin-top:100px;border-top:1px solid var(--ln);padding:34px 0 60px;display:flex;gap:10px 30px;flex-wrap:wrap}code{font:.92em ui-monospace,Consolas,monospace;overflow-wrap:anywhere}
@media(max-width:940px){.abre,.dos{grid-template-columns:minmax(0,1fr);gap:28px}.abre video{order:-1}.abre>div:first-child{order:1}.muestras{grid-template-columns:repeat(2,minmax(0,1fr))}.sec{margin-top:70px}}
@media(max-width:620px){.sup nav{margin:0;gap:0 18px}.lista li,.lista.sin li{grid-template-columns:44px minmax(0,1fr)}.lista li span{grid-column:2}.lista.sin li{grid-template-columns:minmax(0,1fr)}.lista.sin li span{grid-column:1}.cif{grid-template-columns:minmax(0,1fr)}}
"""
JS = """{
const $ = (s, r = document) => r.querySelector(s), $$ = s => [...document.querySelectorAll(s)]
const viste = k => { document.documentElement.dataset.e = k; $('.marca').innerHTML = `<span class="logo" style="display:block">${logo(k)}</span>`; $$('[data-k]').forEach(b => b.setAttribute('aria-pressed', b.dataset.k === k)) }
$('#muestras').innerHTML = Object.keys(ESTILOS).map(k => `<button class="est" data-e="${k}" data-k="${k}"><span class="logo" style="display:block">${logo(k)}</span><b>${ESTILOS[k].n}</b></button>`).join('')
let k = 'aurora'; try { k = localStorage.getItem('qauto-estilo') || k } catch { }
viste(ESTILOS[k] ? k : 'aurora')
document.addEventListener('click', async v => {
  const b = v.target.closest('button'); if (!b) return
  if (b.dataset.k) { viste(b.dataset.k); try { localStorage.setItem('qauto-estilo', b.dataset.k) } catch { } }
  if ('copia' in b.dataset) { const t = $('pre', b.parentElement); try { await navigator.clipboard.writeText(t.textContent); b.textContent = 'Copiado' } catch { getSelection().selectAllChildren(t); b.textContent = 'Pulsa Ctrl+C' } setTimeout(() => b.textContent = 'Copiar', 2200) }
})
}"""
li = lambda L: "".join(f"<li>{f'<i>{x[0]}</i>' if len(x) == 3 else ''}<b>{x[-2]}</b><span>{x[-1]}</span></li>" for x in L)  # noqa: E731
HTML = f"""<!DOCTYPE html>
<html lang="es" data-e="aurora"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Guía de QAuto</title>
<meta name="claude:search" content="Guía y tutorial en vídeo de QAuto, una herramienta gratuita que audita webs con Claude Code. Explica cómo instalarla, hacer la primera auditoría, leer el informe, cuánto cuesta y qué cuidar. Se puede cambiar el aspecto entre diez estilos. Documentación, manual, QA, auditoría web.">
<style>{informe.fuentes_css()}{lee('qauto.css')}{CSS}</style></head><body>
<div class="aurora" aria-hidden="true"><i></i><i></i><i></i></div><div class="caja">
<header class="sup"><a class="marca" href="#inicio" aria-label="QAuto"></a><nav aria-label="Secciones"><a href="#empieza">Empezar</a><a href="#instalar">Instalar</a><a href="#usar">Usar</a><a href="#informe">Informe</a><a href="#coste">Coste</a><a href="#seguridad">Seguridad</a><a href="{REPO}">GitHub</a></nav></header>
<main><section class="abre" id="inicio"><div><h1>Qué funciona en tu web, qué falla y cuánto te lo puedes creer</h1><p class="m">Le das una dirección. Claude Code la prueba en tu ordenador y te deja un informe con vídeos y pantallazos.</p><div class="bot"><a class="b g" href="#empieza">Empezar</a><a class="b" href="{REPO}">Ver en GitHub</a></div></div>
<video controls playsinline preload="metadata" poster="portada.webp" src="tutorial.mp4" aria-label="Tutorial de un minuto, con voz y subtítulos"></video></section>
<section class="sec" id="empieza"><h2>Empieza aquí</h2><ol class="lista">{li(PASOS_YA)}</ol><div class="copia" style="margin-top:26px"><p>¿Prefieres que lo haga Claude Code? Abre <code>claude</code> y pega esto:</p><pre>{FRASE}</pre><button class="b" data-copia>Copiar</button></div></section>
<section class="sec" id="estilos"><h2>Pruébalo con tu estilo</h2><p class="m">Pulsa uno: cambia esta página igual que cambia el panel y los informes.</p><div class="muestras" id="muestras"></div></section>
<section class="sec" id="instalar"><h2>Instalar a mano</h2><p class="m">Solo si no quieres usar «iniciar».</p><div class="copia" style="margin-top:24px"><p>En macOS y Linux. En Windows cambian dos líneas: <code>python -m venv .venv</code> y <code>.venv\\Scripts\\Activate.ps1</code>.</p><pre>git clone {REPO}.git qauto
cd qauto
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium
python verificar.py</pre><button class="b" data-copia>Copiar</button></div></section>
<section class="sec" id="usar"><h2>El formulario, paso a paso</h2><p class="m">Abre «iniciar» o, con el entorno de Python activado, usa estos comandos. Nada viene elegido y nada empieza solo.</p><div class="copia" style="margin-top:22px;max-width:620px"><pre>cd runtime
python -m qauto panel</pre><button class="b" data-copia>Copiar</button></div>
<ol class="lista">{li([(n, a, b) for n, (a, b) in enumerate(PASOS, 1)])}</ol><p class="consejo w">Pulsa Revisar, comprueba el resumen y pulsa Arrancar. Puedes cerrar la página, pero deja el ordenador encendido.</p>
<div class="dos"><div><h3>Niveles</h3><ul><li><b>Estándar.</b> Vistazo general y recorridos principales.</li><li><b>Profundo.</b> Prueba todas las secciones.</li><li><b>Exhaustivo.</b> Casi todas las pantallas. Puede llevar horas.</li></ul></div><div><h3>Qué puede hacer</h3><ul><li><b>Solo mirar.</b> Navega y lee. Las pruebas cortan los envíos de formularios.</li><li><b>Probar de verdad.</b> Rellena, guarda y crea datos de prueba. Mejor en un entorno de pruebas.</li></ul></div></div>
<p class="consejo w"><b>Para la primera vez:</b> pulsa Prueba rápida. Marca ordenador, nivel Estándar, Solo mirar y un límite de 5 $.</p></section>
<section class="sec" id="informe"><h2>Qué recibes</h2><p class="m">Un informe que se abre con doble clic. El panel trae uno de ejemplo, con datos inventados.</p><div class="dos"><img src="informe.webp" alt="Informe de ejemplo: la nota y el veredicto" width="1200" height="844"><ul class="lista sin" style="margin:0">{li(PARTES)}</ul></div></section>
<section class="sec" id="fases"><h2>Cómo trabaja</h2><p class="m">El orden lo lleva un programa, no la IA: una fase no se cierra si faltan sus pruebas. Lo que no se ha podido medir se dice.</p><ol class="lista">{li(FASES)}</ol></section>
<section class="sec" id="coste"><h2>Cuánto cuesta y cuánto tarda</h2><p class="m">QAuto es gratis. Lo que consume es Claude Code. Estos son dos casos reales, a precio de API.</p><div class="cif"><div class="v p"><p>Una página sencilla</p><strong>1,32 $</strong><p class="m">6 minutos. Nivel Estándar, con Sonnet</p></div><div class="v p"><p>Un CRM con 17 pantallas</p><strong>19,69 $</strong><p class="m">44 minutos. Nivel Profundo, con Opus</p></div></div><p class="consejo w">Con suscripción no es un cargo aparte, pero sí gasta de tu plan. Al llegar al límite que pongas, se para.</p></section>
<section class="sec" id="seguridad"><h2>Antes de empezar, ten en cuenta</h2><div class="dos"><div><h3>Tu ordenador</h3><ul><li>Claude Code escribe y ejecuta código sin preguntarte a cada paso. <b>No es un entorno aislado.</b></li><li>Para una web que no sea de confianza, usa una máquina virtual.</li><li>Audita solo webs tuyas o de quien te haya autorizado.</li></ul></div><div><h3>Tus datos</h3><ul><li>Los textos y pantallazos de la web que lee Claude Code van a Anthropic, como en cualquier otro uso.</li><li>La contraseña se escribe en el panel y no se guarda. Usa un usuario de pruebas.</li><li>Mira el informe antes de compartirlo: se tapan teléfonos y correos, pero no nombres.</li><li>Envía la carpeta entera. Si la web pedía contraseña, borra antes <code>tests/state.json</code>.</li></ul></div></div></section>
<section class="sec" id="dudas"><h2>Si algo va mal</h2><div style="margin-top:24px">{"".join(f'<details class="d"><summary><h3>{a}</h3></summary><div class="dn"><p class="w">{b}</p></div></details>' for a, b in DUDAS)}</div></section></main>
<footer><span>QAuto, gratis con licencia MIT</span><a href="{REPO}">Código en GitHub</a><a href="{REPO}/blob/main/docs/guia.md">Guía completa</a></footer></div>
<script>{lee('logos.js')}{LOGO}</script><script>{JS}</script></body></html>
"""
(DOCS / "index.html").write_text(HTML, encoding="utf-8", newline="\n")
print("docs/index.html", len(HTML) // 1024, "KB")
