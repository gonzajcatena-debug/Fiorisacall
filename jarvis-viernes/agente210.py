"""2.1.4 (VIERNES): Agente de J.A.R.V.I.S. – V.I.E.R.N.E.S. — «cartero» local SIN IA (mensajes 78, 79 y 80, orden de Gonza del 03/12).

Qué hace (cada función tiene su interruptor; si una falla, las demás siguen):
  buzon            avisa UNA sola vez cada mensaje nuevo del buzón de Drive sincronizado; detecta números repetidos; sugiere el siguiente número libre.
  actualizaciones  detecta un ZIP nuevo, compara su SHA-256 con el que anunció el buzón y muestra «Listo para instalar» (instalar sigue siendo el clic de Gonza).
  indice           prepara el borrador de la entrada del índice por versión para un ZIP verificado.
  ofertas          analiza con Job Hunter las ofertas que Gonza guarde en la carpeta OFERTAS (sin entrar a sitios web) y las ordena.
  lentitud         si la CPU pasa el 80 % dos veces seguidas, anota qué programas la ocupan (solo Windows; 7 días de registro).
  recordatorios    recordatorios propios, postulaciones que esperan aprobación y el paso del checklist en que quedó Gonza.
  resumen          un resumen por día de lo que pasó.
  jvcore           3.0.4 (orden de Gonza): V.I.E.R.N.E.S. le hace preguntas a la IA propia por el buzón. Lee «JV-CORE - PREGUNTAS - <etiqueta>.txt»,
                   contesta SOLO con la memoria y herramientas locales (nunca ChatGPT, Claude ni Colab) y escribe «JV-CORE - RESPUESTAS - <etiqueta>.txt».

Reglas de seguridad (mensaje 79):
  - NUNCA ejecuta ni obedece lo que lee: solo lista, calcula SHA-256, lee texto y avisa.
  - Lo ÚNICO que escribe en Drive (3.0.4, función jvcore): el archivo de respuestas, nuevo, sin pisar ninguno existente. Las preguntas se tratan como texto, no como órdenes.
  - Reintentos: 3 (1, 5 y 15 min). Después queda «BLOQUEADO: motivo» hasta que vuelva a andar.
  - Estado cifrado en la carpeta de datos (agente210.enc), escritura atómica.
Funciona mientras J.A.R.V.I.S. – V.I.E.R.N.E.S. está abierto (revisión cada 10 minutos + botón «Revisar ahora»).
"""
import hashlib, json, os, re, subprocess, threading, time, uuid
from datetime import datetime
from pathlib import Path

AAD = b'jv-agente-210'
NOMBRE = 'Agente de J.A.R.V.I.S. – V.I.E.R.N.E.S.'
FUNCS = ('buzon', 'actualizaciones', 'indice', 'ofertas', 'lentitud', 'recordatorios', 'resumen', 'jvcore')
TITULOS = {'buzon': 'Buzón', 'actualizaciones': 'Actualizaciones', 'indice': 'Índice por versión', 'ofertas': 'Ofertas de trabajo',
           'lentitud': 'Lentitud', 'recordatorios': 'Recordatorios', 'resumen': 'Resumen diario', 'jvcore': 'Preguntas de V.I.E.R.N.E.S. a la IA'}
# 3.0.4: preguntas por el buzón para la IA propia (solo memoria/herramientas locales).
JVQ = re.compile(r'^JV-CORE - PREGUNTAS - ([A-Za-z0-9_-]{1,40})\.txt$')
JVQ_MAX = 50; JVQ_LEN = 1000; JVQ_FILE = 64_000
INTERVAL = 600                 # 10 minutos
BACKOFF = (60, 300, 900)       # reintentos: 1, 5 y 15 minutos
MAX_EVENTS = 200
MAX_READ = 300_000             # bytes por mensaje leído
STABLE_S = 30                  # un archivo que Drive sigue escribiendo se lee en la próxima vuelta
CPU_LIMIT = 80
BUZON = 'J.A.R.V.I.S-VIERNES'
MSG = re.compile(r'MENSAJE\s*0*(\d{1,4})', re.I)
ZIPNAME = re.compile(r'JARVIS-VIERNES-[0-9][0-9A-Za-z._-]*?\.zip', re.I)
ANYZIP = re.compile(r'[0-9A-Za-z][0-9A-Za-z._-]*\.zip', re.I)  # 2.1.2: cualquier ZIP corta la asociación (p. ej. JV-CORE-GENERATIVO-0.1.2.zip)
NEAR = 400  # 2.1.2: el SHA-256 tiene que estar a menos de 400 caracteres de su nombre de ZIP
HEX64 = re.compile(r'\b[0-9a-f]{64}\b')
OFFER_EXT = {'.txt', '.eml', '.html', '.htm', '.md'}

# Checklist de prueba de la 3.0.1 en la Lenovo (el agente recuerda en qué paso quedó Gonza).
CHECKLIST = [
    ('c1', 'Título de la ventana y pie dicen J.A.R.V.I.S. – V.I.E.R.N.E.S. 3.1.3'),
    ('c2', '«hola» responde con la etiqueta «Memoria de J.A.R.V.I.S. – V.I.E.R.N.E.S. · …»'),
    ('c3', 'Con la lectura activada, la voz dice «Jarvis Viernes» sin deletrear'),
    ('c4', '«¿estás aprendiendo y guardando toda la información?» lo contesta la memoria (etiqueta «sobre mí»), no ChatGPT'),
    ('c5', 'El panel del agente muestra «Activo» y la carpeta del buzón encontrada'),
    ('c6', '«Revisar ahora»: aparece «Conocí el buzón…» y NO un aviso por cada mensaje viejo'),
    ('c7', 'Dejar un archivo nuevo de prueba en el buzón → «Mensaje NN nuevo» aparece UNA sola vez'),
    ('c8', 'Reiniciar J.A.R.V.I.S. – V.I.E.R.N.E.S.: el aviso no se repite'),
    ('c9', 'Apagar un interruptor (por ejemplo Lentitud): esa función queda «apagada» y el resto sigue'),
    ('c10', 'Agregar un recordatorio para dentro de 1 minuto y ver que aparece en la próxima revisión'),
    ('c11', 'Escribir «¿qué hay de nuevo?» → contesta el Agente con el resumen'),
    ('c12', 'Dictar una sola palabra: queda escrita pero NO se envía sola'),
    ('c13', 'Job Hunter y la memoria (Mongolia) siguen funcionando como en la 2.0.3'),
    ('c14', '3.0.4: CONECTAR_CLAUDE.bat termina con «V.I.E.R.N.E.S. quedó conectada con tu plan de Claude»'),
    ('c15', '3.0.4: elegir V.I.E.R.N.E.S. arriba, preguntar algo: contesta Claude y la nube dorada se mueve mientras piensa'),
    ('c16', '3.0.4: en el buzón aparece «JV-CORE - RESPUESTAS - …» cuando V.I.E.R.N.E.S. deja preguntas'),
    ('c17', '3.1.2: «↻ Reiniciar Jarvis» cierra y vuelve a abrir la ventana sola, sin reiniciar la PC'),
    ('c18', '3.1.2: cerrar la ventana y abrir el icono de nuevo: entra directo, sin «Cerrá la instancia anterior»'),
    ('c19', '3.1.2: «Conectar V.I.E.R.N.E.S.» → seguir la ventana negra → «Probar» dice «conectada»'),
    ('c20', '3.1.2: 🗣 Modo voz: «Jarvis, andá a Job Hunter» baja la pantalla hasta Job Hunter'),
    ('c21', '3.1.2: decir «mañana es viernes» NO hace nada; «Viernes, ¿qué hora es?» pregunta a V.I.E.R.N.E.S.'),
    ('c22', '3.1.2: en Importar, elegir un archivo EXAMEN avisa y no envía nada'),
]


def _now():
    return time.time()


def _fmt(t):
    return datetime.fromtimestamp(t).strftime('%d/%m %H:%M')


def _sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''): h.update(chunk)
    return h.hexdigest()


def buzon_candidates():
    """Las mismas ubicaciones de Google Drive para escritorio que usa el actualizador, pero la carpeta del buzón."""
    out = []
    if os.getenv('JV_BUZON_DIR'): out.append(Path(os.environ['JV_BUZON_DIR']))
    if os.name == 'nt':
        for letter in 'GHIJKLMNOPQRSTUVWXYZDEF':
            for mine in ('Mi unidad', 'My Drive'):
                out.append(Path(f'{letter}:/') / mine / BUZON)
    home = Path.home()
    for mine in ('Mi unidad', 'My Drive', 'Google Drive/Mi unidad', 'Google Drive/My Drive'):
        out.append(home / mine / BUZON)
    return out


def _title(name):
    stem = Path(name).stem
    stem = re.sub(r'^\s*BUZ[OÓ]N\s*-\s*', '', stem, flags=re.I)
    stem = re.sub(r'^MENSAJE\s*\d+\s*-\s*', '', stem, flags=re.I)
    stem = re.sub(r'^[\w.]+\s+para\s+[\w.]+\s*-\s*', '', stem, flags=re.I)  # «JARVIS para VIERNES - » ya va en el título
    return stem.strip()[:160]


def _from(name):
    n = name.upper().replace('.', '')
    if re.search(r'JARVIS\s+PARA\s+VIERNES', n): return 'de J.A.R.V.I.S.'
    if re.search(r'VIERNES\s+PARA\s+JARVIS', n): return 'de V.I.E.R.N.E.S.'
    if 'GONZA' in n: return 'de Gonza'
    return ''


def announced_shas(text):
    """{nombre del ZIP: {sha256…}}: cada SHA-256 se asocia al último nombre de ZIP que aparece antes en el texto.
    2.1.2 (VIERNES, revisión del 85): si el ZIP más cercano NO es de JARVIS-VIERNES (p. ej. JV-CORE-GENERATIVO-0.1.2.zip)
    o está lejos, el SHA no se asocia. Antes el SHA del Core quedaba pegado a JARVIS-VIERNES-2.1.1.zip → «conflicto» falso."""
    out = {}
    names = [(m.end(), m.group(0)) for m in ANYZIP.finditer(text)]
    for m in HEX64.finditer(text.lower()):
        prev = [(end, n) for end, n in names if end <= m.start()]
        if not prev: continue
        end, n = prev[-1]
        if ZIPNAME.fullmatch(n) and m.start() - end <= NEAR: out.setdefault(n.lower(), set()).add(m.group(0))
    return out


def _cpu_times():
    if os.name != 'nt': return None
    import ctypes
    from ctypes import wintypes
    idle, kernel, user = wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME()
    if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)): return None
    v = lambda f: (f.dwHighDateTime << 32) | f.dwLowDateTime
    return v(idle), v(kernel) + v(user)


def cpu_percent(sleep=1.0):
    a = _cpu_times()
    if a is None: return None
    time.sleep(sleep); b = _cpu_times()
    idle, total = b[0] - a[0], b[1] - a[1]
    return None if total <= 0 else round(100 * (1 - idle / total))


def top_processes(n=5):
    """Los programas que más CPU usan ahora (Windows). Sin dependencias: wmic; si no está, la lista queda vacía."""
    if os.name != 'nt': return []
    try:
        flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
        out = subprocess.run(['wmic', 'path', 'Win32_PerfFormattedData_PerfProc_Process', 'get', 'Name,PercentProcessorTime', '/format:csv'],
                             capture_output=True, text=True, timeout=20, creationflags=flags).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    cpus = os.cpu_count() or 1; rows = {}
    for line in out.splitlines():
        parts = [p.strip() for p in line.split(',')]
        if len(parts) < 3 or not parts[-1].isdigit(): continue
        name = re.sub(r'#\d+$', '', parts[-2])
        if name.lower() in ('_total', 'idle', 'system idle process'): continue
        rows[name] = rows.get(name, 0) + int(parts[-1])
    top = sorted(rows.items(), key=lambda x: -x[1])[:n]
    return [[k, round(v / cpus)] for k, v in top if v > 0]


class Idle(Exception):
    """La función no tiene con qué trabajar (por ejemplo, no hay carpeta OFERTAS). No es un error ni cuenta reintentos."""


class Agent:
    def __init__(self, data, vault=None, version='', jobs=None, find_update=None, buzon_dirs=None, ofertas_dirs=None, cpu=None, procs=None, clock=None, responder=None):
        self.data = Path(data); self.path = self.data / ('agente210.enc' if vault else 'agente210.json'); self.vault = vault
        self.version = version; self.jobs = jobs; self.find_update = find_update; self.responder = responder
        self._buzon_dirs = buzon_dirs; self._ofertas_dirs = ofertas_dirs
        self.cpu = cpu or cpu_percent; self.procs = procs or top_processes; self.clock = clock or _now
        self.lock = threading.RLock(); self.stop = threading.Event(); self.thread = None
        self.state = self._load()

    # ---------------------------------------------------------------- estado
    def _blank(self):
        return {'enabled': {f: True for f in FUNCS}, 'buzon_dir': None, 'ofertas_dir': None, 'files': {}, 'dups': [], 'anuncios': {},
                'zips': {}, 'ofertas': {}, 'events': [], 'reminders': [], 'checklist': {}, 'lentitud': [], 'cpu_high': False,
                'buzon_base': False, 'errors': {}, 'idle': {}, 'last_run': None, 'next_run': None, 'last_summary_day': None, 'last_check_day': None, 'jobs_warned': {}}

    def _load(self):
        st = self._blank()
        try:
            raw = self.path.read_text(encoding='utf-8')
            saved = json.loads(self.vault.open(raw, AAD)) if self.vault else json.loads(raw)
            if isinstance(saved, dict):
                for k, v in saved.items():
                    if k in st: st[k] = v
                for f in FUNCS: st['enabled'].setdefault(f, True)
        except (OSError, ValueError):
            pass
        return st

    def _save(self):
        from secure109 import atomic
        raw = json.dumps(self.state, ensure_ascii=False, separators=(',', ':')).encode()
        atomic(self.path, self.vault.seal(raw, AAD).encode() if self.vault else raw)

    def _event(self, func, title, text='', data=None, key=None):
        """key evita repetir el mismo aviso (por ejemplo, el mismo mensaje)."""
        if key and any(e.get('key') == key for e in self.state['events']): return None
        e = {'id': str(uuid.uuid4()), 'func': func, 'title': title[:200], 'text': text[:2000], 'time': self.clock(), 'estado': 'nuevo', 'data': data or {}, 'key': key}
        self.state['events'] = (self.state['events'] + [e])[-MAX_EVENTS:]
        return e

    # ---------------------------------------------------------------- carpetas
    def buzon_dir(self):
        if self.state.get('buzon_dir'):
            p = Path(self.state['buzon_dir'])
            return p if p.is_dir() else None
        for d in (self._buzon_dirs if self._buzon_dirs is not None else buzon_candidates()):
            try:
                if Path(d).is_dir(): return Path(d)
            except OSError:
                pass
        return None

    def ofertas_dir(self):
        cands = []
        if self.state.get('ofertas_dir'): cands.append(Path(self.state['ofertas_dir']))
        if self._ofertas_dirs is not None: cands += [Path(x) for x in self._ofertas_dirs]
        else:
            b = self.buzon_dir()
            if b: cands.append(b / 'OFERTAS')
            home = Path.home(); cands += [home / 'Desktop' / 'OFERTAS', home / 'Escritorio' / 'OFERTAS']
        for d in cands:
            try:
                if d.is_dir(): return d
            except OSError:
                pass
        return None

    # ---------------------------------------------------------------- funciones
    def do_buzon(self):
        d = self.buzon_dir()
        if d is None: raise RuntimeError('no encuentro la carpeta del buzón de Drive (elegila en el panel)')
        files = self.state['files']; first = not self.state.get('buzon_base'); now = self.clock(); nuevos = 0
        for p in sorted(d.iterdir(), key=lambda x: x.name):
            name = p.name
            if not p.is_file() or name.startswith(('~$', '.')) or name.lower().endswith(('.tmp', '.partial', '.crdownload')): continue
            m = MSG.search(name)
            if not m: continue
            st = p.stat()
            if now - st.st_mtime < STABLE_S: continue  # Drive todavía lo está sincronizando
            sig = [st.st_size, int(st.st_mtime)]; old = files.get(name)
            if old and old.get('sig') == sig: continue
            sha = _sha(p)
            if old and old.get('sha') == sha: old['sig'] = sig; continue
            num = int(m.group(1))
            files[name] = {'sig': sig, 'sha': sha, 'num': num, 'visto': now}
            if p.suffix.lower() in ('.txt', '.md'):
                try:
                    with open(p, 'rb') as f: text = f.read(MAX_READ).decode('utf-8', 'replace')
                    for z, hs in announced_shas(text).items():
                        self.state['anuncios'][z] = sorted(set(self.state['anuncios'].get(z, [])) | hs)[-10:]
                except OSError:
                    pass
            if not first:
                quien = _from(name)
                self._event('buzon', f'Mensaje {num} {"actualizado" if old else "nuevo"}' + (f' {quien}' if quien else ''),
                            _title(name) + '. Espera que lo leas.', {'num': num, 'archivo': name}, key=f'buzon:{name}:{sha}')
                nuevos += 1
        nums = {}
        for name, info in files.items(): nums.setdefault(info['num'], []).append(name)
        for num, names in sorted(nums.items()):
            if len(names) > 1 and num not in self.state['dups']:
                self.state['dups'].append(num)
                self._event('buzon', f'Número de mensaje repetido: {num}', 'Hay dos mensajes con el mismo número: ' + ' · '.join(names) + '. No elijo uno: revisalo vos.', {'num': num}, key=f'dup:{num}')
        if first:
            self.state['buzon_base'] = True
            ult = max(nums) if nums else None
            self._event('buzon', f'Conocí el buzón: {len(files)} mensajes', (f'El último es el {ult}. ' if ult else '') + 'Desde ahora te aviso solo los nuevos, una vez cada uno.', key='buzon:inicio')
        return nuevos

    def do_jvcore(self):
        """3.0.4: contesta las preguntas que V.I.E.R.N.E.S. deja en el buzón, solo con la memoria local."""
        if self.responder is None: raise Idle('la IA propia no está conectada al agente')
        d = self.buzon_dir()
        if d is None: raise RuntimeError('no encuentro la carpeta del buzón de Drive (elegila en el panel)')
        now = self.clock(); hechos = self.state.setdefault('jvcore', {}); n_arch = 0
        for p in sorted(d.iterdir(), key=lambda x: x.name):
            m = JVQ.match(p.name)
            if not m or not p.is_file(): continue
            tag = m.group(1); out = d / f'JV-CORE - RESPUESTAS - {tag}.txt'
            st = p.stat()
            if now - st.st_mtime < STABLE_S: continue  # Drive todavía lo está sincronizando
            sig = [st.st_size, int(st.st_mtime)]
            if hechos.get(tag) == sig or out.exists(): hechos[tag] = sig; continue
            if st.st_size > JVQ_FILE:
                hechos[tag] = sig
                self._event('jvcore', f'Preguntas «{tag}» demasiado largas', f'El archivo pasa de {JVQ_FILE // 1000} KB: no lo contesto.', key=f'jvq:{tag}:{sig}'); continue
            with open(p, 'rb') as f: text = f.read(JVQ_FILE).decode('utf-8', 'replace')
            preguntas = []
            for line in text.splitlines():
                line = line.strip()
                if not line or line.startswith('#'): continue
                if line[:2].upper() == 'P:': line = line[2:].strip()
                if line: preguntas.append(line[:JVQ_LEN])
            preguntas = preguntas[:JVQ_MAX]
            lineas = [f'# Respuestas de la IA propia de J.A.R.V.I.S. – V.I.E.R.N.E.S. ({self.version}) a «{p.name}»',
                      f'# {_fmt(now)} · solo memoria y herramientas locales; no se consultó ChatGPT, Claude ni Colab.', '']
            ok = 0
            for i, q in enumerate(preguntas, 1):
                try:
                    res = self.responder(q)
                except TimeoutError:
                    raise Idle('hay una consulta en curso; contesto en la próxima revisión')
                except Exception as e:
                    res = None; err = e.__class__.__name__
                else:
                    err = None
                if isinstance(res, tuple) and len(res) == 2 and isinstance(res[0], str) and res[0].strip():
                    resp, origen = res[0].strip(), str(res[1] or '')
                    ok += 1
                else:
                    resp, origen = ('(error al consultar: ' + err + ')' if err else '(sin respuesta aprobada en la memoria)'), ''
                resp = ' '.join(resp.split())[:4000]
                lineas += [f'P{i}: {q}', f'R{i}: {resp}' + (f'  [{origen}]' if origen else ''), '']
            if not preguntas: lineas.append('(no encontré preguntas: escribí una por renglón, opcionalmente con «P:» adelante)')
            tmp = d / f'.JV-CORE - RESPUESTAS - {tag}.{uuid.uuid4().hex}.tmp'
            try:
                with open(tmp, 'x', encoding='utf-8', newline='\n') as f: f.write('\n'.join(lineas) + '\n')
                try: os.link(tmp, out)  # no pisa una respuesta que haya aparecido mientras tanto
                except FileExistsError: pass
                except OSError:
                    if not out.exists(): os.replace(tmp, out)
            finally:
                try: tmp.unlink()
                except OSError: pass
            hechos[tag] = sig; n_arch += 1
            self._event('jvcore', f'Contesté las preguntas «{tag}»', f'{ok} de {len(preguntas)} con la memoria local. Quedó «{out.name}» en el buzón.', {'archivo': out.name}, key=f'jvq:{tag}:{sig}')
        if len(hechos) > 500:
            for k in list(hechos)[:len(hechos) - 500]: hechos.pop(k, None)
        return n_arch

    def next_number(self):
        nums = [i['num'] for i in self.state['files'].values()]
        return max(nums) + 1 if nums else None

    def do_actualizaciones(self):
        if not self.find_update: raise Idle('actualizador no disponible en este modo')
        best, _rejected = self.find_update()
        if not best: return 0
        name = best['name']; sha = best['sha256']; known = self.state['zips'].get(name)
        anunciados = set(self.state['anuncios'].get(name.lower(), []))
        estado = ('conflicto' if len(anunciados) > 1 else
                  'coincide' if sha in anunciados else 'NO COINCIDE' if anunciados else 'sin anuncio')
        if known and known.get('sha') == sha and known.get('estado') == estado: return 0
        self.state['zips'][name] = {'sha': sha, 'version': best['version'], 'estado': estado, 'time': self.clock()}
        # Retirar avisos anteriores de este paquete: el estado puede cambiar al llegar el anuncio.
        for e in self.state['events']:
            if e['func'] in ('actualizaciones', 'indice') and (e.get('data', {}).get('archivo') == name or
                    str(e.get('key') or '').startswith((f'zip:{name}:', f'indice:{name}:'))):
                e['estado'] = 'descartado'
                e['key'] = None
        data = {'version': best['version'], 'archivo': name, 'sha256': sha, 'estado': estado}
        if estado in ('NO COINCIDE', 'conflicto'):
            txt = ('Hay varios SHA-256 anunciados para el mismo ZIP. Revisar y publicar una versión inequívoca.'
                   if estado == 'conflicto' else 'El ZIP no es el que anunció el buzón. No se ofrece instalar.')
            self._event('actualizaciones', f'⚠ {name}: {estado.upper()}', txt, data, key=f'zip:{name}:{sha}:{estado}')
        elif estado == 'sin anuncio':
            self._event('actualizaciones', f'Versión {best["version"]}: pendiente de verificar',
                        'El buzón todavía no anunció su SHA-256. Compará el hash por un canal confiable antes de aprobar.',
                        data, key=f'zip:{name}:{sha}:{estado}')
        else:
            self._event('actualizaciones', f'Versión {best["version"]} lista para instalar',
                        'SHA-256 ✔ coincide con el buzón. Listo para instalar con aprobación local; el hash no prueba autoría.',
                        data, key=f'zip:{name}:{sha}:{estado}')
            if self.state['enabled'].get('indice', True):
                self._event('indice', f'Borrador del índice para la {best["version"]}', self.index_draft(best, estado), data, key=f'indice:{name}:{sha}:{estado}')
        return 1

    def index_draft(self, info, estado):
        hoy = datetime.fromtimestamp(self.clock()).strftime('%d/%m/%Y')
        return (f'{info["version"]} — {hoy} — (autor)\nBase: {self.version}\nQué aportó: (completar)\nCorrecciones: (completar)\nQué heredó: todo lo de {self.version}\n'
                f'ZIP: {info["name"]} (enlace del buzón)\nSHA-256: {info["sha256"]} ({estado})\nPruebas automatizadas: (completar)\nResultado en la Lenovo: pendiente\nPendientes: (completar)')

    def blocked_zip(self, name, sha):
        """True si el buzón anunció otro SHA-256 para ese ZIP: el servidor no lo instala."""
        anunciados = self.state['anuncios'].get(str(name).lower(), [])
        return bool(anunciados) and (len(set(anunciados)) > 1 or sha not in anunciados)

    def do_ofertas(self):
        d = self.ofertas_dir()
        if d is None: raise Idle('sin carpeta OFERTAS (opcional: creala dentro del buzón o en el Escritorio)')
        if not self.jobs: raise Idle('Job Hunter no disponible')
        prof = self.jobs.profile()
        if not prof.get('confirmado'):
            self._event('ofertas', 'Ofertas: falta confirmar tu perfil', 'Confirmá tu perfil en Job Hunter para que pueda calcular la compatibilidad.', key='ofertas:sin-perfil')
            return 0
        import jobhunter202 as jh
        seen = self.state['ofertas']; nuevas = []
        for p in sorted(d.iterdir(), key=lambda x: x.name):
            if not p.is_file() or p.suffix.lower() not in OFFER_EXT or p.name.startswith(('~$', '.')): continue
            if self.clock() - p.stat().st_mtime < STABLE_S: continue
            sha = _sha(p)
            if seen.get(p.name, {}).get('sha') == sha: continue
            with open(p, 'rb') as f: text = f.read(MAX_READ).decode('utf-8', 'replace')
            if p.suffix.lower() in ('.html', '.htm'): text = re.sub(r'<[^>]+>', ' ', text)
            text = re.sub(r'[ \t]+', ' ', text).strip()
            if len(text) < 40: continue
            an = jh.analyze(prof['perfil'], text)
            titulo = next((l.strip() for l in text.splitlines() if l.strip()), p.stem)[:120]
            seen[p.name] = {'sha': sha, 'score': an['score'], 'titulo': titulo, 'time': self.clock()}
            nuevas.append((an['score'], titulo, p.name, text[:6000]))
        if len(seen) > 300:
            for k in sorted(seen, key=lambda k: seen[k]['time'])[:-300]: seen.pop(k)
        if nuevas:
            nuevas.sort(key=lambda x: -x[0])
            self._event('ofertas', f'{len(nuevas)} oferta{"s" if len(nuevas) > 1 else ""} nueva{"s" if len(nuevas) > 1 else ""} (la mejor: {nuevas[0][0]}%)',
                        '\n'.join(f'{s}% {t}' for s, t, _, _ in nuevas[:5]) + '\nPostularte sigue siendo decisión tuya.',
                        {'ofertas': [{'score': s, 'titulo': t, 'archivo': n, 'texto': x} for s, t, n, x in nuevas[:5]]})
        return len(nuevas)

    def do_lentitud(self):
        c1 = self.cpu()
        if c1 is None: raise Idle('la medición de CPU funciona solo en Windows')
        if c1 < CPU_LIMIT: self.state['cpu_high'] = False; return c1
        c2 = self.cpu()
        if c2 is None or c2 < CPU_LIMIT: return c1
        top = self.procs(); now = self.clock()
        self.state['lentitud'] = [x for x in self.state['lentitud'] if now - x['time'] < 7 * 86400][-299:] + [{'time': now, 'cpu': max(c1, c2), 'top': top}]
        last_warn = max((e['time'] for e in self.state['events'] if e['func'] == 'lentitud'), default=0)
        if now - last_warn > 3600:
            detalle = ', '.join(f'{n} ({p}%)' for n, p in top) or 'no pude leer la lista de programas'
            self._event('lentitud', f'Lentitud {datetime.fromtimestamp(now).strftime("%H:%M")}: CPU al {max(c1, c2)}%', 'Lo que más consumía: ' + detalle + '.')
        self.state['cpu_high'] = True
        return max(c1, c2)

    def do_recordatorios(self):
        now = self.clock(); n = 0
        for r in self.state['reminders']:
            if not r.get('hecho') and not r.get('avisado') and r['cuando'] <= now:
                r['avisado'] = now; n += 1
                self._event('recordatorios', 'Recordatorio', r['texto'], {'reminder': r['id']}, key='rec:' + r['id'])
        if self.jobs:
            try:
                for a in self.jobs.listing():
                    if a['estado'] == 'pendiente de aprobación' and now - a['creada'] > 3 * 86400:
                        last = self.state['jobs_warned'].get(a['id'], 0)
                        if now - last > 3 * 86400:
                            self.state['jobs_warned'][a['id']] = now; n += 1
                            self._event('recordatorios', 'Postulación esperando tu aprobación', f'{a["empresa"]} · {a["puesto"]} espera desde el {_fmt(a["creada"])}.', {'job': a['id']})
            except (KeyError, TypeError, ValueError):
                pass
        day = datetime.fromtimestamp(now).strftime('%Y-%m-%d'); paso = self.checklist_next()
        if paso and self.state['checklist'] and self.state.get('last_check_day') != day:
            self.state['last_check_day'] = day; n += 1
            self._event('recordatorios', 'Checklist 3.0.1', f'Te quedaste en el paso {paso[0]}: {paso[1]}', key=f'check:{day}')
        return n

    def do_resumen(self):
        now = self.clock(); day = datetime.fromtimestamp(now).strftime('%Y-%m-%d')
        if self.state.get('last_summary_day') == day: return 0
        self.state['last_summary_day'] = day
        self._event('resumen', 'Resumen del día', self.summary_text(), key='resumen:' + day)
        return 1

    # ---------------------------------------------------------------- textos
    def checklist_next(self):
        done = self.state['checklist']
        for i, (cid, text) in enumerate(CHECKLIST, 1):
            if not done.get(cid): return (i, text)
        return None

    def summary_text(self):
        with self.lock:
            now = self.clock(); ev = [e for e in self.state['events'] if e['estado'] == 'nuevo' and now - e['time'] < 86400 and e['func'] != 'resumen']
            cnt = lambda f: sum(1 for e in ev if e['func'] == f)
            parts = []
            if cnt('buzon'): parts.append(f'{cnt("buzon")} aviso{"s" if cnt("buzon") > 1 else ""} del buzón')
            ups = [e for e in ev if e['func'] == 'actualizaciones']
            if ups: parts.append(ups[-1]['title'].lower())
            if cnt('ofertas'): parts.append('ofertas de trabajo nuevas')
            if cnt('lentitud'): parts.append('la PC estuvo lenta')
            if cnt('recordatorios'): parts.append(f'{cnt("recordatorios")} recordatorio{"s" if cnt("recordatorios") > 1 else ""}')
            paso = self.checklist_next() if self.state['checklist'] else None
            txt = ('Novedades de las últimas 24 h: ' + '; '.join(parts) + '.') if parts else 'Sin novedades en las últimas 24 h.'
            if paso: txt += f' Checklist 3.0.1: seguís en el paso {paso[0]}.'
            nn = self.next_number()
            if nn: txt += f' Próximo número libre del buzón: {nn}.'
            return txt

    # ---------------------------------------------------------------- ciclo
    def run_once(self, only=None, force=False):
        with self.lock:
            now = self.clock(); res = {}
            for f in FUNCS:
                if only and f not in only: continue
                if f == 'indice': continue  # lo hace «actualizaciones» cuando verifica un ZIP
                if not self.state['enabled'].get(f, True): res[f] = 'apagada'; continue
                err = self.state['errors'].get(f)
                if err and err.get('until', 0) > now and not (only or force): res[f] = 'esperando reintento'; continue
                try:
                    getattr(self, 'do_' + f)(); self.state['errors'].pop(f, None); self.state['idle'].pop(f, None); res[f] = 'ok'
                except Idle as e:
                    self.state['errors'].pop(f, None); self.state['idle'][f] = str(e); res[f] = 'en espera: ' + str(e)
                except Exception as e:  # cada función falla sola, sin frenar a las demás
                    n = (err or {}).get('count', 0) + 1; msg = str(e)[:200] or e.__class__.__name__
                    self.state['errors'][f] = {'count': n, 'msg': msg, 'until': now + BACKOFF[min(n, len(BACKOFF)) - 1], 'bloqueado': n >= len(BACKOFF)}
                    res[f] = ('BLOQUEADO: ' if n >= len(BACKOFF) else 'error: ') + msg
            self.state['last_run'] = now; self.state['next_run'] = now + INTERVAL
            self._save()
            return res

    def start(self, first_delay=20):
        def loop():
            if self.stop.wait(first_delay): return
            while True:
                try: self.run_once()
                except Exception: pass
                if self.stop.wait(INTERVAL): return
        self.thread = threading.Thread(target=loop, name='agente210', daemon=True); self.thread.start()

    # ---------------------------------------------------------------- acciones de Gonza
    def toggle(self, func, on):
        if func not in FUNCS or type(on) is not bool: raise ValueError('Función inválida.')
        with self.lock:
            self.state['enabled'][func] = on
            if on: self.state['errors'].pop(func, None)
            self._save()

    def mark(self, ident, estado):
        if estado not in ('leido', 'descartado'): raise ValueError('Estado inválido.')
        with self.lock:
            for e in self.state['events']:
                if e['id'] == ident: e['estado'] = estado; self._save(); return True
        raise ValueError('Aviso inexistente.')

    def mark_all(self):
        with self.lock:
            for e in self.state['events']:
                if e['estado'] == 'nuevo': e['estado'] = 'leido'
            self._save()

    def set_dir(self, kind, path):
        if kind not in ('buzon', 'ofertas'): raise ValueError('Carpeta inválida.')
        path = (path or '').strip().strip('"')
        with self.lock:
            if not path: self.state[kind + '_dir'] = None
            else:
                p = Path(path)
                if not p.is_absolute() or not p.is_dir(): raise ValueError('Esa carpeta no existe en esta PC.')
                if kind == 'buzon' and self.state.get('buzon_dir') != str(p): self.state['files'] = {}; self.state['dups'] = []; self.state['buzon_base'] = False
                self.state[kind + '_dir'] = str(p)
            self.state['errors'].pop(kind, None); self._save()

    def add_reminder(self, texto, cuando):
        texto = (texto or '').strip()
        if not 1 <= len(texto) <= 300: raise ValueError('Escribí el recordatorio (hasta 300 caracteres).')
        try: t = datetime.fromisoformat(str(cuando)).timestamp()
        except ValueError: raise ValueError('Fecha u hora inválida.') from None
        with self.lock:
            r = {'id': str(uuid.uuid4()), 'texto': texto, 'cuando': t, 'hecho': False}
            self.state['reminders'] = [x for x in self.state['reminders'] if not x.get('hecho')][-49:] + [r]; self._save(); return r

    def done_reminder(self, ident):
        with self.lock:
            for r in self.state['reminders']:
                if r['id'] == ident: r['hecho'] = True; self._save(); return True
        raise ValueError('Recordatorio inexistente.')

    def check_step(self, cid, done):
        if cid not in dict(CHECKLIST) or type(done) is not bool: raise ValueError('Paso inválido.')
        with self.lock:
            if done: self.state['checklist'][cid] = self.clock()
            else: self.state['checklist'].pop(cid, None)
            self._save()

    def view(self):
        with self.lock:
            st = self.state; now = self.clock(); status = {}
            for f in FUNCS:
                err = st['errors'].get(f)
                if not st['enabled'].get(f, True): status[f] = 'apagada'
                elif err: status[f] = ('BLOQUEADO: ' if err.get('bloqueado') else 'reintentando: ') + err['msg']
                elif st['idle'].get(f): status[f] = 'en espera: ' + st['idle'][f]
                else: status[f] = 'ok'
            b = self.buzon_dir(); o = self.ofertas_dir()
            return {'enabled': True, 'nombre': NOMBRE, 'funcs': [{'id': f, 'titulo': TITULOS[f], 'on': st['enabled'].get(f, True), 'estado': status[f]} for f in FUNCS],
                    'last_run': st['last_run'], 'next_run': st['next_run'], 'activo': bool(self.thread and self.thread.is_alive()),
                    'buzon_dir': str(b) if b else None, 'ofertas_dir': str(o) if o else None, 'mensajes': len(st['files']), 'proximo_numero': self.next_number(),
                    'events': [e for e in st['events'] if e['estado'] != 'descartado'][-40:][::-1], 'nuevos': sum(1 for e in st['events'] if e['estado'] == 'nuevo'),
                    'reminders': [r for r in st['reminders'] if not r.get('hecho')],
                    'checklist': [{'id': c, 'n': i, 'texto': t, 'hecho': bool(st['checklist'].get(c))} for i, (c, t) in enumerate(CHECKLIST, 1)],
                    'lentitud': st['lentitud'][-5:][::-1], 'resumen': self.summary_text(), 'now': now}
