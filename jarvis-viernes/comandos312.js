'use strict';
/* 3.1.2 VIERNES: intérprete de órdenes por voz (puro, sin pantalla: se prueba con node).
 Regla de Gonza: SOLO actúa si la frase EMPIEZA con «Jarvis» o «Viernes».
 «Mañana es viernes, tengo gimnasio» → no hace nada (la palabra no está al principio).
 Jarvis → ChatGPT · Viernes → V.I.E.R.N.E.S. (Claude). Las acciones sensibles nunca se ejecutan por voz. */
(function (root) {
 const WAKE = { jarvis: /^(jarvis|yarvis|jarbis|yarbis|harvis|garvis|jarvi|yarvi|charvis)$/, viernes: /^viernes$/ };
 const SECTIONS = [
 ['jobs', /\b(hub ?hunter|hab ?hunter|job ?hunter|jab ?hunter|yob ?hunter|postulacion(es)?|trabajos?|busqueda de trabajo)\b/],
 ['cap', /\b(capacitacion|examen(es)?|ejercicios)\b/],
 ['learn', /\b(aprendizaje|ensenar|memoria)\b/],
 ['agent', /\bagente\b/],
 ['chat', /\b(conversacion|historial|chat|respuestas?)\b/],
 ['settings', /\b(configuracion|ajustes|opciones)\b/],
 ['ia', /\b(inteligencia( artificial)?|selector)\b/],
 ['top', /\b(inicio|principio|arriba de todo|mensaje|orden)\b/],
 ];
 const ROUTES = [['own', /\b(jarvis ?viernes|memoria local|la propia|propia)\b/], ['chatgpt', /\b(chat ?gpt|chat ?g ?p ?t|chatyipiti|openai)\b/],
 ['viernes', /\b(viernes|claude|cloud|anthropic)\b/], ['auto', /\b(automatic[oa]|auto)\b/]];
 const SENSITIVE = /^(apaga(te|lo)?( jarvis| todo| el programa)?|reinicia(te|lo)?|borra(r|lo|me)?|elimina(r|lo)?|instala(r|lo)?|actualiza(r|te|lo)?|aproba(r|lo)?|confirma(r|lo)?|postula(te|me|r)?|envia(r|lo|le)?|manda(r|lo|le)?|paga(r)?|compra(r)?|publica(r|lo)?|olvida(r)? este equipo)\b/;

 function norm(s) {
 return String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '')
 .replace(/[¿?¡!.,;:"'()«»]/g, ' ').replace(/\s+/g, ' ').trim();
 }
 function section(t) { for (const [k, re] of SECTIONS) if (re.test(t)) return k; return null; }
 function route(t) { for (const [k, re] of ROUTES) if (re.test(t)) return k; return null; }
 /* Devuelve el texto original sin la palabra de activación (para mandarlo tal cual lo dijo Gonza). */
 function originalRest(text) {
 const m = String(text).trim().match(/^\s*[¿¡"«(]*\s*[^\s,.:;!?¿¡]+[\s,.:;!?]*/);
 return m ? String(text).trim().slice(m[0].length).trim() : '';
 }

 function parse(text) {
 const t = norm(text);
 if (!t) return { kind: 'none' };
 const [first, ...more] = t.split(' ');
 const who = WAKE.jarvis.test(first) ? 'jarvis' : WAKE.viernes.test(first) ? 'viernes' : null;
 if (!who) return { kind: 'none' };
 let r = more.join(' ').replace(/^(che |dale |por favor |porfa )+/, '').replace(/ (por favor|porfa)$/, '').trim();
 const base = { who, heard: String(text).trim() };
 if (!r) return { ...base, kind: 'command', action: 'wake' };
 if (/^(apaga|desactiva|cerra|corta)( el)? (microfono|micro)\b|^deja de escuchar\b|^no escuches\b/.test(r)) return { ...base, kind: 'command', action: 'mic_off' };
 if (SENSITIVE.test(r)) return { ...base, kind: 'command', action: 'sensitive', what: r };
 if (/^(modo silencioso|no hables|silencio|calla(te)?|para de hablar|deja de hablar)\b/.test(r)) return { ...base, kind: 'command', action: 'silent', on: true };
 if (/^(habla(me)?|lee en voz alta|activa la voz|volve a hablar)\b/.test(r)) return { ...base, kind: 'command', action: 'silent', on: false };
 if (/^(lee(me)?|repeti(me)?|deci(me)?)( de nuevo)?( la)? (ultima )?respuesta\b|^repeti(me)?$|^lee(me)? (eso|lo ultimo)\b/.test(r)) return { ...base, kind: 'command', action: 'read' };
 if (/^(mostra(me)?|abri|pone(me)?|pasa a|activa)( la)? (pantalla secundaria|segunda pantalla)\b/.test(r)) return { ...base, kind: 'command', action: 'orb', on: false };
 if (/^(volve|volver)( al modo orbe)?$/.test(r)) return { ...base, kind: 'command', action: 'orb', on: true };
 if (/^(mostra(me)?|abri|pone(me)?|pasa a|activa)( la| el)? (modo orbe|orbe|nube)\b/.test(r)) return { ...base, kind: 'command', action: 'orb', on: true };
 if (/^(pantalla normal|sali(r)?( del modo orbe)?|quita(r)? el orbe)\b/.test(r)) return { ...base, kind: 'command', action: 'orb', on: false };
 if (/^(baja(me)?|bajar|scroll abajo|mas abajo|abajo de todo|anda abajo)\b/.test(r)) return { ...base, kind: 'command', action: 'scroll', dir: /de todo/.test(r) ? 'bottom' : 'down' };
 if (/^(subi(me)?|subir|scroll arriba|mas arriba|arriba de todo|anda arriba)\b/.test(r)) return { ...base, kind: 'command', action: 'scroll', dir: /de todo/.test(r) ? 'top' : 'up' };
 let m = r.match(/^(elegi|elegir|usa|usar|cambia a|cambiar a|pasa a|selecciona|responde con|que responda)( la)?( ia| inteligencia artificial)?( de)? (.+)$/);
 if (m && route(m[5])) return { ...base, kind: 'command', action: 'route', route: route(m[5]) };
 m = r.match(/^(cerra(me)?|cerrar|ocult(a|ar)|minimiza(r)?)( la| el| los| las)? (.+)$/);
 if (m) { if (/^todo\b/.test(m[6])) return { ...base, kind: 'command', action: 'close', section: 'all' }; const s = section(m[6]); if (s) return { ...base, kind: 'command', action: 'close', section: s }; }
 m = r.match(/^(anda|andate|ir|ve|vamos|llevame|abri(me)?|abrir|mostra(me)?|mostrar|entra|entrar)( a| al| en)?( la| el| los| las)? (.+)$/);
 if (m) { const s = section(m[m.length - 1]); if (s) return { ...base, kind: 'command', action: 'go', section: s }; }
 return { ...base, kind: 'question', route: who === 'jarvis' ? 'chatgpt' : 'viernes', text: originalRest(text) || r };
 }

 const api = { parse, norm };
 if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.JV312 = api;
})(typeof window !== 'undefined' ? window : globalThis);

