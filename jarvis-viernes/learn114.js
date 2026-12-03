'use strict';
// 1.14 VIERNES: aprendizaje visible, lotes de maestros, crecimiento de J.A.R.V.I.S. – V.I.E.R.N.E.S., actualizador y «Olvidar este equipo».
(() => {
const $ = x => document.getElementById(x);
const el = (tag, text, cls) => { const n = document.createElement(tag); if (text !== undefined) n.textContent = text; if (cls) n.className = cls; return n; };
async function api(path, opts) { const r = await fetch(path, { cache: 'no-store', ...opts }); let x; try { x = await r.json(); } catch { throw new Error('Respuesta inválida.'); } if (!r.ok) throw new Error(x.error || 'Error HTTP ' + r.status); return x; }
const post = (path, data) => api(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });
// Avisos al lado del botón que los provoca (antes quedaban en #notice, fuera de la vista).
function say(id, text, kind) { const n = $(id); n.textContent = text; n.className = 'notice ' + (kind || ''); if (kind === 'ok') setTimeout(() => { if (n.textContent === text) n.className = 'notice'; }, 8000); }
const pct = v => v == null ? '—' : Math.round(v * 100) + ' %';
const when = t => new Date(t * 1000).toLocaleString('es-AR', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });

function openLearn(focus) { const d = $('learn'); d.open = true; $('learn-section').scrollIntoView({ behavior: 'smooth', block: 'start' }); if (focus) setTimeout(() => $(focus).focus(), 300); refreshAll(); }
$('teach-open').onclick = () => openLearn('teach-label');
window.addEventListener('jv-core-turn', e => {
  const x = e.detail || {};
  if (x.core_action === 'abrir_ensenar') openLearn('teach-label');
  if (/aprendido|guardad|corrección/.test(x.origin || '')) refreshStats();
});
document.addEventListener('click', e => {
  const b = e.target.closest('.teach-this'); if (!b) return;
  $('teach-label').value = b.dataset.q.split(/\s+/).slice(0, 6).join(' ').replace(/[¿?¡!.,]/g, '');
  $('teach-examples').value = b.dataset.q; $('teach-answer').value = b.dataset.a.slice(0, 4000); $('teach-source').value = 'jarvis';
  openLearn('teach-examples'); say('teach-notice', 'Revisá y sumá más formas de preguntarlo antes de aprobar.', '');
});

// ---------- estado y crecimiento ----------
async function refreshStats() {
  try {
    const c = await api('/api/core');
    if (!c.enabled) { $('core-stats').textContent = 'J.A.R.V.I.S. – V.I.E.R.N.E.S. cifrado no disponible en esta sesión.'; return; }
    let saved = 0; try { saved = (await api('/api/memory/saved')).saved_answers || 0; } catch { }  // 2.1.0: el contador muestra las dos memorias (mensaje 75)
    $('core-summary').textContent = `${c.intents} intenciones · ${c.examples} ejemplos · ${c.facts} datos que guardaste · ${saved} respuestas guardadas de ChatGPT`;
    $('core-stats').textContent = `J.A.R.V.I.S. – V.I.E.R.N.E.S.: ${c.intents} intenciones · ${c.examples} ejemplos · ${c.negatives} correcciones · ${c.facts} datos recordados · ${c.unknown} preguntas pendientes de enseñar`;
    const ex = c.exams || [];
    $('exam-stats').textContent = ex.length ? 'Exámenes: ' + ex.slice(-5).map(x => `${when(x.time)} ${pct(x.accuracy)} (${x.correct}/${x.total}, ${x.false_positives} falsos positivos)`).join(' → ') : 'Exámenes: todavía ninguno. Importá el currículo de J.A.R.V.I.S. y tomá el examen.';
  } catch (e) { $('core-stats').textContent = e.message; }
}
async function refreshDiag() {
  try {
    const d = await api('/api/diagnostic'); const p = d.process || {};
    $('diag-stats').textContent = `Proveedor: ${d.model || '—'} · p50 ${d.p50_ms ?? '—'} ms · p95 ${d.p95_ms ?? '—'} ms (${d.samples} muestras) · respuestas locales ${d.local}/30 · servidor: RAM ${p.ram_mb ?? '—'} MB, CPU ${p.cpu_s ?? '—'} s`;
  } catch (e) { $('diag-stats').textContent = e.message; }
}
async function refreshCatalog() {
  try {
    const c = await api('/api/core/catalog');
    const u = $('unknown-list'); u.replaceChildren();
    if (!c.unknown.length) u.append(el('p', 'Nada pendiente: todo lo que preguntaste lo supo responder J.A.R.V.I.S. – V.I.E.R.N.E.S. o fue a ChatGPT con tu permiso.', 'hint'));
    for (const x of c.unknown.slice(0, 12)) {
      const row = el('div', undefined, 'row'); row.append(el('span', x.text));
      const t = el('button', 'Enseñar esta'); t.type = 'button'; t.onclick = () => { $('teach-examples').value = x.text; $('teach-label').focus(); say('teach-notice', 'Poné una intención, más formas de decirlo y la respuesta.', ''); };
      const d = el('button', 'Descartar'); d.type = 'button'; d.onclick = async () => { await post('/api/core', { action: 'dismiss_unknown', text: x.text }).catch(() => {}); refreshCatalog(); refreshStats(); };
      row.append(t, d); u.append(row);
    }
    const k = $('catalog'); k.replaceChildren();
    if (!c.intents.length && !c.facts.length) k.append(el('p', 'J.A.R.V.I.S. – V.I.E.R.N.E.S. está vacío. Enseñale algo o importá un lote.', 'hint'));
    for (const x of c.intents) {
      const row = el('div', undefined, 'row'); row.append(el('b', x.label), el('span', ` ${x.examples} ejemplos${x.negatives ? ' · ' + x.negatives + ' correcciones' : ''} · ${x.sources.join(', ')} — ${x.answer}`));
      const f = el('button', 'Olvidar'); f.type = 'button'; f.onclick = async () => { if (!confirm(`¿Olvidar la intención «${x.label}»? Se puede deshacer.`)) return; try { await post('/api/core', { action: 'forget_intent', label: x.key, confirm: 'OLVIDAR' }); say('teach-notice', `Olvidé «${x.label}».`, 'ok'); refreshAll(); } catch (e) { say('teach-notice', e.message, 'err'); } };
      row.append(f); k.append(row);
    }
    if (c.facts.length) { k.append(el('h4', 'Memoria de datos')); for (const f of c.facts) k.append(el('p', '• ' + f.text)); }
  } catch (e) { $('catalog').textContent = e.message; }
}
function refreshAll() { refreshStats(); refreshDiag(); refreshCatalog(); }
$('learn').addEventListener('toggle', () => { if ($('learn').open) refreshAll(); });
$('diag-refresh').onclick = refreshAll;

// ---------- enseñar ----------
$('teach').onclick = async () => {
  const examples = $('teach-examples').value.split(/\n/).map(s => s.trim()).filter(Boolean);
  const body = { action: 'teach', label: $('teach-label').value.trim(), answer: $('teach-answer').value.trim(), examples, source: $('teach-source').value, confirm: 'APRENDER' };
  if (!body.label || !body.answer || !examples.length) { say('teach-notice', 'Falta completar: intención, al menos un ejemplo y la respuesta.', 'err'); return; }
  if (examples.length < 3) say('teach-notice', 'Consejo: con 3 o más formas de decirlo, J.A.R.V.I.S. – V.I.E.R.N.E.S. reconoce mejor frases nuevas.', '');
  if (!confirm(`¿Aprobar «${body.label}» con ${examples.length} ejemplo(s)?`)) { say('teach-notice', 'No se guardó nada (cancelado).', 'err'); return; }
  try {
    const s = await post('/api/core', body);
    say('teach-notice', `✔ Lote aprendido. J.A.R.V.I.S. – V.I.E.R.N.E.S.: ${s.intents} intenciones · ${s.examples} ejemplos.`, 'ok');
    $('teach-label').value = ''; $('teach-examples').value = ''; $('teach-answer').value = ''; refreshAll();
  } catch (e) { say('teach-notice', '✖ No se guardó: ' + e.message, 'err'); }
};
$('undo-learn').onclick = async () => {
  if (!confirm('¿Deshacer el último aprendizaje (lote, importación, corrección o dato)?')) return;
  try { const s = await post('/api/core', { action: 'rollback', confirm: 'DESHACER' }); say('teach-notice', `Deshecho. J.A.R.V.I.S. – V.I.E.R.N.E.S.: ${s.intents} intenciones · ${s.examples} ejemplos.`, 'ok'); refreshAll(); }
  catch (e) { say('teach-notice', e.message, 'err'); }
};

// ---------- examen y autoexamen ----------
$('exam-run').onclick = async () => {
  say('exam-notice', 'Tomando examen…', '');
  try {
    const r = await post('/api/core', { action: 'exam', name: $('exam-choice').value });
    if (!r.total) { say('exam-notice', 'J.A.R.V.I.S. – V.I.E.R.N.E.S. todavía no tiene las intenciones de este examen. Importá primero el lote correspondiente.', 'err'); return; }
    say('exam-notice', `Examen «${r.name}» (lo escribió ${r.author.toUpperCase()}, frases reservadas para el examen): ${r.correct}/${r.total} = ${pct(r.accuracy)} · falsos positivos ${r.false_positives}/${r.negatives} · ${r.ms_per_question} ms por pregunta` + (r.missing_intents.length ? ` · sin enseñar: ${r.missing_intents.join(', ')}` : '') + (r.misses.length ? ` · no reconoció: ${r.misses.map(m => '«' + m.q + '»').join(', ')}` : ''), 'ok');
    refreshStats();
  } catch (e) { say('exam-notice', e.message, 'err'); }
};
$('self-check').onclick = async () => {
  say('exam-notice', 'Autoexamen: escondo cada ejemplo y veo si igual lo reconozco…', '');
  try {
    const r = await post('/api/core', { action: 'self_check' });
    if (!r.total) { say('exam-notice', 'Hace falta al menos una intención con 3 ejemplos.', 'err'); return; }
    say('exam-notice', `Autoexamen: ${r.correct}/${r.total} reconocidos (${pct(r.accuracy)}), ${r.abstain} sin respuesta (prudencia), ${r.wrong} confundidos` + (r.confusions.length ? ': ' + r.confusions.slice(0, 4).map(c => `«${c.text}» → ${c.got} (era ${c.expected})`).join('; ') + '. Sumá ejemplos para separar esas intenciones.' : '.'), r.wrong ? '' : 'ok');
  } catch (e) { say('exam-notice', e.message, 'err'); }
};

// ---------- importar lotes ----------
let previewData = null;
async function previewText(text, name) {
  say('import-notice', 'Revisando ' + name + '…', '');
  try {
    const r = await post('/api/core', { action: 'preview', text });
    previewData = r.batches; const box = $('import-preview'); box.replaceChildren();
    r.batches.forEach((b, i) => {
      const card = el('article', undefined, 'message batch');
      const head = el('label', undefined, 'check'); const all = el('input'); all.type = 'checkbox'; all.checked = true; all.dataset.batch = i; all.className = 'batch-all';
      head.append(all, el('b', ` ${b.label} · ${b.examples.length} ejemplos · origen ${b.source.toUpperCase()}${b.exists ? ' · ya existe' : ' · nueva'}`)); card.append(head);
      card.append(el('p', 'Respuesta: ' + b.answer));
      if (b.answer_changes) card.append(el('p', '⚠ Reemplaza la respuesta actual: ' + b.current_answer, 'warn'));
      const list = el('div', undefined, 'examples');
      b.rows.forEach((row, j) => { const l = el('label', undefined, 'check'); const c = el('input'); c.type = 'checkbox'; c.checked = row.status === 'nuevo' || row.status.startsWith('en otra intención'); if (row.status.startsWith('lo enseñaste vos')) c.disabled = true; c.dataset.batch = i; c.dataset.ex = j; c.className = 'ex'; l.append(c, el('span', ' ' + row.text + (row.status === 'nuevo' ? '' : ' (' + row.status + ')'))); list.append(l); });
      all.onchange = () => list.querySelectorAll('input').forEach(x => { x.checked = all.checked; });
      card.append(list); box.append(card);
    });
    $('import-approve').hidden = false; $('import-cancel').hidden = false;
    say('import-notice', `${r.batches.length} lote(s) listos para revisar. Destildá lo que no quieras.`, 'ok');
  } catch (e) { say('import-notice', '✖ ' + e.message, 'err'); }
}
$('import-file').onchange = async () => { const f = $('import-file').files[0]; if (!f) return; if (f.size > 300000) { say('import-notice', 'Archivo demasiado grande.', 'err'); return; } previewText(await f.text(), f.name); };
function resetImport() { previewData = null; $('import-preview').replaceChildren(); $('import-approve').hidden = true; $('import-cancel').hidden = true; $('import-file').value = ''; }
$('import-cancel').onclick = () => { resetImport(); say('import-notice', 'Descartado: no se aprendió nada.', ''); };
$('import-approve').onclick = async () => {
  if (!previewData) return;
  const batches = previewData.map((b, i) => ({ label: b.label, answer: b.answer, source: b.source, examples: b.examples.filter((_, j) => document.querySelector(`input.ex[data-batch="${i}"][data-ex="${j}"]`)?.checked) })).filter(b => b.examples.length);
  if (!batches.length) { say('import-notice', 'No hay ejemplos seleccionados.', 'err'); return; }
  const n = batches.reduce((a, b) => a + b.examples.length, 0);
  if (!confirm(`¿Aprender ${batches.length} intención(es) con ${n} ejemplos? Un solo «Deshacer» lo revierte.`)) return;
  try { const s = await post('/api/core', { action: 'import', batches, confirm: 'APRENDER' }); resetImport(); say('import-notice', `✔ Importado. J.A.R.V.I.S. – V.I.E.R.N.E.S.: ${s.intents} intenciones · ${s.examples} ejemplos. Ahora probá «Tomar examen».`, 'ok'); refreshAll(); }
  catch (e) { say('import-notice', '✖ ' + e.message, 'err'); }
};
async function bundled() {
  try {
    const r = await api('/api/core/lotes'); const box = $('bundled'); box.replaceChildren();
    if (!r.lotes.length) return; box.append(el('span', 'o lotes incluidos: '));
    for (const l of r.lotes) { if (l.error) continue; const b = el('button', `${l.file.replace(/^LOTE-|\.json$/g, '')} (${l.examples})`); b.type = 'button'; b.onclick = () => previewText(l.text, l.file); box.append(b); }
  } catch { /* opcional */ }
}

// ---------- recordar / olvidar este equipo ----------
async function device() { try { const d = await api('/api/device'); $('device-status').textContent = d.remembered ? 'Este equipo está recordado: el icono entra sin código.' : 'Este equipo no está recordado: el icono pide el código temporal.'; $('forget-device').disabled = !d.remembered; } catch { $('device-status').textContent = ''; } }
$('forget-device').onclick = async () => {
  if (!confirm('¿Olvidar este equipo? La próxima vez que abras J.A.R.V.I.S. – V.I.E.R.N.E.S. se pedirá el código temporal. Esta ventana puede pedirlo ahora mismo.')) return;
  try { const r = await post('/api/device/forget', { confirm: 'OLVIDAR' }); $('device-status').textContent = r.message; $('forget-device').disabled = true; } catch (e) { $('device-status').textContent = e.message; }
};

// ---------- actualizador ----------
let pending = null;
async function checkUpdate(silent) {
  if (!silent) $('update-status').textContent = 'Buscando en Descargas y en la carpeta de actualizaciones…';
  try {
    const x = await api('/api/update/check'); pending = x.available;
    if (x.last && !sessionStorageGet('jv-update-seen-' + x.last.time)) { const r = $('update-result'); r.textContent = (x.last.ok ? '✔ ' : '⚠ ') + x.last.message; r.className = 'banner ' + (x.last.ok ? 'ok' : 'err'); r.hidden = false; r.onclick = () => { r.hidden = true; sessionStorageSet('jv-update-seen-' + x.last.time); }; }
    $('update-revert').hidden = !(x.last && x.last.ok && x.last.version === x.version && x.last.backup);
    if (pending) {
      $('update-banner-text').textContent = `Hay una nueva versión (${pending.version})`; $('update-banner').hidden = false;
      $('update-status').textContent = `Instalada: ${x.version} · Disponible: ${pending.version} (${pending.name})`;
      $('update-info').textContent = `${pending.files} archivos · ${(pending.size / 1048576).toFixed(1)} MB · SHA-256 ${pending.sha256.slice(0, 12)}… · al aprobar, tu clic queda firmado en esta PC${pending.notes ? ' · Novedades: ' + pending.notes : ''}`;
      $('update-sha-label').hidden = true; $('update-detail').hidden = false;
    } else {
      $('update-banner').hidden = true; $('update-detail').hidden = true;
      if (!silent) $('update-status').textContent = `Instalada: ${x.version}. No hay versiones nuevas en: ${x.folders.join(' · ') || '—'}. Descargá el ZIP desde el link del BUZÓN y volvé a buscar.` + (x.rejected?.length ? ' Rechazados: ' + x.rejected.map(r => r.name + ' (' + r.reason + ')').join('; ') : '');
    }
  } catch (e) { if (!silent) $('update-status').textContent = e.message; }
}
function sessionStorageGet(k) { try { return sessionStorage.getItem(k); } catch { return null; } }
function sessionStorageSet(k) { try { sessionStorage.setItem(k, '1'); } catch { } }
$('update-check').onclick = () => checkUpdate(false);
$('update-open').onclick = () => { $('settings').open = true; $('update-detail').scrollIntoView({ behavior: 'smooth', block: 'center' }); $('update-apply').focus(); };
$('update-apply').onclick = async () => {
  if (!pending) return;
  const sha = pending.sha256;  // rc7 (opción C): Gonza aprueba con un clic; la aprobación se firma en esta PC
  if (!confirm(`¿Aprobás e instalás la versión ${pending.version}? Se hace un respaldo, se prueba la versión nueva y si falla se vuelve sola a la actual. Tus datos no se tocan.`)) return;
  try { const r = await post('/api/update/apply', { file: pending.file, sha256: sha, confirm: 'ACTUALIZAR', approve: true }); say('update-notice', r.message, 'ok'); $('update-banner-text').textContent = r.message; $('update-open').hidden = true; afterApply(); }
  catch (e) { say('update-notice', '✖ ' + e.message, 'err'); }
};
$('update-revert').onclick = async () => {
  if (!confirm('¿Volver a la versión anterior? Tus datos no se tocan.')) return;
  try { const r = await post('/api/update/revert', { confirm: 'VOLVER' }); $('update-status').textContent = r.message; } catch (e) { $('update-status').textContent = e.message; }
};

// ---------- rc5: botón Conectar / Desconectar ChatGPT ----------
async function toggleChatGPT() {
  try {
    const st = await api('/api/status'); if (st.demo || !st.provider_ready) { $('notice').textContent = 'ChatGPT no está autorizado: ejecutá CONECTAR_CHATGPT.bat.'; return; }
    const r = await post('/api/provider', { connected: !st.chatgpt_connected });
    $('status').textContent = r.connected ? 'CHATGPT AUTORIZADO · tocá para desconectar' : 'SOLO MEMORIA DE J.A.R.V.I.S. – V.I.E.R.N.E.S. · tocá para conectar ChatGPT';
    $('status').classList.toggle('local', !r.connected);
    $('notice').textContent = r.connected ? 'ChatGPT conectado: si la Memoria de J.A.R.V.I.S. – V.I.E.R.N.E.S. no sabe, consulta a ChatGPT y guarda la respuesta.' : 'ChatGPT desconectado: responde solo la Memoria de J.A.R.V.I.S. – V.I.E.R.N.E.S. (rápido, sin gastar cuota). Ideal para entrenarla.';
  } catch (e) { $('notice').textContent = e.message; }
}
$('status').addEventListener('click', toggleChatGPT);
$('status').addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggleChatGPT(); } });
// ---------- rc5: respuestas guardadas ----------
document.addEventListener('click', async e => {
  const f = e.target.closest('.forget-saved'), a = e.target.closest('.ask-again'); if (!f && !a) return;
  const key = (f || a).dataset.key;
  try { await post('/api/memory', { action: 'forget_saved', key }); } catch (err) { $('notice').textContent = err.message; return; }
  if (f) { f.replaceWith(el('small', '✖ Borrada de la Memoria de J.A.R.V.I.S. – V.I.E.R.N.E.S.', 'saved-note')); return; }
  $('question').value = a.dataset.q; $('notice').textContent = 'Borré la respuesta guardada; consultando de nuevo…'; $('form').requestSubmit();
});
// ---------- rc5: actualización automática desde la carpeta ACTUALIZACIONES de Drive ----------
let lastActivity = Date.now();
['keydown', 'pointerdown'].forEach(t => document.addEventListener(t, () => { lastActivity = Date.now(); }, { passive: true }));
try { $('update-auto').checked = localStorage.getItem('jv-update-auto') === '1'; } catch { }
$('update-auto').onchange = () => { try { localStorage.setItem('jv-update-auto', $('update-auto').checked ? '1' : '0'); } catch { } };
setInterval(async () => {
  await checkUpdate(true);
  if (pending && pending.signed && $('update-auto').checked && Date.now() - lastActivity > 120000) {
    try { const r = await post('/api/update/apply', { file: pending.file, sha256: pending.sha256, confirm: 'ACTUALIZAR', automatic: true }); $('update-banner-text').textContent = r.message; $('update-open').hidden = true; afterApply(); } catch (e) { $('update-banner-text').textContent = e.message; }
  }
}, 600000);
function afterApply() {
  // Jarvis se cierra solo, actualiza y abre una ventana nueva. Esta queda vieja: se cierra sola al terminar.
  setTimeout(() => { $('update-banner-text').textContent = 'Actualizando… se va a abrir una ventana nueva. Esta se cierra sola.'; }, 1500);
  setTimeout(() => { try { window.close(); } catch { } }, 60000);
}

refreshStats(); bundled(); device(); checkUpdate(true);
})();
