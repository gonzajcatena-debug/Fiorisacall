"""rc5 (VIERNES): «Memoria de J.A.R.V.I.S. – V.I.E.R.N.E.S. · guardado de ChatGPT».

Cuando ChatGPT responde algo que Core no sabía, la pregunta y la respuesta se guardan solas (pedido de Gonza),
en un almacén SEPARADO de lo que enseñó Gonza (nunca lo mueve ni lo pisa). Reglas (MENSAJE 58):
  - Solo se reutiliza la misma pregunta. Se conservan el orden, los operadores y la puntuación interna.
  - Información que cambia (hoy, dólar, clima, precio…) se guarda con vencimiento corto o no se guarda.
  - No se guardan datos sensibles, errores, respuestas vacías ni órdenes de memoria.
  - Todo cifrado, con límite de tamaño (se descartan las menos usadas) y se puede borrar.
"""
import json, re, threading, time, unicodedata
from pathlib import Path
from secure109 import atomic, canon
from core114 import norm, FILLER

AAD = b'jv-respuestas-115'
MAX_ITEMS = 2000
DAY = 86400
VOLATILE_SHORT = re.compile(r'\b(hoy|ahora|ahorita|manana|ayer|esta (?:noche|tarde|semana)|dolar|cotizacion|precio|precios|cuanto (?:sale|cuesta|esta)|clima|temperatura|pronostico|llueve|lluvia|noticias?|resultado|partido|juega|hora|horario|abierto|transito)\b')
VOLATILE_LONG = re.compile(r'\b(ultim[oa]s?|actual(?:es|mente)?|nuev[oa]s?|reciente|este ano|version|presidente|campeon|record)\b')
SENSITIVE = re.compile(r'(contrase(?:n|ñ)a|password|clave|pin|token|cbu|cvu|dni|cuil|cuit|tarjeta|cvv|codigo de seguridad|\b\d{12,19}\b|\b\d{7,8}\b|[\w.+-]+@[\w-]+\.\w+)', re.I)
# 2.1.0: preguntas sobre el propio asistente: ChatGPT no sabe cómo funciona por dentro (mensaje 75), así que no se guardan.
SELF_QUESTION = re.compile(r'\b(?:quien|que|como) (?:es|sos|funciona|funcionas) (?:jarvis|viernes|el asistente|vos)\b|\btenes memoria\b|\b(?:estas|vas|podes|sabes|seguis|aprendes|guardas|recordas|tenes)\b(?:\s+\w+){0,3}\s+(?:aprend\w*|guard\w*|record\w*|memori\w*)|\bte llamas\b|\bquien sos\b|\bque sos\b')
MEMORY_COMMAND = re.compile(r'^(?:(?:jarvis|viernes)\s+)?(?:recorda|acordate|anota|guarda|memoriza|olvida|olvidate|borra|cuando te diga)\b')
STOP = FILLER | {'es', 'son', 'el', 'la', 'los', 'las', 'del', 'al', 'en', 'para', 'con', 'como', 'cual', 'cuales', 'que', 'quien',
                 'donde', 'cuando', 'cuanto', 'cuanta', 'me', 'mi', 'decime', 'sabes', 'podes', 'por', 'favor', 'una', 'un', 'lo', 'le', 'se', 'hay'}

def content(q):
    return frozenset(w for w in norm(q).split() if w not in STOP)

def cache_key(question):
    text = unicodedata.normalize('NFD', question.strip().lower())
    text = re.sub(r'[\u0301\u0308]', '', text)
    text = unicodedata.normalize('NFC', text)
    return ' '.join(text.removeprefix('¿').removesuffix('?').split())


def ttl_for(q):
    n = norm(q)
    if VOLATILE_SHORT.search(n): return DAY          # precios, clima, «hoy»: 24 h
    if VOLATILE_LONG.search(n): return 7 * DAY       # «último», «actual»: 7 días
    return None                                       # no vence

def savable(q, answer):
    n = norm(q)
    if not n or not answer or not answer.strip(): return False, 'respuesta vacía'
    if MEMORY_COMMAND.match(n): return False, 'orden de memoria (la maneja Core)'
    if SENSITIVE.search(q) or SENSITIVE.search(answer): return False, 'puede contener datos sensibles'
    if SELF_QUESTION.search(n): return False, 'pregunta sobre J.A.R.V.I.S. – V.I.E.R.N.E.S. (la contesta su propia memoria)'
    if len(q.strip()) > 500: return False, 'pregunta demasiado larga'
    if len(answer) > 6000: return False, 'respuesta demasiado larga'
    if len(content(q)) == 0: return False, 'pregunta sin contenido'
    return True, ''

class SavedAnswers:
    def __init__(self, path, vault):
        self.path = Path(path); self.vault = vault; self.lock = threading.RLock(); self.items = {}
        if self.path.exists(): self.items = json.loads(vault.open(self.path.read_text(), AAD))
    def _save(self, items):
        atomic(self.path, self.vault.seal(canon(items), AAD).encode())
        self.items = items

    def save(self, q, answer, source='chatgpt'):
        ok, why = savable(q, answer)
        if not ok: return {'saved': False, 'reason': why}
        key = cache_key(q); now = time.time(); ttl = ttl_for(q)
        with self.lock:
            new = self.items.copy()
            new[key] = {'q': q.strip(), 'a': answer.strip(), 'source': source, 'time': now,
                        'expires': now + ttl if ttl else None, 'uses': new.get(key, {}).get('uses', 0)}
            if len(new) > MAX_ITEMS:
                oldest = min((k for k in new if k != key), key=lambda k: (new[k]['uses'], new[k]['time']))
                del new[oldest]
            self._save(new)
            return {'saved': True, 'key': key, 'expires': new[key]['expires']}

    def find(self, q):
        key = cache_key(q)
        now = time.time()
        with self.lock:
            hit = self.items.get(key)
            if hit is None:
                key = norm(q)
                hit = self.items.get(key)
            if hit and cache_key(hit['q']) != cache_key(q):
                return None
            if not hit: return None
            if hit.get('expires') and hit['expires'] < now: return None  # vencida: se vuelve a consultar (y se reemplaza)
            hit['uses'] = hit.get('uses', 0) + 1
            return {'key': key, **hit}

    def forget(self, key):
        with self.lock:
            if key not in self.items: return False
            new = self.items.copy()
            del new[key]
            self._save(new)
            return True
    def clear(self):
        with self.lock: self._save({})
    def stats(self):
        with self.lock: return {'saved_answers': len(self.items)}
    def catalog(self, limit=50):
        with self.lock:
            rows = sorted(self.items.items(), key=lambda kv: -kv[1]['time'])[:limit]
            return [{'key': k, 'q': v['q'], 'a': v['a'][:200], 'time': v['time'], 'expires': v.get('expires'), 'uses': v.get('uses', 0)} for k, v in rows]
