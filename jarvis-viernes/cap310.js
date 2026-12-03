'use strict';
// 3.1.0 VIERNES: Capacitación — importar los ejercicios JSONL con vista previa y aprobación, y medir con el examen reservado.
(() => {
const $ = x => document.getElementById(x);
if (!$('cap310')) return;
const el = (tag, text, cls) => { const n = document.createElement(tag); if (text !== undefined) n.textContent = text; if (cls) n.className = cls; return n; };
async function api(path, opts) { const r = await fetch(path, { cache: 'no-store', ...opts }); let x; try { x = await r.json(); } catch { throw new Error('Respuesta inválida.'); } if (!r.ok) throw new Error(x.error || 'Error HTTP ' + r.status); return x; }
const post = data => api('/api/cap310', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });
function say(id, text, kind) { const n = $(id); n.textContent = text; n.className = 'notice ' + (kind || ''); }
const NOMBRES = { matematicas: 'Matemáticas', programacion: 'Programación', data_entry: 'Data Entry', data_analyst: 'Data Analyst', ingles: 'Inglés', logistica: 'Logística', conocimientos_generales: 'Conocimientos generales', razonamiento_asistencia: 'Razonamiento y asistencia' };
const nom = m => NOMBRES[m] || m;
const when = t => new Date(t * 1000).toLocaleString('es-AR', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });

// Manda un archivo JSONL en trozos de hasta ~300 KB (renglones enteros), para no pasar el límite del servidor.
async function sendFile(file, action) {
  const text = await file.text(); const lines = text.split(/\r?\n/); let chunk = [], size = 0, ok = 0, bad = 0, extra = {};
  const flush = async () => { if (!chunk.length) return; const r = await post({ action, name: file.name, text: chunk.join('\n') }); ok += r.aceptados; bad += r.rechazados; extra = r; chunk = []; size = 0; };
  for (const l of lines) { const b = new Blob([l]).size + 1; if (size + b > 300000) await flush(); chunk.push(l); size += b; }
  await flush(); return { ok, bad, extra };
}

function table(rows, head) {
  const t = el('table', undefined, 'cap-table'); const h = el('tr'); head.forEach(x => h.append(el('th', x))); t.append(h);
  rows.forEach(r => { const tr = el('tr'); r.forEach(x => tr.append(el('td', String(x)))); t.append(tr); }); return t;
}

function render(s) {
  if (!s.enabled) { $('cap-summary').textContent = 'no disponible en esta sesión'; return; }
  $('cap-summary').textContent = `${s.ejercicios} ejercicios en memoria`;
  $('cap-stats').textContent = s.ejercicios ? 'En memoria: ' + Object.entries(s.por_materia).map(([m, n]) => `${nom(m)} ${n}`).join(' · ') : 'Todavía no hay ejercicios importados.';
  const p = $('cap-preview'); p.replaceChildren();
  const t = s.tanda;
  if (t) {
    p.append(el('p', `Vista previa: ${t.total} ejercicios (${t.verificados} verificados por máquina, ${t.total - t.verificados} pendientes de revisión) · archivos: ${t.archivos.join(', ')}`));
    p.append(table(Object.entries(t.materias).map(([m, b]) => [nom(m), b.total, b.verificados, b.pendientes, b.nuevos]), ['Materia', 'Total', 'Verificados', 'Pendientes', 'Nuevos']));
    if (t.cantidad_errores) { p.append(el('p', `${t.cantidad_errores} renglones rechazados:`, 'warn')); const u = el('ul'); t.errores.forEach(e => u.append(el('li', e))); p.append(u); }
    const m = el('details'); m.append(el('summary', 'Muestra de ejercicios')); t.muestra.forEach(x => m.append(el('p', `${x.id} · ${x.pregunta.slice(0, 160)} → ${x.respuesta.slice(0, 80)}`))); p.append(m);
  }
  $('cap-approve-box').hidden = !t || t.aprobada;
  const a = s.avance; $('cap-progress').hidden = !a;
  if (a) { $('cap-progress').max = a[1] || 1; $('cap-progress').value = a[0]; say('cap-notice', s.importando ? `Importando… ${a[0]} de ${a[1]}` : `Importación cortada en ${a[0]} de ${a[1]}. Tocá «Retomar».`, s.importando ? '' : 'warn'); }
  $('cap-resume').hidden = !(s.tanda_aprobada && !s.importando);
  if (s.ultima_importacion && !a && !t) say('cap-notice', `Importación terminada: ${s.ultima_importacion.importados} ejercicios` + (s.ultima_importacion.omitidos_pendientes ? `; ${s.ultima_importacion.omitidos_pendientes} pendientes de revisión no se importaron.` : '.'), 'ok');
  $('cap-exam-loaded').textContent = s.examen_en_curso ? `Examen «${s.examen_en_curso.etiqueta}» en curso: ${s.examen_en_curso.hechas} de ${s.examen_en_curso.total}` : (s.examen_cargado ? `${s.examen_cargado} preguntas de examen cargadas (solo en memoria temporal, no se guardan).` : 'Examen: sin cargar.');
  if (!s.examen_en_curso && /^Examen en curso/.test($('cap-exam-notice').textContent)) say('cap-exam-notice', 'Examen terminado. Resultado abajo.', 'ok');
  const r = $('cap-results'); r.replaceChildren();
  (s.examenes || []).slice().reverse().forEach(x => {
    const d = el('details'); d.append(el('summary', `${when(x.time)} · ${x.etiqueta.toUpperCase()} · ${x.aciertos}/${x.total} aciertos · ${x.errores} errores · ${x.abstenciones} abstenciones · ${x.ejercicios_en_memoria} ejercicios en memoria`));
    d.append(table(Object.entries(x.por_materia).map(([m, c]) => [nom(m), c.acierto || 0, c.error || 0, c.abstencion || 0]), ['Materia', 'Aciertos', 'Errores', 'Abstenciones']));
    d.append(table(Object.entries(x.por_tipo).map(([m, c]) => [m, c.acierto || 0, c.error || 0, c.abstencion || 0]), ['Tipo de pregunta', 'Aciertos', 'Errores', 'Abstenciones']));
    if (x.preguntas_del_examen_en_memoria) d.append(el('p', `Atención: ${x.preguntas_del_examen_en_memoria} preguntas del examen estaban en la memoria.`, 'warn'));
    r.append(d);
  });
  if (s.error_operacion) { say('cap-notice', s.error_operacion, 'warn'); say('cap-exam-notice', s.error_operacion, 'warn'); }
  return s.importando || s.examen_en_curso;
}

let timer = null;
async function refresh() {
  try { const busy = render(await api('/api/cap310')); clearTimeout(timer); if (busy) timer = setTimeout(refresh, 1500); }
  catch (e) { say('cap-notice', e.message, 'warn'); }
}
for (const [inp, out, want] of [['cap-files', 'cap-notice', /^CAPACITACION/i], ['cap-exam-files', 'cap-exam-notice', /^EXAMEN/i]]) {
  $(inp).addEventListener('change', () => { const f = [...$(inp).files], other = f.filter(x => !want.test(x.name)).length;
    say(out, `Elegiste ${f.length} archivo(s).` + (other ? ` Atención: ${other} no parece(n) del tipo correcto; revisá antes de seguir.` : ' Ahora tocá el botón de al lado.'), other ? 'warn' : 'ok'); });
}
$('cap310').addEventListener('toggle', () => { if ($('cap310').open) refresh(); });
$('cap-load').onclick = async () => {
  const files = [...$('cap-files').files]; if (!files.length) return say('cap-notice', 'Elegí los archivos CAPACITACION-*.jsonl.', 'warn');
  const wrong = files.filter(f => /^EXAMEN/i.test(f.name)); /* 3.1.2: Gonza los cruzó una vez */
  if (wrong.length) return say('cap-notice', `Elegiste ${wrong.length} archivo(s) de EXAMEN (${wrong[0].name}). Esos van en el punto 2 «Examen reservado», nunca en Importar. No se envió nada: volvé a elegir solo los CAPACITACION-*.jsonl.`, 'warn');
  say('cap-notice', 'Leyendo archivos…'); let ok = 0, bad = 0;
  try { for (const f of files) { const r = await sendFile(f, 'stage'); ok += r.ok; bad += r.bad; } say('cap-notice', `Vista previa lista: ${ok} aceptados, ${bad} rechazados. Revisala y aprobá.`, bad ? 'warn' : 'ok'); }
  catch (e) { say('cap-notice', e.message, 'warn'); }
  refresh();
};
$('cap-approve').onclick = async () => {
  try { await post({ action: 'approve', confirm: $('cap-confirm').value.trim(), include_pending: $('cap-pending').checked }); $('cap-confirm').value = ''; say('cap-notice', 'Importando…'); refresh(); }
  catch (e) { say('cap-notice', e.message, 'warn'); }
};
$('cap-cancel').onclick = async () => { try { await post({ action: 'cancel' }); say('cap-notice', 'Vista previa descartada. No se importó nada.', 'ok'); refresh(); } catch (e) { say('cap-notice', e.message, 'warn'); } };
$('cap-resume').onclick = async () => { try { await post({ action: 'resume' }); refresh(); } catch (e) { say('cap-notice', e.message, 'warn'); } };
$('cap-exam-load').onclick = async () => {
  const files = [...$('cap-exam-files').files]; if (!files.length) return say('cap-exam-notice', 'Elegí los archivos EXAMEN-RESERVADO-*.jsonl.', 'warn');
  const wrong = files.filter(f => /^CAPACITACION/i.test(f.name));
  if (wrong.length) return say('cap-exam-notice', `Elegiste ${wrong.length} archivo(s) de CAPACITACION (${wrong[0].name}). Esos van en el punto 1 «Importar ejercicios». No se envió nada: volvé a elegir solo los EXAMEN-RESERVADO-*.jsonl.`, 'warn');
  let ok = 0, bad = 0;
  try { for (const f of files) { const r = await sendFile(f, 'exam_add'); ok += r.ok; bad += r.bad; } say('cap-exam-notice', `Examen cargado: ${ok} preguntas, ${bad} rechazadas.`, bad ? 'warn' : 'ok'); }
  catch (e) { say('cap-exam-notice', e.message, 'warn'); }
  refresh();
};
$('cap-exam-run').onclick = async () => { try { await post({ action: 'exam_run', label: $('cap-exam-label').value }); say('cap-exam-notice', 'Examen en curso… (no se muestran las respuestas)'); refresh(); } catch (e) { say('cap-exam-notice', e.message, 'warn'); } };
$('cap-exam-clear').onclick = async () => { try { await post({ action: 'exam_clear' }); refresh(); } catch (e) { say('cap-exam-notice', e.message, 'warn'); } };
$('cap-remove').onclick = async () => { try { await post({ action: 'remove', confirm: $('cap-remove-confirm').value.trim() }); $('cap-remove-confirm').value = ''; say('cap-notice', 'Capacitación borrada de la memoria.', 'ok'); refresh(); } catch (e) { say('cap-notice', e.message, 'warn'); } };
})();
