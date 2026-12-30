/* Lo que comparten la biblioteca y el informe. Regla: todo texto pasa por e() antes de pintarse. */
'use strict'
const D = JSON.parse(document.getElementById('datos').textContent), $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)]
const e = t => String(t ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]))
const pl = (n, uno, varios) => `${n} ${n === 1 ? uno : varios}`
const guarda = (k, v) => { try { v === undefined ? 0 : localStorage.setItem(k, v); return localStorage.getItem(k) } catch { return null } }
const color = n => n == null ? 'na' : n >= 75 ? 'ok' : n >= 50 ? 'md' : 'no'
const nota = n => n == null ? 'Sin nota' : n >= 90 ? 'Excelente' : n >= 75 ? 'Bien' : n >= 50 ? 'Mejorable' : 'Flojo'
const AREAS = { ux: ['Uso', '¿Es fácil de usar?'], confianza: ['Confianza', '¿Te puedes fiar de lo que dice?'], claridad: ['Claridad', '¿Se entiende sin ayuda?'], adecuacion_negocio: ['Negocio', '¿Sirve para lo que existe?'] }
const VER = { pasa: ['ok', 'Pasa'], falla: ['no', 'Falla'], no_evaluado: ['na', 'Sin evaluar'], aviso: ['md', 'Con reservas'], pend: ['na', 'Pendiente'] }
const SEV = { critica: ['no', 'Crítica'], alta: ['no', 'Alta'], media: ['md', 'Media'], baja: ['na', 'Leve'] }
const NIVEL = { estandar: 'Estándar', profundo: 'Profundo', exhaustivo: 'Exhaustivo' }
const chip = ([c, t]) => `<span class="chip ${c}">${e(t)}</span>`
const anillo = (n, tit = '') => `<svg class="an cero ${color(n)}" viewBox="0 0 100 100" role="img" aria-label="${e(tit)} ${n == null ? 'sin nota' : Math.round(n) + ' sobre 100'}"><circle class="f" cx="50" cy="50" r="44"/>${n > 0 ? `<circle class="a" stroke="currentColor" cx="50" cy="50" r="44" pathLength="100" style="--n:${Number(n)}"/>` : ''}<text x="50" y="51.5" data-n="${n == null ? '' : Math.round(n)}">${n == null ? '–' : Math.round(n)}</text></svg>`
const fecha = r => { const m = /^(\d{4})-(\d\d)-(\d\d)(?:_(\d\d)(\d\d))?/.exec(r || ''); return m ? new Date(m[1], m[2] - 1, m[3], m[4] || 0, m[5] || 0).toLocaleString('es', { day: 'numeric', month: 'short', year: 'numeric', ...(m[4] ? { hour: '2-digit', minute: '2-digit' } : {}) }) : e(r) }
const quieto = matchMedia('(prefers-reduced-motion:reduce)').matches
const LOGO = `<h1 class="logo" aria-label="QAuto">${[...'QAuto'].map((l, i) => `<span aria-hidden="true" style="--i:${i}">${l}</span>`).join('')}</h1>`
const PALETAS = `<div class="ctl" role="group" aria-label="Aspecto">${[['a', 'Aurora'], ['b', 'Océano'], ['c', 'Ocaso']].map(([k, n]) => `<button class="pt" data-pal="${k}" aria-label="Paleta ${n}" title="${n}"><i></i></button>`).join('')}<button class="pt" data-tema aria-label="Cambiar entre claro y oscuro" title="Claro u oscuro">◐</button></div>`
function aspecto() { const R = document.documentElement; R.dataset.p = guarda('qauto-paleta') || 'a'; R.dataset.t = guarda('qauto-tema') || 'oscuro'; $$('[data-pal]').forEach(b => b.setAttribute('aria-pressed', b.dataset.pal === R.dataset.p)) }
function avisa(t) { $('.aviso')?.remove(); const d = document.createElement('div'); d.className = 'aviso'; d.setAttribute('role', 'status'); d.textContent = t; document.body.append(d); setTimeout(() => d.remove(), 4200) }
/* Los anillos se llenan al entrar en pantalla */
const ojo = new IntersectionObserver(L => L.forEach(x => {
  if (!x.isIntersecting) return
  ojo.unobserve(x.target); x.target.classList.remove('cero')
  const t = $('text', x.target), n = +t.dataset.n; if (!t.dataset.n || quieto) return
  const t0 = performance.now(), f = a => { const k = Math.min(1, (a - t0) / 1300); t.textContent = Math.round(n * (1 - (1 - k) ** 4)); k < 1 && requestAnimationFrame(f) }; requestAnimationFrame(f)
}), { threshold: .2 })
const anima = r => $$('.an.cero', r).forEach(x => ojo.observe(x))
document.addEventListener('pointermove', v => { const c = v.target.closest?.('.luz'); if (!c) return; const r = c.getBoundingClientRect(); c.style.setProperty('--mx', v.clientX - r.left + 'px'); c.style.setProperty('--my', v.clientY - r.top + 'px') }, { passive: true })
document.addEventListener('click', v => {
  const b = v.target.closest('button'); if (!b) return
  if (b.dataset.pal) guarda('qauto-paleta', b.dataset.pal), aspecto()
  else if ('tema' in b.dataset) guarda('qauto-tema', document.documentElement.dataset.t === 'claro' ? 'oscuro' : 'claro'), aspecto()
})
/* Qué cambió entre dos auditorías: lo usan el informe y la biblioteca */
function pintaComparacion(c) {
  const p = c.pruebas, h = c.hallazgos, L = (t, col, l, txt) => l.length ? `<details class="d"${['no', 'ok'].includes(col) ? ' open' : ''}><summary><span class="chip ${col}">${e(t)}</span><span class="m">${l.length}</span></summary><div class="dn"><ul>${l.map(x => `<li>${e(x.titulo)}</li>`).join('')}</ul>${txt ? `<p class="m s">${txt}</p>` : ''}</div></details>` : ''
  const notas = Object.entries(c.notas).map(([k, v]) => { const d = v.antes == null || v.ahora == null ? null : v.ahora - v.antes; return `<div><h4>${e(AREAS[k]?.[0] || k)}</h4><p style="font:600 30px Unbounded,sans-serif;letter-spacing:-.05em">${v.ahora ?? '–'}</p><p class="s ${d > 0 ? 'ok' : d < 0 ? 'no' : 'm'}">${d == null ? 'Sin nota anterior' : d ? `${d > 0 ? '+' : '−'}${Math.abs(d)} desde ${v.antes}` : 'Igual que antes'}</p></div>` }).join('')
  const res = L('Arregladas', 'ok', p.arregladas) + L('Han empeorado', 'no', p.rotas) + L('Siguen fallando', 'no', p.siguen_fallando) + L('Siguen bien', 'na', p.siguen_bien) + L('Pruebas nuevas', 'na', p.nuevas) + L('No se han repetido', 'na', p.no_repetidas, 'No sabemos si siguen igual.') + L('Sin resultado comparable', 'na', p.sin_veredicto)
  const hal = L('Arreglados', 'ok', h.arreglados, 'La prueba que lo demostraba se repitió y ahora pasa.') + L('Nuevos', 'no', h.nuevos) + L('Siguen ahí', 'md', h.siguen) + L('Sin volver a comprobar', 'na', h.sin_comprobar)
  return `<p class="m">De ${fecha(c.antes)} a ${fecha(c.despues)}.${c.niveles[0] !== c.niveles[1] ? ' Se hicieron con niveles distintos, así que hay cosas que solo miró una de las dos.' : ''}</p><div class="reja r4">${notas}</div><div class="reja r2"><div><h3>Pruebas</h3><div style="margin-top:12px">${res || '<p class="m">Nada que comparar.</p>'}</div></div><div><h3>Hallazgos</h3><div style="margin-top:12px">${hal || '<p class="m">Nada que comparar.</p>'}</div></div></div>`
}
