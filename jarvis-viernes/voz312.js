'use strict';
/* 3.1.2 VIERNES: «Modo voz». Gonza maneja la pantalla hablando.
   - Solo actúa si la frase empieza con «Jarvis» o «Viernes» (comandos312.js).
   - Motor local (Vosk, el audio no sale de la PC) si está instalado con INSTALAR_VOZ.bat; si no, dictado de Chrome (avisa que el audio va a Google).
   - Muestra siempre qué entendió. Se pausa mientras Jarvis habla. Se apaga solo tras 3 minutos sin órdenes.
   - Lo sensible (apagar, borrar, instalar, aprobar, enviar, postular) NUNCA se hace por voz: se confirma en pantalla. */
(function () {
  const g = id => document.getElementById(id);
  const IDLE_MS = 180000, CHUNK = 8000; /* 0,5 s de audio a 16 kHz */
  const SECTION = { jobs: 'jobs', cap: 'cap310', learn: 'learn', agent: 'agent', settings: 'settings', chat: 'history', ia: 'route300-panel', top: null };
  const NAMES = { jobs: 'Job Hunter', cap: 'Capacitación', learn: 'Aprendizaje', agent: 'Agente', settings: 'Configuración', chat: 'Conversación', ia: 'Inteligencia artificial', top: 'Inicio' };
  const ROUTE_NAMES = { chatgpt: 'ChatGPT', viernes: 'V.I.E.R.N.E.S.', own: 'J.A.R.V.I.S. – V.I.E.R.N.E.S.', auto: 'Automático' };
  let on = false, engine = null, silent = false, idleTimer = null, status = null, chromeOk = false;
  try { silent = localStorage.getItem('jv312-silencio') === '1'; } catch {}

  function show(text, cls) { const s = g('voz312-heard'); if (s) { s.textContent = text; s.className = 'voz312-heard ' + (cls || ''); g('voz312-strip').hidden = false; } }
  function confirmBox(text) {
    const b = g('voz312-confirm'); if (!b) return;
    b.hidden = false; g('voz312-confirm-text').textContent = text;
  }
  function setButton() {
    const b = g('voz312'); if (!b) return;
    b.classList.toggle('on', on); b.setAttribute('aria-pressed', String(on));
    b.textContent = on ? '● Modo voz: escuchando (tocar para apagar)' : '🗣 Modo voz';
    document.body.classList.toggle('jv-escuchando', on);
    const strip = g('voz312-strip'); if (strip) strip.hidden = !on && !g('voz312-heard').textContent;
  }
  function armIdle() { clearTimeout(idleTimer); idleTimer = setTimeout(() => { stop(); show('Modo voz apagado: 3 minutos sin órdenes. Tocá 🗣 Modo voz para volver.', 'warn'); }, IDLE_MS); }
  const speaking = () => ('speechSynthesis' in window) && speechSynthesis.speaking;

  /* ---------- acciones ---------- */
  function goTo(key, open) {
    if (key === 'top') { window.scrollTo({ top: 0, behavior: 'smooth' }); return true; }
    const n = g(SECTION[key]); if (!n) return false;
    if (n.tagName === 'DETAILS') n.open = open;
    if (open) n.scrollIntoView({ behavior: 'smooth', block: 'start' });
    return true;
  }
  function lastAnswer() { try { for (let i = turns.length - 1; i >= 0; i--) if (turns[i].answer) return turns[i]; } catch {} return null; }
  function handle(text, meta) {
    const p = window.JV312.parse(text);
    if (p.kind === 'none') { show('Oí: «' + text + '» — no empieza con «Jarvis» ni «Viernes»: no hago nada.', 'muted'); return p; }
    if (meta && meta.es_gonza === false) { show('Oí: «' + text + '» — no parece tu voz (similitud ' + meta.similitud + '). No hago nada.', 'warn'); return { kind: 'ignored' }; }
    armIdle();
    const who = p.who === 'viernes' ? 'V.I.E.R.N.E.S.' : 'J.A.R.V.I.S.';
    if (p.kind === 'question') {
      if (typeof busy !== 'undefined' && busy) { show('Entendí: «' + p.text + '». Esperá que termine la consulta anterior y repetilo.', 'warn'); return p; }
      g('route300').value = p.route; g('route300').dispatchEvent(new Event('change'));
      g('question').value = p.text; show('Entendí: pregunta para ' + ROUTE_NAMES[p.route] + ' — «' + p.text + '»', 'ok');
      g('form').requestSubmit(); return p;
    }
    switch (p.action) {
      case 'wake': show(who + ': te escucho. Decí la orden empezando con «' + (p.who === 'viernes' ? 'Viernes' : 'Jarvis') + '».', 'ok'); break;
      case 'go': goTo(p.section, true); show('Entendí: ir a ' + NAMES[p.section] + '.', 'ok'); break;
      case 'close':
        if (p.section === 'all') document.querySelectorAll('main details[open]').forEach(d => { d.open = false; });
        else goTo(p.section, false);
        show('Entendí: cerrar ' + (p.section === 'all' ? 'todo' : NAMES[p.section]) + '.', 'ok'); break;
      case 'scroll': {
        const h = window.innerHeight * 0.7;
        if (p.dir === 'top') window.scrollTo({ top: 0, behavior: 'smooth' });
        else if (p.dir === 'bottom') window.scrollTo({ top: document.body.scrollHeight, behavior: 'smooth' });
        else window.scrollBy({ top: p.dir === 'down' ? h : -h, behavior: 'smooth' });
        show('Entendí: ' + (p.dir === 'down' || p.dir === 'bottom' ? 'bajar' : 'subir') + ' la pantalla.', 'ok'); break; }
      case 'route': g('route300').value = p.route; g('route300').dispatchEvent(new Event('change')); show('Entendí: responde ' + ROUTE_NAMES[p.route] + '.', 'ok'); break;
      case 'read': {
        const t = lastAnswer(); if (!t) { show('Todavía no hay respuestas para leer.', 'warn'); break; }
        if (typeof readAloud !== 'undefined' && !readAloud) g('speak').click();
        setTimeout(() => say(t.answer, t.origin === 'V.I.E.R.N.E.S.' ? V : J), 400); show('Entendí: leer la última respuesta.', 'ok'); break; }
      case 'mic_off': stop(); show('Entendí: apagar el micrófono. Modo voz apagado.', 'ok'); break;
      case 'silent':
        silent = p.on; try { localStorage.setItem('jv312-silencio', silent ? '1' : '0'); } catch {}
        if (typeof readAloud !== 'undefined' && readAloud === silent) g('speak').click();
        show(silent ? 'Entendí: modo silencioso (respondo solo en pantalla).' : 'Entendí: respondo también en voz alta.', 'ok'); break;
      case 'orb':
        if (window.JV312Orbe && window.JV312Orbe.set(p.on)) show(p.on ? 'Entendí: pantalla secundaria (orbe). Decí «Jarvis, volvé» o tocá Esc para salir.' : 'Entendí: pantalla normal.', 'ok');
        else show('El modo orbe está apagado. Activalo en Configuración → «Modo orbe (prueba)».', 'warn');
        break;
      case 'sensitive': confirmBox('Pediste por voz: «' + p.what + '». Por seguridad eso no se hace por voz: hacelo con el botón en pantalla.'); show('Entendí una acción sensible: no se ejecuta por voz.', 'warn'); break;
    }
    return p;
  }

  /* ---------- motor local (Vosk) ---------- */
  async function localEngine(kind) {
    const s = await post('/api/voz', { action: 'start', perfil: kind === 'enroll' });
    const stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true } });
    const ctx = new (window.AudioContext || window.webkitAudioContext)({ sampleRate: 16000 });
    const src = ctx.createMediaStreamSource(stream), proc = ctx.createScriptProcessor(4096, 1, 1);
    let buf = new Int16Array(0), queue = [], sending = false, closed = false;
    const e = { kind, sid: s.sesion, onfinal: null, onpartial: null };
    const pump = async () => {
      if (sending || closed) return; const chunk = queue.shift(); if (!chunk) return; sending = true;
      try {
        const r = await fetch('/api/voz/audio?s=' + encodeURIComponent(e.sid), { method: 'POST', headers: { 'Content-Type': 'application/octet-stream' }, body: chunk, cache: 'no-store' });
        const x = await r.json(); if (!r.ok) throw new Error(x.error || 'Error de voz');
        if (x.parcial && e.onpartial) e.onpartial(x.parcial);
        for (const f of x.finales || []) if (e.onfinal) e.onfinal(f);
      } catch (err) { if (!closed) { show('Voz local: ' + err.message, 'warn'); e.stop(); if (kind === 'listen') { on = false; setButton(); } } }
      finally { sending = false; pump(); }
    };
    proc.onaudioprocess = ev => {
      if (closed || speaking()) return; /* no se escucha a sí mismo */
      const f = ev.inputBuffer.getChannelData(0), out = new Int16Array(buf.length + f.length); out.set(buf);
      for (let i = 0; i < f.length; i++) { const v = Math.max(-1, Math.min(1, f[i])); out[buf.length + i] = v < 0 ? v * 32768 : v * 32767; }
      buf = out;
      while (buf.length >= CHUNK) { queue.push(buf.slice(0, CHUNK).buffer); buf = buf.slice(CHUNK); if (queue.length > 12) queue.shift(); }
      pump();
    };
    src.connect(proc); proc.connect(ctx.destination);
    e.stop = async (save) => {
      if (closed) return {}; closed = true;
      try { proc.disconnect(); src.disconnect(); stream.getTracks().forEach(t => t.stop()); ctx.close(); } catch {}
      try { return await post('/api/voz', { action: 'stop', sesion: e.sid, guardar: save === true }); } catch (err) { return { error: err.message }; }
    };
    return e;
  }

  /* ---------- motor Chrome (el audio va a Google) ---------- */
  function chromeEngine() {
    const R = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!R || !window.isSecureContext) throw new Error('Este navegador no tiene dictado. Instalá la voz local con INSTALAR_VOZ.bat.');
    const e = { onfinal: null, onpartial: null }; let r = null, closed = false, paused = false, starts = [];
    const begin = () => {
      if (closed) return; r = new R(); r.lang = 'es-AR'; r.continuous = true; r.interimResults = true;
      r.onresult = ev => { for (let i = ev.resultIndex; i < ev.results.length; i++) { const t = ev.results[i][0].transcript.trim(); if (ev.results[i].isFinal) { if (t && e.onfinal) e.onfinal({ texto: t }); } else if (e.onpartial) e.onpartial(t); } };
      r.onerror = ev => { if (ev.error === 'not-allowed' || ev.error === 'service-not-allowed' || ev.error === 'audio-capture') { show('Micrófono no disponible o sin permiso.', 'warn'); closed = true; on = false; setButton(); } };
      r.onend = () => { if (closed || paused) return; const t = performance.now(); starts = starts.filter(x => t - x < 10000); if (starts.length > 6) { show('El dictado de Chrome se corta solo. Modo voz apagado.', 'warn'); closed = true; on = false; setButton(); return; } starts.push(t); try { r.start(); } catch {} };
      try { r.start(); } catch {}
    };
    const tick = setInterval(() => { /* pausa mientras Jarvis habla */
      if (closed) return clearInterval(tick);
      if (speaking() && !paused) { paused = true; try { r.abort(); } catch {} }
      else if (!speaking() && paused) { paused = false; begin(); }
    }, 300);
    e.stop = async () => { closed = true; clearInterval(tick); try { r && r.abort(); } catch {} return {}; };
    begin(); return e;
  }

  async function voiceStatus() { try { status = await api('/api/voz'); } catch { status = { motor: 'chrome' }; } return status; }

  async function start() {
    if (on) return;
    if (typeof recognizer !== 'undefined' && recognizer) { show('Terminá primero el dictado de «🎙 Hablar».', 'warn'); return; }
    const st = await voiceStatus();
    try {
      if (st.motor === 'local') engine = await localEngine('listen');
      else {
        if (!chromeOk) {
          chromeOk = confirm('La voz local no está instalada.\n\nSi seguís, se usa el dictado de Chrome: el audio se envía a Google para pasarlo a texto y NO se puede reconocer que sea tu voz.\n\nPara que el audio no salga de la PC, ejecutá INSTALAR_VOZ.bat (gratis).\n\n¿Usar el dictado de Chrome ahora?');
          if (!chromeOk) return;
        }
        engine = chromeEngine();
      }
    } catch (err) { show('No se pudo abrir el micrófono: ' + (err.message || err.name), 'warn'); engine = null; return; }
    engine.onpartial = t => { if (t) show('… ' + t, 'muted'); };
    engine.onfinal = f => handle(f.texto, f);
    on = true; setButton(); armIdle();
    if (!silent && typeof readAloud !== 'undefined' && !readAloud) g('speak').click();
    show((st.motor === 'local' ? 'Voz local (el audio no sale de la PC)' + (st.perfil ? ' · perfil de voz activo' : ' · sin perfil de voz') : 'Dictado de Chrome (el audio va a Google)') + '. Decí «Jarvis, …» o «Viernes, …».', 'ok');
  }
  async function stop() { clearTimeout(idleTimer); const e = engine; engine = null; on = false; setButton(); if (e) await e.stop(); }

  /* ---------- perfil de voz (experimental) ---------- */
  let enroll = null;
  async function enrollStart() {
    const st = await voiceStatus(), n = g('voz312-perfil-notice');
    if (st.motor !== 'local' || !st.hablante) { n.textContent = 'Para el perfil de voz hace falta la voz local: ejecutá INSTALAR_VOZ.bat y reabrí Jarvis.'; return; }
    if (on) await stop();
    try { enroll = await localEngine('enroll'); } catch (err) { n.textContent = 'No se pudo abrir el micrófono: ' + err.message; return; }
    let count = 0; g('voz312-perfil-save').disabled = true; g('voz312-perfil-start').disabled = true;
    n.textContent = 'Grabando. Leé en voz alta, de a una, con pausa: 1) «Jarvis, andá a la capacitación» 2) «Viernes, ¿qué tengo que hacer hoy?» 3) «Jarvis, bajá la pantalla y leé la última respuesta».';
    enroll.onfinal = f => { if (f.muestras) count = f.muestras; g('voz312-perfil-count').textContent = 'Frases tomadas: ' + count + ' de ' + (st.frases_perfil || 3); if (count >= (st.frases_perfil || 3)) g('voz312-perfil-save').disabled = false; };
  }
  async function enrollSave() {
    if (!enroll) return; const e = enroll; enroll = null; const r = await e.stop(true);
    g('voz312-perfil-start').disabled = false; g('voz312-perfil-save').disabled = true;
    g('voz312-perfil-notice').textContent = r.ok ? 'Perfil de voz guardado (cifrado en esta PC). Desde ahora el modo voz ignora otras voces. Es experimental: si no te reconoce, volvé a grabarlo.' : ('No se guardó: ' + (r.error || 'faltan frases claras.'));
    refreshProfile();
  }
  async function refreshProfile() {
    const st = await voiceStatus(), t = g('voz312-motor'); if (!t) return;
    t.textContent = st.motor === 'local' ? 'Voz local instalada (el audio no sale de la PC).' + (st.perfil ? ' Perfil de voz: activo.' : ' Perfil de voz: sin grabar.') : 'Voz local no instalada: se usa el dictado de Chrome (audio a Google). Para instalarla: INSTALAR_VOZ.bat.';
    g('voz312-perfil-forget').hidden = !st.perfil;
  }

  function init() {
    if (!g('voz312') || !window.JV312) return;
    g('voz312').onclick = () => (on ? stop() : start());
    g('mic').addEventListener('click', () => { if (on) stop(); }, true); /* el dictado común y el modo voz no se pisan */
    g('voz312-confirm-close').onclick = () => { g('voz312-confirm').hidden = true; };
    g('voz312-perfil-start').onclick = enrollStart; g('voz312-perfil-save').onclick = enrollSave;
    g('voz312-perfil-forget').onclick = async () => { if (!confirm('¿Olvidar tu perfil de voz?')) return; try { await post('/api/voz', { action: 'forget', confirm: 'OLVIDAR' }); g('voz312-perfil-notice').textContent = 'Perfil de voz borrado.'; } catch (e) { g('voz312-perfil-notice').textContent = e.message; } refreshProfile(); };
    refreshProfile(); setButton();
  }
  window.JV312Voz = { handle, start, stop, get on() { return on; } };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
