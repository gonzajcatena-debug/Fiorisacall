"""Job Hunter (2.0.2, VIERNES) — módulo aislado dentro de JARVIS-VIERNES. MODO PRÁCTICA: nunca envía postulaciones reales.

Flujo: perfil maestro (CV real de Gonza, cifrado) → vacante (texto + URL) → análisis (coincidencias, brechas, idioma, ATS visible)
→ CV adaptado (solo con datos verificados del perfil: reordena y destaca, NUNCA inventa) → postulación con campos del formulario
→ GATE: Gonza aprueba esa versión exacta (huella SHA-256 del contenido); cualquier cambio invalida la aprobación
→ «enviar» (en rc1 solo simulación, y solo si está aprobada) → seguimiento.
Aprende: las respuestas de formulario que Gonza aprueba se reutilizan; sus decisiones (aprobar/rechazar) ajustan el puntaje de las
palabras de las vacantes. Todo cifrado en la carpeta de datos de la PC; nada de esto va a Drive ni a los logs.
"""
import hashlib, json, re, threading, time, unicodedata, uuid
from pathlib import Path
from secure109 import atomic, canon

AAD = b'jv-jobhunter-202'
STATES = ('detectada', 'analizada', 'borrador', 'pendiente de aprobación', 'aprobada', 'enviada (simulación)', 'rechazada', 'error', 'respuesta')

def plain(s):
    return ''.join(c for c in unicodedata.normalize('NFKD', s.lower()) if not unicodedata.combining(c))
def words(s):
    return re.findall(r'[a-z0-9][a-z0-9+#./-]*', plain(s))

# ---------------------------------------------------------------- perfil maestro
SECTION = re.compile(r'^\s*(PERFIL PROFESIONAL|PERFIL|RESUMEN|EXPERIENCIA PROFESIONAL|EXPERIENCIA LABORAL|EXPERIENCIA|FORMACI[OÓ]N ACAD[EÉ]MICA|FORMACI[OÓ]N|EDUCACI[OÓ]N|CURSOS Y CERTIFICACIONES|CURSOS|CERTIFICACIONES|IDIOMAS|COMPETENCIAS CLAVE|COMPETENCIAS|HABILIDADES)\b(.*)$')
KEYS = {'PERFIL': 'perfil', 'RESUMEN': 'perfil', 'EXPERIENCIA': 'experiencia', 'FORMACI': 'formacion', 'EDUCACI': 'formacion', 'CURSOS': 'cursos',
        'CERTIFICACIONES': 'cursos', 'IDIOMAS': 'idiomas', 'COMPETENCIAS': 'competencias', 'HABILIDADES': 'competencias'}
JOB = re.compile(r'^\s*(?P<empresa>[^—–\-|]+?)\s*[—–\-|]\s*(?P<rol>.+?)\s{2,}(?P<desde>(?:19|20)\d\d)\s*[–\-—]\s*(?P<hasta>(?:19|20)\d\d|actualidad|presente|hoy)\s*$', re.I)
EMAIL = re.compile(r'[\w.+-]+@[\w-]+\.[\w.]+'); PHONE = re.compile(r'\+?\d[\d\s-]{7,}\d')

def parse_cv(text):
    """Convierte el texto de un CV (secciones en mayúsculas, como el de Gonza) en un perfil estructurado para CONFIRMAR.
    Soporta texto en una columna y en dos columnas (como sale de un PDF). Lo que no se reconoce queda en «sin_clasificar»."""
    lines = [l.rstrip() for l in text.replace('\r', '').replace('\t', '    ').split('\n')]
    prof = {'nombre': '', 'contacto': {}, 'perfil': '', 'experiencia': [], 'formacion': [], 'cursos': [], 'idiomas': [], 'competencias': [], 'sin_clasificar': []}
    first_sec = next((i for i, l in enumerate(lines) if SECTION.match(l.strip())), len(lines))
    head = [l.strip() for l in lines[:first_sec] if l.strip()]
    if head: prof['nombre'] = head[0].title() if head[0].isupper() else head[0]
    for l in head[1:]:
        for part in [x.strip() for x in l.split('|')]:
            if EMAIL.search(part): prof['contacto']['email'] = EMAIL.search(part).group(0)
            elif PHONE.search(part): prof['contacto']['telefono'] = PHONE.search(part).group(0).strip()
            elif part and 'ubicacion' not in prof['contacto']: prof['contacto']['ubicacion'] = part
    state = {'sec': None, 'job': None}
    def section_of(c):
        m = SECTION.match(c.strip())
        return (next(v for k, v in KEYS.items() if m.group(1).upper().startswith(k)), m.group(2).strip()) if m else (None, None)
    def feed(sec, c, job_holder):
        c = c.strip()
        if not c: return
        if sec == 'perfil': prof['perfil'] = (prof['perfil'] + ' ' + c).strip()
        elif sec == 'experiencia':
            jm = JOB.match(c)
            if jm:
                job = {k: jm.group(k).strip() for k in ('empresa', 'rol', 'desde', 'hasta')}; job['logros'] = []; prof['experiencia'].append(job); job_holder['job'] = job
            elif job_holder.get('job') is not None:
                job = job_holder['job']; b = c.lstrip('▪•-*· ').strip()
                if c[:1] in '▪•-*·' or not job['logros']: job['logros'].append(b)
                else: job['logros'][-1] += ' ' + b
            else: prof['sin_clasificar'].append(c)
        elif sec == 'competencias': prof['competencias'] += [x.strip() for x in re.split(r'\s*[•·|;]\s*', c) if x.strip()]
        elif sec in ('formacion', 'cursos', 'idiomas'):
            b = c.lstrip('▪•-*· ').strip(); lst = prof[sec]
            if lst and c[:1] not in '▪•-*·' and sec != 'idiomas' and (lst[-1].rstrip().endswith(',') or b[:1].islower() or b[:1].isdigit()): lst[-1] += ' ' + b
            else: lst.append(b)
        else: prof['sin_clasificar'].append(c)
    cols = None  # (posición de la 2.ª columna, sección izquierda, sección derecha)
    holder = {'job': None}
    for raw in lines[first_sec:]:
        if not raw.strip(): continue
        heads = [(m.start(), m.group(0)) for m in re.finditer(r'(?<!\S)(PERFIL PROFESIONAL|EXPERIENCIA PROFESIONAL|EXPERIENCIA LABORAL|FORMACI[OÓ]N ACAD[EÉ]MICA|FORMACI[OÓ]N|EDUCACI[OÓ]N|CURSOS Y CERTIFICACIONES|CURSOS|CERTIFICACIONES|IDIOMAS|COMPETENCIAS CLAVE|COMPETENCIAS|HABILIDADES)(?!\S)', raw)]
        if len(heads) >= 2 and heads[1][0] - heads[0][0] > 20:  # encabezado de dos columnas
            cols = [heads[1][0], section_of(heads[0][1])[0], section_of(heads[1][1])[0]]; continue
        if cols:
            sec0, _ = section_of(raw) if raw[:1].strip() else (None, None)
            if sec0 and sec0 not in ('formacion', 'cursos', 'idiomas'): cols = None
            else:
                left, right = raw[:cols[0] - 2], raw[cols[0] - 2:]
                if left.strip():
                    sl, rest = section_of(left)
                    if sl: cols[1] = sl; left = rest or ''
                    feed(cols[1], left, holder)
                if right.strip():
                    sr, rest = section_of(right)
                    if sr: cols[2] = sr; right = rest or ''
                    feed(cols[2], right, holder)
                continue
        sec, rest = section_of(raw)
        if sec:
            state['sec'] = sec; holder['job'] = None
            if rest: feed(sec, rest, holder)
            continue
        feed(state['sec'], raw, holder)
    return prof

def profile_text(p):
    return ' '.join([p.get('perfil', ''), ' '.join(p.get('competencias', [])), ' '.join(p.get('cursos', [])), ' '.join(p.get('formacion', [])), ' '.join(p.get('idiomas', []))] +
                    [' '.join([j.get('rol', ''), j.get('empresa', '')] + j.get('logros', [])) for j in p.get('experiencia', [])])

# ---------------------------------------------------------------- vacantes
STOP = set('a al algo con como de del el en entre es esta este for la las lo los o of on para por que se sin su sus the to un una y with and in our you your we will be are is as at an or nos'.split())
ATS = {'myworkdayjobs': 'Workday', 'workday': 'Workday', 'greenhouse.io': 'Greenhouse', 'lever.co': 'Lever', 'smartrecruiters': 'SmartRecruiters', 'bamboohr': 'BambooHR',
       'successfactors': 'SAP SuccessFactors', 'taleo': 'Oracle Taleo', 'icims': 'iCIMS', 'gupy': 'Gupy', 'computrabajo': 'Computrabajo', 'bumeran': 'Bumeran',
       'zonajobs': 'ZonaJobs', 'linkedin.com/jobs': 'LinkedIn (postulación por LinkedIn)', 'jobvite': 'Jobvite', 'teamtailor': 'Teamtailor', 'recruitee': 'Recruitee'}
PRIORITY = ['ups', 'energia', 'critica', 'data', 'center', 'mantenimiento', 'servicio', 'tecnico', 'field', 'service', 'posventa', 'soporte', 'industrial',
            'coordinador', 'supervisor', 'infraestructura', 'tableros', 'electrico', 'comercial', 'cuentas', 'b2b', 'contratos']
SYN = {'ups': ['ups', 'sai', 'uninterruptible'], 'mantenimiento': ['mantenimiento', 'maintenance'], 'tecnico': ['tecnico', 'technician', 'technical'],
       'servicio': ['servicio', 'servicios', 'service', 'services'], 'electrico': ['electrico', 'electricos', 'electrica', 'electrical'], 'ventas': ['venta', 'ventas', 'sales', 'comercial'],
       'cuentas': ['cuentas', 'accounts', 'account', 'kam'], 'energia': ['energia', 'power', 'energy'], 'tableros': ['tableros', 'switchgear', 'panels'], 'contratos': ['contratos', 'contracts', 'sla']}

def detect_language(text):
    w = words(text); en = sum(x in {'the', 'and', 'with', 'you', 'our', 'experience', 'skills', 'requirements', 'we', 'will'} for x in w)
    es = sum(x in {'el', 'la', 'con', 'para', 'experiencia', 'requisitos', 'conocimientos', 'buscamos', 'nos', 'de'} for x in w)
    return 'en' if en > es else 'es'

def detect_ats(url, text=''):
    s = plain((url or '') + ' ' + text[:4000])
    for k, v in ATS.items():
        if k in s: return v
    return 'desconocido'

def canonical(w):
    for k, alts in SYN.items():
        if w in alts: return k
    return w

def keywords(text, n=30):
    cnt = {}
    for w in words(text):
        if len(w) < 3 or w in STOP or w.isdigit(): continue
        cnt[canonical(w)] = cnt.get(canonical(w), 0) + 1
    return [w for w, _ in sorted(cnt.items(), key=lambda kv: (-kv[1] - (2 if kv[0] in PRIORITY else 0), kv[0]))[:n]]

def analyze(profile, vacancy_text, url='', learned=None):
    learned = learned or {}
    kw = keywords(vacancy_text); have = {canonical(w) for w in words(profile_text(profile))}
    match = [k for k in kw if k in have]; gaps = [k for k in kw if k not in have]
    base = len(match) / max(1, len(kw))
    prio = sum(1 for k in match if k in PRIORITY) / max(1, sum(1 for k in kw if k in PRIORITY) or 1)
    adj = sum(learned.get(k, 0) for k in kw) / max(1, len(kw))  # aprendido de aprobaciones/rechazos de Gonza
    score = max(0, min(100, round(100 * (0.6 * base + 0.4 * prio) + 25 * adj)))
    sal = re.search(r'(\$|usd|ars|u\$s)\s?[\d.,]+', plain(vacancy_text))
    return {'score': score, 'coincidencias': match[:15], 'brechas': gaps[:12], 'idioma': detect_language(vacancy_text), 'ats': detect_ats(url, vacancy_text),
            'salario': sal.group(0) if sal else 'no informado (no se descarta)', 'motivo': f'{len(match)} de {len(kw)} palabras clave del aviso están en tu perfil.'}

# ---------------------------------------------------------------- CV adaptado (solo datos reales)
def tailor(profile, analysis):
    """Reordena y destaca contenido VERDADERO del perfil según el aviso. No agrega experiencia, títulos ni habilidades."""
    rel = set(analysis['coincidencias'])
    def r(s): return sum(1 for w in words(s) if canonical(w) in rel)
    comps = sorted(profile.get('competencias', []), key=lambda c: -r(c))
    exp = [{**j, 'logros': sorted(j.get('logros', []), key=lambda b: -r(b))} for j in profile.get('experiencia', [])]
    cv = {'nombre': profile.get('nombre', ''), 'contacto': profile.get('contacto', {}), 'perfil': profile.get('perfil', ''), 'experiencia': exp,
          'formacion': profile.get('formacion', []), 'cursos': profile.get('cursos', []), 'idiomas': profile.get('idiomas', []), 'competencias': comps,
          'idioma': analysis['idioma']}
    return cv

def cv_diff(profile, cv):
    """Diferencias respecto del CV maestro: solo orden y énfasis. Si apareciera texto nuevo, se marca como ALERTA."""
    out = []
    if cv['competencias'] != profile.get('competencias', []): out.append('Competencias reordenadas: primero las que pide el aviso.')
    for a, b in zip(profile.get('experiencia', []), cv['experiencia']):
        if a.get('logros') != b.get('logros'): out.append(f"{b.get('empresa', '')}: logros reordenados por relevancia.")
    master = plain(json.dumps(profile, ensure_ascii=False)); new = []
    for s in [cv['perfil']] + cv['competencias'] + [x for j in cv['experiencia'] for x in j['logros']]:
        if plain(s) not in master: new.append(s)
    if new: out.append('ALERTA: texto que no está en el CV maestro: ' + ' | '.join(new[:3]))
    return out or ['Sin cambios: es el CV maestro.']

def cv_lines(cv):
    """CV en texto plano, formato ATS simple: una columna, secciones claras, sin tablas ni íconos."""
    en = cv.get('idioma') == 'en'
    T = {'perfil': 'PROFESSIONAL SUMMARY' if en else 'PERFIL PROFESIONAL', 'exp': 'EXPERIENCE' if en else 'EXPERIENCIA PROFESIONAL',
         'form': 'EDUCATION' if en else 'FORMACIÓN', 'cursos': 'TRAINING AND CERTIFICATIONS' if en else 'CURSOS Y CERTIFICACIONES',
         'idiomas': 'LANGUAGES' if en else 'IDIOMAS', 'comp': 'KEY SKILLS' if en else 'COMPETENCIAS CLAVE'}
    c = cv['contacto']; L = [('h1', cv['nombre'].upper()), ('p', ' | '.join(x for x in (c.get('ubicacion'), c.get('telefono'), c.get('email')) if x))]
    L += [('h2', T['perfil']), ('p', cv['perfil']), ('h2', T['comp']), ('p', ' • '.join(cv['competencias'])), ('h2', T['exp'])]
    for j in cv['experiencia']:
        L.append(('h3', f"{j['empresa']} — {j['rol']} ({j['desde']} – {j['hasta']})"))
        L += [('li', b) for b in j['logros']]
    for key, sec in (('form', 'formacion'), ('cursos', 'cursos'), ('idiomas', 'idiomas')):
        if cv[sec]: L.append(('h2', T[key])); L += [('li', x) for x in cv[sec]]
    return L

def export_docx(cv):
    """DOCX mínimo y válido (sin dependencias): una columna, estilos simples, texto seleccionable."""
    import io, zipfile
    from xml.sax.saxutils import escape
    def run(t, b=False, sz=22): return f'<w:r><w:rPr>{"<w:b/>" if b else ""}<w:sz w:val="{sz}"/></w:rPr><w:t xml:space="preserve">{escape(t)}</w:t></w:r>'
    body = []
    for kind, t in cv_lines(cv):
        if kind == 'h1': body.append(f'<w:p><w:pPr><w:jc w:val="center"/></w:pPr>{run(t, True, 32)}</w:p>')
        elif kind == 'h2': body.append(f'<w:p><w:pPr><w:spacing w:before="200"/></w:pPr>{run(t, True, 24)}</w:p>')
        elif kind == 'h3': body.append(f'<w:p>{run(t, True)}</w:p>')
        elif kind == 'li': body.append(f'<w:p><w:pPr><w:ind w:left="360"/></w:pPr>{run("- " + t)}</w:p>')
        else: body.append(f'<w:p>{run(t)}</w:p>')
    doc = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
           + ''.join(body) + '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1000" w:right="1000" w:bottom="1000" w:left="1000"/></w:sectPr></w:body></w:document>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        z.writestr('_rels/.rels', '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr('word/document.xml', doc)
    return buf.getvalue()

def export_pdf(cv):
    """PDF mínimo con texto real (seleccionable y legible por ATS), Helvetica, codificación WinAnsi (tildes y ñ). Sin dependencias."""
    import textwrap
    def enc(s):
        b = s.replace('•', '-').replace('—', '-').replace('–', '-').replace('▪', '-').encode('cp1252', 'replace')
        return b.replace(b'\\', b'\\\\').replace(b'(', b'\\(').replace(b')', b'\\)')
    pages = []; ops = []; y = 800
    def newpage():
        nonlocal ops, y
        if ops: pages.append(b'\n'.join(ops))
        ops = []; y = 800
    for kind, t in cv_lines(cv):
        size, font, width, indent = {'h1': (15, 'F2', 60, 0), 'h2': (11.5, 'F2', 85, 0), 'h3': (10.5, 'F2', 90, 0), 'li': (10, 'F1', 92, 12)}.get(kind, (10, 'F1', 98, 0))
        if kind == 'h2': y -= 8
        for i, part in enumerate(textwrap.wrap(('- ' if kind == 'li' else '') + t, width) or ['']):
            if y < 50: newpage()
            x = 50 + (indent if (kind == 'li' and i > 0) else 0) + (0 if kind != 'h1' else 120)
            ops.append(b'BT /' + font.encode() + b' ' + str(size).encode() + b' Tf ' + f'{x} {y}'.encode() + b' Td (' + enc(part) + b') Tj ET'); y -= size + 4
    newpage()
    objs = [b'<< /Type /Catalog /Pages 2 0 R >>', None, b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>',
            b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>']
    kids = []
    for content in pages:
        objs.append(b'<< /Length ' + str(len(content)).encode() + b' >>\nstream\n' + content + b'\nendstream')
        objs.append(b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents ' + str(len(objs)).encode() + b' 0 R >>')
        kids.append(len(objs))
    objs[1] = b'<< /Type /Pages /Kids [' + b' '.join(f'{k} 0 R'.encode() for k in kids) + b'] /Count ' + str(len(kids)).encode() + b' >>'
    out = b'%PDF-1.4\n'; offs = []
    for i, o in enumerate(objs, 1): offs.append(len(out)); out += f'{i} 0 obj\n'.encode() + o + b'\nendobj\n'
    x = len(out); out += f'xref\n0 {len(objs)+1}\n0000000000 65535 f \n'.encode() + b''.join(f'{o:010d} 00000 n \n'.encode() for o in offs)
    return out + f'trailer\n<< /Size {len(objs)+1} /Root 1 0 R >>\nstartxref\n{x}\n%%EOF\n'.encode()

# ---------------------------------------------------------------- campos de formulario
FIELDS = [('nombre', 'Nombre y apellido'), ('email', 'Email'), ('telefono', 'Teléfono'), ('ubicacion', 'Ubicación'), ('puesto_actual', 'Puesto actual / último'),
          ('empresa_actual', 'Empresa actual / última'), ('anios_experiencia', 'Años de experiencia'), ('idiomas', 'Idiomas'), ('pretension', 'Pretensión salarial'),
          ('disponibilidad', 'Disponibilidad')]
def form_fields(profile, answers):
    c = profile.get('contacto', {}); exp = profile.get('experiencia', [])
    first = min((int(j['desde']) for j in exp if j.get('desde', '').isdigit()), default=None)
    auto = {'nombre': profile.get('nombre', ''), 'email': c.get('email', ''), 'telefono': c.get('telefono', ''), 'ubicacion': c.get('ubicacion', ''),
            'puesto_actual': exp[0]['rol'] if exp else '', 'empresa_actual': exp[0]['empresa'] if exp else '',
            'anios_experiencia': str(time.localtime().tm_year - first) if first else '', 'idiomas': ', '.join(profile.get('idiomas', []))}
    out = []
    for key, label in FIELDS:
        if key in answers: out.append({'key': key, 'label': label, 'value': answers[key], 'origen': 'Memoria de Jarvis · respuesta que aprobaste'})
        elif auto.get(key): out.append({'key': key, 'label': label, 'value': auto[key], 'origen': 'tu CV maestro'})
        else: out.append({'key': key, 'label': label, 'value': '', 'origen': 'FALTA: completalo vos (no se inventa)'})
    return out

def fingerprint(app):
    return hashlib.sha256(canon({k: app[k] for k in ('empresa', 'puesto', 'url', 'cv', 'campos', 'adjuntos')})).hexdigest()

# ---------------------------------------------------------------- almacén cifrado
class JobHunter:
    def __init__(self, path, vault):
        self.path = Path(path); self.vault = vault; self.lock = threading.RLock()
        self.data = {'perfil': None, 'perfil_confirmado': False, 'postulaciones': {}, 'respuestas': {}, 'aprendido': {}, 'historial': []}
        if self.path.exists(): self.data.update(json.loads(vault.open(self.path.read_text(), AAD)))
    def _save(self): atomic(self.path, self.vault.seal(canon(self.data), AAD).encode())
    def _log(self, what, app_id=None):
        self.data['historial'] = (self.data['historial'] + [{'time': time.time(), 'evento': what, 'id': app_id}])[-500:]

    # perfil
    def import_cv(self, text):
        if not isinstance(text, str) or len(text.strip()) < 40 or len(text) > 60000: raise ValueError('Pegá el texto completo del CV.')
        with self.lock:
            self.data['perfil'] = parse_cv(text); self.data['perfil_confirmado'] = False; self._log('CV importado (pendiente de confirmar)'); self._save()
            return self.data['perfil']
    def import_profile(self, profile):
        if not isinstance(profile, dict) or not profile.get('nombre'): raise ValueError('Archivo de perfil inválido.')
        with self.lock:
            self.data['perfil'] = profile; self.data['perfil_confirmado'] = False; self._log('Perfil importado (pendiente de confirmar)'); self._save(); return profile
    def confirm_profile(self, profile):
        if not isinstance(profile, dict) or not profile.get('nombre') or not profile.get('experiencia'): raise ValueError('Faltan nombre o experiencia.')
        with self.lock:
            self.data['perfil'] = profile; self.data['perfil_confirmado'] = True; self._log('Perfil maestro confirmado por Gonza'); self._save(); return True
    def profile(self):
        return {'perfil': self.data['perfil'], 'confirmado': self.data['perfil_confirmado']}

    # vacantes y postulaciones
    def new_application(self, empresa, puesto, url, texto):
        if not self.data['perfil_confirmado']: raise ValueError('Primero confirmá tu perfil maestro.')
        if not texto or len(texto.strip()) < 30: raise ValueError('Pegá el texto del aviso.')
        url = (url or '').strip()[:500]
        with self.lock:
            for a in self.data['postulaciones'].values():  # sin duplicados
                if (url and a['url'] == url) or (plain(a['empresa']) == plain(empresa or '') and plain(a['puesto']) == plain(puesto or '')):
                    return a
            an = analyze(self.data['perfil'], texto, url, self.data['aprendido']); cv = tailor(self.data['perfil'], an)
            app = {'id': str(uuid.uuid4()), 'empresa': (empresa or 'sin empresa').strip()[:200], 'puesto': (puesto or 'sin puesto').strip()[:200], 'url': url,
                   'texto': texto[:20000], 'analisis': an, 'cv': cv, 'diferencias': cv_diff(self.data['perfil'], cv),
                   'campos': form_fields(self.data['perfil'], self.data['respuestas']), 'adjuntos': ['CV adaptado (PDF)'], 'estado': 'pendiente de aprobación',
                   'creada': time.time(), 'aprobacion': None, 'revision': {'jarvis': 'pendiente', 'viernes': 'pendiente'}, 'envios': []}
            self.data['postulaciones'][app['id']] = app; self._log('Postulación creada', app['id']); self._save(); return app
    def get(self, app_id):
        a = self.data['postulaciones'].get(app_id)
        if not a: raise ValueError('Postulación inexistente.')
        return a
    def edit(self, app_id, campos=None, perfil_cv=None):
        with self.lock:
            a = self.get(app_id)
            if a['estado'] in ('enviada (simulación)',): raise ValueError('Ya se envió: no se puede editar.')
            if campos is not None:
                if not isinstance(campos, dict): raise ValueError('Campos inválidos.')
                for f in a['campos']:
                    if f['key'] in campos: f['value'] = str(campos[f['key']])[:500]; f['origen'] = 'editado por vos'
            if isinstance(perfil_cv, str): a['cv']['perfil'] = perfil_cv[:2000]; a['diferencias'] = cv_diff(self.data['perfil'], a['cv'])
            if a['aprobacion']: a['aprobacion'] = None; a['estado'] = 'pendiente de aprobación'; self._log('Editada: la aprobación anterior quedó invalidada', app_id)
            self._save(); return a
    def approve(self, app_id, fp):
        with self.lock:
            a = self.get(app_id)
            if fp != fingerprint(a): raise ValueError('La postulación cambió desde que la viste. Revisala de nuevo.')
            if any(not f['value'] for f in a['campos'] if f['key'] in ('nombre', 'email')): raise ValueError('Faltan datos obligatorios.')
            a['aprobacion'] = {'huella': fp, 'time': time.time()}; a['estado'] = 'aprobada'
            for f in a['campos']:  # aprende: respuestas aprobadas se reutilizan
                if f['value'] and f['key'] not in ('nombre', 'email', 'telefono'): self.data['respuestas'][f['key']] = f['value']
            for k in a['analisis']['coincidencias'][:10]: self.data['aprendido'][k] = min(1.0, self.data['aprendido'].get(k, 0) + 0.1)
            self._log('Aprobada por Gonza', app_id); self._save(); return a
    def reject(self, app_id, motivo=''):
        with self.lock:
            a = self.get(app_id); a['estado'] = 'rechazada'; a['aprobacion'] = None; a['motivo_rechazo'] = (motivo or '')[:300]
            for k in a['analisis']['brechas'][:6]: self.data['aprendido'][k] = max(-1.0, self.data['aprendido'].get(k, 0) - 0.1)
            self._log('Rechazada por Gonza', app_id); self._save(); return a
    def send(self, app_id):
        """rc1: SOLO SIMULACIÓN. Exige aprobación vigente de esta versión exacta. No duplica."""
        with self.lock:
            a = self.get(app_id)
            if a['estado'] == 'enviada (simulación)': return a
            if not a['aprobacion'] or a['aprobacion']['huella'] != fingerprint(a): raise ValueError('Sin tu aprobación de esta versión no se envía nada.')
            a['envios'].append({'time': time.time(), 'modo': 'simulación', 'resultado': 'ok (no se envió nada real)'}); a['estado'] = 'enviada (simulación)'
            self._log('Envío simulado (modo práctica)', app_id); self._save(); return a
    def review(self, app_id, who, ask):
        """Revisión independiente por un asistente: busca afirmaciones que NO estén en el CV maestro y discrepancias con el aviso.
        El asistente no reescribe ni envía nada; su texto queda registrado como revisión, con su origen."""
        a = self.get(app_id)
        prompt = ('Revisá este CV adaptado contra el CV maestro y el aviso. NO inventes experiencia. Respondé en español, breve: '
                  '1) afirmaciones del CV adaptado que no estén en el CV maestro; 2) requisitos del aviso que el CV cumple y que convendría destacar con datos ya presentes; '
                  '3) requisitos que NO cumple (brechas reales); 4) errores de fechas, ortografía o formato.\n\nAVISO:\n' + a['texto'][:6000] +
                  '\n\nCV MAESTRO:\n' + profile_text(self.data['perfil'])[:6000] + '\n\nCV ADAPTADO:\n' + '\n'.join(t for _, t in cv_lines(a['cv']))[:6000])
        text = ask(prompt)
        with self.lock:
            a['revision'][who] = {'texto': text[:6000], 'time': time.time()}; self._log('Revisión de ' + who, app_id); self._save()
        return a
    def listing(self):
        rows = sorted(self.data['postulaciones'].values(), key=lambda a: -a['creada'])
        return [{k: a[k] for k in ('id', 'empresa', 'puesto', 'url', 'estado', 'creada')} | {'score': a['analisis']['score']} for a in rows]
    def view(self, app_id):
        a = dict(self.get(app_id)); a['huella'] = fingerprint(a); return a
