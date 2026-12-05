'use strict';
/* 3.1.2 VIERNES: Reiniciar / Apagar Jarvis, «Conectar V.I.E.R.N.E.S.» guiado y Modo orbe (prueba, apagado por defecto). */
(function () {
  const g = id => document.getElementById(id);
  const note = (id, text, cls) => { const n = g(id); if (n) { n.textContent = text; n.className = 'notice ' + (cls || ''); } };

  /* ---------- Reiniciar y Apagar ---------- */
  async function restart() {
    if (!confirm('¿Reiniciar Jarvis?\n\nSe cierra y se vuelve a abrir solo en menos de un minuto. No se pierde la memoria ni el historial. No hace falta reiniciar la PC.')) return;
    try { const r = await post('/api/restart', { confirm: 'REINICIAR' }); note('app312-notice', r.message, 'ok'); setTimeout(() => { try { window.close(); } catch {} }, 1500); }
    catch (e) { note('app312-notice', e.message, 'warn'); }
  }
  async function shutdown() {
    if (!confirm('¿Apagar Jarvis?\n\nSe cierra del todo. Para volver a usarlo, abrí el icono JARVIS-VIERNES del escritorio.')) return;
    try { await post('/api/shutdown', { confirm: 'APAGAR' }); note('app312-notice', 'Jarvis apagado. Podés cerrar esta ventana.', 'ok'); setTimeout(() => { try { window.close(); } catch {} }, 1500); }
    catch (e) { note('app312-notice', e.message, 'warn'); }
  }

  /* ---------- Conectar V.I.E.R.N.E.S. ---------- */
  let claudeTimer = null;
  async function claudeView(x) {
    if (!x) { try { x = await api('/api/claude312'); } catch { return; } }
    note('claude312-text', x.texto, x.paso === 'lista' ? 'ok' : x.paso === 'probando' ? '' : 'warn');
    g('claude312-connect').hidden = x.paso === 'lista' || !x.windows;
    g('claude312-test').disabled = x.paso === 'probando' || !x.instalado;
    const s = g('claude312-summary'); if (s) s.textContent = x.paso === 'lista' ? 'conectada' : x.paso === 'probando' ? 'probando…' : 'sin conectar';
    clearTimeout(claudeTimer); if (x.paso === 'probando') claudeTimer = setTimeout(() => claudeView(), 2000);
  }
  async function claudeAction(action) {
    try { const r = await post('/api/claude312', { action }); if (r.paso) claudeView(r); else note('claude312-text', r.texto, 'ok'); }
    catch (e) { note('claude312-text', e.message, 'warn'); }
  }

  /* ---------- Modo orbe (pantalla secundaria) ---------- */
  let orb = false, allowed = false;
  try { allowed = localStorage.getItem('jv312-orbe') === '1'; } catch {}
  function setOrb(v) {
    if (v && !allowed) return false;
    orb = !!v; document.body.classList.toggle('orbe312', orb); g('orbe312-exit').hidden = !orb;
    if (orb) window.scrollTo({ top: 0 });
    return true;
  }
  window.JV312Orbe = { set: setOrb, get on() { return orb; } };

  function init() {
    if (!g('app312-restart')) return;
    g('app312-restart').onclick = restart; g('app312-shutdown').onclick = shutdown;
    g('claude312-connect').onclick = () => claudeAction('connect'); g('claude312-test').onclick = () => claudeAction('test');
    g('claude312').addEventListener('toggle', () => { if (g('claude312').open) claudeView(); });
    g('orbe312-allow').checked = allowed; g('orbe312-try').disabled = !allowed;
    g('orbe312-allow').onchange = () => { allowed = g('orbe312-allow').checked; try { localStorage.setItem('jv312-orbe', allowed ? '1' : '0'); } catch {} g('orbe312-try').disabled = !allowed; if (!allowed) setOrb(false); };
    g('orbe312-try').onclick = () => setOrb(true); g('orbe312-exit').onclick = () => setOrb(false);
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && orb) setOrb(false); });
    api('/api/app312').then(x => { if (!x.escritorio) { g('app312-restart').disabled = true; g('app312-shutdown').disabled = true; note('app312-notice', 'Reiniciar y Apagar funcionan en la aplicación de escritorio (icono JARVIS-VIERNES).'); } }).catch(() => {});
    claudeView();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
