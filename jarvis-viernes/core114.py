"""J.V. Core 1.14 (VIERNES). Aprendizaje local supervisado por Gonza. Sin red, sin ejecutar código.

Capas, en orden:
  1. Confirmaciones pendientes ("sí" / "no") de algo que Core propuso guardar o corregir.
  2. Órdenes de aprendizaje en la conversación: "recordá que…", "olvidá…", "cuando te diga X respondé Y",
     "no era eso", "¿por qué respondiste eso?", "qué recordás", "Jarvis, aprendé esto".
  3. Herramientas deterministas (calculadora, fecha y hora, conversión de unidades).
  4. Memoria de datos ("¿cuál es mi …?").
  5. Intenciones aprendidas: vecino más cercano por similitud de Dice (1.13.1) + ejemplos negativos (correcciones).
Nada se guarda sin una confirmación explícita. Los datos siguen cifrados en el mismo archivo de 1.13
(core113.enc, AAD jv-core-113): lo aprendido en 1.13.1 se conserva.
"""
import json, re, threading, time, unicodedata, random
from pathlib import Path
from secure109 import atomic, canon
import herramientas114

AAD = b'jv-core-113'
AAD_UNKNOWN = b'jv-core-114-pendientes'
THRESHOLD = 0.5; MARGIN = 0.08; NEGATIVE_BLOCK = 0.85; NOVEL_PENALTY = 0.75
MAX_INTENTS = 150; MAX_EXAMPLES = 100; MAX_FACTS = 200; MAX_UNKNOWN = 30; PENDING_SECONDS = 180

def norm(s):
    return ' '.join(re.findall(r'\w+', ''.join(c for c in unicodedata.normalize('NFKD', s.lower()) if not unicodedata.combining(c))))

FILLER = {'jarvis', 'viernes', 'che', 'porfa', 'por', 'favor', 'eh', 'ey', 'hey', 'oye', 'a', 'el', 'la', 'los', 'las', 'un', 'una', 'me', 'te', 'de', 'que', 'y'}
DAY_NAME = re.compile(r'\b(el|los|este|cada|hasta el|para el|proximo) viernes\b')
def features(s):
    # RC3: «el viernes» es un día, no el nombre del asistente («el viernes me voy de viaje» no es una despedida).
    words = [w for w in DAY_NAME.sub(lambda m: m.group(1) + ' dia_viernes', norm(s)).split() if w not in FILLER] or norm(s).split()
    f = {'w:' + w: 2.0 for w in words}; padded = ' ' + ' '.join(words) + ' '
    for i in range(len(padded) - 2):
        g = padded[i:i+3]
        if g.strip(): f['c:' + g] = 1.0
    return f
# 1.14 VIERNES: palabras funcionales del español pesan menos y las palabras que aparecen en muchas intenciones
# también (ponderación tipo IDF calculada sobre lo aprendido). "cómo" ya no decide entre "cómo hago un flan" y "cómo te enseño".
WEAK = {'como', 'cual', 'cuales', 'donde', 'cuando', 'quien', 'es', 'son', 'se', 'en', 'para', 'con', 'lo', 'le', 'les', 'al', 'del', 'o', 'mi', 'mis',
        'tu', 'tus', 'su', 'sus', 'yo', 'vos', 'hago', 'hacer', 'hace', 'quiero', 'puedo', 'podes', 'tengo', 'hay', 'esta', 'esto', 'eso', 'muy', 'mas', 'hoy', 'algo', 'ya', 'no', 'si', 'sin'}
def weigh(f, idf):
    out = {}
    for k, v in f.items():
        if k[0] == 'w':
            w = k[2:]; v *= idf.get(w, 1.0) * (0.4 if w in WEAK else 1.0)
        out[k] = v
    return out
def trigrams(word):
    p = ' ' + word + ' '
    return {p[i:i+3] for i in range(len(p) - 2)}
def dice(a, b):
    if not a or not b: return 0.0
    inter = sum(min(a[k], b[k]) for k in a.keys() & b.keys())
    return 2 * inter / (sum(a.values()) + sum(b.values()))

# ---------- reconocimiento de órdenes de aprendizaje (sobre texto normalizado) ----------
NAME = r'(?:(?:jarvis|viernes)\s+)?'
YES = {'si', 'dale', 'confirmo', 'ok', 'okey', 'de una', 'guardalo', 'si guardalo', 'si dale', 'correcto', 'aprobado', 'si confirmo', 'hacelo', 'si por favor', 'perfecto'}
NO = {'no', 'cancela', 'cancelar', 'dejalo', 'no gracias', 'mejor no', 'no guardes', 'para', 'olvidalo'}
TEACH_PANEL = re.compile(r'^' + NAME + r'(?:aprende esto|quiero ensenarte algo|ensenar a core|te quiero ensenar algo|abri ensenar)$')  # mismo criterio que isTeachingRequest de J.A.R.V.I.S.
REMEMBER = re.compile(r'^\s*(?:(?:jarvis|viernes)[,:]?\s+)?(?:record[aá]|acordate|anot[aá]|guard[aá]|memoriz[aá])(?:\s+que)?\s+(.{3,400}?)[\s.!]*$', re.I)
FORGET = re.compile(r'^' + NAME + r'(?:olvida|olvidate|borra)(?: de)?(?: lo de| que| el dato de| el dato)?\s+(.{2,200})$')
LIST_FACTS = re.compile(r'^' + NAME + r'(?:que (?:recordas|sabes de mi|te pedi que recuerdes|tenes en (?:tu )?memoria|cosas recordas)|mostrame (?:tu|la) memoria|que datos (?:tenes|guardaste))$')
CORRECTION = re.compile(r'^' + NAME + r'(?:no era eso|eso no era|eso no|respuesta incorrecta|te equivocaste|esta mal|mal|no es eso|eso esta mal|incorrecto)$')
WHY = re.compile(r'^' + NAME + r'(?:por que respondiste (?:eso|asi)|por que dijiste eso|de donde sacaste eso|explicame (?:tu|esa) respuesta|como llegaste a eso)$')
WHEN_SAY = re.compile(r'^\s*(?:(?:jarvis|viernes)[,:]?\s+)?cuando\s+(?:yo\s+)?(?:te\s+)?(?:diga|pregunte|escriba|salude)[ns]?\s+[«"“\']?(.{1,300}?)[»"”\']?\s*[,;:]?\s+(?:vos\s+)?(?:respond[eé](?:me)?|contest[aá](?:me)?|dec[ií](?:me)?|respond[eé] con)\s+[«"“\']?(.{1,2000}?)[»"”\']?\s*$', re.I)
QUESTION_START = re.compile(r'^(?:(?:jarvis|viernes)\s+)?(?:cual(?:es)? (?:es|son|era|eran)|como se llama[n]?|que es|que son|donde (?:esta|queda|vive)|cuando (?:es|vence|cumple|fue)|a que hora|que (?:numero|dia|fecha|hora|color|nombre) (?:es|tiene)|decime|te acordas (?:de|cual|que)|sabes cual|me (?:decis|recordas) (?:cual|el|la|mi|mis|que)|qu[ei]en es|cuanto (?:es|mide|pesa|cuesta))\b')
QUESTION_WORDS = {'cual', 'cuales', 'es', 'son', 'era', 'eran', 'como', 'se', 'llama', 'llaman', 'que', 'donde', 'esta', 'queda', 'vive', 'cuando', 'vence', 'cumple', 'fue', 'a', 'hora',
                  'decime', 'te', 'acordas', 'de', 'sabes', 'me', 'decis', 'recordas', 'quien', 'cuanto', 'mide', 'pesa', 'cuesta', 'tiene'}
DETERMINERS = {'mi', 'mis', 'tu', 'tus', 'su', 'sus', 'el', 'la', 'los', 'las', 'un', 'una', 'del', 'al', 'jarvis', 'viernes', 'nuestro', 'nuestra'}
VERBS = [' es ', ' son ', ' se llama ', ' se llaman ', ' está ', ' esta ', ' están ', ' queda ', ' vive ', ' vence ', ' cumple ', ' cumplen ', ' mide ', ' pesa ', ' cuesta ', ' tiene ', ' tengo ', ' empieza ', ' termina ', ' abre ', ' cierra ']

def second_person(text):
    """'mi auto es rojo' → 'tu auto es rojo' (para responder a Gonza)."""
    swaps = {'mi': 'tu', 'mis': 'tus', 'me': 'te', 'yo': 'vos', 'tengo': 'tenés', 'conmigo': 'con vos', 'soy': 'sos', 'estoy': 'estás'}
    out = re.sub(r'\b(\w+)\b', lambda m: swaps.get(m.group(1).lower(), m.group(1)) if m.group(1).lower() in swaps else m.group(1), text)
    return out[:1].upper() + out[1:]

def parse_fact(statement):
    """Separa 'mi auto es un Fiat Uno' en clave ('auto') y frase completa. Sin verbo reconocible: nota libre."""
    s = ' ' + statement.strip().rstrip('.!') + ' '
    low = s.lower()
    cut = min(((low.find(v), v) for v in VERBS if low.find(v) > 0), default=None)
    if cut:
        key_words = [w for w in norm(s[:cut[0]]).split() if w not in DETERMINERS]
        if key_words and len(key_words) <= 8:
            return ' '.join(key_words), statement.strip().rstrip('.!')
    return None, statement.strip().rstrip('.!')

class Core:
    def __init__(self, path, vault):
        self.path = Path(path); self.vault = vault; self.lock = threading.RLock()
        self.data = {'intents': {}, 'history': [], 'facts': {}, 'exams': [], 'counters': {}}
        self._cache = None; self.pending = None; self.last = None
        if self.path.exists():
            loaded = json.loads(vault.open(self.path.read_text(), AAD))
            self.data.update(loaded)
            for k, v in (('facts', {}), ('exams', []), ('counters', {})): self.data.setdefault(k, v)
        self.unknown_path = self.path.with_name('core114-pendientes.enc')
        self.unknown = json.loads(vault.open(self.unknown_path.read_text(), AAD_UNKNOWN)) if self.unknown_path.exists() else []

    # ---------- persistencia ----------
    def save(self, new):
        atomic(self.path, self.vault.seal(canon(new), AAD).encode()); self.data = new; self._cache = None
    def _copy(self): return json.loads(json.dumps(self.data))
    def _snapshot(self, new):
        new['history'] = (new['history'] + [{'__v': 114, 'intents': json.loads(json.dumps(self.data['intents'])), 'facts': json.loads(json.dumps(self.data['facts']))}])[-8:]

    # ---------- enseñanza por lotes (API compatible con 1.13) ----------
    def _validate(self, b):
        label = b.get('label'); answer = b.get('answer'); examples = b.get('examples'); source = b.get('source', 'usuario')
        if (not isinstance(label, str) or not 1 <= len(norm(label)) <= 100 or not isinstance(answer, str) or not 1 <= len(answer.strip()) <= 4000
                or not isinstance(examples, list) or not 1 <= len(examples) <= 30 or any(not isinstance(e, str) or not 1 <= len(norm(e)) <= 500 for e in examples)
                or source not in ('usuario', 'jarvis', 'viernes')):
            raise ValueError('Lote inválido: revisá intención, respuesta, origen y entre 1 y 30 ejemplos.')
        return label, answer, examples, source
    def _merge(self, new, label, answer, examples, source):
        intents = new['intents']; key = norm(label)
        if len(intents) >= MAX_INTENTS and key not in intents: raise ValueError('Límite de intenciones.')
        # rc5: lo que enseñó Gonza (origen «usuario») tiene prioridad. Un lote de maestros no puede mover sus ejemplos: se omiten.
        if source != 'usuario':
            owned = {norm(e['text']) for k, x in intents.items() if k != key for e in x['examples'] if e.get('source', 'usuario') == 'usuario'}
            examples = [e for e in examples if norm(e) not in owned]
            if not examples: return
        taught = {norm(e) for e in examples}
        for other in [k for k in intents if k != key]:  # una frase pertenece a una sola intención: la última enseñanza la mueve
            kept = [e for e in intents[other]['examples'] if norm(e['text']) not in taught]
            if len(kept) != len(intents[other]['examples']):
                if kept: intents[other]['examples'] = kept
                else: del intents[other]
        old = intents.get(key, {})
        merged = {norm(e['text']): e for e in old.get('examples', [])}
        for e in examples: merged[norm(e)] = {'text': e.strip(), 'source': source}
        if len(merged) > MAX_EXAMPLES: raise ValueError('Máximo %d ejemplos por intención.' % MAX_EXAMPLES)
        negatives = [n for n in old.get('negatives', []) if norm(n['text']) not in merged]  # si Gonza lo enseña de nuevo, deja de ser negativo
        intents[key] = {'answer': answer.strip(), 'examples': list(merged.values()), 'negatives': negatives, 'updated': time.time(), 'label': label.strip()}
    def teach(self, b):
        if b.get('confirm') != 'APRENDER': raise ValueError('Aprobación explícita necesaria.')
        label, answer, examples, source = self._validate(b)
        with self.lock:
            new = self._copy(); self._snapshot(new); self._merge(new, label, answer, examples, source); self.save(new)
            self._drop_unknown(examples); return self.stats()
    def teach_many(self, batches, confirm):
        """Importar varios lotes como UNA sola operación (un solo DESHACER los revierte)."""
        if confirm != 'APRENDER': raise ValueError('Aprobación explícita necesaria.')
        if not isinstance(batches, list) or not 1 <= len(batches) <= 20: raise ValueError('Entre 1 y 20 lotes.')
        checked = [self._validate(b) for b in batches]
        with self.lock:
            new = self._copy(); self._snapshot(new)
            for label, answer, examples, source in checked: self._merge(new, label, answer, examples, source)
            self.save(new)
            for c in checked: self._drop_unknown(c[2])
            return self.stats()
    def forget_intent(self, label, confirm):
        if confirm != 'OLVIDAR': raise ValueError('Confirmación necesaria.')
        with self.lock:
            key = norm(label or '')
            if key not in self.data['intents']: raise ValueError('Intención inexistente.')
            new = self._copy(); self._snapshot(new); del new['intents'][key]; self.save(new); return self.stats()
    def rollback(self, confirm):
        if confirm != 'DESHACER': raise ValueError('Confirmación necesaria.')
        with self.lock:
            if not self.data['history']: raise ValueError('No hay aprendizaje para deshacer.')
            new = self._copy(); snap = new['history'].pop()
            if isinstance(snap, dict) and snap.get('__v') == 114: new['intents'] = snap['intents']; new['facts'] = snap['facts']
            else: new['intents'] = snap  # instantánea heredada de 1.13
            self.save(new); return self.stats()

    # ---------- memoria de datos ----------
    def remember(self, statement, source='usuario'):
        key, text = parse_fact(statement)
        with self.lock:
            new = self._copy()
            if len(new['facts']) >= MAX_FACTS: raise ValueError('Memoria llena (%d datos). Olvidá alguno primero.' % MAX_FACTS)
            self._snapshot(new)
            fid = key or ('nota ' + ' '.join(norm(text).split()[:8]))
            new['facts'][fid] = {'key': key, 'text': text, 'source': source, 'updated': time.time()}
            self.save(new); return fid
    def forget_fact(self, fid):
        with self.lock:
            if fid not in self.data['facts']: raise ValueError('Ese dato no está en la memoria.')
            new = self._copy(); self._snapshot(new); del new['facts'][fid]; self.save(new)
    def find_fact(self, words):
        """Busca el dato cuya clave aparece entera en las palabras de la pregunta (y casi nada más)."""
        q = [w for w in words if w not in QUESTION_WORDS and w not in DETERMINERS]
        best = None
        for fid, fact in self.data['facts'].items():
            if not fact.get('key'): continue
            k = fact['key'].split()
            if k and all(w in q for w in k) and len(set(q) - set(k)) <= 1:
                if best is None or len(k) > len(best[1]['key'].split()): best = (fid, fact)
        return best
    def recall(self, q):
        n = norm(q)
        if not (QUESTION_START.match(n) or q.strip().endswith('?')): return None
        found = self.find_fact(n.split())
        if not found: return None
        fid, fact = found
        return second_person(fact['text']) + '.', fid

    # ---------- intenciones ----------
    def _ensure_cache(self):
        if self._cache is None:
            intents = self.data['intents']; n = len(intents); df = {}
            for entry in intents.values():
                for w in {k[2:] for e in entry['examples'] for k in features(e['text']) if k[0] == 'w'}: df[w] = df.get(w, 0) + 1
            self._idf = {w: 1.0 if n < 3 else 1.0 - 0.6 * (d - 1) / (n - 1) for w, d in df.items()}
            self._vocab = {k[2:] for entry in intents.values() for e in entry['examples'] for k in features(e['text']) if k[0] == 'w'}
            self._prefix = {w[:4] for w in self._vocab if len(w) >= 4}
            self._exact = {label: {norm(e['text']) for e in entry['examples']} for label, entry in intents.items()}
            self._cache = {label: ([weigh(features(e['text']), self._idf) for e in entry['examples']], [weigh(features(x['text']), self._idf) for x in entry.get('negatives', [])]) for label, entry in intents.items()}
        return self._cache
    def novel_words(self, q):
        """Palabras con contenido que Core nunca vio en ningún ejemplo (tolera tipeo: 'holaa'≈'hola', y conjugación: 'hablo'≈'hablando')."""
        self._ensure_cache(); out = []
        for w in {k[2:] for k in features(q) if k[0] == 'w'}:
            if len(w) < 4 or w in WEAK or w in FILLER or w in self._vocab or w[:4] in self._prefix: continue
            tw = trigrams(w)
            if any(abs(len(v) - len(w)) <= 2 and 2 * len(tw & trigrams(v)) / (len(tw) + len(trigrams(v))) >= 0.6 for v in self._vocab): continue
            out.append(w)
        return out
    def scores(self, q, exclude=None):
        cache = self._ensure_cache(); f = weigh(features(q), self._idf)
        if not f: return []
        # "cómo hago un flan" no es "cómo hago un plan diario". Con poco vocabulario aprendido casi todo es nuevo,
        # así que la penalización crece con lo que Core ya sabe (completa a partir de ~150 palabras).
        strength = (1 - NOVEL_PENALTY) * min(1.0, len(self._vocab) / 150)
        penalty = (1 - strength) ** len(self.novel_words(q))
        out = []
        for label, (pos, neg) in cache.items():
            best = 0.0; nearest = None
            for i, x in enumerate(pos):
                if exclude and exclude == (label, i): continue
                s = dice(f, x)
                if s > best: best, nearest = s, i
            if neg and max(dice(f, x) for x in neg) >= max(best, NEGATIVE_BLOCK): best = 0.0  # Gonza dijo que esto NO es esa intención
            out.append((best * penalty, label, nearest))
        return sorted(out, reverse=True)
    def classify(self, q, exclude=None):
        with self.lock:
            s = self.scores(q, exclude)
            if not s: return None, s
            if s[0][0] < THRESHOLD: return None, s
            if len(s) > 1 and s[0][0] - s[1][0] < MARGIN:
                # Empate: gana la única intención que tiene exactamente esa frase enseñada (lo último que enseñó Gonza manda).
                close = [x for x in s if s[0][0] - x[0] < MARGIN]
                exact = [x for x in close if norm(q) in self._exact[x[1]] and not (exclude and exclude[0] == x[1])]
                if len(exact) == 1: return exact[0][1], [exact[0]] + [x for x in s if x is not exact[0]]
                return None, s
            return s[0][1], s

    # ---------- API de respuesta (compatible con 1.13: devuelve (texto, tipo) o None) ----------
    def answer(self, q):
        r = self.handle(q)
        return (r['answer'], r['kind']) if r else None

    def handle(self, q):
        """Devuelve {'answer','kind',...} si Core puede responder localmente, o None."""
        n = norm(q)
        with self.lock:
            if self.pending and time.monotonic() > self.pending['expires']: self.pending = None
            if self.pending:
                p = self.pending
                if n in YES: self.pending = None; return self._confirm(p)
                if n in NO: self.pending = None; return {'answer': 'Cancelado. No guardé nada.', 'kind': 'aprendizaje cancelado'}
                self.pending = None  # cualquier otra cosa cancela la propuesta y se procesa normalmente
            if TEACH_PANEL.match(n):
                return {'answer': 'Abrí el panel Enseñar: completá la intención, ejemplos y respuesta, y aprobalo.', 'kind': 'abrir enseñar', 'action': 'abrir_ensenar'}
            m = WHEN_SAY.match(q.strip())
            if m:
                phrase, reply = m.group(1).strip(), m.group(2).strip()
                if norm(phrase) and norm(reply):
                    return self._propose({'type': 'teach', 'label': ' '.join(norm(phrase).split()[:8]), 'examples': [phrase], 'answer': reply},
                                         f'¿Aprendo que cuando digas «{phrase}» responda «{reply}»? Decí «sí» para confirmar o «no» para cancelar.')
            m = REMEMBER.match(q.strip())
            if m and not n.startswith(('recorda que hora', 'anota que hora')):
                statement = m.group(1).strip()
                key, text = parse_fact(statement)
                return self._propose({'type': 'remember', 'statement': statement},
                                     f'¿Guardo en memoria: «{second_person(text)}»? Decí «sí» para confirmar o «no» para cancelar.')
            m = FORGET.match(n)
            if m:
                words = m.group(1).split(); found = self.find_fact(words) or self._fact_by_note(m.group(1))
                if not found: return {'answer': 'No encontré ese dato en mi memoria. Decí «qué recordás» para ver la lista.', 'kind': 'memoria'}
                return self._propose({'type': 'forget', 'fid': found[0]}, f'¿Olvido «{second_person(found[1]["text"])}»? Decí «sí» o «no».')
            if LIST_FACTS.match(n):
                facts = sorted(self.data['facts'].values(), key=lambda f: -f['updated'])[:20]
                if not facts: return {'answer': 'Todavía no me pediste que recuerde nada. Probá: «recordá que mi color favorito es el azul».', 'kind': 'memoria'}
                return {'answer': 'Esto es lo que recuerdo:\n' + '\n'.join('• ' + second_person(f['text']) for f in facts), 'kind': 'memoria'}
            if CORRECTION.match(n):
                if not self.last or time.monotonic() - self.last['time'] > 600 or not self.last.get('label'):
                    return {'answer': 'No tengo una respuesta reciente mía para corregir. Si fue ChatGPT, podés enseñarme la respuesta correcta con Enseñar.', 'kind': 'corrección'}
                last = self.last
                return self._propose({'type': 'negative', 'label': last['label'], 'question': last['question']},
                                     f'Entendido: «{last["question"]}» no es «{self._label(last["label"])}». ¿Lo corrijo para que no vuelva a pasar? Decí «sí» o «no». Después podés enseñarme la respuesta correcta.')
            if WHY.match(n):
                if not self.last: return {'answer': 'Todavía no respondí nada en esta sesión.', 'kind': 'explicación'}
                return {'answer': self.last['why'], 'kind': 'explicación'}
            tool = herramientas114.run(q)
            if tool:
                self.last = {'question': q, 'label': None, 'time': time.monotonic(), 'why': f'Usé la herramienta local «{tool[1]}». Es determinista: no adivina, calcula.'}
                self._count('herramienta')
                return {'answer': tool[0], 'kind': 'herramienta local', 'tool': tool[1]}
            fact = self.recall(q)
            if fact:
                self.last = {'question': q, 'label': None, 'time': time.monotonic(), 'why': f'Lo saqué de la memoria de datos que me pediste guardar (dato «{fact[1]}»).'}
                self._count('memoria')
                return {'answer': fact[0], 'kind': 'memoria'}
            label, s = self.classify(q)
            if label is None: return None
            entry = self.data['intents'][label]; score, _, nearest = s[0]
            ex = entry['examples'][nearest]['text'] if nearest is not None else '—'
            self.last = {'question': q, 'label': label, 'time': time.monotonic(),
                         'why': f'Reconocí la intención «{self._label(label)}» con una similitud de {score:.2f} (mínimo {THRESHOLD}). El ejemplo más parecido que me enseñaste fue «{ex}». Si me equivoqué, decí «no era eso».'}
            self._count('aprendido')
            teacher = entry['examples'][nearest].get('source', 'usuario') if nearest is not None else 'usuario'
            return {'answer': entry['answer'], 'kind': 'aprendido', 'intent': label, 'score': round(score, 3), 'teacher': teacher}

    def _label(self, key): return self.data['intents'].get(key, {}).get('label', key)
    def _fact_by_note(self, text):
        t = norm(text)
        for fid, fact in self.data['facts'].items():
            if t and (t in norm(fact['text']) or t == fid): return fid, fact
        return None
    def _propose(self, action, text):
        self.pending = {**action, 'expires': time.monotonic() + PENDING_SECONDS}
        return {'answer': text, 'kind': 'confirmación pendiente', 'action': 'confirmar'}
    def _confirm(self, p):
        try:
            if p['type'] == 'remember':
                self.remember(p['statement']); return {'answer': 'Listo, lo guardé en mi memoria. Preguntámelo cuando quieras.', 'kind': 'memoria guardada'}
            if p['type'] == 'forget':
                self.forget_fact(p['fid']); return {'answer': 'Listo, lo olvidé.', 'kind': 'memoria'}
            if p['type'] == 'teach':
                self.teach({'confirm': 'APRENDER', 'label': p['label'], 'answer': p['answer'], 'examples': p['examples'], 'source': 'usuario'})
                return {'answer': 'Aprendido. Podés sumar más formas de decirlo desde Enseñar.', 'kind': 'lote aprendido'}
            if p['type'] == 'negative':
                self.add_negative(p['label'], p['question'])
                return {'answer': 'Corregido. Para que aprenda la respuesta buena, tocá Enseñar o decime «cuando te diga … respondé …».', 'kind': 'corrección guardada'}
        except ValueError as e:
            return {'answer': 'No pude guardarlo: ' + str(e), 'kind': 'error de aprendizaje'}
    def add_negative(self, label, question):
        with self.lock:
            if label not in self.data['intents']: raise ValueError('Intención inexistente.')
            new = self._copy(); self._snapshot(new); entry = new['intents'][label]
            entry['examples'] = [e for e in entry['examples'] if norm(e['text']) != norm(question)] or entry['examples']
            entry.setdefault('negatives', [])
            if norm(question) not in {norm(x['text']) for x in entry['negatives']}: entry['negatives'] = (entry['negatives'] + [{'text': question.strip()[:500]}])[-MAX_EXAMPLES:]
            self.save(new)

    # ---------- crecimiento: preguntas sin respuesta, contadores, exámenes ----------
    def note_unknown(self, q):
        q = q.strip()[:300]
        if not norm(q) or len(norm(q)) > 300: return
        with self.lock:
            items = [x for x in self.unknown if norm(x['text']) != norm(q)] + [{'text': q, 'time': time.time()}]
            self.unknown = items[-MAX_UNKNOWN:]; self._save_unknown()
    def _drop_unknown(self, examples):
        keys = {norm(e) for e in examples}
        before = len(self.unknown); self.unknown = [x for x in self.unknown if norm(x['text']) not in keys]
        if len(self.unknown) != before: self._save_unknown()
    def _save_unknown(self): atomic(self.unknown_path, self.vault.seal(canon(self.unknown), AAD_UNKNOWN).encode())
    def dismiss_unknown(self, text):
        with self.lock: self._drop_unknown([text])
    def _count(self, kind):
        self.data['counters'][kind] = self.data['counters'].get(kind, 0) + 1  # en memoria; se persiste con el próximo guardado

    def stats(self):
        with self.lock:
            intents = self.data['intents']
            return {'intents': len(intents), 'examples': sum(len(x['examples']) for x in intents.values()),
                    'negatives': sum(len(x.get('negatives', [])) for x in intents.values()), 'facts': len(self.data['facts']),
                    'rollback': bool(self.data['history']), 'unknown': len(self.unknown), 'exams': self.data['exams'][-10:]}
    def catalog(self):
        with self.lock:
            out = []
            for key, x in sorted(self.data['intents'].items()):
                sources = sorted({e.get('source', 'usuario') for e in x['examples']})
                out.append({'key': key, 'label': x.get('label', key), 'examples': len(x['examples']), 'negatives': len(x.get('negatives', [])), 'sources': sources, 'answer': x['answer'][:160]})
            facts = [{'id': fid, 'text': second_person(f['text'])} for fid, f in sorted(self.data['facts'].items(), key=lambda kv: -kv[1]['updated'])]
            return {'intents': out, 'facts': facts, 'unknown': list(reversed(self.unknown))}

    def self_check(self, limit=300, seed=114):
        """Validación cruzada 'dejar uno afuera': cada ejemplo se esconde y se pregunta. Mide si Core GENERALIZA, no si memoriza."""
        with self.lock:
            self._ensure_cache()
            pool = [(label, i, e['text']) for label, x in self.data['intents'].items() if len(x['examples']) >= 3 for i, e in enumerate(x['examples'])]
            random.Random(seed).shuffle(pool); pool = pool[:limit]
            if not pool: return {'total': 0, 'correct': 0, 'wrong': 0, 'abstain': 0, 'accuracy': None}
            correct = wrong = abstain = 0; fails = []
            for label, i, text in pool:
                got, _ = self.classify(text, exclude=(label, i))
                if got == label: correct += 1
                elif got is None: abstain += 1
                else: wrong += 1; fails.append({'text': text, 'expected': label, 'got': got})
            return {'total': len(pool), 'correct': correct, 'wrong': wrong, 'abstain': abstain, 'accuracy': round(correct / len(pool), 3), 'confusions': fails[:10]}

    def exam(self, exam, record=True):
        """Examen independiente (frases que Core nunca vio, escritas por el otro maestro)."""
        t0 = time.perf_counter()
        with self.lock:
            known = set(self.data['intents'])
            pos = [(q, norm(l)) for q, l in exam['positivos'] if norm(l) in known]
            missing = sorted({l for _, l in exam['positivos'] if norm(l) not in known})
            hits = []; misses = []
            for q, l in pos:
                got, _ = self.classify(q)
                (hits if got == l else misses).append({'q': q, 'expected': l, 'got': got})
            fps = [q for q in exam['negativos'] if self.classify(q)[0] is not None]
        ms = (time.perf_counter() - t0) * 1000 / max(1, len(pos) + len(exam['negativos']))
        result = {'time': time.time(), 'name': exam['nombre'], 'author': exam['autor'], 'total': len(pos), 'correct': len(hits),
                  'accuracy': round(len(hits) / len(pos), 3) if pos else None, 'false_positives': len(fps), 'negatives': len(exam['negativos']),
                  'ms_per_question': round(ms, 2), 'missing_intents': missing, 'misses': misses[:10], 'fp_examples': fps[:10]}
        if record and pos:
            with self.lock:
                new = self._copy(); new['exams'] = (new['exams'] + [{k: result[k] for k in ('time', 'name', 'total', 'correct', 'accuracy', 'false_positives', 'negatives')}])[-30:]; self.save(new)
        return result
