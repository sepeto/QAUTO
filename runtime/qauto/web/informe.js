/* El informe: Resumen, Flujos, Hallazgos, Jueces, Fases y Tripas. Solo enseña lo que hay en los ficheros. */
const F = Object.fromEntries(D.archivos.map(a => [a.ruta, a])), J = n => { try { return JSON.parse(F[n]?.texto ?? 'null') } catch { return null } }
const R = D.relato, MAPA = J('mapa.json'), JO = J('journeys.json')?.journeys || [], RES = J('resultados.json')?.resultados || [], AUD = J('auditoria.json') || {}, EV = J('evaluacion.json'), CAL = J('conocimiento/calibracion.json'), MOT = J('motor.json')
const HALL = AUD.hallazgos || [], vivos = HALL.filter(h => h.refutacion?.estado !== 'retirado'), SECC = Object.fromEntries((MAPA?.estados || []).map(s => [s.id, s]))
const ruta = f => '../' + String(f).split('/').map(encodeURIComponent).join('/')
const orden = ['critica', 'alta', 'media', 'baja'], cuantas = v => RES.filter(r => r.veredicto === v).length
const hueco = t => `<p class="m w">${t}</p>`
const captura = (f, t = '') => { const a = F[f]; return a?.tipo === 'imagen' ? `<button class="cap" data-foto="${e(f)}" data-pie="${e(t)}" aria-label="Ampliar captura${t ? ': ' + e(t) : ''}"><img loading="lazy" src="${ruta(f)}" alt="${e(t || 'Captura')}"></button>` : '' }
const capturas = l => { const h = [...new Set(l || [])].map(x => captura(x)).join(''); return h && `<div class="caps">${h}</div>` }
const tripa = (f, t) => F[f] ? `<button class="mini" data-abre="${e(f)}">${e(t)}</button>` : ''
const REF = { verificado: ['ok', 'Verificado'], inferido: ['md', 'Con matices'], retirado: ['na', 'Retirado'], sin_refutar: ['na', 'Sin revisar'] }
const LENTE = { reproduce: '¿Se repite?', evidencia: '¿Las pruebas lo demuestran?', severidad: '¿Es tan grave?', alcance: '¿Está bien contado?' }
const METRICA = k => ({ credibilidad: 'Credibilidad', impacto: 'Impacto', claridad: 'Claridad' }[k] || (k[0].toUpperCase() + k.slice(1)).replace(/_/g, ' '))
const media = l => l.length ? l.reduce((a, b) => a + b, 0) / l.length : null
const cred = r => r.juicio?.metricas?.credibilidad?.valor
const EJES = { funcional: 'Funciona', carga: 'Carga', seguridad: 'Seguridad básica', seo: 'Buscadores', accesibilidad: 'Accesibilidad', multiusuario: 'Varios usuarios' }

/* Une cada paso BDD con su evidencia: por número («3. …») o, si no lo hay, por posición */
function pasos(r) {
  const T = r.pasos_bdd || [], E = r.evidencia || [], por = {}
  E.forEach((x, i) => { const m = /^\s*(\d+)[.)]/.exec(x.paso || ''), n = m ? +m[1] : i + 1; (por[n] ||= []).push(x) })
  return Array.from({ length: Math.max(T.length, ...Object.keys(por).map(Number), 0) }, (_, i) => {
    const ev = por[i + 1] || [], t = T[i] || ev[0]?.paso?.replace(/^\s*\d+[.)]\s*/, '') || `Paso ${i + 1}`, m = /^(Dado|Dada|Dados|Dadas|Cuando|Entonces|Y|Pero|Given|When|Then|And|But)\b(.*)/s.exec(t)
    return { n: i + 1, clave: m?.[1], texto: (m ? m[2] : t).trim(), ev, estado: ev.find(x => x.estado === 'falla') ? 'falla' : ev.find(x => x.estado)?.estado, t: ev.find(x => x.t_video != null)?.t_video, esperado: ev.find(x => x.esperado)?.esperado, ocurrido: ev.find(x => x.ocurrido)?.ocurrido }
  })
}

const V = {}
V.resumen = () => {
  const S = EV?.scores || {}, no = [...new Set(AUD.degradaciones || [])], fl = vivos.filter(h => h.severidad !== 'baja')
  return `<div class="v vered entra">${anillo(EV?.nota_global, 'Nota global')}<div><p class="fr">${e(R.veredicto.frase)}</p>${(R.veredicto.parrafos || []).map(p => `<p class="m w" style="margin-top:14px">${e(p)}</p>`).join('')}</div></div>
  ${RES.length ? `<div class="sec"><h2>${cuantas('pasa')} de ${RES.length} pruebas pasan</h2><div class="tira" style="margin-top:22px">${[...RES].sort((a, b) => 'pfn'.indexOf(a.veredicto[0]) - 'pfn'.indexOf(b.veredicto[0])).map(r => `<a class="${VER[r.veredicto][0]}" href="#flujos/${encodeURIComponent(r.test)}" title="${e(r.titulo || r.test)}: ${VER[r.veredicto][1].toLowerCase()}" aria-label="${e(r.titulo || r.test)}: ${VER[r.veredicto][1]}"></a>`).join('')}</div></div>` : ''}
  ${(R.ideas_clave || []).length ? `<div class="sec"><h2>Lo que hay que saber</h2><div class="reja r3">${R.ideas_clave.map((i, n) => `<div class="v p luz entra" style="--d:${n}"><p>${chip(VER[i.estado])}</p><h3 style="margin:14px 0 8px">${e(i.titulo)}</h3><p class="m">${e(i.texto)}</p></div>`).join('')}</div></div>` : ''}
  ${esencial()}
  ${EV ? `<div class="sec"><h2>La web, en cuatro notas</h2><p class="m">Son la opinión razonada de un juez de IA, no una medición. <a href="#jueces">Ver en qué se basan</a></p><div class="reja r4">${Object.entries(AREAS).map(([k, [t]]) => `<a class="v p luz" href="#jueces/${k}" style="text-decoration:none;color:inherit"><div style="max-width:118px">${anillo(S[k], t)}</div><h3 style="margin-top:16px">${t}</h3><p class="s ${color(S[k])}">${nota(S[k])}</p></a>`).join('')}</div></div>` : ''}
  ${D.comparacion ? `<div class="sec"><h2>Desde la última vez</h2>${pintaComparacion(D.comparacion)}</div>` : ''}
  ${fl.length ? `<div class="sec"><h2>Por dónde empezar</h2><div style="margin-top:20px">${ordenados(fl).slice(0, 4).map(h => filaHallazgo(h)).join('')}</div></div>` : ''}
  ${no.length ? `<div class="sec"><h2>Lo que no se pudo comprobar</h2><ul class="w">${no.map(x => `<li style="margin:8px 0">${e(x)}</li>`).join('')}</ul></div>` : ''}`
}

const flujoRelato = Object.fromEntries((R.flujos || []).map(f => [f.test, f]))
function fichaPrueba(r) {
  const P = pasos(r), video = r.video && F[r.video]?.tipo === 'video', jo = JO.find(j => j.id === r.test), j = r.juicio
  return `<p class="w"><span class="m">Se da por bueno si:</span> ${e(r.criterio_aceptacion || jo?.criterio_aceptacion || 'no se registró')}</p>
  <div class="flujo${video ? '' : ' solo'}">${video ? `<div><div class="pega"><video controls playsinline preload="metadata" src="${ruta(r.video)}#t=1.5"></video></div></div>` : ''}<div>${P.map(p => { const [c, t] = VER[p.estado] || ['na', '']; return `<div class="paso"><span class="pto ${c}" role="img" aria-label="${t || 'Sin resultado propio'}"></span><div><p style="display:flex;gap:12px;align-items:baseline;flex-wrap:wrap"><span>${p.clave ? `<span class="gk">${e(p.clave)}</span> ` : ''}${e(p.texto)}</span>${video && p.t != null ? `<button class="mini" data-seg="${Number(p.t)}">Ver en ${min(p.t)}</button>` : ''}</p>${p.esperado || p.ocurrido ? `<div class="eo"><p><b>Esperado</b>${e(p.esperado || 'No se registró')}</p><p class="${p.estado === 'falla' ? 'no' : ''}"><b>Ocurrido</b>${e(p.ocurrido || 'No se registró')}</p></div>` : ''}${capturas(p.ev.map(x => x.captura))}</div></div>` }).join('') || hueco('No se registraron los pasos de esta prueba.')}</div></div>
  ${j ? `<details class="d" style="margin-top:16px"><summary><h4>Cuánto fiarse de esta prueba</h4>${j.nota != null ? `<span class="chip ${color(cred(r))}">Credibilidad ${cred(r) ?? '–'}</span>` : ''}</summary><div class="dn"><p class="w" style="margin-bottom:18px">${e(j.metodo || 'El juez no dejó escrito el motivo.')}</p><div class="met" style="max-width:760px">${Object.entries(j.metricas || {}).map(([k, m]) => `<b>${e(METRICA(k))}</b><div class="barra ${color(m.valor)}" style="--n:${Number(m.valor)}"><i></i></div><span>${e(m.valor)}</span><p class="m">${e(m.anclaje_citado)}</p>`).join('')}</div></div></details>` : ''}`
}
/* Los hero: el vídeo manda y los pasos lo siguen */
async function salta(v, t) {
  if (!v.readyState) await new Promise(k => { v.addEventListener('loadedmetadata', k, { once: true }); v.load(); setTimeout(k, 4000) })
  v.currentTime = t; v.play().catch(() => { })
}
const HERO = new Set(JO.filter(j => j.hero).map(j => j.id)), esHero = r => r.hero || HERO.has(r.test), conVideo = r => r.video && F[r.video]?.tipo === 'video'
const lugar = r => { const i = JO.findIndex(j => j.id === r.test); return i < 0 ? 999 : i }, heroes = () => RES.filter(r => esHero(r) && conVideo(r)).sort((a, b) => lugar(a) - lugar(b)), min = t => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`
const nombreT = r => flujoRelato[r.test]?.nombre || r.titulo || r.test
const clave = r => { const E = r.evidencia || []; return (E.find(x => x.estado === 'falla') || E[E.length - 1])?.captura }
let elegido = null
function cine() {
  const H = heroes(); if (!H.length) return ''
  const r = H.find(x => x.test === elegido) || H[0], P = pasos(r), k = clave(r)
  return `<div class="v cine" id="cine">${H.length > 1 ? `<div class="pases" role="tablist" aria-label="Vídeos">${H.map(x => `<button role="tab" aria-selected="${x === r}" data-hero="${e(x.test)}">${captura(clave(x)) ? `<img src="${ruta(clave(x))}" alt="" loading="lazy">` : ''}<span>${chip(VER[x.veredicto])}<b>${e(nombreT(x))}</b></span></button>`).join('')}</div>` : ''}
  <div class="sala"><div class="tele"><video controls playsinline preload="metadata" src="${ruta(r.video)}#t=0.8"${F[k] ? ` aria-label="Vídeo: ${e(nombreT(r))}"` : ''}></video></div><div class="caps2"><h3>${e(nombreT(r))}</h3><p class="m s">${e(flujoRelato[r.test]?.resumen || r.criterio_aceptacion || '')}</p><ol>${P.map(p => `<li><button data-cap="${p.t ?? ''}"${p.t == null ? ' disabled' : ''}><span class="pto ${(VER[p.estado] || ['na'])[0]}"></span><span><b>${p.clave ? e(p.clave) + ' ' : ''}</b>${e(p.texto)}${p.estado === 'falla' ? `<em>${e(p.ocurrido)}</em>` : ''}</span><i>${p.t == null ? '' : min(p.t)}</i></button></li>`).join('')}</ol><a class="mini" style="text-decoration:none" href="#flujos/${encodeURIComponent(r.test)}">Ver los pantallazos y el detalle</a></div></div></div>`
}
const esencial = () => heroes().length ? `<div class="sec"><h2>Lo esencial, en vídeo</h2><p class="m">Los recorridos que explican para qué sirve la web, grabados mientras se probaban. Pulsa un paso para saltar a él.</p>${cine()}</div>` : ''
document.addEventListener('timeupdate', v => {
  const c = v.target.closest?.('.cine'); if (!c) return
  const B = $$('[data-cap]', c).filter(b => b.dataset.cap), a = B.filter(b => +b.dataset.cap <= v.target.currentTime + .05).pop()
  B.forEach(b => b.classList.toggle('on', b === a))
}, true)
let filtro = 'todas'
V.flujos = () => {
  if (!RES.length) return JO.length ? `<h2>Recorridos elegidos</h2><p class="m">Todavía no se han probado.</p><div style="margin-top:20px">${JO.map(j => `<div class="d" style="padding:16px 4px"><h3>${e(j.titulo)}</h3><p class="m">${e(j.criterio_aceptacion)}</p></div>`).join('')}</div>` : hueco('Todavía no hay pruebas.')
  const f = { todas: ['Todas', () => 1], falla: ['Fallan', r => r.veredicto === 'falla'], hero: ['Esenciales', esHero], pasa: ['Pasan', r => r.veredicto === 'pasa'], no_evaluado: ['Sin evaluar', r => r.veredicto === 'no_evaluado'] }
  const L = RES.filter(f[filtro][1]).sort((a, b) => esHero(b) - esHero(a) || 'fnp'.indexOf(a.veredicto[0]) - 'fnp'.indexOf(b.veredicto[0]))
  return `${heroes().length ? `<h2>Lo esencial, en vídeo</h2><p class="m w" style="margin-top:10px">Los recorridos que explican para qué sirve la web, grabados mientras se probaban. Pulsa un paso para saltar a él.</p>${cine()}<div class="sec"></div>` : ''}<h2>Todos los recorridos, paso a paso</h2><p class="m w" style="margin-top:10px">Cada uno se probó de principio a fin. Ábrelo para ver, en cada paso, qué se esperaba, qué ocurrió y el pantallazo del momento.</p><div class="filtros">${Object.entries(f).map(([k, [t, g]]) => { const n = RES.filter(g).length; return n ? `<button class="b" data-filtro="${k}" aria-pressed="${k === filtro}">${t} <span style="opacity:.7">${n}</span></button>` : '' }).join('')}</div>
  ${L.map(r => `<details class="d" data-test="${e(r.test)}"><summary>${F[clave(r)] ? `<img class="mina" src="${ruta(clave(r))}" alt="" loading="lazy">` : ''}<div><p class="s">${chip(VER[r.veredicto])}</p><h3>${e(nombreT(r))}</h3><p class="m s">${e(r.veredicto === 'pasa' ? flujoRelato[r.test]?.resumen || SECC[r.seccion]?.nombre || '' : (r.estado_breve || '').replace(/^[✓✗⚠⚪]\s*/u, ''))}</p></div><span class="m s cuenta">${[esHero(r) ? 'Esencial' : '', conVideo(r) ? 'Vídeo' : '', pl(new Set((r.evidencia || []).map(x => x.captura).filter(f => F[f])).size, 'pantallazo', 'pantallazos')].filter(Boolean).join(' · ')}</span></summary><div class="dn"></div></details>`).join('')}`
}

const ordenados = l => [...l].sort((a, b) => orden.indexOf(a.severidad) - orden.indexOf(b.severidad))
const relatoH = Object.fromEntries((R.grupos_hallazgos || []).flatMap(g => g.items.map(i => [i.id, i])))
function filaHallazgo(h, abierto) {
  const x = h.refutacion || {}, ri = relatoH[h.id], otros = (h.evidencia || []).filter(f => F[f] && F[f].tipo !== 'imagen')
  return `<details class="d" data-hall="${e(h.id)}"${abierto ? ' open' : ''}><summary>${x.estado === 'retirado' ? chip(['na', 'Retirado']) : chip(SEV[h.severidad])}<div><h3${x.estado === 'retirado' ? ' style="text-decoration:line-through"' : ''}>${e(h.titulo)}</h3>${ri ? `<p class="m s">${e(ri.idea)}</p>` : ''}</div></summary><div class="dn"><p class="w">${e(h.descripcion)}</p>${h.arreglo ? `<h4 style="margin:18px 0 4px">Cómo arreglarlo</h4><p class="w">${e(h.arreglo)}</p>` : ''}${(h.como_repetir || []).length ? `<h4 style="margin:18px 0 4px">Cómo verlo tú</h4><ol class="w" style="margin:0;padding-left:22px">${h.como_repetir.map(p => `<li>${e(p)}</li>`).join('')}</ol>` : ''}${capturas(h.evidencia)}
  <p style="display:flex;gap:8px;flex-wrap:wrap;margin-top:16px">${h.test && RES.some(r => r.test === h.test) ? `<a class="mini" style="text-decoration:none" href="#flujos/${encodeURIComponent(h.test)}">Ver la prueba</a>` : ''}${otros.map(f => tripa(f, f.split('/').pop())).join('')}</p>
  ${x.motivo_de_retirada ? `<p class="w" style="margin-top:16px"><b>Por qué se retiró:</b> ${e(x.motivo_de_retirada)}</p>` : ''}
  ${(x.refutadores || []).length ? `<h4 style="margin:26px 0 10px">Intentaron tumbarlo <span class="chip ${REF[x.estado][0]}" style="margin-left:8px">${REF[x.estado][1]}</span></h4><div class="reja r2" style="margin-top:0">${x.refutadores.map(v => `<div style="border-left:3px solid var(--${v.refuta ? 'md' : 'ok'});padding:2px 0 2px 16px"><b class="s">${LENTE[v.lente]}</b> <span class="s ${v.refuta ? 'md' : 'ok'}">${v.refuta ? 'Tenía pegas' : 'Aguanta'}</span><p class="m s">${e(v.argumento)}</p></div>`).join('')}</div>` : `<p class="m s" style="margin-top:16px">No se intentó tumbar: solo es obligatorio con los graves.</p>`}</div></details>`
}
V.hallazgos = () => {
  const g = R.grupos_hallazgos || [], P = Object.fromEntries(HALL.map(h => [h.id, h])), puestos = new Set(g.flatMap(x => x.items.map(i => i.id))), sueltos = HALL.filter(h => !puestos.has(h.id))
  if (!HALL.length) return hueco('No hay hallazgos registrados.')
  return `<h2>${pl(vivos.length, 'cosa por mejorar', 'cosas por mejorar')}</h2><p style="display:flex;gap:20px;flex-wrap:wrap;margin-top:16px">${orden.map(s => { const n = vivos.filter(h => h.severidad === s).length; return n ? `<span class="chip ${SEV[s][0]}">${n} ${{ critica: ['crítica', 'críticas'], alta: ['alta', 'altas'], media: ['media', 'medias'], baja: ['leve', 'leves'] }[s][+(n > 1)]}</span>` : '' }).join('')}</p>
  ${g.map(x => { const l = ordenados(x.items.map(i => P[i.id]).filter(Boolean)); return l.length ? `<div class="sec"><h2 style="font-size:23px">${e(x.tema)}</h2><p class="m">${e(x.idea)}</p><div style="margin-top:16px">${l.map(h => filaHallazgo(h)).join('')}</div></div>` : '' }).join('')}${sueltos.length ? `<div class="sec"><h2 style="font-size:23px">${g.length ? 'Otros' : 'Todos'}</h2><div style="margin-top:16px">${ordenados(sueltos).map(h => filaHallazgo(h)).join('')}</div></div>` : ''}`
}

function calor() {
  const L = RES.filter(r => r.juicio?.metricas), M = [...new Set(L.flatMap(r => Object.keys(r.juicio.metricas)))]
  return L.length ? `<div class="tw"><table class="calor"><thead><tr><th>Prueba</th>${M.map(m => `<th style="padding:3px">${e(METRICA(m))}</th>`).join('')}</tr></thead><tbody>${L.map(r => `<tr><td><a href="#flujos/${encodeURIComponent(r.test)}">${e(r.titulo || r.test)}</a></td>${M.map(m => { const x = r.juicio.metricas[m]; return `<td>${x ? `<i class="x${Math.min(4, Math.round(x.valor / 25))}" title="${e(x.anclaje_citado)}">${e(x.valor)}</i>` : '<i title="No aplica">–</i>'}</td>` }).join('')}</tr>`).join('')}</tbody></table></div>` : hueco('Todavía no hay pruebas puntuadas.')
}
function escala(c) {
  const T = { ...c.metricas_fijas, ...c.metricas_libres }
  return Object.entries(T).map(([k, m]) => `<details class="d"><summary><h4>${e(METRICA(k))}</h4><span class="m s">pesa ${Math.round((c.pesos?.[k] || 0) * 100)} %</span></summary><div class="dn">${m.que_mide ? `<p class="w" style="margin-bottom:14px">${e(m.que_mide)}</p>` : ''}<table><tbody>${Object.entries(m.bandas).sort((a, b) => b[0] - a[0]).map(([n, t]) => `<tr><td class="n ${color(+n)}" style="width:60px"><b>${e(n)}</b></td><td>${e(t)}</td></tr>`).join('')}</tbody></table></div></details>`).join('')
}
V.jueces = () => {
  const S = EV?.scores || {}, C = RES.map(cred).filter(x => x != null), at = HALL.filter(h => h.refutacion?.refutadores?.length), est = s => at.filter(h => h.refutacion.estado === s).length
  const hizo = { juez: C.length ? `${pl(C.length, 'prueba puntuada', 'pruebas puntuadas')}. Credibilidad media: ${Math.round(media(C))} sobre 100.` : 'Todavía no ha puntuado.', evaluador: EV ? `Nota global: ${Math.round(EV.nota_global)} sobre 100.` : 'Todavía no ha puntuado.', abogado: at.length ? `Atacó ${pl(at.length, 'hallazgo', 'hallazgos')}: ${est('verificado')} ${est('verificado') === 1 ? 'aguantó' : 'aguantaron'}, ${est('inferido')} con matices y ${est('retirado')} ${est('retirado') === 1 ? 'retirado' : 'retirados'}.` : 'No tuvo hallazgos que atacar.', ciego: F['examen.md'] ? 'Hizo su examen y se cotejó con el informe.' : 'Todavía no ha hecho el examen.' }
  const mas = { juez: CAL ? `<h4>Su escala</h4>${escala(CAL)}` : '', evaluador: EV?.fiabilidad ? `<p>${e(EV.fiabilidad)}</p>` : '', abogado: `<p>Mira cada hallazgo de cuatro formas: ${Object.values(LENTE).join(' ')}</p>`, ciego: F['examen.md']?.texto ? `<div class="texto">${marcado(F['examen.md'].texto)}</div>` : '' }
  return `<h2>Qué opinan los jueces</h2><p class="m w" style="margin-top:10px">Son agentes de IA que no escribieron las pruebas. Sus notas son una opinión razonada, no una medición: sirven para comparar y decidir por dónde empezar.</p>
  ${EV ? `<div class="reja r2">${Object.entries(AREAS).map(([k, [t, q]], n) => `<div class="v p luz entra" id="area-${k}" style="--d:${n}"><div style="display:grid;grid-template-columns:104px 1fr;gap:24px;align-items:center">${anillo(S[k], t)}<div><h3 style="font-size:22px">${t}</h3><p class="m s">${q}</p><p class="${color(S[k])}" style="font-weight:600">${nota(S[k])}</p></div></div><p style="margin-top:20px">${e(EV.por_que?.[k] || 'No dejó escrito el motivo.')}</p>${EV.mejoras?.[k] ? `<p style="margin-top:12px"><span class="m">Para subir la nota:</span> ${e(EV.mejoras[k])}</p>` : ''}${EV.evidencias?.[k]?.length ? `<details class="d" style="margin-top:16px"><summary><h4>En qué se basa</h4></summary><div class="dn"><ul style="margin:0;padding-left:20px">${EV.evidencias[k].map(x => `<li style="margin:6px 0">${e(x.texto)}</li>`).join('')}</ul>${capturas(EV.evidencias[k].map(x => x.captura).filter(Boolean))}</div></details>` : ''}</div>`).join('')}</div>
  <div class="v p" style="margin-top:18px"><h3>Su opinión de conjunto</h3><p class="w" style="margin-top:10px">${e(EV.opinion)}</p></div>` : hueco('El evaluador todavía no ha puntuado la web.')}
  <div class="sec"><h2>Lo medido por máquinas</h2><p class="m">Esto no es opinión: sale de herramientas automáticas.</p><div class="tw" style="margin-top:14px"><table><thead><tr><th>Qué</th><th>Resultado</th><th>Con qué</th><th>Nota</th></tr></thead><tbody>${(AUD.ejes || []).map(x => `<tr><td><b>${e(EJES[x.eje] || x.eje)}</b></td><td>${chip(x.estado === 'medido' ? [x.nota != null ? color(x.nota) : 'ok', x.nota != null ? `${x.nota} sobre 100` : 'Medido'] : ['na', x.estado === 'degradado' ? 'A medias' : 'Sin medir'])}</td><td>${e(x.motor || '–')}</td><td class="m">${e(x.motivo || '')}</td></tr>`).join('') || '<tr><td colspan="4">Sin medidas todavía.</td></tr>'}</tbody></table></div></div>
  <div class="sec"><h2>Quiénes son</h2><div class="reja r2">${D.jueces.map(j => `<div class="v p"><h3 style="font-size:21px">${e(j.nombre)}</h3><p style="margin:10px 0 16px">${e(j.encargo)}</p><p class="s"><span class="m">Mira:</span> ${e(j.mira)}</p><p class="s"><span class="m">No ve:</span> ${e(j.no_mira)}</p><p style="margin-top:16px;font-weight:600">${e(hizo[j.id])}</p>${mas[j.id] ? `<details class="d" style="margin-top:14px"><summary><h4>Ver más</h4></summary><div class="dn">${mas[j.id]}</div></details>` : ''}</div>`).join('')}</div></div>
  ${(R.correcciones_jueces || []).length ? `<div class="sec"><h2>Qué cambió gracias a ellos</h2><ul class="w" style="margin-top:16px">${R.correcciones_jueces.map(x => `<li style="margin:8px 0">${e(x)}</li>`).join('')}</ul></div>` : ''}
  <div class="sec"><h2>Nota a nota</h2><p class="m">Cada prueba con sus métricas, de 0 a 100. Pasa el ratón para leer por qué.</p><div style="margin-top:18px">${calor()}</div></div>`
}

const dura = (a, b) => { const m = Math.round((new Date(b) - new Date(a)) / 6e4); return !a || !b || isNaN(m) ? '' : m < 1 ? '< 1 min' : m < 60 ? `${m} min` : `${Math.floor(m / 60)} h ${m % 60} min` }
const EST = { completada: ['ok', 'Hecha'], en_curso: ['md', 'En marcha'], fallida: ['no', 'Falló'], omitida: ['na', 'Omitida'], pendiente: ['na', 'Pendiente'] }
function gantt(L) {
  const x = L.filter(f => f.ini), t0 = Math.min(...x.map(f => +new Date(f.ini))), t1 = Math.max(...x.map(f => +new Date(f.fin || f.ini)), t0 + 1)
  return x.length ? `<div class="gantt">${x.map(f => { const a = +new Date(f.ini), b = +new Date(f.fin || f.ini), k = 100 / (t1 - t0); return `<div><span>${e(f.nombre)}</span><u><i style="left:${Math.min(99, (a - t0) * k)}%;width:${(b - a) * k}%"></i></u><span class="m">${dura(f.ini, f.fin)}</span></div>` }).join('')}</div><p class="m s" style="margin-top:14px">Total: ${dura(t0, t1)}. Mide desde que se abre cada fase hasta que se cierra; varias van a la vez.</p>` : hueco('No se registraron las horas.')
}
V.fases = () => `<h2>Cómo se hizo</h2><p class="m w" style="margin-top:10px">Una auditoría pasa por estas fases, siempre en el mismo orden. Ninguna se da por hecha sin dejar su prueba en disco.</p><div style="margin-top:26px">${D.fases.map(f => `<details class="d"><summary><span style="font:600 22px var(--fd);letter-spacing:-.05em;min-width:52px;color:var(--ac)">${f.id}</span><div><h3>${e(f.nombre)}</h3><p class="m s">${e(f.contado || f.que)}</p></div>${chip(EST[f.estado])}</summary><div class="dn"><div class="eo" style="max-width:none"><p><b>En qué consiste</b>${e(f.que)}</p><p><b>Qué se hizo aquí</b>${e(f.hecho || f.contado || 'No se registró un resumen.')}</p></div>${f.motivo ? `<p class="no" style="margin-top:12px">${e(f.motivo)}</p>` : ''}<p style="display:flex;gap:8px;flex-wrap:wrap;margin-top:16px;align-items:center">${dura(f.ini, f.fin) ? `<span class="m s">Duró ${dura(f.ini, f.fin)}</span>` : ''}${f.artefactos.map(a => tripa(a, 'Ver ' + a)).join('')}</p></div></details>`).join('')}</div>
  <div class="sec"><h2>En el tiempo</h2><div class="v p" style="margin-top:20px">${gantt(D.fases)}</div></div>${MOT ? `<div class="sec"><h2>Quién la condujo</h2><p class="m">Claude Code, arrancado desde el panel${MOT.modelo ? `, con ${e(MOT.modelo)}` : ''}. ${MOT.coste_usd != null ? `Consumo: ${Number(MOT.coste_usd).toLocaleString('es', { maximumFractionDigits: 2 })} $ a precio de API. ${CON ? '<a href="#tripas/consumo.json">Ver el gasto tarea a tarea</a>' : ''}` : 'El consumo no se ha registrado.'}</p></div>` : ''}`

/* ── Tripas: cada artefacto con su dibujo ───────────────────────────── */
const GRUPOS = [['gasto', 'Lo que costó'], ['contado', 'Lo que se cuenta'], ['encontrado', 'Lo que se encontró'], ['probado', 'Cómo se probó'], ['medido', 'Qué se midió'], ['juzgado', 'Cómo se juzgó'], ['diario', 'El diario'], ['resto', 'Otros']]
const NOMBRE = { 'consumo.json': 'Consumo y configuración', 'mapa.json': 'Mapa de la web', 'journeys.json': 'Recorridos', 'resultados.json': 'Resultados', 'auditoria.json': 'Hallazgos y debate', 'evaluacion.json': 'Notas de la web', 'relato.json': 'El relato', 'estado.json': 'Fases', 'journal.jsonl': 'Diario de a bordo', 'motor.json': 'Arranque', 'examen.md': 'Examen a ciegas', 'retrospectiva.md': 'Retrospectiva', 'plan.md': 'Plan', 'conocimiento/calibracion.json': 'Escala del juez', 'conocimiento/juicios.json': 'Notas por prueba', '_ciego/preguntas.md': 'Preguntas del examen', '_ciego/respuestas.md': 'Respuestas a ciegas', '_motor/salida.jsonl': 'Conversación de Claude' }
const nombre = f => NOMBRE[f] || f.replace(/^(conocimiento\/_bruto|tests|videos|_parcial|_ciego|_brief|conocimiento|_motor)\//, '')
function marcado(t) {
  const L = e(t).split(/\r?\n/), inl = s => s.replace(/`([^`]+)`/g, '<code>$1</code>').replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>').replace(/\[([^\]]+)\]\([^)]*\)/g, '$1'); let o = '', i = 0
  const lista = (re, tag) => { o += `<${tag}>`; while (i < L.length && re.test(L[i])) { let x = L[i++].replace(re, ''); while (i < L.length && /^\s{2,}\S/.test(L[i]) && !re.test(L[i])) x += ' ' + L[i++].trim(); o += `<li>${inl(x).replace(/^\[x\] /i, '✓ ').replace(/^\[ \] /, '○ ')}</li>` } o += `</${tag}>` }
  while (i < L.length) {
    const l = L[i], h = /^(#{1,4})\s+(.*)/.exec(l)
    if (h) { o += `<h${h[1].length}>${inl(h[2])}</h${h[1].length}>`; i++ }
    else if (/^```/.test(l)) { const c = []; i++; while (i < L.length && !/^```/.test(L[i])) c.push(L[i++]); i++; o += `<pre>${c.join('\n')}</pre>` }
    else if (/^\s*\|/.test(l)) { const f = []; while (i < L.length && /^\s*\|/.test(L[i])) f.push(L[i++].trim().replace(/^\||\|$/g, '').split('|').map(x => inl(x.trim()))); const [a, ...b] = f.filter(x => !x.every(c => /^:?-+:?$/.test(c))); o += `<div class="tw"><table><thead><tr>${a.map(c => `<th>${c}</th>`).join('')}</tr></thead><tbody>${b.map(r => `<tr>${r.map(c => `<td>${c}</td>`).join('')}</tr>`).join('')}</tbody></table></div>` }
    else if (/^\s*[-*]\s+/.test(l)) lista(/^\s*[-*]\s+/, 'ul')
    else if (/^\s*\d+[.)]\s+/.test(l)) lista(/^\s*\d+[.)]\s+/, 'ol')
    else if (!l.trim() || /^---+$/.test(l)) i++
    else { const p = []; do p.push(L[i++]); while (i < L.length && L[i].trim() && !/^(#{1,4}\s|```|\s*\||\s*[-*]\s+|\s*\d+[.)]\s+)/.test(L[i])); o += `<p>${inl(p.join(' '))}</p>` }
  } return o
}
const codigo = t => `<pre>${e(t).replace(/(#[^\n]*|\/\/[^\n]*)|(&quot;&quot;&quot;[\s\S]*?&quot;&quot;&quot;|&quot;(?:(?!&quot;)[^\n\\]|\\.)*&quot;|&#39;(?:(?!&#39;)[^\n\\]|\\.)*&#39;)|\b(def|class|return|if|else|elif|for|while|in|not|and|or|import|from|as|with|try|except|finally|raise|lambda|const|let|var|function|async|await|None|True|False|null|true|false)\b|\b(\d+(?:\.\d+)?)\b/g, (m, c, s, k, n) => c ? `<span class="c-c">${c}</span>` : s ? `<span class="c-s">${s}</span>` : k ? `<span class="c-k">${k}</span>` : `<span class="c-n">${n}</span>`)}</pre>`
function arbol(v, k, n = 0) {
  const p = k != null ? `<b>${e(k)}</b>: ` : ''
  if (v === null || typeof v !== 'object') return `<div>${p}<span class="${typeof v === 'string' ? '' : 'c-n'}">${e(v === null ? 'vacío' : v)}</span></div>`
  const E = Object.entries(v), m = E.slice(0, 200)
  return `<details${n < 2 && E.length < 40 ? ' open' : ''}><summary>${p}<span class="m">${Array.isArray(v) ? pl(E.length, 'elemento', 'elementos') : pl(E.length, 'dato', 'datos')}</span></summary>${m.map(([a, b]) => arbol(b, a, n + 1)).join('')}${E.length > 200 ? `<div class="m">y ${E.length - 200} más, en el original</div>` : ''}</details>`
}
function generico(d) {
  const L = Array.isArray(d) ? d : Array.isArray(d?.checks) ? d.checks : null
  if (L?.length && L.length < 300 && L.every(x => x && typeof x === 'object' && !Array.isArray(x) && Object.values(x).every(v => v === null || typeof v !== 'object'))) { const C = [...new Set(L.flatMap(Object.keys))]; return `<div class="tw"><table><thead><tr>${C.map(c => `<th>${e(c)}</th>`).join('')}</tr></thead><tbody>${L.map(x => `<tr>${C.map(c => `<td class="${c === 'resultado' ? { ok: 'ok', fallo: 'no', aviso: 'md' }[x[c]] || 'na' : ''}">${e(x[c] === 'no_aplica' ? 'no aplica' : x[c])}</td>`).join('')}</tr>`).join('')}</tbody></table></div>` }
  return `<div class="arb">${arbol(d)}</div>`
}
function grafo() {
  const N = MAPA.estados.slice(0, 48), ids = new Set(N.map(n => n.id)), E = new Map(), W = 960
  N.forEach(n => (n.transiciones || []).forEach(t => ids.has(t) && t !== n.id && E.set([n.id, t].sort().join('\u0000'), [n.id, t])))
  const gr = id => [...E.values()].filter(x => x.includes(id)).length, c = N.reduce((a, b) => gr(b.id) > gr(a.id) ? b : a), R0 = N.filter(n => n !== c), K = 14, an = Math.max(1, Math.ceil(R0.length / K)), H = 400 + an * 90, P = { [c.id]: [W / 2, H / 2] }
  R0.forEach((n, i) => { const a = i % an, l = Math.ceil((R0.length - a) / an), t = -Math.PI / 2 + (Math.floor(i / an) + a / 2) / l * 2 * Math.PI, f = (a + 1) / an; P[n.id] = [W / 2 + Math.cos(t) * (150 + 240 * f), H / 2 + Math.sin(t) * (60 + (H / 2 - 95) * f)] })
  const muchas = E.size > N.length * 2, L = [...E.values()].filter(x => !muchas || x.includes(c.id)), corta = t => t.length > 18 ? t.slice(0, 17) + '…' : t
  return `<p class="m w">${pl(MAPA.estados.length, 'pantalla', 'pantallas')}${MAPA.estados.length > 48 ? ' (se dibujan 48)' : ''}. ${muchas ? 'Casi todas se enlazan entre sí, así que solo se dibujan los enlaces de la principal. ' : ''}Pulsa una para ver su captura y sus pruebas.</p><svg class="grafo" viewBox="0 0 ${W} ${H}" role="group" aria-label="Mapa de pantallas">${L.map(([a, b]) => `<line data-l="${e(a)} ${e(b)}" x1="${P[a][0]}" y1="${P[a][1]}" x2="${P[b][0]}" y2="${P[b][1]}"/>`).join('')}${N.map(n => { const [x, y] = P[n.id], f = RES.filter(r => r.seccion === n.id), k = f.some(r => r.veredicto === 'falla') ? 'no' : f.length ? 'ok' : 'na'; return `<g tabindex="0" role="button" data-nodo="${e(n.id)}" aria-label="${e(n.nombre)}"><rect x="${x - 84}" y="${y - 22}" width="168" height="44" rx="14"/><circle class="p ${k}" cx="${x - 66}" cy="${y}" r="5"/><text x="${x + 6}" y="${y + 1}">${e(corta(n.nombre))}</text></g>` }).join('')}</svg><div id="nodo"></div>`
}
function nodo(id) {
  const n = SECC[id], f = RES.filter(r => r.seccion === id); $$('.grafo g').forEach(g => g.classList.toggle('on', g.dataset.nodo === id)); $$('.grafo line').forEach(l => l.classList.toggle('on', l.dataset.l.split(' ').includes(id)))
  $('#nodo').innerHTML = `<div class="flujo" style="margin-top:26px"><div>${captura(n.captura, n.nombre) || hueco('No hay captura de esta pantalla.')}</div><div><h3>${e(n.nombre)}</h3><p class="ruta">${e(n.url)}</p><h4 style="margin:18px 0 6px">Pruebas que pasan por aquí</h4>${f.map(r => `<p style="margin:7px 0">${chip(VER[r.veredicto])} <a href="#flujos/${encodeURIComponent(r.test)}">${e(r.titulo || r.test)}</a></p>`).join('') || hueco('Ninguna la tiene como pantalla principal.')}</div></div>`
}
function diario(t) {
  const L = t.split('\n').map(l => { try { return JSON.parse(l) } catch { return null } }).filter(Boolean)
  return L.map(x => `<div class="paso"><span class="pto" style="color:var(--ac)"></span><div><p><b>${e(x.agente || 'QAuto')}</b> <span class="m s">${x.en ? new Date(x.en).toLocaleTimeString('es', { hour: '2-digit', minute: '2-digit' }) : ''}${x.fase && x.fase !== '0' ? ` · fase ${e(x.fase)}` : ''}</span></p><p class="m">${e(x.salida || x.resumen || x.accion || '')}</p></div></div>`).join('')
}
function charla(t) {
  const L = []; t.split('\n').forEach(l => { try { const x = JSON.parse(l); (x.type === 'assistant' ? x.message?.content || [] : []).forEach(c => { if (c.type === 'text' && c.text.trim()) L.push([x.parent_tool_use_id ? 'Un subagente' : 'Claude', c.text]); else if (c.type === 'tool_use') L.push([null, `${c.name}: ${c.input?.description || c.input?.file_path || c.input?.command || ''}`.slice(0, 260)]) }) } catch { } })
  return L.length ? L.slice(-400).map(([q, x]) => q ? `<p style="margin:16px 0 4px"><b>${q}</b></p><p class="w" style="white-space:pre-wrap">${e(x)}</p>` : `<p class="ruta">${e(x)}</p>`).join('') : hueco('Todavía no hay conversación.')
}
/* Consumo: lo que costó el análisis, tarea a tarea */
const CON = J('consumo.json'), usd = n => n == null ? 'Sin tarifa' : n.toLocaleString('es', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + '\u00a0$'
const tk = n => n >= 1e6 ? (n / 1e6).toLocaleString('es', { maximumFractionDigits: 1 }) + ' M' : n >= 1e3 ? Math.round(n / 1e3).toLocaleString('es') + ' mil' : String(n)
const TIPO = [['entrada', 'Entrada nueva', 'Lo que lee por primera vez, sin guardar.'], ['cache_5m', 'Guardar en caché (5 min)', 'Lo que lee y guarda para releerlo barato enseguida.'], ['cache_1h', 'Guardar en caché (1 h)', 'Lo mismo, guardado una hora.'], ['cache_leida', 'Releer de caché', 'Lo que ya había leído. Es la mayoría y lo más barato.'], ['salida', 'Salida', 'Lo que escribe y lo que razona. Es lo más caro.']]
const suma = t => Object.values(t).reduce((a, b) => a + b, 0)
function consumo() {
  const c = CON, T = c.total, g = c.configuracion, L = c.tareas, mx = Math.max(...L.map(t => t.coste_usd || 0), .01), tar = Object.entries(c.tarifas.por_millon), una = tar.length === 1 ? tar[0][1] : null
  const fila = (a, b) => b == null || b === '' ? '' : `<tr><th scope="row">${a}</th><td>${b}</td></tr>`, nf = Object.fromEntries(D.fases.map(f => [f.id, f.nombre]))
  return `<div class="reja r3 fijo cifras"><div><b>${usd(T.coste_usd)}</b><p class="m s">Coste a precio de API</p></div><div><b>${tk(suma(T.tokens))}</b><p class="m s">Tokens en total</p></div><div><b>${L.length}</b><p class="m s">${L.length === 1 ? 'Tarea' : 'Tareas'}, ${pl(L.reduce((a, t) => a + t.llamadas, 0), 'llamada', 'llamadas')} al modelo</p></div></div>
  <p class="w" style="margin-top:20px">${c.cobro === 'sesion_claude' ? 'Se hizo con la sesión de Claude de este ordenador, no con una clave de API. El importe es lo que habría costado por API, no un cargo.' : 'Se hizo con una clave de API: el importe es lo que se cobra.'}</p>
  <h3 class="tit">Tarea a tarea</h3><p class="m s">${c.suma_tareas.cuadra ? `Las ${L.length} tareas suman exactamente el total que da Claude Code.` : e(c.avisos.join(' '))} Abre una para ver sus tokens.</p>
  <div style="margin-top:14px">${L.map(t => `<details class="d gasto"><summary><div><h4>${e(t.tarea)}</h4><p class="m s">${[t.fase ? `Fase ${t.fase}, ${nf[t.fase]}` : 'Todas las fases', t.modelos.join(', '), dura(t.ini, t.fin)].filter(Boolean).map(e).join(' · ')}</p></div><div class="barra" style="--n:${100 * (t.coste_usd || 0) / mx};color:var(--ac)"><i></i></div><span class="n">${tk(suma(t.tokens))}</span><b class="n">${usd(t.coste_usd)}</b></summary><div class="dn"><div class="tw"><table><tbody>${TIPO.filter(([k]) => t.tokens[k]).map(([k, n]) => `<tr><td>${n}</td><td class="n">${t.tokens[k].toLocaleString('es')}</td><td class="n">${una && t.modelos.length === 1 ? usd(t.tokens[k] * una[k] / 1e6) : ''}</td></tr>`).join('')}</tbody></table></div><p class="m s" style="margin-top:12px">${pl(t.llamadas, 'llamada', 'llamadas')} al modelo y ${pl(t.herramientas, 'uso', 'usos')} de herramientas${t.esfuerzo ? `, con esfuerzo ${e(t.esfuerzo)}` : ''}.</p></div></details>`).join('')}<div class="gtot"><h4>Total</h4><span class="n">${tk(suma(T.tokens))}</span><b class="n">${usd(T.coste_usd)}</b></div></div>
  <h3 class="tit">Cómo se calcula</h3><p class="m s">Tokens de cada tipo por su tarifa oficial${c.tarifas.consultadas ? `, consultada el ${e(fecha(c.tarifas.consultadas))}` : ''}.</p><div class="tw" style="margin-top:12px"><table><thead><tr><th>Tipo</th><th>Tokens</th>${tar.map(([m]) => `<th>$ por millón${tar.length > 1 ? `<br>${e(m)}` : ''}</th>`).join('')}${una ? '<th>Coste</th>' : ''}</tr></thead><tbody>${TIPO.map(([k, n, q]) => `<tr><td>${n}<p class="m s">${q}</p></td><td class="n">${T.tokens[k].toLocaleString('es')}</td>${tar.map(([, p]) => `<td class="n">${p[k].toLocaleString('es')}</td>`).join('')}${una ? `<td class="n">${usd(T.tokens[k] * una[k] / 1e6)}</td>` : ''}</tr>`).join('')}</tbody></table></div>
  ${Object.keys(c.modelos).length > 1 ? `<h3 class="tit">Por modelo</h3><div class="tw"><table><tbody>${Object.entries(c.modelos).map(([m, x]) => `<tr><td>${e(m)}</td><td class="n">${usd(x.coste_usd)}</td></tr>`).join('')}</tbody></table></div>` : ''}
  <h3 class="tit">Configuración elegida</h3><div class="tw"><table class="conf"><tbody>${fila('Web', e(g.url))}${fila('Nivel', e(NIVEL[g.nivel] || g.nivel))}${fila('Tipo de web', e(g.preset || 'Sin indicar'))}${fila('Dónde se usa', e((g.dispositivos || []).map(x => ({ ordenador: 'Ordenador', movil: 'Móvil' }[x])).join(' y ')))}${fila('Lo esencial, en vídeo', e((g.esenciales || []).join('; ')))}${fila('Lo que más importaba', e(g.foco))}${fila('Qué podía hacer', { mirar: 'Solo mirar', probar: 'Probar de verdad, con datos de prueba' }[g.permitido])}${fila('Qué no debía tocar', e(g.evitar))}${fila('Límite de gasto', g.limite_usd == null ? null : `${usd(g.limite_usd)}${T.coste_usd != null ? ` <span class="m">(usó el ${Math.round(100 * T.coste_usd / g.limite_usd)} %)</span>` : ''}`)}${fila('Modelo', e(g.modelo))}${fila('Esfuerzo de razonamiento', e(g.esfuerzo))}${fila('Contraseña', g.con_contrasena ? 'Sí, sin guardarla' : 'No hacía falta')}${fila('Duración', e(dura(g.inicio, g.fin)))}${fila('Arranques', g.arranques > 1 ? g.arranques : null)}${fila('Versión de Claude Code', e(g.claude_code))}${fila('Herramientas permitidas', `<span class="ruta">${g.herramientas.map(e).join(', ')}</span>`)}${fila('Órdenes denegadas', g.ordenes_denegadas ? `${g.ordenes_denegadas}, por no estar en esa lista` : 'Ninguna')}${fila('Servidores externos (MCP)', g.mcp.length ? e(g.mcp.join(', ')) : 'Ninguno')}</tbody></table></div>`
}
const VISTA = {
  'consumo.json': () => CON ? consumo() : hueco('No hay datos de consumo.'),
  'mapa.json': () => MAPA?.estados?.length ? grafo() : hueco('El mapa está vacío.'),
  'journeys.json': () => JO.map(j => `<div class="d" style="padding:20px 0"><h3>${e(j.titulo)}${j.hero ? ' <span class="chip" style="color:var(--ac);margin-left:8px">Esencial</span>' : ''}</h3><p class="m w" style="margin:4px 0 12px">${e(j.criterio_aceptacion)}</p><ol style="margin:0;padding-left:22px">${j.pasos_bdd.map(p => `<li>${e(p)}</li>`).join('')}</ol></div>`).join(''),
  'resultados.json': () => `<div class="tw"><table><thead><tr><th>Prueba</th><th>Resultado</th><th>Dónde</th><th>Pasos</th><th>Credibilidad</th></tr></thead><tbody>${RES.map(r => `<tr><td><a href="#flujos/${encodeURIComponent(r.test)}">${e(r.titulo || r.test)}</a></td><td>${chip(VER[r.veredicto])}</td><td>${e(SECC[r.seccion]?.nombre || r.seccion || '–')}</td><td class="n">${pasos(r).length}</td><td class="n">${cred(r) ?? '–'}</td></tr>`).join('')}</tbody></table></div>`,
  'auditoria.json': () => ordenados(HALL).map(h => filaHallazgo(h)).join('') || hueco('Sin hallazgos.'),
  'evaluacion.json': () => `<div class="reja r4 fijo">${Object.entries(AREAS).map(([k, [t]]) => `<div>${anillo(EV?.scores[k], t)}<h4 style="text-align:center;margin-top:8px">${t}</h4></div>`).join('')}</div><p class="w" style="margin-top:24px">${e(EV?.opinion)}</p>`,
  'conocimiento/calibracion.json': () => CAL ? escala(CAL) : generico(null), 'conocimiento/juicios.json': () => calor(),
  'relato.json': () => `<h3>${e(R.veredicto.frase)}</h3>${(R.ideas_clave || []).map(i => `<p style="margin-top:12px"><b>${e(i.titulo)}.</b> ${e(i.texto)}</p>`).join('')}`,
  'estado.json': () => gantt(D.fases), 'journal.jsonl': a => diario(a.texto), '_motor/salida.jsonl': a => charla(a.texto)
}
let abierto = null, original = false
const defecto = () => F['mapa.json'] ? 'mapa.json' : D.archivos.find(a => a.texto)?.ruta
function visor() {
  const c = $('#visor'), a = F[abierto]; if (!c) return
  $$('.arbol button').forEach(b => b.setAttribute('aria-current', b.dataset.abre === abierto))
  if (abierto === 'capturas/*') { c.innerHTML = `<div class="cab"><div><h3 style="font-size:23px">Capturas</h3></div></div><div class="caps">${D.archivos.filter(x => x.tipo === 'imagen').map(x => `<div>${captura(x.ruta, x.ruta)}<p class="ruta" style="margin-top:6px">${e(x.ruta.split('/').pop())}</p></div>`).join('')}</div>`; return }
  if (!a) { c.innerHTML = hueco('Elige un archivo.'); return }
  const propia = VISTA[a.ruta] || /\.(md|py|js|ts)$/.test(a.ruta) || /\.json$/.test(a.ruta); let h
  if (a.aviso) h = hueco(e(a.aviso))
  else if (a.tipo === 'imagen') h = captura(a.ruta, a.ruta)
  else if (a.tipo === 'video') h = `<video controls preload="metadata" src="${ruta(a.ruta)}"></video>`
  else if (a.texto == null) h = hueco('Este tipo de archivo no se puede enseñar aquí.')
  else if (original || !propia) { let t = a.texto; if (/\.json$/.test(a.ruta)) try { t = JSON.stringify(JSON.parse(t), null, 2) } catch { } h = `<pre class="aj">${e(t)}</pre>` }
  else try { h = VISTA[a.ruta] ? VISTA[a.ruta](a) : /\.md$/.test(a.ruta) ? `<div class="texto">${marcado(a.texto)}</div>` : /\.json$/.test(a.ruta) ? generico(JSON.parse(a.texto)) : codigo(a.texto) } catch { h = `<p class="m">No se ha podido dibujar. Este es el original:</p><pre class="aj">${e(a.texto)}</pre>` }
  c.innerHTML = `<div class="cab"><div><h3 style="font-size:23px">${e(nombre(a.ruta))}</h3><p class="ruta">${e(a.ruta)} · ${a.tam < 1024 ? a.tam + ' B' : a.tam < 1048576 ? Math.round(a.tam / 1024) + ' KB' : (a.tam / 1048576).toFixed(1).replace('.', ',') + ' MB'}</p></div><div style="display:flex;gap:8px">${propia && a.texto != null ? `<button class="mini" data-original>${original ? 'Ver dibujado' : 'Ver original'}</button>` : ''}${a.texto != null ? '<button class="mini" data-copia>Copiar</button>' : ''}</div></div>${h}`
  anima(c)
}
V.tripas = () => {
  const imgs = D.archivos.filter(a => a.tipo === 'imagen'); abierto ||= defecto()
  return `<h2>Las tripas</h2><p class="m w" style="margin:10px 0 26px">Todo lo que dejó la auditoría, archivo a archivo. Cada uno se dibuja a su manera y siempre puedes ver el original.</p><div class="ex"><nav class="v arbol" aria-label="Archivos">${GRUPOS.map(([g, t]) => { if (g === 'gasto' && !CON) return `<h4>${t}</h4><p class="m s" style="padding:4px 10px">Sin medir: no lo lanzó el panel.</p>`; const l = D.archivos.filter(a => a.grupo === g && a.tipo !== 'imagen').sort((a, b) => !!NOMBRE[b.ruta] - !!NOMBRE[a.ruta] || a.ruta.localeCompare(b.ruta)); const c = g === 'encontrado' && imgs.length ? `<button data-abre="capturas/*">Capturas (${imgs.length})</button>` : ''; return l.length || c ? `<h4>${t}</h4>${l.map(a => `<button data-abre="${e(a.ruta)}" title="${e(a.ruta)}">${e(nombre(a.ruta))}</button>`).join('')}${c}` : '' }).join('')}</nav><div class="v visor" id="visor"></div></div>`
}

/* ── Armazón y navegación ───────────────────────────────────────────── */
const TABS = [['resumen', 'Resumen'], ['flujos', 'Flujos', RES.length], ['hallazgos', 'Hallazgos', vivos.length], ['jueces', 'Jueces'], ['fases', 'Fases'], ['tripas', 'Tripas']], servido = location.protocol.startsWith('http')
document.getElementById('app').innerHTML = `<div class="caja"><header><div class="sup">${servido ? '<a class="b" href="/">Biblioteca</a>' : ''}<span class="m s">${e(fecha(D.run))}${D.profundidad ? ` · Nivel ${NIVEL[D.profundidad].toLowerCase()}` : ''}</span>${PALETAS}</div><div class="hero">${LOGO}<p class="web entra" style="--d:5">${e(R.titulo)}</p><p class="m entra" style="--d:6;margin-top:6px;overflow-wrap:anywhere">${e(D.objetivo)}${R.provisional ? ' <span class="chip md" style="margin-left:12px">Provisional: la auditoría no ha terminado</span>' : ''}</p></div></header><nav class="v tabs" role="tablist" aria-label="Secciones">${TABS.map(([k, t, n]) => `<button role="tab" id="tab-${k}" aria-controls="vista" data-tab="${k}">${t}${n ? `<sup>${n}</sup>` : ''}</button>`).join('')}</nav><main id="vista" class="vista" role="tabpanel"></main></div><dialog id="foto" aria-label="Captura ampliada"></dialog>`
aspecto()
let actual = null
const llena = d => { const c = $(':scope > .dn', d), r = RES.find(x => x.test === d.dataset.test); if (r && !c.innerHTML) c.innerHTML = fichaPrueba(r) }
function pinta(t) { const m = $('#vista'); actual = t; document.body.classList.toggle('portada', t === 'resumen'); m.innerHTML = V[t](); m.style.animation = 'none'; m.offsetWidth; m.style.animation = ''; m.setAttribute('aria-labelledby', 'tab-' + t); $$('.tabs button').forEach(b => { b.setAttribute('aria-selected', b.dataset.tab === t); b.tabIndex = b.dataset.tab === t ? 0 : -1 }); anima(m); if (t === 'tripas') visor() }
function ve() {
  let [t, x] = location.hash.slice(1).split(/\/(.*)/s); x = x ? decodeURIComponent(x) : ''; if (!V[t]) t = 'resumen'
  if (t === 'tripas' && x && x !== abierto) { abierto = x; original = false; if (actual === t) return visor() }
  if (t === 'flujos' && x) filtro = 'todas'
  const antes = actual; if (t !== actual || x) pinta(t)
  if (antes === null && !x) return
  const o = t === 'flujos' && x ? $$('[data-test]').find(d => d.dataset.test === x) : t === 'jueces' && x ? document.getElementById('area-' + x) : t === 'hallazgos' && x ? $$('[data-hall]').find(d => d.dataset.hall === x) : null
  if (o) { if (o.tagName === 'DETAILS') { o.open = true; o.dataset.test && llena(o) } o.scrollIntoView({ block: 'start' }) }
  else { const y = $('.tabs').parentElement.querySelector('header').offsetHeight; scrollY > y && scrollTo(0, y) }
}
addEventListener('hashchange', ve)
document.addEventListener('toggle', v => { const d = v.target; if (d.open && d.dataset?.test) llena(d); if (d.open) anima(d) }, true)
document.addEventListener('click', async v => {
  const g = v.target.closest('[data-nodo]'); if (g) return nodo(g.dataset.nodo)
  const b = v.target.closest('button'), dl = $('#foto'); if (v.target === dl) return dl.close(); if (!b) return
  if (b.dataset.tab) location.hash = b.dataset.tab
  else if (b.dataset.filtro) filtro = b.dataset.filtro, pinta('flujos')
  else if (b.dataset.hero) { elegido = b.dataset.hero; $('#cine').outerHTML = cine(); $(`[data-hero="${CSS.escape(elegido)}"]`)?.focus({ preventScroll: true }) }
  else if (b.dataset.cap) { const x = $('video', b.closest('.cine')); salta(x, +b.dataset.cap + .1); if (innerWidth < 941) x.scrollIntoView({ block: 'center' }) }
  else if (b.dataset.foto) { dl.innerHTML = `<img src="${ruta(b.dataset.foto)}" alt="${e(b.dataset.pie || 'Captura ampliada')}"><div class="pie"><span>${e(b.dataset.pie)}</span><button class="b" data-cierra>Cerrar</button></div>`; dl.showModal() }
  else if ('cierra' in b.dataset) dl.close()
  else if (b.dataset.seg) { const x = $('video', b.closest('.flujo')); salta(x, +b.dataset.seg); x.scrollIntoView({ block: 'nearest' }) }
  else if (b.dataset.abre) location.hash = 'tripas/' + encodeURIComponent(b.dataset.abre), innerWidth < 941 && setTimeout(() => $('#visor')?.scrollIntoView(), 60)
  else if ('original' in b.dataset) original = !original, visor()
  else if ('copia' in b.dataset) try { await navigator.clipboard.writeText(F[abierto].texto); avisa('Copiado') } catch { avisa('El navegador no ha dejado copiar') }
})
document.addEventListener('keydown', v => {
  const g = v.target.closest?.('[data-nodo]'); if (g && (v.key === 'Enter' || v.key === ' ')) { v.preventDefault(); nodo(g.dataset.nodo) }
  if (v.target.dataset?.tab && /^Arrow(Left|Right)$/.test(v.key)) { const l = $$('.tabs button'), n = l[(l.indexOf(v.target) + (v.key === 'ArrowRight' ? 1 : -1) + l.length) % l.length]; n.click(); n.focus() }
})
ve()
