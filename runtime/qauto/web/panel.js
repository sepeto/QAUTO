/* La biblioteca y el lanzador. */
document.body.classList.add('portada')
let B = null, comparando = null, ultimo = ''
const pide = async (u, d) => { const r = await fetch(u, d ? { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-QAuto': D.ficha }, body: JSON.stringify(d) } : {}), j = await r.json().catch(() => ({})); if (!r.ok) throw Error(j.error || 'No se ha podido hacer.'); return j }
const DIC = { estandar: 'Vistazo general y recorridos principales', profundo: 'Prueba todas las secciones', exhaustivo: 'Casi todas las pantallas. Puede llevar horas' }
document.getElementById('app').innerHTML = `<div class="caja"><header><div class="sup"><span class="m s">Auditoría de webs con pruebas a la vista</span>${PALETAS}</div><div class="hero">${LOGO}<button class="b g" data-nueva>Auditar mi web</button></div></header><main id="marcha"></main><main id="biblio"></main><section class="sec" id="nueva" style="padding-bottom:110px"></section></div>`
$('#biblio').outerHTML = '<section id="biblio"></section>'
aspecto()
const enlace = (w, a) => `/r/${encodeURIComponent(w.slug)}/${encodeURIComponent(a.run)}/informe/index.html`
const dolares = n => Number(n).toLocaleString('es', { maximumFractionDigits: 2 }) + ' $'
function marcha() {
  const L = B.webs.flatMap(w => w.analisis.filter(a => a.fases && a.motor.estado).map(a => [w, a]))
  return L.map(([w, a]) => { const m = a.motor, va = m.estado === 'trabajando', f = a.fases.filter(x => x.estado === 'en_curso').map(x => x.nombre), n = a.fases.filter(x => x.estado === 'completada').length
    return `<div class="v p" style="margin-bottom:18px"><div style="display:flex;gap:20px;align-items:flex-start;justify-content:space-between;flex-wrap:wrap"><div><p>${chip(va ? ['ok', 'En marcha'] : ['md', m.estado === 'parado' ? 'Parada' : 'Se interrumpió'])}</p><h3 style="font-size:23px;margin-top:10px">${e(w.objetivo || w.slug)}</h3></div><div style="display:flex;gap:9px;flex-wrap:wrap">${a.informe ? `<a class="b" href="${enlace(w, a)}">Ver lo que hay</a>` : ''}${va ? `<button class="b" data-para data-w="${e(w.slug)}" data-r="${e(a.run)}">Parar</button>` : `<button class="b g" data-sigue data-limite="${Number(m.limite_usd) || 25}" data-w="${e(w.slug)}" data-r="${e(a.run)}">Continuar</button>`}</div></div><div class="fasesv" role="img" aria-label="${n} de ${a.fases.length} fases hechas">${a.fases.map(x => `<i class="${x.estado}" title="${e(x.nombre)}"></i>`).join('')}</div><p>${n} de ${a.fases.length} fases hechas${f.length && va ? `. Ahora: ${e(f.join(' y '))}` : ''}</p><p class="m" style="margin-top:4px;overflow-wrap:anywhere">${e(va ? m.accion : m.motivo)}</p>${va ? '<p class="m s" style="margin-top:10px">Puedes cerrar esta página: seguirá trabajando.</p>' : ''}</div>` }).join('')
}
function biblio() {
  const W = B.webs.map(w => ({ ...w, analisis: w.analisis.filter(a => a.informe && !(a.fases && a.motor.estado)) })).filter(w => w.analisis.length)
  const X = B.ejemplo
  if (!W.length) return `<h2>Biblioteca</h2><p class="m" style="margin-top:10px">Todavía no has auditado ninguna web.${X.length ? ' Mientras tanto, abre este ejemplo: es lo que recibirás al terminar.' : ''}</p><div class="dom" style="margin-top:24px">${X.map(tarjeta).join('')}</div>`
  return `<h2>Biblioteca</h2><div class="dom" style="margin-top:24px">${W.map(tarjeta).join('')}</div>${X.map(w => `<p style="margin-top:22px"><a href="${enlace(w, w.analisis[0])}">Ver el análisis de ejemplo</a></p>`).join('')}`
}
function tarjeta(w) {
  const u = w.analisis[0]
  return `<article class="v p"><div style="display:flex;gap:20px;justify-content:space-between;align-items:flex-start;flex-wrap:wrap"><div style="min-width:0">${w.ejemplo ? '<p class="chip" style="color:var(--ac);margin-bottom:10px">Ejemplo con datos inventados</p>' : ''}<h3 style="font:var(--fw) calc(25px*var(--fs))/1.2 var(--fd);letter-spacing:var(--le);overflow-wrap:anywhere">${e((u.titulo || w.slug).split(' · ')[0])}</h3><p class="m" style="margin-top:6px;overflow-wrap:anywhere">${e(w.objetivo || '')} · ${pl(w.analisis.length, 'versión', 'versiones')}</p></div>${w.ejemplo ? `<a class="b g" href="${enlace(w, u)}">Ver el ejemplo</a>` : `<button class="b" data-otra="${e(w.objetivo || '')}">Auditar otra vez</button>`}</div>
    <div class="linea" tabindex="0" role="group" aria-label="Línea de tiempo">${w.analisis.map((a, i) => { const h = Object.values(a.hallazgos).reduce((x, y) => x + y, 0), t = a.pruebas ? a.pruebas.pasa + a.pruebas.falla + a.pruebas.no_evaluado : 0; return `<div><a class="v hito luz" href="${enlace(w, a)}"><p class="s ${i ? 'm' : ''}">${i || w.ejemplo ? '' : 'Última · '}${e(fecha(a.run))}</p><div style="display:flex;gap:16px;align-items:center;margin:14px 0">${anillo(a.nota, 'Nota')}<div><p><b>${t ? `${a.pruebas.pasa} de ${t}` : '–'}</b> <span class="m s">pasan</span></p><p><b>${h}</b> <span class="m s">${h === 1 ? 'hallazgo' : 'hallazgos'}</span></p></div></div><p class="s m">Nivel ${e((NIVEL[a.profundidad] || '–').toLowerCase())}${a.coste_usd != null ? ` · ${dolares(a.coste_usd)}` : ''}${a.estado === 'cerrado' ? '' : ' · <span class="md">sin terminar</span>'}</p></a></div>` }).join('')}</div>
    ${u.frase ? `<p class="w">${e(u.frase)}</p>` : ''}${w.analisis.length > 1 ? `<div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:20px"><label class="s m" for="a-${e(w.slug)}">Comparar</label>${['a', 'b'].map((k, n) => `<select class="in" style="width:auto;min-height:44px;padding:8px 12px" id="${k}-${e(w.slug)}" data-${k} aria-label="${n ? 'con' : 'Comparar'}">${w.analisis.map((x, i) => `<option value="${e(x.run)}"${i === (n ? 0 : 1) ? ' selected' : ''}>${e(fecha(x.run))}</option>`).join('')}</select>`).join('<span class="m">con</span>')}<button class="b" data-compara="${e(w.slug)}">Ver qué cambió</button></div><div data-resultado="${e(w.slug)}"></div>` : ''}</article>`
}
const op = (tipo, nombre, valor, titulo, texto) => `<label class="op"><input type="${tipo}" name="${nombre}" value="${e(valor)}"${tipo === 'radio' ? ' required' : ''}><span>${e(titulo)}${texto ? `<small>${e(texto)}</small>` : ''}</span></label>`
const HACER = { mirar: ['Solo mirar', 'Navega y lee. Los formularios no llegan a enviarse'], probar: ['Probar de verdad', 'Rellena, guarda y crea datos de prueba'] }
const APARATO = { ordenador: 'Ordenador', movil: 'Móvil' }
const MODELOS = { '': 'El que uses en Claude Code', opus: 'Opus', sonnet: 'Sonnet, más barato', fable: 'Fable, el más capaz' }, ESFUERZOS = { '': 'El que uses en Claude Code', low: 'Bajo', medium: 'Medio', high: 'Alto', xhigh: 'Muy alto' }
const opciones = d => Object.entries(d).map(([k, t]) => `<option value="${k}">${t}</option>`).join('')
const pasof = (n, t, m, h) => `<div class="pasof"><div><h3>${n}. ${t}</h3><p class="m">${m}</p></div><div>${h}</div></div>`
const opc = '<span class="m" style="font-weight:400">(opcional)</span>'
/* Nada viene elegido: la auditoría es de quien la pide. */
function formulario() {
  return `<h2>Nueva auditoría</h2><p class="m">Elige qué quieres que se pruebe. Antes de empezar verás un resumen, y nada arranca hasta que lo confirmes.</p><div class="rapida"><button type="button" class="b" data-rapida>Prueba rápida</button><span class="m s">Marca ordenador, Estándar, Solo mirar y 5 $. Puedes cambiarlo.</span></div><form class="v form" style="margin-top:24px" id="f">
  ${pasof(1, 'La web', 'La dirección y a qué se dedica.', `<fieldset><label for="url">Dirección</label><input class="in" id="url" name="url" type="url" required placeholder="https://" autocomplete="off" spellcheck="false"></fieldset>
  <fieldset><legend>Tipo de web</legend><div class="ops dos">${B.presets.map(p => op('radio', 'preset', p.id, p.nombre)).join('')}</div></fieldset>
  <details class="d"><summary><h4>La web pide contraseña</h4></summary><div class="dn dosc"><div><label for="usuario">Usuario</label><input class="in" id="usuario" name="usuario" autocomplete="off"></div><div><label for="secreto">Contraseña</label><input class="in" id="secreto" name="secreto" type="password" autocomplete="new-password"></div><p class="m s" style="grid-column:1/-1;margin-top:10px">La contraseña no se guarda. El usuario sí, en la carpeta de la auditoría.</p></div></details>`)}
  ${pasof(2, 'Qué probar', 'Cuanto más concreto, mejor acierta.', `<fieldset><legend>Dónde se usa</legend><div class="ops dos">${Object.entries(APARATO).map(([k, t]) => op('checkbox', 'dispositivos', k, t)).join('')}</div></fieldset>
  <fieldset><label for="esenciales">Lo esencial, en vídeo ${opc}</label><textarea class="in" id="esenciales" name="esenciales" maxlength="800" placeholder="Comprar un producto&#10;Pedir una devolución"></textarea><p class="m s" style="margin-top:7px">Un recorrido por línea, hasta cuatro. Si lo dejas vacío, los elige QAuto.</p></fieldset>
  <fieldset><label for="foco">Qué te preocupa ${opc}</label><textarea class="in" id="foco" name="foco" maxlength="1500" placeholder="Por ejemplo: que se pueda pagar desde el móvil"></textarea></fieldset>`)}
  ${pasof(3, 'Hasta dónde', 'Lo que puede tocar y lo que no.', `<fieldset><legend>Nivel</legend><div class="ops tres">${Object.entries(DIC).map(([k, t]) => op('radio', 'profundidad', k, NIVEL[k], t)).join('')}</div></fieldset>
  <fieldset><legend>Qué puede hacer</legend><div class="ops dos">${Object.entries(HACER).map(([k, [t, x]]) => op('radio', 'permitido', k, t, x)).join('')}</div></fieldset>
  <fieldset><label for="evitar">Qué no debe tocar ${opc}</label><textarea class="in" id="evitar" name="evitar" maxlength="800" placeholder="Por ejemplo: la sección Facturas ni el botón Enviar a todos"></textarea></fieldset>`)}
  ${pasof(4, 'Claude Code', 'Quien hace el trabajo, en este ordenador.', `<div class="dosc"><fieldset><label for="modelo">Modelo</label><select class="in" id="modelo" name="modelo">${opciones(MODELOS)}</select></fieldset><fieldset><label for="esfuerzo">Esfuerzo</label><select class="in" id="esfuerzo" name="esfuerzo">${opciones(ESFUERZOS)}</select></fieldset></div>
  <fieldset><label for="limite">Límite de gasto, en dólares</label><input class="in" id="limite" name="limite" type="number" min="1" max="200" step="1" required placeholder="Entre 1 y 200"><p class="m s" style="margin-top:7px">Al llegar, para. Como referencia, una auditoría de nivel profundo con 17 pantallas gastó unos 20 $. Con suscripción es una estimación a precio de API, no un cargo.</p></fieldset>`)}
  <div class="finf"><label class="check" style="flex:1 1 380px"><input type="checkbox" name="permiso" required><span>Tengo permiso para auditar esta web, y sé que Claude Code creará y ejecutará pruebas en este ordenador sin preguntarme.</span></label><button class="b g">Revisar</button></div></form>
  <dialog class="repaso" id="repaso" aria-labelledby="tr"></dialog>`
}
const pedido = () => { const f = new FormData($('#f')), d = Object.fromEntries(f); return { ...d, dispositivos: f.getAll('dispositivos'), permiso: !!d.permiso, limite: +d.limite, estilo: estilo() } }
/* El resumen: lo que se va a hacer, tal cual. Aquí está el único botón que arranca. */
function repaso(p, orden) {
  const F = [['Web', p.url], ['Tipo', B.presets.find(x => x.id === p.preset)?.nombre], ['Contraseña', p.secreto ? `Sí${p.usuario ? `, con el usuario ${p.usuario}` : ''}` : 'No'], ['Dónde', p.dispositivos.map(x => APARATO[x]).join(' y ')], ['En vídeo', p.esenciales.trim() || 'Lo elige QAuto'], ['Te preocupa', p.foco.trim()], ['Nivel', `${NIVEL[p.profundidad]}. ${DIC[p.profundidad]}`], ['Puede', HACER[p.permitido].join('. ')], ['No debe tocar', p.evitar.trim()], ['Modelo', MODELOS[p.modelo]], ['Esfuerzo', ESFUERZOS[p.esfuerzo]], ['Límite de gasto', dolares(p.limite)]]
  $('#repaso').innerHTML = `<h2 id="tr">¿Empezamos?</h2><dl>${F.filter(x => x[1]).map(([a, b]) => `<dt>${a}</dt><dd>${e(b).replace(/\n/g, '<br>')}</dd>`).join('')}</dl>${B.claude ? '' : '<p class="md" style="margin-bottom:16px">No encuentro Claude Code en este ordenador. Copia la orden y pégala donde lo tengas.</p>'}<div style="display:flex;gap:10px;flex-wrap:wrap"><button class="b g" data-arranca${B.claude ? '' : ' disabled'}>Arrancar</button><button class="b" data-vuelve>Cambiar algo</button><button class="b" data-copia="${e(orden)}">Copiar la orden</button></div><div id="orden"></div>`
  $('#repaso').showModal()
}
async function refresca() {
  try { B = await pide('/api/biblioteca') } catch { $('#marcha').innerHTML = '<div class="v p" style="margin-bottom:18px"><h3>El panel se ha cerrado</h3><p class="m">Vuelve a abrirlo con <code>python -m qauto panel</code>. Si había una auditoría en marcha, sigue trabajando.</p></div>'; ultimo = ''; return }
  $('#nueva').innerHTML || ($('#nueva').innerHTML = formulario())
  $('#marcha').innerHTML = marcha()
  const h = biblio(); if (h !== ultimo) { ultimo = h; $('#biblio').innerHTML = h; anima($('#biblio')) }
}
document.addEventListener('submit', async v => {
  v.preventDefault()
  try { const p = pedido(), { orden } = await pide('/api/orden', { ...p, secreto: undefined }); repaso(p, orden) } catch (x) { avisa(x.message) }
})
document.addEventListener('click', async v => {
  const b = v.target.closest('button'); if (!b) return; const q = b.dataset
  try {
    if ('arranca' in q) { b.disabled = true; await pide('/api/arrancar', pedido()); $('#repaso').close(); $('#secreto').value = ''; $('#f').permiso.checked = false; avisa('Auditoría en marcha'); await refresca(); $('#marcha').scrollIntoView({ block: 'center' }) }
    else if ('vuelve' in q) $('#repaso').close()
    else if (q.copia) { $('#orden').innerHTML = `<p style="margin:18px 0 8px">Pégala en Claude Code, abierto en la carpeta de QAuto:</p><pre class="aj">${e(q.copia)}</pre>`; try { await navigator.clipboard.writeText(q.copia); b.textContent = 'Copiada' } catch { b.textContent = 'Cópiala de abajo' } }
    else if ('nueva' in q) $('#nueva').scrollIntoView({ behavior: quieto ? 'auto' : 'smooth' })
    else if ('rapida' in q) { const f = $('#f'); for (const [k, x] of [['dispositivos', 'ordenador'], ['profundidad', 'estandar'], ['permitido', 'mirar']]) $(`[name=${k}][value=${x}]`, f).checked = true; f.limite.value = 5; $('#url').focus(); avisa('Marcado. Falta la dirección, el tipo de web y tu permiso.') }
    else if ('otra' in q) { $('#url').value = q.otra; $('#nueva').scrollIntoView(); $('#url').focus({ preventScroll: true }) }
    else if ('para' in q) { if (confirm('¿Parar esta auditoría? Lo que ya está hecho se conserva y podrás continuar.')) { b.disabled = true; await pide('/api/parar', { web: q.w, run: q.r }); refresca() } }
    else if ('sigue' in q) { if (!confirm(`¿Continuar? Podrá gastar hasta otros ${q.limite} $.`)) return; b.disabled = true; await pide('/api/continuar', { web: q.w, run: q.r, secreto: $('#secreto').value }); $('#secreto').value = ''; avisa('Sigue por donde iba'); refresca() }
    else if (q.compara) { const c = b.closest('article'), r = $('[data-resultado]', c), j = await pide('/api/comparar?' + new URLSearchParams({ web: q.compara, a: $('[data-a]', c).value, b: $('[data-b]', c).value })); r.innerHTML = `<div style="margin-top:26px">${pintaComparacion(j)}</div>`; anima(r) }
  } catch (x) { b.disabled = false; avisa(x.message) }
})
refresca(); setInterval(() => document.hidden || refresca(), 4000)
