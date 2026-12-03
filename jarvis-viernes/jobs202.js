'use strict';
// 2.0.2 (VIERNES): Job Hunter — modo práctica. Nunca envía postulaciones reales.
(() => {
const $ = x => document.getElementById(x);
const el = (tag, text, cls) => { const n = document.createElement(tag); if (text !== undefined) n.textContent = text; if (cls) n.className = cls; return n; };
async function api(path, opts) { const r = await fetch(path, { cache: 'no-store', ...opts }); let x; try { x = await r.json(); } catch { throw new Error('Respuesta inválida.'); } if (!r.ok) throw new Error(x.error || 'Error HTTP ' + r.status); return x; }
const post = d => api('/api/jobs', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(d) });
const say = (id, t, k) => { const n = $(id); n.textContent = t; n.className = 'notice ' + (k || ''); };
let profile = null, current = null;

$('jobs-open').onclick = () => { $('jobs').open = true; $('jobs-section').scrollIntoView({ behavior: 'smooth', block: 'start' }); load(); };
$('jobs').addEventListener('toggle', () => { if ($('jobs').open) load(); });

function showProfile(p, confirmed) {
  const box = $('profile-view'); box.replaceChildren();
  if (!p) { box.append(el('p', 'Todavía no cargaste tu CV.', 'hint')); return; }
  box.append(el('h4', `${p.nombre} ${confirmed ? '✔ confirmado' : '· revisá y confirmá'}`));
  const c = p.contacto || {}; box.append(el('p', [c.ubicacion, c.telefono, c.email].filter(Boolean).join(' | ')));
  box.append(el('p', p.perfil || '(sin perfil)', 'hint'));
  for (const j of p.experiencia || []) { box.append(el('b', `${j.empresa} — ${j.rol} (${j.desde}–${j.hasta})`)); const ul = el('ul'); (j.logros || []).forEach(l => ul.append(el('li', l))); box.append(ul); }
  box.append(el('p', 'Formación: ' + (p.formacion || []).join(' · '))); box.append(el('p', 'Cursos: ' + (p.cursos || []).join(' · ')));
  box.append(el('p', 'Idiomas: ' + (p.idiomas || []).join(' · '))); box.append(el('p', 'Competencias: ' + (p.competencias || []).join(' · ')));
  if ((p.sin_clasificar || []).length) box.append(el('p', '⚠ Sin clasificar (revisalo): ' + p.sin_clasificar.join(' | '), 'warn'));
  $('profile-json').value = JSON.stringify(p, null, 2); $('profile-confirm').hidden = false;
}
async function load() {
  try {
    const x = await api('/api/jobs'); if (!x.enabled) { say('jobs-notice', 'Job Hunter no disponible en este modo.', 'err'); return; }
    profile = x.perfil; showProfile(profile, x.confirmado);
    $('jobs-step2').hidden = !x.confirmado;
    const box = $('apps'); box.replaceChildren();
    if (!x.postulaciones.length) box.append(el('p', 'Sin postulaciones todavía.', 'hint'));
    for (const a of x.postulaciones) {
      const r = el('div', undefined, 'row'); r.append(el('b', `${a.score}%`), el('span', ` ${a.empresa} · ${a.puesto} — ${a.estado}`));
      const o = el('button', 'Abrir'); o.type = 'button'; o.onclick = () => open(a.id); r.append(o); box.append(r);
    }
  } catch (e) { say('jobs-notice', e.message, 'err'); }
}
$('cv-import').onclick = async () => { try { const r = await post({ action: 'import_cv', text: $('cv-text').value }); showProfile(r.perfil, false); say('profile-notice', 'Leí tu CV. Revisá cada dato y, si está bien, tocá «Confirmar perfil».', 'ok'); } catch (e) { say('profile-notice', e.message, 'err'); } };
$('profile-file').onchange = async () => { const f = $('profile-file').files[0]; if (!f) return; try { const r = await post({ action: 'import_profile', profile: JSON.parse(await f.text()) }); showProfile(r.perfil, false); say('profile-notice', 'Perfil cargado. Revisalo y confirmá.', 'ok'); } catch (e) { say('profile-notice', 'Archivo inválido: ' + e.message, 'err'); } };
$('profile-confirm').onclick = async () => {
  let p; try { p = JSON.parse($('profile-json').value); } catch { say('profile-notice', 'El texto del perfil (avanzado) no es JSON válido.', 'err'); return; }
  if (!confirm('¿Confirmás que estos datos son correctos? Job Hunter nunca agrega experiencia que no esté acá.')) return;
  try { await post({ action: 'confirm_profile', profile: p }); say('profile-notice', '✔ Perfil maestro confirmado.', 'ok'); load(); } catch (e) { say('profile-notice', e.message, 'err'); }
};
$('job-new').onclick = async () => {
  try { const a = await post({ action: 'new', empresa: $('job-company').value, puesto: $('job-title').value, url: $('job-url').value, texto: $('job-text').value }); say('job-notice', 'Analizada. Revisala abajo antes de aprobar.', 'ok'); await load(); open(a.id); }
  catch (e) { say('job-notice', e.message, 'err'); }
};
async function open(id) {
  try { current = await api('/api/jobs/' + id); render(); $('app-detail').scrollIntoView({ behavior: 'smooth', block: 'start' }); } catch (e) { say('jobs-notice', e.message, 'err'); }
}
function render() {
  const a = current, box = $('app-detail'); box.replaceChildren(); box.hidden = false; const an = a.analisis;
  box.append(el('h3', `${a.empresa} · ${a.puesto}`)); if (a.url) { const l = el('a', a.url); l.href = a.url; l.target = '_blank'; l.rel = 'noopener noreferrer'; box.append(l); }
  box.append(el('p', `Compatibilidad ${an.score}% · ${an.motivo} · Idioma del aviso: ${an.idioma === 'en' ? 'inglés' : 'español'} · ATS visible: ${an.ats} · Salario: ${an.salario}`));
  box.append(el('p', '✔ Coincide: ' + (an.coincidencias.join(', ') || '—'))); box.append(el('p', '✖ Brechas (no se inventan): ' + (an.brechas.join(', ') || '—'), 'warn'));
  const v = a.verificacion; box.append(el('p', v.ok ? `✔ PDF verificado: texto seleccionable y en orden${v.faltan_datos.length ? ' · Faltan en tu perfil: ' + v.faltan_datos.join(', ') : ''}` : '⚠ Revisá el PDF: ' + (v.lineas_perdidas.join(' | ') || 'orden o texto') , v.ok ? 'hint' : 'warn'));
  box.append(el('h4', 'Cambios respecto de tu CV maestro')); const ul = el('ul'); a.diferencias.forEach(d => ul.append(el('li', d, d.startsWith('ALERTA') ? 'warn' : ''))); box.append(ul);
  box.append(el('h4', 'Perfil del CV adaptado (podés editarlo)')); const pv = el('textarea'); pv.id = 'app-perfil'; pv.value = a.cv.perfil; box.append(pv);
  box.append(el('h4', 'Campos del formulario')); const form = el('div', undefined, 'fields');
  for (const f of a.campos) { const lb = el('label'); lb.append(el('span', f.label + ' ')); const i = el('input'); i.value = f.value; i.dataset.key = f.key; lb.append(i, el('small', ' ' + f.origen, f.origen.startsWith('FALTA') ? 'warn' : 'hint')); form.append(lb); }
  box.append(form);
  box.append(el('h4', 'Revisiones')); for (const [who, r] of Object.entries(a.revision)) box.append(el('p', `${who === 'jarvis' ? 'J.A.R.V.I.S.' : 'VIERNES'}: ` + (typeof r === 'string' ? r : r.texto)));
  box.append(el('p', `Estado: ${a.estado}` + (a.aprobacion ? ' · aprobada el ' + new Date(a.aprobacion.time * 1000).toLocaleString('es-AR') : ''), 'state-line'));
  const bar = el('p', undefined, 'actions');
  const btn = (t, fn, cls) => { const b = el('button', t, cls); b.type = 'button'; b.onclick = fn; bar.append(b); return b; };
  btn('⬇ CV en PDF', () => { location.href = '/api/jobs/' + a.id + '/cv.pdf'; }); btn('⬇ CV en Word', () => { location.href = '/api/jobs/' + a.id + '/cv.docx'; });
  if (an.idioma === 'en' || a.cv.idioma === 'en') btn('Traducir CV al inglés', async () => { say('app-notice', 'Traduciendo con ChatGPT…', ''); try { await post({ action: 'translate_en', id: a.id }); await open(a.id); say('app-notice', 'CV en inglés listo. Revisalo antes de aprobar.', 'ok'); } catch (e) { say('app-notice', e.message, 'err'); } });
  btn('Pedir revisión a J.A.R.V.I.S.', async () => { say('app-notice', 'Consultando a ChatGPT…', ''); try { await post({ action: 'review_jarvis', id: a.id }); await open(a.id); say('app-notice', 'Revisión recibida.', 'ok'); } catch (e) { say('app-notice', e.message, 'err'); } });
  btn('Guardar cambios', async () => {
    const campos = {}; form.querySelectorAll('input').forEach(i => { campos[i.dataset.key] = i.value; });
    try { current = await post({ action: 'edit', id: a.id, campos, perfil_cv: $('app-perfil').value }); render(); say('app-notice', 'Guardado. Si estaba aprobada, tenés que volver a aprobarla.', 'ok'); } catch (e) { say('app-notice', e.message, 'err'); }
  });
  btn('✔ Aprobar esta versión', async () => {
    if (!confirm('¿Aprobás ESTA versión exacta (CV, campos y adjuntos) para esta empresa? Si cambiás algo después, hay que volver a aprobar.')) return;
    try { current = await post({ action: 'approve', id: a.id, huella: a.huella }); render(); say('app-notice', '✔ Aprobada. J.A.R.V.I.S. – V.I.E.R.N.E.S. aprendió tus respuestas para reutilizarlas.', 'ok'); load(); } catch (e) { say('app-notice', e.message, 'err'); }
  }, 'primary');
  btn('Rechazar', async () => { const m = prompt('¿Por qué la rechazás? (ayuda a J.A.R.V.I.S. – V.I.E.R.N.E.S. a aprender)') || ''; try { current = await post({ action: 'reject', id: a.id, motivo: m }); render(); load(); } catch (e) { say('app-notice', e.message, 'err'); } });
  btn('Enviar (simulación)', async () => { try { current = await post({ action: 'send', id: a.id }); render(); say('app-notice', 'Simulación registrada: NO se envió nada real (modo práctica).', 'ok'); load(); } catch (e) { say('app-notice', e.message, 'err'); } });
  box.append(bar, el('span', '', 'notice')); box.lastChild.id = 'app-notice';
}
})();
