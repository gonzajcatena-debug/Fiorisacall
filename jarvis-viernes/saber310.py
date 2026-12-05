"""3.1.0 (V.I.E.R.N.E.S., orden de Gonza): «Capacitación» de J.A.R.V.I.S. – V.I.E.R.N.E.S.

Importa los ejercicios de capacitación (JSONL de J.A.R.V.I.S. y V.I.E.R.N.E.S.) con vista previa y aprobación de Gonza,
los guarda CIFRADOS en un almacén propio (saber310.enc, aparte de lo que enseña Gonza) y los usa para responder
con recuperación semántica (TF-IDF de palabras y trigramas de letras, sin internet ni modelos externos).

Reglas:
  - Solo entra lo marcado «uso: capacitacion». Un archivo o registro de examen se rechaza entero: el examen NUNCA se guarda.
  - Por defecto se importan solo los ejercicios verificados (validacion.ok = true). Los pendientes de revisión, solo si Gonza lo marca.
  - Recuperación prudente: si la pregunta tiene números, textos entre comillas o código, tienen que coincidir con el ejercicio;
    si no, se abstiene (nunca contesta el resultado de otro ejercicio con otros datos).
  - La importación avanza por tandas y guarda el avance: si se corta, se retoma desde donde quedó (por id, sin duplicar).
  - El examen reservado se carga solo en memoria RAM, se corre sin mostrar las respuestas y se guardan solo los conteos.
"""
import json, math, re, threading, time
from collections import Counter, defaultdict
from pathlib import Path
from secure109 import atomic, canon
from core114 import norm

AAD = b'jv-saber-310'
AAD_STAGE = b'jv-saber-310-tanda'
AAD_EXAMS = b'jv-saber-310-examenes'
MATERIAS = {'matematicas', 'programacion', 'data_entry', 'data_analyst', 'ingles', 'logistica', 'conocimientos_generales', 'razonamiento_asistencia'}
ID_RE = re.compile(r'^[A-Z]{3}-[A-Z]?\d{4}$')
MAX_STAGE = 6000          # registros en la tanda de vista previa
MAX_ITEMS = 20000         # ejercicios en el almacén
MAX_LINE = 20000          # bytes por renglón JSONL
LIMITS = {'pregunta': 2000, 'respuesta': 2000, 'explicacion': 3000}
BATCH = 250               # ejercicios por tanda de importación (se guarda el avance después de cada una)
THRESHOLD = 0.62
STOP = {'el', 'la', 'los', 'las', 'un', 'una', 'de', 'del', 'que', 'y', 'a', 'en', 'es', 'por', 'con', 'para', 'se', 'al', 'lo', 'me', 'cual', 'cuales',
        'como', 'jarvis', 'viernes', 'che', 'decime', 'sabes', 'esta', 'este', 'esto', 'son', 'su', 'sus'}


def nums(text):
    """Números (con signo) y operadores, EN ORDEN: «3 rojas y 2 azules» ≠ «2 rojas y 3 azules»; «10 + 6 × 4» ≠ «(10 + 6) × 4»."""
    return tuple(re.findall(r'-?\d+|[+−×÷*/()%=<>^]', text))


def symbols(text):
    """Símbolos y siglas cortas en mayúscula (Al, Fe, Y, SKU…): tienen que coincidir."""
    return tuple(re.findall(r'(?<![\w])[A-Z][A-Za-z]{0,3}(?![\w])', text))


def quoted(text):
    return tuple(sorted(' '.join((a or b).split()) for a, b in re.findall(r'«([^»]*)»|"([^"]*)"', text)))  # el chat junta espacios


def tokens(text):
    n = norm(text)
    words = [w for w in n.split() if w not in STOP]
    grams = []
    for w in words:
        p = f'#{w}#'
        grams += ['3:' + p[i:i + 3] for i in range(len(p) - 2)]
    return words + grams


GENERIC = {'cual', 'cuales', 'que', 'quien', 'cuanto', 'cuantos', 'cuanta', 'cuantas', 'como', 'donde', 'cuando', 'decime', 'dime', 'sabes', 'podes',
           'contame', 'explicame', 'queria', 'saber', 'por', 'favor', 'porfa', 'hola', 'che', 'significa', 'quiere', 'decir'}


def content(text):
    return [w for w in norm(text).split() if w not in STOP and w not in GENERIC]


def same_word(a, b):
    return a == b or (len(a) >= 5 and len(b) >= 5 and a[:5] == b[:5])


def parametric(text):
    return bool(re.search(r'\d', text)) or text.count(',') >= 3


def covered(q, item_q):
    """Todas las palabras con contenido de la pregunta tienen que estar en el ejercicio (Francia ≠ Mongolia),
    y la pregunta tiene que cubrir al menos el 60 % de las del ejercicio."""
    a, b = content(q), content(item_q)
    if not a or not b: return False
    # Prefer abstention to guessing from prefixes, missing qualifiers or reversed wording.
    return a == b


def check_record(x, uso):
    """Devuelve el registro limpio o lanza ValueError con el motivo."""
    if not isinstance(x, dict): raise ValueError('no es un objeto JSON')
    if x.get('uso') != uso:
        raise ValueError('es de EXAMEN: el examen nunca se importa a la memoria' if x.get('uso') == 'examen' else f'«uso» debe ser «{uso}»')
    i = x.get('id')
    if not isinstance(i, str) or not ID_RE.match(i): raise ValueError('id inválido')
    if x.get('materia') not in MATERIAS: raise ValueError('materia desconocida')
    out = {'id': i, 'materia': x['materia'], 'tema': str(x.get('tema') or '')[:80]}
    for k, lim in LIMITS.items():
        v = x.get(k, '' if k == 'explicacion' else None)
        if not isinstance(v, str) or (k != 'explicacion' and not v.strip()): raise ValueError(f'falta «{k}»')
        if len(v) > lim: raise ValueError(f'«{k}» demasiado largo')
        out[k] = v.strip()
    val = x.get('validacion') if isinstance(x.get('validacion'), dict) else {}
    out['verificado'] = val.get('ok') is True
    acc = x.get('respuestas_aceptables')
    out['aceptables'] = [str(a)[:300] for a in acc[:20]] if isinstance(acc, list) else []
    if uso == 'examen': out['examen_tipo'] = str(x.get('examen_tipo') or '')[:30]
    else:
        out['procedencia'] = str(x.get('procedencia') or '')[:80]
        for k in ('fuente', 'fuente_url', 'fecha'):
            if isinstance(x.get(k), str): out[k] = x[k][:300]
    return out


def parse_lines(text, uso, name=''):
    """Parsea un trozo de JSONL. Devuelve (registros válidos, errores [(renglón, motivo)])."""
    if uso == 'capacitacion' and re.search(r'examen', name or '', re.I):
        return [], [(0, 'el archivo es de EXAMEN: no se importa a la memoria')]
    ok, bad = [], []
    for k, line in enumerate(text.splitlines(), 1):
        if not line.strip(): continue
        if len(line.encode('utf-8')) > MAX_LINE: bad.append((k, 'renglón demasiado largo')); continue
        try: ok.append(check_record(json.loads(line), uso))
        except (ValueError, TypeError) as e: bad.append((k, str(e) or 'JSON inválido'))
    if uso == 'capacitacion' and any('EXAMEN' in reason for _, reason in bad):
        return [], bad + [(0, 'Tanda rechazada: contiene registros de examen')]
    return ok, bad


def grade(expected, accepted, answer):
    """Conservative scoring: no substring, unit or operator loss; numeric-only equivalence."""
    from decimal import Decimal, InvalidOperation
    import unicodedata
    if answer is None: return 'abstencion'
    if not isinstance(answer, str): return 'error'
    raw = answer.split(' — ', 1)[0].strip()
    def canonical(value):
        value = unicodedata.normalize('NFC', value.strip())
        # Case/accent folding only for ordinary prose, not code or symbols.
        if re.fullmatch(r'[\w ]+', value) and not any(c.isdigit() or c == '_' for c in value):
            return norm(value)
        return value
    def numeric(value):
        # Explicit locale: comma decimal; dot decimal unless grouped before comma.
        m = re.fullmatch(r'(\$?)(-?(?:\d+(?:[.,]\d+)?|\d{1,3}(?:\.\d{3})+,\d+))', value.strip())
        if not m: return None
        n = m.group(2)
        if ',' in n: n = n.replace('.', '').replace(',', '.')
        try: return m.group(1), Decimal(n)
        except InvalidOperation: return None
    for e in [expected] + list(accepted or []):
        if not isinstance(e, str) or not e.strip(): continue
        if canonical(raw) == canonical(e): return 'acierto'
        ea, fa = numeric(e), numeric(raw)
        if ea is not None and fa is not None and ea == fa: return 'acierto'
    return 'error'


class Saber:
    def __init__(self, folder, vault):
        self.folder = Path(folder); self.vault = vault; self.lock = threading.RLock()
        self.path = self.folder / 'saber310.enc'; self.stage_path = self.folder / 'saber310-tanda.enc'; self.exam_path = self.folder / 'saber310-examenes.enc'
        self.items = json.loads(vault.open(self.path.read_text(), AAD)) if self.path.exists() else {}
        self.stage = json.loads(vault.open(self.stage_path.read_text(), AAD_STAGE)) if self.stage_path.exists() else None
        self.exams = json.loads(vault.open(self.exam_path.read_text(), AAD_EXAMS)) if self.exam_path.exists() else []
        self.exam_stage = []; self.exam_running = None; self.importing = False
        self._index()

    # ---------- índice ----------
    def _index(self):
        self.vec = {}; df = Counter(); post = defaultdict(set)
        toks = {i: Counter(tokens(x['pregunta'])) for i, x in self.items.items()}
        for i, c in toks.items():
            for t in c: df[t] += 1; post[t].add(i)
        n = max(1, len(toks)); self.idf = {t: math.log((n + 1) / (d + 1)) + 1 for t, d in df.items()}; self.post = post
        for i, c in toks.items():
            v = {t: (1 + math.log(f)) * self.idf[t] for t, f in c.items()}; s = math.sqrt(sum(w * w for w in v.values())) or 1
            self.vec[i] = {t: w / s for t, w in v.items()}
        self.exact = defaultdict(list)
        for i, x in self.items.items(): self.exact[norm(x['pregunta'])].append(i)

    def _query(self, q):
        c = Counter(tokens(q)); v = {t: (1 + math.log(f)) * self.idf[t] for t, f in c.items() if t in self.idf}
        s = math.sqrt(sum(w * w for w in v.values())) or 1
        return {t: w / s for t, w in v.items()}

    def find(self, q):
        """Devuelve el ejercicio que responde q o None (abstención prudente)."""
        with self.lock:
            if not self.items or not isinstance(q, str) or not q.strip(): return None
            n = norm(q)
            exact = [self.items[i] for i in self.exact.get(n, ()) if self._same_data(q, self.items[i]['pregunta'])]
            if exact:
                return exact[0] if len({x['respuesta'] for x in exact}) == 1 else None
            if '\n' in q.strip(): return None     # código o tablas: solo coincidencia exacta
            v = self._query(q)
            if not v: return None
            cand = set()
            for t in sorted(v, key=lambda t: -v[t])[:12]: cand |= self.post.get(t, set())
            best, score = None, 0.0
            for i in cand:
                s = sum(w * self.vec[i].get(t, 0.0) for t, w in v.items())
                if s > score: best, score = i, s
            if best is None or score < THRESHOLD: return None
            x = self.items[best]
            if not covered(q, x['pregunta']): return None
            return x if self._same_data(q, x['pregunta']) else None

    @staticmethod
    def _same_data(q, item_q):
        return (nums(q) == nums(item_q) and quoted(q) == quoted(item_q) and symbols(q) == symbols(item_q)
                and re.findall(r'[^\w\s¿?¡!.,:;]', q) == re.findall(r'[^\w\s¿?¡!.,:;]', item_q)
                and re.findall(r'\d+[.,]\d+', q) == re.findall(r'\d+[.,]\d+', item_q))

    def answer(self, q):
        x = self.find(q)
        if not x: return None
        txt = x['respuesta'] + (' — ' + x['explicacion'] if x.get('explicacion') else '')
        return txt, x

    # ---------- importación ----------
    def _save_stage(self):
        if self.stage is None:
            try: self.stage_path.unlink()
            except FileNotFoundError: pass
        else: atomic(self.stage_path, self.vault.seal(canon(self.stage), AAD_STAGE).encode())

    def stage_add(self, text, name=''):
        with self.lock:
            if self.importing or self.exam_running: raise ValueError('Hay una importación o examen en curso.')
            ok, bad = parse_lines(text if isinstance(text, str) else '', 'capacitacion', name)
            st = self.stage or {'records': {}, 'errors': [], 'files': [], 'done': [], 'approved': False, 'include_pending': False}
            if st.get('approved'): raise ValueError('Ya aprobaste esta tanda: esperá que termine o cancelala.')
            if len(st['records']) + len(ok) > MAX_STAGE: raise ValueError(f'Máximo {MAX_STAGE} ejercicios por tanda.')
            for r in ok: st['records'][r['id']] = r
            st['errors'] += [f'{name or "archivo"} renglón {k}: {m}' for k, m in bad][:200 - len(st['errors'])]
            if name and name not in st['files']: st['files'].append(name[:120])
            self.stage = st; self._save_stage()
            return {'aceptados': len(ok), 'rechazados': len(bad)}

    def preview(self):
        with self.lock:
            st = self.stage
            if not st: return {'tanda': None}
            recs = list(st['records'].values()); by = defaultdict(lambda: {'total': 0, 'verificados': 0, 'pendientes': 0, 'nuevos': 0})
            for r in recs:
                b = by[r['materia']]; b['total'] += 1; b['verificados' if r['verificado'] else 'pendientes'] += 1; b['nuevos'] += r['id'] not in self.items
            muestra = [{k: r[k] for k in ('id', 'materia', 'pregunta', 'respuesta')} for r in recs[:: max(1, len(recs) // 8)][:8]]
            return {'tanda': {'archivos': st['files'], 'total': len(recs), 'verificados': sum(r['verificado'] for r in recs), 'materias': dict(by),
                              'errores': st['errors'][:50], 'cantidad_errores': len(st['errors']), 'muestra': muestra, 'aprobada': st['approved'],
                              'importados': len(st['done']), 'incluir_pendientes': st['include_pending']}}

    def approve(self, confirm, include_pending=False):
        with self.lock:
            if self.importing or self.exam_running: raise ValueError('Hay una importación o examen en curso.')
            if self.stage and self.stage.get('approved'): raise ValueError('La tanda ya está aprobada; usá Retomar.')
            if confirm != 'IMPORTAR': raise ValueError('Para aprobar escribí IMPORTAR.')
            if not self.stage or not self.stage['records']: raise ValueError('No hay ejercicios en la vista previa.')
            if len(set(self.items) | set(self.stage['records'])) > MAX_ITEMS: raise ValueError('La memoria de capacitación llegaría al máximo.')
            self.stage['approved'] = True; self.stage['include_pending'] = bool(include_pending); self._save_stage()
        return self.resume()

    def resume(self, sleep=0.0):
        """Importa por tandas; guarda el avance después de cada una. Se puede llamar de nuevo si se cortó."""
        with self.lock:
            if self.exam_running: raise ValueError('Hay un examen en curso.')
            if not self.stage or not self.stage.get('approved') or self.importing: return self.progress()
            if len(set(self.items) | set(self.stage['records'])) > MAX_ITEMS: raise ValueError('La memoria de capacitación llegaría al máximo.')
            self.importing = True
        try:
            while True:
                with self.lock:
                    st = self.stage; done = set(st['done'])
                    todo = [r for i, r in st['records'].items() if i not in done and (r['verificado'] or st['include_pending'])][:BATCH]
                    if not todo:
                        skipped = sum(1 for r in st['records'].values() if not (r['verificado'] or st['include_pending']))
                        self.stage = None; self._save_stage(); self.last_import = {'time': time.time(), 'importados': len(done), 'omitidos_pendientes': skipped}
                        return self.progress()
                    items = dict(self.items)
                    for r in todo: items[r['id']] = {k: v for k, v in r.items()}
                    atomic(self.path, self.vault.seal(canon(items), AAD).encode()); self.items = items
                    st['done'] += [r['id'] for r in todo]; self._save_stage(); self._index()
                if sleep: time.sleep(sleep)
        finally:
            with self.lock: self.importing = False

    def cancel(self):
        with self.lock:
            if self.importing or self.exam_running: raise ValueError('Hay una importación o examen en curso.')
            self.stage = None; self._save_stage(); return self.progress()

    def remove_all(self, confirm):
        with self.lock:
            if confirm != 'BORRAR': raise ValueError('Para borrar la capacitación escribí BORRAR.')
            if self.importing or self.exam_running: raise ValueError('Hay una importación o examen en curso.')
            self.items = {}; atomic(self.path, self.vault.seal(canon({}), AAD).encode()); self._index(); return self.progress()

    def progress(self):
        with self.lock:
            by = Counter(x['materia'] for x in self.items.values())
            st = self.stage
            return {'ejercicios': len(self.items), 'por_materia': dict(by), 'verificados': sum(1 for x in self.items.values() if x.get('verificado')),
                    'importando': self.importing or getattr(self, 'api_job', None) == 'import', 'error_operacion': getattr(self, 'api_error', None), 'tanda_pendiente': bool(st), 'tanda_aprobada': bool(st and st.get('approved')),
                    'avance': [len(st['done']), sum(1 for r in st['records'].values() if r['verificado'] or st['include_pending'])] if st and st.get('approved') else None,
                    'ultima_importacion': getattr(self, 'last_import', None), 'examenes': self.exams[-10:],
                    'examen_cargado': len(self.exam_stage), 'examen_en_curso': self.exam_running or ({'etiqueta': 'iniciando', 'hechas': 0, 'total': len(self.exam_stage)} if getattr(self, 'api_job', None) == 'exam' else None)}

    # ---------- examen reservado (solo RAM) ----------
    def exam_add(self, text, name=''):
        with self.lock:
            if self.exam_running: raise ValueError('Hay un examen en curso.')
            ok, bad = parse_lines(text if isinstance(text, str) else '', 'examen', name)
            ids = {r['id'] for r in self.exam_stage}
            unique = []
            for r in ok:
                if r['id'] in ids: bad.append((0, 'ID de examen duplicado')); continue
                ids.add(r['id']); unique.append(r)
            if len(self.exam_stage) + len(unique) > MAX_STAGE: raise ValueError('Examen demasiado grande.')
            self.exam_stage += unique
            return {'aceptados': len(unique), 'rechazados': len(bad), 'cargadas': len(self.exam_stage), 'errores': [f'renglón {k}: {m}' for k, m in bad[:10]]}

    def exam_clear(self):
        with self.lock:
            if self.exam_running: raise ValueError('Hay un examen en curso.')
            self.exam_stage = []

    def exam_run(self, label, responder):
        """Corre el examen cargado con el responder local (sin IA externa). Guarda solo conteos y borra el examen de la RAM."""
        if label not in ('antes', 'despues', 'control'): raise ValueError('Etiqueta inválida.')
        with self.lock:
            if self.exam_running: raise ValueError('Hay un examen en curso.')
            if not self.exam_stage: raise ValueError('Primero cargá los archivos del examen reservado.')
            if self.importing: raise ValueError('Esperá que termine la importación.')
            exam = self.exam_stage; self.exam_stage = []; self.exam_running = {'etiqueta': label, 'total': len(exam), 'hechas': 0}
        try:
            res = defaultdict(lambda: Counter()); tipos = defaultdict(lambda: Counter()); leaks = 0
            for k, r in enumerate(exam):
                try: ans = responder(r['pregunta'])
                except Exception: ans = None
                g = grade(r['respuesta'], r['aceptables'], ans)
                res[r['materia']][g] += 1; tipos[r.get('examen_tipo') or 'sin_tipo'][g] += 1
                if self.exact.get(norm(r['pregunta'])): leaks += 1
                with self.lock: self.exam_running['hechas'] = k + 1
            tot = Counter()
            for c in res.values(): tot.update(c)
            out = {'time': time.time(), 'etiqueta': label, 'total': len(exam), 'aciertos': tot['acierto'], 'errores': tot['error'], 'abstenciones': tot['abstencion'],
                   'por_materia': {m: dict(c) for m, c in sorted(res.items())}, 'por_tipo': {t: dict(c) for t, c in sorted(tipos.items())},
                   'preguntas_del_examen_en_memoria': leaks, 'ejercicios_en_memoria': len(self.items)}
            with self.lock:
                self.exams = (self.exams + [out])[-50:]
                atomic(self.exam_path, self.vault.seal(canon(self.exams), AAD_EXAMS).encode())
            return out
        finally:
            with self.lock: self.exam_running = None
