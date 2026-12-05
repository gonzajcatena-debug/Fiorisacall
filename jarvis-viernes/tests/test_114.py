"""Pruebas 1.14 (VIERNES): Core que crece (memoria, correcciones, enseñanza hablada, herramientas, exámenes),
lotes de maestros, «Recordar este equipo» y actualizador con respaldo y vuelta atrás."""
import base64, hashlib, io, json, os, sys, tempfile, threading, time, unittest, uuid, zipfile
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from secure109 import Vault, canon, b64
import core113
from core114 import Core, norm
from examen114 import EXAMEN_VIERNES_CURRICULO_JARVIS as EXAM
import lotes114, actualizador114 as up, publicar114
from server import Bridge, LocalStore, ThreadingHTTPServer, make_handler, VERSION

CURRICULO = json.loads((ROOT / 'lotes' / 'LOTE-curriculo-JARVIS-1.14.json').read_text(encoding='utf-8'))
LOTE_V = json.loads((ROOT / 'lotes' / 'LOTE-VIERNES-2.0.0.json').read_text(encoding='utf-8'))

def fresh(tmp, vault=None):
    return Core(Path(tmp) / 'core113.enc', vault or Vault(os.urandom(32)))

class CoreGrowth(unittest.TestCase):
    def setUp(self): self.tmp = tempfile.TemporaryDirectory(); self.v = Vault(os.urandom(32)); self.c = fresh(self.tmp.name, self.v)
    def tearDown(self): self.tmp.cleanup()

    def test_keeps_what_113_learned(self):
        old = core113.Core(Path(self.tmp.name) / 'core113.enc', self.v)
        old.teach({'confirm': 'APRENDER', 'label': 'saludo', 'answer': 'Hola Gonzalo', 'examples': ['hola', 'buenas', 'hola jarvis']})
        old.teach({'confirm': 'APRENDER', 'label': 'saludo', 'answer': 'Hola de nuevo', 'examples': ['hola', 'buenas', 'hola jarvis']})
        c = fresh(self.tmp.name, self.v)
        self.assertEqual(c.answer('buenas tardes jarvis')[0], 'Hola de nuevo')
        c.rollback('DESHACER')  # instantánea con formato 1.13
        self.assertEqual(c.answer('hola')[0], 'Hola Gonzalo')

    def test_curriculum_exam_written_by_the_other_teacher(self):
        trained = {norm(e) for b in CURRICULO for e in b['examples']}
        self.assertFalse([q for q, _ in EXAM['positivos'] if norm(q) in trained], 'el examen no puede repetir frases del entrenamiento')
        self.c.teach_many(CURRICULO, 'APRENDER')
        r = self.c.exam(EXAM)
        self.assertGreaterEqual(r['correct'], 25, r['misses']); self.assertEqual(r['false_positives'], 0, r['fp_examples'])
        self.assertLess(r['ms_per_question'], 50)
        self.assertEqual(len(self.c.stats()['exams']), 1)

    def test_both_teachers_together_stay_safe(self):
        self.c.teach_many(CURRICULO, 'APRENDER'); self.c.teach_many(LOTE_V, 'APRENDER')
        r = self.c.exam(EXAM, record=False)
        self.assertEqual(r['false_positives'], 0); self.assertGreaterEqual(r['correct'], 25)
        s = self.c.self_check()
        self.assertLessEqual(s['wrong'] / s['total'], 0.03, s['confusions'])
        self.assertEqual(self.c.answer('chau jarvis, nos vemos')[1], 'aprendido')

    def test_rc3_development_set(self):
        """Piso de cobertura con el conjunto de desarrollo de VIERNES (no es el examen oficial)."""
        sys.path.insert(0, str(ROOT / 'tests')); from desarrollo_rc3 import POSITIVOS, NEGATIVOS
        self.c.teach_many(CURRICULO, 'APRENDER'); self.c.teach_many(LOTE_V, 'APRENDER')
        self.assertGreaterEqual(sum(self.c.classify(q)[0] == norm(l) for q, l in POSITIVOS), 27)
        self.assertLessEqual(len([q for q in NEGATIVOS if self.c.classify(q)[0]]), 1)

    def test_friday_the_day_is_not_the_assistant(self):
        self.c.teach_many(LOTE_V, 'APRENDER')
        self.assertIsNone(self.c.handle('el viernes me voy de viaje'))
        self.assertEqual(self.c.handle('chau viernes')['intent'], 'despedida')

    def test_one_undo_reverts_whole_import(self):
        self.c.teach_many(CURRICULO, 'APRENDER'); self.assertEqual(self.c.stats()['intents'], 5)
        self.c.rollback('DESHACER'); self.assertEqual(self.c.stats()['intents'], 0)

    def test_memory_needs_confirmation(self):
        r = self.c.handle('Jarvis, recordá que mi color favorito es el azul')
        self.assertEqual(r['kind'], 'confirmación pendiente'); self.assertIn('Tu color favorito es el azul', r['answer'])
        self.assertIsNone(self.c.handle('¿cuál es mi color favorito?'))  # cualquier otra cosa cancela; no se guardó
        self.c.handle('recordá que mi color favorito es el azul'); self.assertEqual(self.c.handle('no')['kind'], 'aprendizaje cancelado')
        self.assertEqual(self.c.stats()['facts'], 0)
        self.c.handle('recordá que mi color favorito es el azul'); self.c.handle('sí')
        self.assertEqual(self.c.handle('¿cuál es mi color favorito?')['answer'], 'Tu color favorito es el azul.')
        self.assertIsNone(self.c.handle('¿cuál es el color del cielo en marte?'))
        self.assertIn('Tu color favorito', self.c.handle('qué recordás')['answer'])
        c2 = fresh(self.tmp.name, self.v); self.assertEqual(c2.handle('cuál es mi color favorito?')['kind'], 'memoria')  # persiste cifrado
        self.assertNotIn('azul', (Path(self.tmp.name) / 'core113.enc').read_text())
        self.c.handle('olvidá mi color favorito'); self.c.handle('dale')
        self.assertIsNone(self.c.handle('¿cuál es mi color favorito?'))

    def test_teach_by_talking_and_latest_wins(self):
        self.c.teach_many(CURRICULO, 'APRENDER')
        r = self.c.handle('cuando te diga «buenas noches jarvis» respondé «Que descanses, Gonza»')
        self.assertEqual(r['kind'], 'confirmación pendiente'); self.c.handle('sí')
        self.assertEqual(self.c.handle('buenas noches jarvis')['answer'], 'Que descanses, Gonza')
        self.assertEqual(self.c.handle('hola')['intent'], 'saludo')

    def test_correction_blocks_wrong_answer(self):
        self.c.teach({'confirm': 'APRENDER', 'label': 'saludo', 'answer': 'Hola', 'examples': ['hola', 'buenas', 'hola jarvis', 'buen día']})
        self.assertEqual(self.c.handle('buenas tardes')['intent'], 'saludo')
        self.assertIn('similitud', self.c.handle('¿por qué respondiste eso?')['answer'])
        r = self.c.handle('no era eso'); self.assertEqual(r['kind'], 'confirmación pendiente'); self.c.handle('sí')
        self.assertIsNone(self.c.handle('buenas tardes'))
        self.assertEqual(self.c.handle('hola')['intent'], 'saludo')
        self.assertEqual(self.c.stats()['negatives'], 1)

    def test_tools(self):
        cases = {'calculá (2+3)*4': 'Resultado: 20', 'cuánto es el 15% de 2000': 'Resultado: 300', 'cuánto es raíz de 144 más 3 al cuadrado': 'Resultado: 21',
                 'cuánto es 7 dividido 2': 'Resultado: 3,5', 'convertí 10 km a metros': '10 km = 10.000 metros', 'pasá 100 c a f': '100 °C = 212 °F'}
        for q, a in cases.items(): self.assertEqual(self.c.answer(q)[0], a, q)
        self.assertTrue(self.c.answer('qué hora es')[0].startswith('Son las'))
        self.assertIn('de 20', self.c.answer('qué día es hoy')[0])
        for bad in ('calculá __import__("os")', 'calculá 2**999999', 'calculá 9'*50): self.assertIsNone(self.c.answer(bad))

    def test_unknown_questions_are_kept_to_teach_later(self):
        self.c.note_unknown('¿cómo está el clima en Rosario?'); self.c.note_unknown('cómo está el clima en rosario')
        self.assertEqual(self.c.stats()['unknown'], 1)
        self.c.teach({'confirm': 'APRENDER', 'label': 'clima', 'answer': 'Mirá el pronóstico.', 'examples': ['cómo está el clima en Rosario']})
        self.assertEqual(self.c.stats()['unknown'], 0)

class Batches(unittest.TestCase):
    def test_same_rules_as_jarvis_validator(self):
        good = {'label': 'x', 'answer': 'y', 'examples': ['a'], 'source': 'jarvis'}
        self.assertEqual(len(lotes114.read_batches('﻿' + json.dumps(good))), 1)
        for bad in ({**good, 'source': 'otro'}, {**good, 'examples': []}, {**good, 'examples': ['a'] * 31}, {**good, 'examples': ['Hola', 'hola!']}, {**good, 'label': ' '}, [good] * 21):
            with self.assertRaises(ValueError): lotes114.read_batches(json.dumps(bad))
        with self.assertRaises(ValueError): lotes114.read_batches('{no es json')
        for name in ('LOTE-curriculo-JARVIS-1.14.json', 'LOTE-VIERNES-2.0.0.json'):
            lotes114.read_batches((ROOT / 'lotes' / name).read_text(encoding='utf-8'))

class Http114(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); p = Path(self.tmp.name); self.v = Vault(os.urandom(32))
        class P:
            demo = False; single_agent = True; calls = 0
            def ready(s): return True
            def ask(s, *a): s.calls += 1; return 'respuesta externa', {}
        self.p = P(); self.bridge = Bridge(LocalStore(p / 'historial.sqlite3', self.v), self.p); self.bridge.data_dir = p
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), make_handler(self.bridge, 'secreto-de-prueba'))
        threading.Thread(target=self.server.serve_forever, daemon=True).start(); self.url = f'http://127.0.0.1:{self.server.server_port}'
    def tearDown(self): self.server.shutdown(); self.server.server_close(); self.tmp.cleanup()
    def req(self, path, data=None, auth=True, cookie=None):
        h = {'Content-Type': 'application/json', 'Origin': self.url}
        if auth: h['Authorization'] = 'Basic ' + base64.b64encode(b'jarvis:secreto-de-prueba').decode()
        if cookie: h['Cookie'] = cookie
        r = Request(self.url + path, data=None if data is None else json.dumps(data).encode(), headers=h, method='GET' if data is None else 'POST')
        class NoRedirect(__import__('urllib.request').request.HTTPRedirectHandler):
            def redirect_request(self, *a, **k): return None
        opener = __import__('urllib.request').request.build_opener(NoRedirect)
        try:
            with opener.open(r, timeout=10) as x: return x.status, x.headers, x.read()
        except HTTPError as e: return e.code, e.headers, e.read()
    def chat(self, q, local=False):
        return json.loads(self.req('/api/chat', {'id': str(uuid.uuid4()), 'question': q, 'target': 'jarvis', 'collaborate': False, 'local_only': local})[2])

    def test_import_preview_and_learning_visible(self):
        code, _, body = self.req('/api/core', {'action': 'preview', 'text': json.dumps(CURRICULO)})
        self.assertEqual(code, 200); b = json.loads(body)['batches']; self.assertEqual(len(b), 5); self.assertEqual(b[0]['rows'][0]['status'], 'nuevo')
        self.assertEqual(json.loads(self.req('/api/core')[2])['intents'], 0)  # la vista previa no aprende
        s = json.loads(self.req('/api/core', {'action': 'import', 'batches': CURRICULO, 'confirm': 'APRENDER'})[2]); self.assertEqual(s['intents'], 5)
        self.assertEqual(self.req('/api/core', {'action': 'import', 'batches': CURRICULO})[0], 400)  # sin aprobación
        r = self.chat('hola che'); self.assertEqual(r['source'], 'core_local'); self.assertEqual(self.p.calls, 0)
        exam = json.loads(self.req('/api/core', {'action': 'exam', 'name': 'curriculo-jarvis'})[2]); self.assertGreaterEqual(exam['accuracy'], .9)
        lotes = json.loads(self.req('/api/core/lotes')[2])['lotes']; self.assertEqual({l['file'] for l in lotes}, {'LOTE-curriculo-JARVIS-1.14.json', 'LOTE-VIERNES-2.0.0.json'})

    def test_unknown_goes_to_chatgpt_and_is_kept(self):
        r = self.chat('¿cuál es la capital de Mongolia?'); self.assertEqual(r['origin'], 'ChatGPT'); self.assertEqual(self.p.calls, 1)
        cat = json.loads(self.req('/api/core/catalog')[2]); self.assertEqual(cat['unknown'][0]['text'], '¿cuál es la capital de Mongolia?')
        self.assertEqual(self.chat('jarvis, aprendé esto')['core_action'], 'abrir_ensenar')
        self.assertEqual(self.chat('qué hora es')['origin'], 'Memoria de J.A.R.V.I.S. – V.I.E.R.N.E.S. · herramienta (fecha y hora)'); self.assertEqual(self.p.calls, 1)

    def test_remember_device_ticket_and_forget(self):
        self.assertEqual(self.req('/api/status', auth=False)[0], 401)
        t = json.loads(self.req('/api/launch-ticket', {})[2])['ticket']
        code, h, _ = self.req('/entrar?pase=' + t, auth=False); self.assertEqual(code, 303)
        cookie = h['Set-Cookie']; self.assertIn('HttpOnly', cookie); self.assertIn('SameSite=Strict', cookie)
        session = cookie.split(';')[0]
        self.assertEqual(self.req('/api/status', auth=False, cookie=session)[0], 200)
        self.assertEqual(self.req('/entrar?pase=' + t, auth=False)[0], 403)  # un solo uso
        self.assertEqual(self.req('/entrar?pase=inventado', auth=False)[0], 403)
        self.assertEqual(self.req('/api/launch-ticket', {}, auth=False)[0], 401)  # sin credenciales no hay pase
        (Path(self.tmp.name) / 'recordar-equipo.enc').write_text('x')
        self.assertTrue(json.loads(self.req('/api/device')[2])['remembered'])
        self.assertEqual(self.req('/api/device/forget', {'confirm': 'OLVIDAR'}, auth=False, cookie=session)[0], 200)
        self.assertFalse((Path(self.tmp.name) / 'recordar-equipo.enc').exists())
        self.assertEqual(self.req('/api/status', auth=False, cookie=session)[0], 401)

    def test_diagnostic_reports_process_usage(self):
        d = json.loads(self.req('/api/diagnostic')[2]); self.assertIn('ram_mb', d['process']); self.assertEqual(d['version'], VERSION)

def make_package(src, version, key=None, tamper=None, extra=None):
    out = Path(tempfile.mkdtemp())
    path, digest, n = publicar114.build(src, version, 'notas de prueba', key, out)
    if tamper or extra:
        data = io.BytesIO()
        with zipfile.ZipFile(path) as zin, zipfile.ZipFile(data, 'w') as zout:
            for i in zin.infolist():
                b = zin.read(i)
                if tamper and i.filename.endswith(tamper): b += b'#alterado'
                zout.writestr(i, b)
            for name, b in (extra or {}).items(): zout.writestr(name, b)
        path.write_bytes(data.getvalue())
    return path

class Updater(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()); self.root = self.tmp / 'instalada'; self.data = self.tmp / 'datos'; self.new = self.tmp / 'nueva'
        for d in (self.root, self.data, self.new): d.mkdir()
        (self.root / 'server.py').write_text("VERSION='1.14'\n"); (self.root / 'app.js').write_text('viejo')
        (self.new / 'server.py').write_text("VERSION='1.15'\n"); (self.new / 'app.js').write_text('nuevo'); (self.new / 'lotes').mkdir(); (self.new / 'lotes' / 'L.json').write_text('[]')
        (self.data / 'historial.sqlite3').write_text('datos de Gonza')
    def plan(self, zip_path):
        info = up.inspect(zip_path, '1.14'); st = up.stage(info, self.data)
        from aprobacion116 import approve
        approve(st, self.data, Vault(os.urandom(32)), info['version'], info['sha256'])
        return {'root': str(self.root), 'data': str(self.data), 'staging': str(st), 'backup': str(self.data / 'updates' / 'respaldo'), 'version': info['version'], 'previous': '1.14'}

    def test_inspect_accepts_good_and_rejects_bad(self):
        info = up.inspect(make_package(self.new, '1.15'), '1.14'); self.assertEqual(info['version'], '1.15'); self.assertEqual(info['files'], 3); self.assertFalse(info['signed'])
        with self.assertRaisesRegex(ValueError, 'no es más nueva'): up.inspect(make_package(self.new, '1.13'), '1.14')
        with self.assertRaisesRegex(ValueError, 'SHA-256'): up.inspect(make_package(self.new, '1.15', tamper='app.js'), '1.14')
        with self.assertRaisesRegex(ValueError, 'peligrosa'): up.inspect(make_package(self.new, '1.15', extra={'../../evil.py': b'x'}), '1.14')
        bad = self.tmp / 'JARVIS-VIERNES-1.16.zip'; bad.write_bytes(b'PK\x03\x04 cortado');
        with self.assertRaisesRegex(ValueError, 'dañado'): up.inspect(bad, '1.14')

    def test_signature_required_when_key_configured(self):
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from secure109 import raw_public
        k = Ed25519PrivateKey.generate(); other = Ed25519PrivateKey.generate(); pub = raw_public(k)
        self.assertTrue(up.inspect(make_package(self.new, '1.15', key=k), '1.14', pub)['signed'])
        with self.assertRaisesRegex(ValueError, 'Falta la firma'): up.inspect(make_package(self.new, '1.15'), '1.14', pub)
        with self.assertRaisesRegex(ValueError, 'NO es válida'): up.inspect(make_package(self.new, '1.15', key=other), '1.14', pub)

    def test_find_in_downloads(self):
        p = make_package(self.new, '1.15'); (self.data / 'actualizaciones').mkdir(); target = self.data / 'actualizaciones' / p.name; target.write_bytes(p.read_bytes())
        best, rejected = up.find(self.data, '1.14'); self.assertEqual(best['version'], '1.15')

    def test_apply_ok_keeps_data(self):
        ok = up.run_apply(self.plan(make_package(self.new, '1.15')), start=lambda v, d, t: v == '1.15')
        self.assertTrue(ok); self.assertEqual((self.root / 'app.js').read_text(), 'nuevo'); self.assertTrue((self.root / 'lotes' / 'L.json').exists())
        self.assertEqual((self.data / 'historial.sqlite3').read_text(), 'datos de Gonza')
        r = up.last_result(self.data); self.assertTrue(r['ok']); self.assertEqual(r['version'], '1.15')
        # «Volver a la versión anterior» desde la interfaz
        self.assertTrue(up.run_revert({'root': str(self.root), 'data': str(self.data), 'backup': r['backup'], 'previous': '1.14', 'current': '1.15'}, start=lambda v, d, t: True))
        self.assertEqual((self.root / 'app.js').read_text(), 'viejo'); self.assertFalse((self.root / 'lotes' / 'L.json').exists())

    def test_failed_health_check_rolls_back(self):
        started = []
        ok = up.run_apply(self.plan(make_package(self.new, '1.15')), start=lambda v, d, t: started.append(v) or v == '1.14')
        self.assertFalse(ok); self.assertEqual(started, ['1.15', '1.14'])
        self.assertEqual((self.root / 'app.js').read_text(), 'viejo'); self.assertEqual((self.root / 'server.py').read_text(), "VERSION='1.14'\n")
        self.assertFalse((self.root / 'lotes' / 'L.json').exists()); self.assertEqual((self.data / 'historial.sqlite3').read_text(), 'datos de Gonza')
        self.assertIn('prueba de salud', up.last_result(self.data)['message'])

    def test_crash_during_health_check_still_rolls_back(self):
        def boom(v, d, t):
            if v == '1.15': raise RuntimeError('no arrancó')
            return True
        self.assertFalse(up.run_apply(self.plan(make_package(self.new, '1.15')), start=boom))
        self.assertEqual((self.root / 'app.js').read_text(), 'viejo'); self.assertIn('no arrancó', (self.data / 'updates' / 'actualizador.log').read_text())

    def test_real_helper_process(self):
        """El auxiliar corre como proceso aparte (como en Windows). Acá no hay DPAPI: la prueba de salud falla y tiene que volver atrás solo."""
        import subprocess
        plan = self.plan(make_package(self.new, '1.15')); pp = self.data / 'plan.json'; pp.write_text(json.dumps(plan))
        r = subprocess.run([sys.executable, str(ROOT / 'actualizador114.py'), '--aplicar', str(pp)], cwd=str(ROOT), timeout=120, capture_output=True, text=True)
        self.assertEqual((self.root / 'app.js').read_text(), 'viejo', r.stderr); self.assertFalse(up.last_result(self.data)['ok'])

    def test_waits_for_running_server(self):
        from lanzador114 import try_lock
        lock = try_lock(self.data / 'servidor.lock'); plan = self.plan(make_package(self.new, '1.15'))
        t = threading.Timer(1.0, lock.close); t.start()
        self.assertTrue(up.run_apply(plan, start=lambda v, d, tt: True)); t.join()

    def test_release_candidates_order(self):
        t = up.version_tuple
        self.assertLess(t('1.14'), t('2.0.0-rc2')); self.assertLess(t('2.0.0-rc2'), t('2.0.0-rc3')); self.assertLess(t('2.0.0-rc3'), t('2.0.0')); self.assertLess(t('2.0.0'), t('2.0.1'))
        self.assertEqual(up.inspect(make_package(self.new, '2.0.0-rc4'), '2.0.0-rc3')['version'], '2.0.0-rc4')
        with self.assertRaisesRegex(ValueError, 'no es más nueva'): up.inspect(make_package(self.new, '2.0.0-rc3'), '2.0.0')
        for bad in ('2.0.0rc3', '2.0.0-beta', 'v2.0'):
            with self.assertRaises(ValueError): t(bad)

    def test_real_package_is_valid(self):
        """El propio paquete 1.14 se puede publicar con su manifiesto (las próximas versiones actualizan desde la interfaz)."""
        p = make_package(ROOT, '1.14.1'); info = up.inspect(p, '1.14'); self.assertGreater(info['files'], 50)
        with zipfile.ZipFile(p) as z: self.assertFalse([n for n in z.namelist() if '__pycache__' in n or '/.' in n])

if __name__ == '__main__': unittest.main()
