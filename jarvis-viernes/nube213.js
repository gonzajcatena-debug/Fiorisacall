'use strict';
// 2.1.3 (VIERNES): «nube neuronal» que reemplaza al círculo del núcleo (pedido de Gonza, bosquejo 2 aprobado).
// En reposo se hincha despacio; mientras piensa salta entre formas AL AZAR (sin repetir la anterior) transformándose sin cortes.
// J.A.R.V.I.S. = celeste, V.I.E.R.N.E.S. = dorado. Solo dibuja: no lee ni envía nada.
// 2.1.4 JARVIS: hasta 60 puntos y 5 cuadros/s en reposo; hasta 90 y 15 cuadros/s activo.
// Sin bucle de animación en pausa, pestaña oculta o movimiento reducido; se reanuda por eventos.
// 2.5.0 VIERNES (pedido de Gonza): más fluida (20 cuadros/s en reposo, 30 activo, transiciones más rápidas);
// las dos nubes no se mueven sincronizadas.
// 2.5.1 VIERNES (pedido de Gonza): reposo tranquilo; se transforma SOLO la nube con la que habla Gonza (o las dos si habla con ambas),
// saltando al azar entre todas las formas mientras escucha, piensa o habla; si están activas las dos, nunca la misma forma a la vez.
// 3.0.1 REV. VIERNES-ORBES (pedido de Gonza): en reposo cada nube LATE (se agranda y se achica) a su ritmo;
// activa: cada cambio mezcla 2 formas con peso, estiramiento y torsión al azar -> infinitas variantes, sin bucle;
// V.I.E.R.N.E.S. dorado; si trabajan juntas se ENTRELAZAN y comparten información hasta que termina la respuesta.
(() => {
const TAU = Math.PI * 2, N = 90;
// 3.0.1 revision JARVIS: priorizar fluidez; mantener detalle adaptativo, no reducir cadencia por CPU.
const INTERVALO_REPOSO = 50, INTERVALO_ACTIVO = 25;
const PALETA = {
  j: { halo: '30,110,255', linea: '90,200,255', chispa: '210,245,255', punto: '170,230,255' },
  v: { halo: '255,175,35', linea: '255,205,85', chispa: '255,246,205', punto: '255,226,140' },  // dorado
};
// Formas: devuelven un punto 3D (radio ~1) para la partícula i con sus números fijos [a,b,c].
const F = {
  esfera: (i, [a, b, c]) => { const u = a * 2 - 1, t = b * TAU, r = Math.cbrt(c); return [Math.sqrt(1 - u * u) * Math.cos(t) * r, u * r, Math.sqrt(1 - u * u) * Math.sin(t) * r]; },
  toro: (i, [a, b]) => { const t = a * TAU, p = b * TAU, r = .32; return [(.75 + r * Math.cos(p)) * Math.cos(t), r * Math.sin(p), (.75 + r * Math.cos(p)) * Math.sin(t)]; },
  helice: (i, [a, b, c]) => { const s = i % 2 ? Math.PI : 0, t = a * TAU * 2.2; return [.5 * Math.cos(t + s) + (c - .5) * .12, a * 2 - 1, .5 * Math.sin(t + s) + (b - .5) * .12]; },
  cerebro: (i, [a, b, c]) => { const u = a * 2 - 1, t = b * TAU, r = Math.cbrt(c), s = i % 2 ? 1 : -1; return [s * .42 + Math.sqrt(1 - u * u) * Math.cos(t) * r * .48, u * r * .62, Math.sqrt(1 - u * u) * Math.sin(t) * r * .8]; },
  galaxia: (i, [a, b, c]) => { const r = Math.sqrt(a), t = (i % 3) / 3 * TAU + r * 4.2 + (b - .5) * .5; return [Math.cos(t) * r, (c - .5) * .12, Math.sin(t) * r]; },
  estallido: (i, [a, b, c]) => { const u = a * 2 - 1, t = b * TAU, r = .7 + .5 * c; return [Math.sqrt(1 - u * u) * Math.cos(t) * r, u * r, Math.sqrt(1 - u * u) * Math.sin(t) * r]; },
  ola: (i, [a, b]) => { const X = a * 2 - 1, Z = b * 2 - 1; return [X, .25 * Math.sin(X * 4) * Math.cos(Z * 3), Z * .8]; },
  atomo: (i, [a, b, c]) => { const t = a * TAU, r = .85 + (c - .5) * .08, X = Math.cos(t) * r, Y = Math.sin(t) * r * .35, Z = (b - .5) * .08, g = (i % 3) * TAU / 3; return [X * Math.cos(g) - Z * Math.sin(g), Y, X * Math.sin(g) + Z * Math.cos(g)]; },
  erizo: (i, [a, b, c]) => { const u = a * 2 - 1, t = b * TAU, r = .25 + .85 * Math.pow(c, .4) * (i % 4 ? .45 : 1); return [Math.sqrt(1 - u * u) * Math.cos(t) * r, u * r, Math.sqrt(1 - u * u) * Math.sin(t) * r]; },
  cubo: (i, [a, b, c]) => { const u = a * 2 - 1, v = b * 2 - 1, e = .62, q = [[e, u * e, v * e], [-e, u * e, v * e], [u * e, e, v * e], [u * e, -e, v * e], [u * e, v * e, e], [u * e, v * e, -e]][i % 6]; return q.map(z => z + (c - .5) * .05); },
  embudo: (i, [a, b]) => { const y = a * 2 - 1, r = .12 + .75 * Math.pow(a, 1.6), t = b * TAU + y * 3; return [Math.cos(t) * r, -y * .9, Math.sin(t) * r]; },
  moebius: (i, [a, b]) => { const u = a * TAU, v = (b - .5) * .5; return [(.75 + v * Math.cos(u / 2)) * Math.cos(u), v * Math.sin(u / 2), (.75 + v * Math.cos(u / 2)) * Math.sin(u)]; },
  gemelas: (i, [a, b, c]) => { const u = a * 2 - 1, t = b * TAU, r = .42 * Math.cbrt(c), s = i % 2 ? 1 : -1; return [s * .55 + Math.sqrt(1 - u * u) * Math.cos(t) * r, u * r + s * .15, Math.sqrt(1 - u * u) * Math.sin(t) * r]; },
};
const AZAR = Object.keys(F).filter(k => k !== 'esfera');
const ACTIVOS = ['processing', 'speaking', 'listening', 'typing'];
const ACTUAL = {};  // forma que muestra cada nube ahora: la otra la evita
// Estado del núcleo (clases que ya pone app.js) → comportamiento.
function modo(core) {
  if (!core) return 'idle';
  if (core.closest('.stage')?.dataset.collaboration === 'true') return 'processing';
  for (const s of ['processing', 'speaking', 'listening', 'typing', 'error']) if (core.classList.contains(s)) return s;
  return 'idle';
}

function nube(canvasId, quien) {
  const c = document.getElementById(canvasId); if (!c) return null;
  const ctx = c.getContext('2d'); if (!ctx) return null;
  const core = c.closest('.core'), pal = PALETA[quien];
  // 2.5.1: cada núcleo usa su propio estado (app.js marca solo al asistente con el que habla Gonza); «error» cuenta como reposo.
  const modoDe = () => { const m = modo(core); return ACTIVOS.includes(m) ? m : 'idle'; };
  const otro = quien === 'j' ? 'v' : 'j';
  // 2.5.0: ritmo propio de cada nube (respiración, giro, inclinación y fase distintos) para que no vayan a la par.
  const ritmo = quien === 'j' ? { resp: 2.4, giro: 1, incl: .2, vib: 2.3, chispa: .8, cada: [.7, 1.4] } : { resp: 3.1, giro: -.8, incl: -.3, vib: 1.7, chispa: .55, cada: [.9, 1.7] };
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const R = Array.from({ length: N }, () => [Math.random(), Math.random(), Math.random(), Math.random()]);
  const P = R.map((r, i) => F.esfera(i, r)), Vl = R.map(() => [0, 0, 0]);
  const cache = {}; const destino = f => cache[f] || (cache[f] = R.map((r, i) => F[f](i, r)));  // cada forma se calcula una sola vez
  const pts = Array.from({ length: N }, () => [0, 0, 0]);
  let limite = N, Nd = 60, costo = 0;  // puntos que se dibujan: baja sola (hasta 50) si en esta PC un cuadro tarda más de 16 ms
  const st = { forma: 'esfera', hasta: 0, hist: ['esfera'], spd: .15, tSpd: .15, tilt: ritmo.incl, tTilt: ritmo.incl, swell: .22, tSwell: .22, vib: .015, tVib: .015, rot: Math.random() * TAU, t: Math.random() * 10 };
  st.D = destino('esfera');
  // Brillo de los puntos: una imagen chica que se reutiliza (más barato que un degradado por punto).
  // Brillos ya dibujados en 4 tamaños (se pegan sin escalar) y un halo que se escala con una sola operación.
  const brillo = (r, col, a) => { const k = document.createElement('canvas'); k.width = k.height = Math.ceil(r * 2); const g = k.getContext('2d'), q = g.createRadialGradient(r, r, 0, r, r, r); q.addColorStop(0, `rgba(${col},${a})`); q.addColorStop(1, `rgba(${col},0)`); g.fillStyle = q; g.fillRect(0, 0, k.width, k.height); return k; };
  const sprites = [2, 2.5, 3, 4].map(r => brillo(r, pal.punto, .8)), halo = brillo(64, pal.halo, .5);

  // 3.0.1 ORBES: cada elección es una variante nueva e irrepetible (mezcla de 2 formas + estiramiento + torsión al azar).
  function variante(forma) {
    const otra = AZAR[Math.floor(Math.random() * AZAR.length)], w = Math.random() * .45, A = destino(forma), B = destino(otra);
    const sx = .75 + Math.random() * .5, sy = .75 + Math.random() * .5, sz = .75 + Math.random() * .5, tw = (Math.random() * 2 - 1) * 1.4;
    return A.map((p, i) => { const x = p[0] * (1 - w) + B[i][0] * w, y = p[1] * (1 - w) + B[i][1] * w, z = p[2] * (1 - w) + B[i][2] * w, a = tw * y, ca = Math.cos(a), sa = Math.sin(a);
      return [(x * ca - z * sa) * sx, y * sy, (x * sa + z * ca) * sz]; });
  }
  function elegir(m, t) {
    const activo = m !== 'idle', rango = ritmo.cada; let forma = 'esfera';
    // Activa: forma al azar, distinta de las 2 anteriores y de la que muestra la otra nube en este momento.
    if (activo) { const ok = AZAR.filter(f => !st.hist.slice(-2).includes(f) && f !== ACTUAL[otro]); forma = ok[Math.floor(Math.random() * ok.length)]; }
    st.D = activo ? variante(forma) : destino('esfera');
    if (forma !== st.forma) { st.hist.push(forma); st.hist = st.hist.slice(-4); }
    st.forma = ACTUAL[quien] = forma; st.hasta = t + rango[0] + Math.random() * (rango[1] - rango[0]);
    // Volteretas: giro rápido en uno u otro sentido e inclinación amplia mientras está activa; en reposo, casi quieta.
    st.tSpd = activo ? (Math.random() < .5 ? -1 : 1) * (.7 + Math.random() * 1.5) : .15;
    st.tTilt = activo ? (Math.random() * 2 - 1) * 1.1 : ritmo.incl;
    st.tSwell = activo ? (forma === 'estallido' ? .35 : .12 + Math.random() * .2) : .22;  // reposo: late
    st.tVib = activo ? .05 : .015;
  }
  let ultimoModo = 'idle';
  function paso(dt, reloj) {
    const m = modoDe();
    if (m !== ultimoModo || (m !== 'idle' && reloj >= st.hasta)) { ultimoModo = m; elegir(m, reloj); }
    const sm = 1 - Math.exp(-dt * 2.2);
    st.spd += (st.tSpd - st.spd) * sm; st.tilt += (st.tTilt - st.tilt) * sm; st.swell += (st.tSwell - st.swell) * sm; st.vib += (st.tVib - st.vib) * sm; st.rot += dt * st.spd * ritmo.giro;
    // Cada punto es un resorte suave que persigue su lugar en la forma actual: se transforma, nunca salta.
    const D = st.D;
    for (let i = 0; i < N; i++) {
      const T = D[i], k = 8 + 7 * R[i][3];
      for (let j = 0; j < 3; j++) { Vl[i][j] += (k * (T[j] - P[i][j]) - 5.2 * Vl[i][j]) * dt; P[i][j] += Vl[i][j] * dt; }
    }
  }
  function dibujar() {
    const dpr = 1, w = Math.round(c.clientWidth * dpr), h = Math.round(c.clientHeight * dpr);
    if (!w || !h) return;
    if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
    const t = st.t, CX = w / 2, CY = h / 2, S = Math.min(w, h);
    const breath = .5 - .5 * Math.cos(TAU * t / ritmo.resp), Rad = S * (.34 * (1 + st.swell * (breath * 2 - 1) * .9) + .02);
    const cr = Math.cos(st.rot), sr = Math.sin(st.rot), ct = Math.cos(st.tilt), stl = Math.sin(st.tilt);
    for (let i = 0; i < Nd; i++) {
      const ww = 1 + st.vib * Math.sin(t * ritmo.vib + R[i][3] * TAU); let [X, Y, Z] = P[i]; X *= ww; Y *= ww; Z *= ww;
      const cx = X * cr - Z * sr; let cz = X * sr + Z * cr; const cy = Y * ct - cz * stl; cz = Y * stl + cz * ct;
      const f = 1 / (1.9 - cz * .55), q = pts[i]; q[0] = CX + cx * Rad * f * 1.5; q[1] = CY + cy * Rad * f * 1.5; q[2] = f;
    }
    ctx.clearRect(0, 0, w, h);
    const hr = Rad * 1.3; ctx.globalAlpha = Math.min(1, .45 + .6 * breath * st.swell); ctx.drawImage(halo, CX - hr, CY - hr, hr * 2, hr * 2); ctx.globalAlpha = 1;
    // Líneas entre puntos cercanos, agrupadas en 3 intensidades + 1 de «chispas»: 4 trazos por cuadro en vez de cientos.
    const L = S * (.13 + .05 * breath), L2 = L * L, fire = (t * ritmo.chispa) % 1, grupos = [[], [], [], []]; ctx.lineWidth = 1;
    for (let i = 0; i < Nd; i++) { const a = pts[i]; for (let j = i + 1; j < Nd; j++) {
      const b = pts[j], dx = a[0] - b[0], dy = a[1] - b[1], d = dx * dx + dy * dy;
      if (d < L2) { const g = Math.abs(((i * 7 + j * 13) % 97) / 97 - fire) < .05 ? 3 : d < L2 * .2 ? 2 : d < L2 * .55 ? 1 : 0; grupos[g].push(a[0], a[1], b[0], b[1]); }
    } }
    const estilos = [`rgba(${pal.linea},.1)`, `rgba(${pal.linea},.2)`, `rgba(${pal.linea},.32)`, `rgba(${pal.chispa},.75)`];
    for (let g = 0; g < 4; g++) { const v = grupos[g]; if (!v.length) continue; ctx.strokeStyle = estilos[g]; ctx.beginPath(); for (let k = 0; k < v.length; k += 4) { ctx.moveTo(v[k], v[k + 1]); ctx.lineTo(v[k + 2], v[k + 3]); } ctx.stroke(); }
    ctx.globalCompositeOperation = 'lighter';
    for (let i = 0; i < Nd; i++) { const p = pts[i], k = sprites[Math.max(0, Math.min(3, Math.round((p[2] - .45) * 8)))]; ctx.drawImage(k, (p[0] - k.width / 2) | 0, (p[1] - k.height / 2) | 0); }
    ctx.globalCompositeOperation = 'source-over';
  }
  let ultimo = performance.now(), reloj = 0, timer = null, frame = null;
  const pausado = () => (typeof motionPaused !== 'undefined' && motionPaused) || reduced.matches;
  const suspendido = () => document.hidden || pausado();
  function cancelar() {
    if (timer !== null) { clearTimeout(timer); timer = null; }
    if (frame !== null) { cancelAnimationFrame(frame); frame = null; }
  }
  function cuadro() {
    frame = null;
    if (suspendido()) return;
    const ahora = performance.now(), transcurrido = Math.max(0, (ahora - ultimo) / 1000);
    ultimo = ahora; reloj += transcurrido;
    const activo = modoDe() !== 'idle';
    Nd = Math.min(limite, activo ? N : 60);
    const dt = Math.min(.25, transcurrido), n = Math.max(1, Math.ceil(dt / .034));
    for (let q = 0; q < n; q++) { st.t += dt / n; paso(dt / n, reloj); }
    const t0 = performance.now(); dibujar(); costo = costo * .9 + (performance.now() - t0) * .1;
    if (costo > 16 && limite > 50) { limite = Math.max(50, limite - 10); costo = 8; }
    timer = setTimeout(() => { timer = null; if (!suspendido()) frame = requestAnimationFrame(cuadro); }, activo ? INTERVALO_ACTIVO : INTERVALO_REPOSO);
  }
  function sincronizar() {
    cancelar();
    ultimo = performance.now();
    if (!suspendido()) frame = requestAnimationFrame(cuadro);
  }
  // Un dibujo estático inicial y al cambiar el tamaño, incluso con movimiento reducido.
  if (!document.hidden) dibujar();
  document.addEventListener('visibilitychange', () => {
    if (!document.hidden && pausado()) dibujar();
    sincronizar();
  });
  const boton = document.getElementById('motion');
  if (boton) boton.addEventListener('click', sincronizar);
  if (reduced.addEventListener) reduced.addEventListener('change', sincronizar);
  else if (reduced.addListener) reduced.addListener(sincronizar);
  if (typeof ResizeObserver !== 'undefined') new ResizeObserver(() => {
    if (!document.hidden && pausado()) dibujar();
  }).observe(c);
  sincronizar();
  return { estado: () => ({ forma: st.forma, modo: modoDe(), historial: st.hist.slice(), puntos: Nd, ms: +costo.toFixed(2) }),
    activa: () => modoDe() !== 'idle', puntos: () => ({ pts, n: Nd, canvas: c }), color: pal };
}
window.jvNube = { j: nube('particles-j', 'j'), v: nube('particles-v', 'v'), formas: Object.keys(F) };
// 3.0.1 ORBES — ENLACE: si J.A.R.V.I.S. y V.I.E.R.N.E.S. están activos a la vez, las nubes se acercan, giran una alrededor
// de la otra y se entrelazan (líneas compartidas + paquetes que viajan cambiando de color). El enlace dura mientras
// estén activas las dos (hasta que llega la respuesta conjunta) y después se separan solas. Solo dibuja.
(function enlace() {
  const J = window.jvNube.j, V = window.jvNube.v, stage = document.querySelector('.stage');
  const cj = document.getElementById('jarvis-core'), cv = document.getElementById('viernes-core');
  if (!J || !V || !stage || !cj || !cv) return;
  const vj = cj.querySelector('.core-visual'), vv = cv.querySelector('.core-visual');
  const ov = document.createElement('canvas'); ov.id = 'enlace-nubes'; ov.setAttribute('aria-hidden', 'true');
  ov.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:2';
  if (getComputedStyle(stage).position === 'static') stage.style.position = 'relative';
  stage.appendChild(ov);
  const g = ov.getContext('2d'), reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const paq = Array.from({ length: 12 }, () => [Math.random(), .3 + Math.random() * .3, Math.random() * 2 - 1]);
  const cj1 = J.color.linea.split(',').map(Number), cv1 = V.color.linea.split(',').map(Number);
  let m = 0, t = 0, ultimo = performance.now(), linkTimer = null;
  const suspendido = () => document.hidden || reduced.matches || (typeof motionPaused !== 'undefined' && motionPaused);
  function cancelarEnlace() { if (linkTimer !== null) { clearTimeout(linkTimer); linkTimer = null; } }
  function programarEnlace() { if (linkTimer === null && !suspendido() && (juntas() || m > 0)) linkTimer = setTimeout(tick, 25); }
  function sincronizarEnlace() { if (suspendido()) { cancelarEnlace(); m = 0; limpiar(); return; } if (linkTimer === null) { ultimo = performance.now(); programarEnlace(); } }
  const juntas = () => J.activa() && V.activa();
  function limpiar() { vj.style.transform = vv.style.transform = ''; g.clearRect(0, 0, ov.width, ov.height); }
  function tick() {
    linkTimer = null;
    if (suspendido()) { m = 0; limpiar(); return; }
    const ahora = performance.now(), dt = Math.min(.1, (ahora - ultimo) / 1000); ultimo = ahora; t += dt;
    m += ((juntas() ? 1 : 0) - m) * (1 - Math.exp(-dt * 1.3));
    if (m < .004 && !juntas()) { m = 0; limpiar(); return; }
    const e = m * m * (3 - 2 * m), rs = stage.getBoundingClientRect(), rj = cj.getBoundingClientRect(), rv = cv.getBoundingClientRect();
    const d = (rv.left + rv.width / 2) - (rj.left + rj.width / 2), rr = vj.offsetWidth * .2, a = t * 1.1, ox = Math.cos(a) * rr, oy = Math.sin(a) * rr * .6;
    const dx = d * .5 * e;  // se juntan en el centro y giran una alrededor de la otra (radio relativo al tamaño de la nube)
    vj.style.transform = `translate(${(dx + ox * e).toFixed(1)}px,${(oy * e).toFixed(1)}px)`;
    vv.style.transform = `translate(${(-dx - ox * e).toFixed(1)}px,${(-oy * e).toFixed(1)}px)`;
    if (ov.width !== Math.round(rs.width) || ov.height !== Math.round(rs.height)) { ov.width = Math.round(rs.width); ov.height = Math.round(rs.height); }
    g.clearRect(0, 0, ov.width, ov.height);
    const A = J.puntos(), B = V.puntos(), ra = A.canvas.getBoundingClientRect(), rb = B.canvas.getBoundingClientRect();
    const ax = ra.left - rs.left, ay = ra.top - rs.top, bx = rb.left - rs.left, by = rb.top - rs.top;
    // Líneas compartidas entre puntos cercanos de las dos nubes.
    const L = Math.min(ra.width, rb.width) * .14, L2 = L * L; g.lineWidth = 1; g.strokeStyle = `rgba(235,240,255,${(.28 * e).toFixed(3)})`; g.beginPath();
    for (let i = 0; i < A.n; i++) { const p = A.pts[i], px = p[0] + ax, py = p[1] + ay;
      for (let j = 0; j < B.n; j++) { const q = B.pts[j], qx = q[0] + bx, qy = q[1] + by, ddx = px - qx, ddy = py - qy;
        if (ddx * ddx + ddy * ddy < L2) { g.moveTo(px, py); g.lineTo(qx, qy); } } }
    g.stroke();
    // Paquetes de información: viajan de una nube a la otra y cambian de color en el camino.
    const ca = [ax + ra.width / 2, ay + ra.height / 2], cb = [bx + rb.width / 2, by + rb.height / 2], nx = -(cb[1] - ca[1]), ny = cb[0] - ca[0], nl = Math.hypot(nx, ny) || 1;
    g.globalCompositeOperation = 'lighter';
    paq.forEach((k, idx) => { const u0 = (t * k[1] + k[0]) % 1, ida = idx % 2 === 0;
      for (let tr = 0; tr < 5; tr++) { const u = Math.max(0, u0 - tr * .018), s = ida ? u : 1 - u, x = ca[0] + (cb[0] - ca[0]) * s + nx / nl * Math.sin(Math.PI * s) * 45 * k[2], y = ca[1] + (cb[1] - ca[1]) * s + ny / nl * Math.sin(Math.PI * s) * 45 * k[2];
        const c = cj1.map((v, z) => Math.round(v * (1 - s) + cv1[z] * s)); g.fillStyle = `rgba(${c},${(.9 * e * (1 - tr / 5)).toFixed(3)})`; g.beginPath(); g.arc(x, y, 2.2 - tr * .3, 0, TAU); g.fill(); } });
    g.globalCompositeOperation = 'source-over';
    programarEnlace();
  }
  window.jvNube.enlace = { fuerza: () => +m.toFixed(3) };
  const observer = new MutationObserver(sincronizarEnlace);
  observer.observe(cj, {attributes:true, attributeFilter:['class']}); observer.observe(cv, {attributes:true, attributeFilter:['class']});
  observer.observe(stage, {attributes:true, attributeFilter:['data-collaboration']});
  document.addEventListener('visibilitychange', sincronizarEnlace);
  document.getElementById('motion')?.addEventListener('click', sincronizarEnlace);
  if (reduced.addEventListener) reduced.addEventListener('change', sincronizarEnlace); else if (reduced.addListener) reduced.addListener(sincronizarEnlace);
  sincronizarEnlace();
})();
})();
