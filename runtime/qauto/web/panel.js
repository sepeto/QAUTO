/* La biblioteca y el lanzador. */
document.body.classList.add('portada')
let B = null, comparando = null, ultimo = ''
const pide = async (u, d) => { const r = await fetch(u, d ? { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-QAuto': D.ficha }, body: JSON.stringify(d) } : {}), j = await r.json().catch(() => ({})); if (!r.ok) throw Error(j.error || 'No se ha podido hacer.'); return j }
const DIC = { estandar: 'Vistazo general y recorridos principales', profundo: 'Prueba todas las secciones', exhaustivo: 'Casi todas las pantallas. Puede llevar horas' }
document.getElementById('app').innerHTML = `<div class="caja"><header><div class="sup"><span class="m s">Auditoría de webs con pruebas a la vista</span>${PALETAS}</div><div class="hero">${LOGO}</div></header><main id="marcha"></main><main id="biblio"></main><section class="sec" id="nueva" style="padding-bottom:110px"></section></div>`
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
  if (!W.length) return `<h2>Biblioteca</h2><p class="m" style="margin-top:10px">Aquí aparecerán tus auditorías, agrupadas por web. Arranca la primera aquí abajo.</p>`
  return `<h2>Biblioteca</h2><div class="dom" style="margin-top:24px">${W.map(w => { const u = w.analisis[0]
    return `<article class="v p"><div style="display:flex;gap:20px;justify-content:space-between;align-items:flex-start;flex-wrap:wrap"><div style="min-width:0"><h3 style="font:600 25px/1.2 Unbounded,sans-serif;letter-spacing:-.04em;overflow-wrap:anywhere">${e((u.titulo || w.slug).split(' · ')[0])}</h3><p class="m" style="margin-top:6px;overflow-wrap:anywhere">${e(w.objetivo || '')} · ${pl(w.analisis.length, 'versión', 'versiones')}</p></div><button class="b" data-otra="${e(w.objetivo || '')}">Auditar otra vez</button></div>
    <div class="linea" tabindex="0" role="group" aria-label="Línea de tiempo">${w.analisis.map((a, i) => { const h = Object.values(a.hallazgos).reduce((x, y) => x + y, 0), t = a.pruebas ? a.pruebas.pasa + a.pruebas.falla + a.pruebas.no_evaluado : 0; return `<div><a class="v hito luz" href="${enlace(w, a)}"><p class="s ${i ? 'm' : ''}">${i ? '' : 'Última · '}${e(fecha(a.run))}</p><div style="display:flex;gap:16px;align-items:center;margin:14px 0">${anillo(a.nota, 'Nota')}<div><p><b>${t ? `${a.pruebas.pasa} de ${t}` : '–'}</b> <span class="m s">pasan</span></p><p><b>${h}</b> <span class="m s">${h === 1 ? 'hallazgo' : 'hallazgos'}</span></p></div></div><p class="s m">Nivel ${e((NIVEL[a.profundidad] || '–').toLowerCase())}${a.coste_usd != null ? ` · ${dolares(a.coste_usd)}` : ''}${a.estado === 'cerrado' ? '' : ' · <span class="md">sin terminar</span>'}</p></a></div>` }).join('')}</div>
    ${u.frase ? `<p class="w">${e(u.frase)}</p>` : ''}${w.analisis.length > 1 ? `<div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:20px"><label class="s m" for="a-${e(w.slug)}">Comparar</label>${['a', 'b'].map((k, n) => `<select class="in" style="width:auto;min-height:44px;padding:8px 12px" id="${k}-${e(w.slug)}" data-${k} aria-label="${n ? 'con' : 'Comparar'}">${w.analisis.map((x, i) => `<option value="${e(x.run)}"${i === (n ? 0 : 1) ? ' selected' : ''}>${e(fecha(x.run))}</option>`).join('')}</select>`).join('<span class="m">con</span>')}<button class="b" data-compara="${e(w.slug)}">Ver qué cambió</button></div><div data-resultado="${e(w.slug)}"></div>` : ''}</article>` }).join('')}</div>`
}
function formulario() {
  return `<h2>Nueva auditoría</h2><form class="v p form" style="margin-top:24px" id="f"><div><fieldset><label for="url">Web que quieres auditar</label><input class="in" id="url" name="url" type="url" required placeholder="https://" autocomplete="off" spellcheck="false"></fieldset>
  <fieldset><legend>Tipo de web</legend><div class="ops dos">${B.presets.map((p, i) => `<label class="op"><input type="radio" name="preset" value="${e(p.id)}"${p.id === 'saas-dashboard-bi' || (!i && !B.presets.some(x => x.id === 'saas-dashboard-bi')) ? ' checked' : ''}><span>${e(p.nombre)}</span></label>`).join('')}</div></fieldset>
  <fieldset><legend>Nivel</legend><div class="ops">${Object.entries(DIC).map(([k, t]) => `<label class="op"><input type="radio" name="profundidad" value="${k}"${k === 'profundo' ? ' checked' : ''}><span>${NIVEL[k]}<small>${t}</small></span></label>`).join('')}</div></fieldset></div>
  <div><fieldset><label for="foco">Qué te importa más <span class="m" style="font-weight:400">(opcional)</span></label><textarea class="in" id="foco" name="foco" maxlength="1500" placeholder="Por ejemplo: que se pueda comprar desde el móvil"></textarea></fieldset>
  <fieldset><label for="limite">Límite de gasto, en dólares</label><input class="in" id="limite" name="limite" type="number" min="1" max="200" step="1" value="25" required><p class="m s" style="margin-top:7px">Claude Code para al llegar. Con suscripción es una estimación a precio de API, no un cargo.</p></fieldset>
  <details class="d" style="margin-bottom:22px"><summary><h4>La web pide contraseña</h4></summary><div class="dn"><label for="usuario">Usuario</label><input class="in" id="usuario" name="usuario" autocomplete="off"><label for="secreto" style="margin-top:14px">Contraseña</label><input class="in" id="secreto" name="secreto" type="password" autocomplete="new-password"><p class="m s" style="margin-top:7px">La contraseña no se guarda. El usuario sí, en la carpeta de la auditoría.</p></div></details>
  <fieldset><label class="check"><input type="checkbox" name="permiso" required><span>Tengo permiso para auditar esta web, y sé que Claude Code creará y ejecutará pruebas en este ordenador sin preguntarme.</span></label></fieldset>
  <div style="display:flex;gap:10px;flex-wrap:wrap"><button class="b g"${B.claude ? '' : ' disabled'}>Arrancar</button><button class="b" type="button" data-orden>Copiar la orden</button></div>${B.claude ? '' : '<p class="md s" style="margin-top:12px">No encuentro Claude Code en este ordenador. Copia la orden y pégala donde lo tengas.</p>'}<div id="orden"></div></div></form>`
}
const pedido = () => { const d = Object.fromEntries(new FormData($('#f'))); return { ...d, permiso: !!d.permiso, limite: +d.limite } }
async function refresca() {
  try { B = await pide('/api/biblioteca') } catch { $('#marcha').innerHTML = '<div class="v p" style="margin-bottom:18px"><h3>El panel se ha cerrado</h3><p class="m">Vuelve a abrirlo con <code>python -m qauto panel</code>. Si había una auditoría en marcha, sigue trabajando.</p></div>'; ultimo = ''; return }
  $('#nueva').innerHTML || ($('#nueva').innerHTML = formulario())
  $('#marcha').innerHTML = marcha()
  const h = biblio(); if (h !== ultimo) { ultimo = h; $('#biblio').innerHTML = h; anima($('#biblio')) }
}
document.addEventListener('submit', async v => {
  v.preventDefault(); const b = $('#f .g'); b.disabled = true
  try { await pide('/api/arrancar', pedido()); $('#secreto').value = ''; $('#f').permiso.checked = false; avisa('Auditoría en marcha'); await refresca(); $('#marcha').scrollIntoView({ block: 'center' }) } catch (x) { avisa(x.message) } b.disabled = false
})
document.addEventListener('click', async v => {
  const b = v.target.closest('button'); if (!b) return; const q = b.dataset
  try {
    if ('orden' in q) { if (!$('#f').reportValidity()) return; const { orden } = await pide('/api/orden', { ...pedido(), secreto: undefined }); $('#orden').innerHTML = `<p style="margin:18px 0 8px">Pégala en Claude Code, abierto en la carpeta de QAuto:</p><pre class="aj">${e(orden)}</pre>`; try { await navigator.clipboard.writeText(orden); avisa('Orden copiada') } catch { avisa('Cópiala del recuadro') } }
    else if ('otra' in q) { $('#url').value = q.otra; $('#nueva').scrollIntoView(); $('#url').focus({ preventScroll: true }) }
    else if ('para' in q) { if (confirm('¿Parar esta auditoría? Lo que ya está hecho se conserva y podrás continuar.')) { b.disabled = true; await pide('/api/parar', { web: q.w, run: q.r }); refresca() } }
    else if ('sigue' in q) { if (!confirm(`¿Continuar? Podrá gastar hasta otros ${q.limite} $.`)) return; b.disabled = true; await pide('/api/continuar', { web: q.w, run: q.r, secreto: $('#secreto').value }); $('#secreto').value = ''; avisa('Sigue por donde iba'); refresca() }
    else if (q.compara) { const c = b.closest('article'), r = $('[data-resultado]', c), j = await pide('/api/comparar?' + new URLSearchParams({ web: q.compara, a: $('[data-a]', c).value, b: $('[data-b]', c).value })); r.innerHTML = `<div style="margin-top:26px">${pintaComparacion(j)}</div>`; anima(r) }
  } catch (x) { b.disabled = false; avisa(x.message) }
})
refresca(); setInterval(() => document.hidden || refresca(), 4000)
