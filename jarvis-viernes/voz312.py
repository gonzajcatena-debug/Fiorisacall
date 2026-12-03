"""3.1.2 VIERNES: voz local (opcional y experimental).

Motor local Vosk: el audio NO sale de la PC. Se instala aparte con INSTALAR_VOZ.bat (gratis: pip vosk + modelos de
alphacephei). Si no está instalado, la pantalla usa el dictado de Chrome (el audio va a Google) y lo avisa.

Perfil de voz: NO clona la voz. Guarda solo un promedio de «huellas» numéricas (x-vector del modelo de hablante),
cifrado con la clave local (DPAPI). Sirve para que Jarvis atienda órdenes de Gonza y no de otra voz. Es experimental:
con ruido o resfrío puede fallar; por eso las acciones sensibles NUNCA se ejecutan por voz (se confirman en pantalla).
"""
import json, math, os, secrets, sys, threading, time, urllib.request, zipfile
from pathlib import Path

FOLDER = 'voz312'
ASR_MODEL = 'vosk-model-small-es-0.42'
SPK_MODEL = 'vosk-model-spk-0.4'
BASE_URL = 'https://alphacephei.com/vosk/models/'
PROFILE_FILE = 'perfil-voz312.enc'; PROFILE_AAD = b'jv-perfil-voz-312'
RATE = 16000
MAX_CHUNK = 64000          # ~2 s de audio por envío
MAX_SESSIONS = 2
SESSION_IDLE = 120         # s sin audio: la sesión se cierra sola
ENROLL_MIN = 3             # frases para crear el perfil
THRESHOLD = 0.55           # similitud mínima (coseno) para «es Gonza»


def cosine(a, b):
    if not a or not b or len(a) != len(b): return 0.0
    num = sum(x * y for x, y in zip(a, b)); den = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return num / den if den else 0.0


def mean(vectors):
    n = len(vectors); return [sum(v[i] for v in vectors) / n for i in range(len(vectors[0]))]


class Voice:
    """loader= permite probarlo sin Vosk (pruebas)."""
    def __init__(self, data, vault=None, loader=None):
        self.data = Path(data) if data else None; self.vault = vault; self.loader = loader
        self.lock = threading.Lock(); self.sessions = {}; self._models = None; self.error = None

    # ---------- instalación ----------
    def folder(self): return self.data / FOLDER if self.data else None

    def vosk_installed(self):
        if self.loader: return True
        try:
            import importlib.util; return importlib.util.find_spec('vosk') is not None
        except Exception: return False

    def models_present(self):
        f = self.folder(); return bool(f and (f / ASR_MODEL / 'conf').is_dir())

    def speaker_present(self):
        f = self.folder(); return bool(f and (f / SPK_MODEL).is_dir())

    def ready(self): return self.vosk_installed() and (self.loader is not None or self.models_present())

    def models(self):
        if self._models is None:
            if self.loader: self._models = self.loader()
            else:
                import vosk
                try: vosk.SetLogLevel(-1)
                except Exception: pass
                f = self.folder()
                spk = vosk.SpkModel(str(f / SPK_MODEL)) if self.speaker_present() else None
                self._models = (vosk.Model(str(f / ASR_MODEL)), spk, vosk.KaldiRecognizer)
        return self._models

    # ---------- perfil de voz ----------
    def profile(self):
        p = self.data / PROFILE_FILE if self.data else None
        if not p or not p.is_file() or not self.vault: return None
        try:
            x = json.loads(self.vault.open(p.read_text(), PROFILE_AAD))
            return x if isinstance(x.get('vector'), list) else None
        except Exception: return None

    def save_profile(self, vectors):
        from secure109 import atomic
        if not self.vault: raise ValueError('Sin clave local: no se puede guardar el perfil de voz.')
        if len(vectors) < ENROLL_MIN: raise ValueError(f'Faltan frases: se necesitan {ENROLL_MIN}.')
        rec = {'vector': mean(vectors), 'muestras': len(vectors), 'desde': time.strftime('%Y-%m-%d %H:%M')}
        atomic(self.data / PROFILE_FILE, self.vault.seal(json.dumps(rec).encode(), PROFILE_AAD).encode())
        return {'ok': True, 'muestras': len(vectors)}

    def forget_profile(self):
        if self.data: (self.data / PROFILE_FILE).unlink(missing_ok=True)
        return {'ok': True}

    def status(self):
        p = self.profile()
        return {'motor': 'local' if self.ready() else 'chrome', 'vosk': self.vosk_installed(), 'modelo': self.models_present() or bool(self.loader),
                'hablante': self.speaker_present() or bool(self.loader), 'perfil': bool(p), 'perfil_muestras': p['muestras'] if p else 0,
                'frases_perfil': ENROLL_MIN, 'error': self.error}

    # ---------- sesiones de escucha ----------
    def _sweep(self):
        t = time.monotonic()
        for k in [k for k, s in self.sessions.items() if t - s['t'] > SESSION_IDLE]: self.sessions.pop(k, None)

    def start(self, kind='listen'):
        if kind not in ('listen', 'enroll'): raise ValueError('Modo inválido.')
        if not self.ready(): raise ValueError('La voz local no está instalada. Ejecutá INSTALAR_VOZ.bat o usá el dictado de Chrome.')
        with self.lock:
            self._sweep()
            if len(self.sessions) >= MAX_SESSIONS: self.sessions.pop(next(iter(self.sessions)))
            try:
                model, spk, Rec = self.models()
                rec = Rec(model, RATE, spk) if spk is not None else Rec(model, RATE)
            except Exception as e:
                self.error = 'No se pudo abrir el motor de voz local.'; raise ValueError(self.error) from None
            sid = secrets.token_urlsafe(12)
            self.sessions[sid] = {'rec': rec, 'kind': kind, 't': time.monotonic(), 'vectors': []}
            return {'sesion': sid, 'perfil': self.profile() is not None}

    def _final(self, s, raw):
        try: res = json.loads(raw)
        except ValueError: return None
        text = (res.get('text') or '').strip()
        if not text: return None
        out = {'texto': text}
        vec = res.get('spk')
        if isinstance(vec, list) and vec:
            if s['kind'] == 'enroll': s['vectors'].append([float(x) for x in vec]); out['muestras'] = len(s['vectors'])
            else:
                p = self.profile()
                if p:
                    sim = cosine(p['vector'], vec); out['similitud'] = round(sim, 3); out['es_gonza'] = sim >= THRESHOLD
        return out

    def feed(self, sid, pcm):
        if not isinstance(pcm, (bytes, bytearray)) or len(pcm) > MAX_CHUNK or len(pcm) % 2: raise ValueError('Audio inválido.')
        with self.lock:
            s = self.sessions.get(sid)
            if not s: raise ValueError('La escucha terminó. Tocá el micrófono de nuevo.')
            s['t'] = time.monotonic()
            finals = []
            if s['rec'].AcceptWaveform(bytes(pcm)):
                f = self._final(s, s['rec'].Result())
                if f: finals.append(f)
                partial = ''
            else:
                try: partial = json.loads(s['rec'].PartialResult()).get('partial', '')
                except ValueError: partial = ''
            return {'parcial': partial, 'finales': finals}

    def stop(self, sid, save=False):
        with self.lock:
            s = self.sessions.pop(sid, None)
        if not s: return {'finales': []}
        f = self._final(s, s['rec'].FinalResult())
        out = {'finales': [f] if f else []}
        if s['kind'] == 'enroll':
            out['muestras'] = len(s['vectors'])
            if save: out.update(self.save_profile(s['vectors']))
        return out


# ---------- instalador (lo llama INSTALAR_VOZ.bat) ----------
def install(data, opener=urllib.request.urlopen, out=print):
    f = Path(data) / FOLDER; f.mkdir(parents=True, exist_ok=True)
    for name in (ASR_MODEL, SPK_MODEL):
        if (f / name).is_dir(): out('Ya estaba:', name); continue
        out('Descargando', name, '(puede tardar unos minutos)…')
        tmp = f / (name + '.zip.part')
        with opener(BASE_URL + name + '.zip', timeout=60) as r, tmp.open('wb') as w:
            while True:
                b = r.read(1 << 20)
                if not b: break
                w.write(b)
        with zipfile.ZipFile(tmp) as z:
            root = f.resolve()
            for m in z.namelist():  # nunca fuera de la carpeta de voz
                if not (f / m).resolve().is_relative_to(root): raise SystemExit('ZIP de modelo inválido. No se instala nada.')
            z.extractall(f)
        tmp.unlink(missing_ok=True)
        out('Listo:', name)
    out('Voz local instalada. Abrí Jarvis y tocá el micrófono: el audio ya no sale de la PC.')
    return True


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from lanzador114 import data_dir
    if '--instalar' in sys.argv: install(data_dir())
    else: print(json.dumps(Voice(data_dir()).status(), ensure_ascii=False))
