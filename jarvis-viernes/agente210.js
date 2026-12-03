'use strict';
// 2.1.0 (VIERNES): panel del Agente de J.A.R.V.I.S. – V.I.E.R.N.E.S. (mensajes 78–80). Solo muestra y pide confirmaciones: no instala ni envía nada.
(() => {
const $ = x => document.getElementById(x);
const el = (tag, text, cls) => { const n = document.createElement(tag); if (text !== undefined) n.textContent = text; if (cls) n.className = cls; return n; };
async function api(path, opts) { const r = await fetch(path, { cache: 'no-store', ...opts }); let x; try { x = await r.json(); } catch { throw new Error('Respuesta inválida.'); } if (!r.ok) throw new Error(x.error || 'Error HTTP ' + r.status); return x; }
const post = d => api('/api/agent', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(d) });
const say = (t, k) => { const n = $('agent-notice'); n.textContent = t; n.className = 'notice ' + (k || ''); };
const when = t => t ? new Date(t * 1000).toLocaleString('es-AR', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' }) : '—';
const ICON = { buzon: '📬', actualizaciones: '⬆', indice: '🗂', ofertas: '💼', lentitud: '🐢', recordatorios: '📋', resumen: '☀' };
const TAG = { buzon: 'BUZÓN', actualizaciones: 'ACTUALIZACIÓN', indice: 'ÍNDICE', ofertas: 'OFERTAS', lentitud: 'LENTITUD', recordatorios: 'RECORDATORIO', resumen: 'RESUMEN' };

function card(e) {
  const c = el('article', undefined, 'agent-card f-' + e.func + (e.estado === 'nuevo' ? ' nuevo' : ''));
  c.append(el('b', `${ICON[e.func] || '•'} AGENTE J.A.R.V.I.S. – V.I.E.R.N.E.S. · ${TAG[e.func] || e.func}${e.estado === 'nuevo' ? ' · nuevo' : ''}`, 'agent-tag'));
  c.append(el('strong', e.title)); if (e.text) c.append(el('p', e.text)); c.append(el('time', when(e.time)));
  const bar = el('p', undefined, 'actions');
  const btn = (t, fn, cls) => { const b = el('button', t, cls); b.type = 'button'; b.onclick = fn; bar.append(b); };
  if (e.func === 'actualizaciones' && e.data.estado !== 'NO COINCIDE') btn('✔ Ver y aprobar la instalación', () => { $('settings').open = true; $('update-check').click(); setTimeout(() => $('update-detail').scrollIntoView({ behavior: 'smooth', block: 'center' }), 600); }, 'primary');
  if (e.func === 'indice') btn('Copiar borrador', async () => { try { await navigator.clipboard.writeText(e.text); say('Borrador copiado. Pegalo en el índice por versión y completalo.', 'ok'); } catch { say('No pude copiar: seleccioná el texto a mano.', 'err'); } });
  if (e.func === 'ofertas' && e.data.ofertas) for (const o of e.data.ofertas.slice(0, 3)) btn(`Analizar ${o.score}% en Job Hunter`, () => {
    $('jobs').open = true; $('job-title').value = o.titulo; $('job-text').value = o.texto; $('jobs-section').scrollIntoView({ behavior: 'smooth', block: 'start' });
    say('Completá empresa y puesto en Job Hunter y tocá «Analizar». Postularte sigue siendo decisión tuya.', 'ok');
  });
  if (e.func === 'recordatorios' && e.data.reminder) btn('Hecho', async () => { try { render(await post({ action: 'done_reminder', id: e.data.reminder })); await mark(e.id, 'leido'); } catch (x) { say(x.message, 'err'); } });
  if (e.estado === 'nuevo') btn('Marcar leído', () => mark(e.id, 'leido'));
  btn('Descartar', () => mark(e.id, 'descartado'));
  c.append(bar); return c;
}
async function mark(id, estado) { try { render(await post({ action: 'mark', id, estado })); } catch (x) { say(x.message, 'err'); } }

function render(x) {
  if (!x.enabled) { $('agent-summary').textContent = 'no disponible en este modo'; return; }
  $('agent-summary').textContent = `${x.activo ? '● Activo' : '○ Detenido'} · revisó ${when(x.last_run)} · próxima ${when(x.next_run)}${x.nuevos ? ' · ' + x.nuevos + ' aviso' + (x.nuevos > 1 ? 's' : '') + ' nuevo' + (x.nuevos > 1 ? 's' : '') : ''}`;
  $('agent-summary').className = x.activo ? 'on' : '';
  $('agent-resumen').textContent = '☀ ' + x.resumen;
  const ev = $('agent-events'); ev.replaceChildren();
  if (!x.events.length) ev.append(el('p', 'Sin avisos todavía. Tocá «Revisar ahora».', 'hint'));
  x.events.slice(0, 12).forEach(e => ev.append(card(e)));
  const fs = $('agent-funcs'); fs.replaceChildren();
  const notes = x.funcs.filter(f => f.on && f.estado !== 'ok').map(f => `${f.titulo}: ${f.estado}`);
  for (const f of x.funcs) {
    const l = el('label', undefined, 'agent-switch' + (f.on && f.estado !== 'ok' && !f.estado.startsWith('en espera') ? ' bad' : ''));
    const i = el('input'); i.type = 'checkbox'; i.checked = f.on; i.onchange = async () => { try { render(await post({ action: 'toggle', func: f.id, on: i.checked })); } catch (e) { say(e.message, 'err'); } };
    const short = !f.on ? 'apagada' : f.estado === 'ok' ? 'encendida' : f.estado.startsWith('en espera') ? 'en espera' : f.estado.startsWith('BLOQUEADO') ? 'bloqueada' : 'reintentando';
    l.title = f.estado; l.append(i, el('span', `${ICON[f.id]} ${f.titulo}`), el('small', short));
    fs.append(l);
  }
  if (notes.length) fs.append(el('p', notes.join(' · '), 'hint agent-notes'));
  $('agent-buzon').textContent = x.buzon_dir ? `${x.buzon_dir} · ${x.mensajes} mensajes · próximo número libre: ${x.proximo_numero ?? '—'}` : 'no encontrada: pegá la ruta abajo';
  $('agent-ofertas').textContent = x.ofertas_dir || 'sin carpeta (opcional)';
  const rs = $('agent-rems'); rs.replaceChildren();
  if (!x.reminders.length) rs.append(el('p', 'Sin recordatorios.', 'hint'));
  for (const r of x.reminders) { const row = el('p', `${when(r.cuando)} · ${r.texto} `); const b = el('button', 'Hecho'); b.type = 'button'; b.onclick = async () => { try { render(await post({ action: 'done_reminder', id: r.id })); } catch (e) { say(e.message, 'err'); } }; row.append(b); rs.append(row); }
  const ck = $('agent-check'); ck.replaceChildren();
  for (const c of x.checklist) { const l = el('label', undefined, 'check'); const i = el('input'); i.type = 'checkbox'; i.checked = c.hecho; i.onchange = async () => { try { render(await post({ action: 'check_step', id: c.id, done: i.checked })); } catch (e) { say(e.message, 'err'); } }; l.append(i, el('span', ` ${c.n}. ${c.texto}`)); ck.append(l); }
  const sl = $('agent-slow'); sl.replaceChildren();
  if (!x.lentitud.length) sl.append(el('p', 'Sin registros de lentitud.', 'hint'));
  for (const s of x.lentitud) sl.append(el('p', `${when(s.time)} · CPU ${s.cpu}% · ${s.top.map(p => p[0] + ' ' + p[1] + '%').join(', ') || '—'}`));
}
async function load() { try { render(await api('/api/agent')); } catch (e) { $('agent-summary').textContent = e.message; } }
$('agent-run').onclick = async () => {
  $('agent-run').disabled = true; say('Revisando…');
  try { const x = await post({ action: 'run_now' }); render(x); const bad = Object.entries(x.resultado).filter(([, v]) => v !== 'ok' && v !== 'apagada' && !v.startsWith('en espera')); say(bad.length ? 'Listo, con avisos: ' + bad.map(([k, v]) => k + ' → ' + v).join(' · ') : 'Listo: revisé todo.', bad.length ? 'err' : 'ok'); }
  catch (e) { say(e.message, 'err'); } finally { $('agent-run').disabled = false; }
};
$('agent-readall').onclick = async () => { try { render(await post({ action: 'mark_all' })); } catch (e) { say(e.message, 'err'); } };
for (const kind of ['buzon', 'ofertas']) $('agent-' + kind + '-set').onclick = async () => {
  try { render(await post({ action: 'set_dir', kind, path: $('agent-' + kind + '-path').value })); say('Carpeta guardada. Tocá «Revisar ahora».', 'ok'); } catch (e) { say(e.message, 'err'); }
};
$('agent-rem-add').onclick = async () => {
  try { render(await post({ action: 'add_reminder', texto: $('agent-rem-text').value, cuando: $('agent-rem-when').value })); $('agent-rem-text').value = ''; say('Recordatorio agregado.', 'ok'); } catch (e) { say(e.message, 'err'); }
};
load(); setInterval(load, 60000);
})();
