"""Pruebas rc5 (VIERNES): Memoria de Jarvis primero, guardado automático de ChatGPT con reglas, botón de ChatGPT,
protección de lo enseñado por Gonza, mensajes de varios renglones y regresiones de la prueba en la Lenovo."""
import json, os, sys, tempfile, time, unittest, uuid
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from secure109 import Vault
from server import Bridge, LocalStore
from respuestas115 import SavedAnswers, savable, ttl_for
import lotes114

CURRICULO = json.loads((ROOT / 'lotes' / 'LOTE-curriculo-JARVIS-1.14.json').read_text(encoding='utf-8'))

class Plan:
    demo = False; single_agent = True
    def __init__(self): self.calls = []
    def ready(self): return True
    def ask(self, who, task, ctx): self.calls.append(ctx['question']); return 'Respuesta de ChatGPT a: ' + ctx['question'], {}

class Rc5(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.p = Path(self.tmp.name); self.v = Vault(os.urandom(32)); self.plan = Plan()
        self.b = Bridge(LocalStore(self.p / 'historial.sqlite3', self.v), self.plan)
    def tearDown(self): self.tmp.cleanup()
    def ask(self, q, local=False): return self.b.start({'question': q, 'id': str(uuid.uuid4()), 'target': 'jarvis', 'collaborate': False, 'local_only': local})

    def test_memory_first_autosave_survives_restart(self):
        r = self.ask('¿cuál es la capital de Mongolia?'); self.assertEqual(r['origin'], 'ChatGPT'); self.assertTrue(r['memory_save']['saved'])
        r2 = self.ask('cual es la capital de mongolia'); self.assertTrue(r2['origin'].startswith('Memoria de J.A.R.V.I.S. – V.I.E.R.N.E.S. · guardado de ChatGPT')); self.assertEqual(len(self.plan.calls), 1)
        b2 = Bridge(LocalStore(self.p / 'historial.sqlite3', self.v), self.plan)  # reinicio
        r3 = b2.start({'question': '¿Cuál es la capital de Mongolia?', 'id': str(uuid.uuid4()), 'target': 'jarvis', 'collaborate': False})
        self.assertIn('guardado de ChatGPT', r3['origin']); self.assertEqual(len(self.plan.calls), 1)
        self.assertNotIn('Mongolia', (self.p / 'respuestas115.enc').read_text())  # cifrado

    def test_similar_but_different_question_goes_to_chatgpt(self):
        self.ask('¿cuál es la capital de Francia?')
        r = self.ask('¿cuál es la capital de Italia?'); self.assertEqual(r['origin'], 'ChatGPT'); self.assertEqual(len(self.plan.calls), 2)

    def test_volatile_and_sensitive_rules(self):
        self.assertEqual(ttl_for('¿cuánto está el dólar hoy?'), 86400); self.assertEqual(ttl_for('¿cuál es la última versión de Windows?'), 7 * 86400); self.assertIsNone(ttl_for('capital de Mongolia'))
        for q, a in (('mi contraseña es hola123', 'ok'), ('mi DNI es 30123456', 'ok'), ('recordá que mi auto es rojo', 'ok'), ('hola', ''), ('mail', 'escribí a juan@example.com')):
            self.assertFalse(savable(q, a)[0], q)
        s = SavedAnswers(self.p / 'x.enc', self.v); s.save('¿cuánto está el dólar hoy?', '1000')
        s.items[next(iter(s.items))]['expires'] = time.time() - 1
        self.assertIsNone(s.find('cuánto está el dólar hoy'))  # vencida → se vuelve a consultar

    def test_forget_last_saved_answer(self):
        self.ask('¿qué es la fotosíntesis?')
        self.assertIn('borré', self.ask('no guardes esto')['answer'])
        self.assertEqual(self.ask('¿qué es la fotosíntesis?')['origin'], 'ChatGPT')

    def test_chatgpt_toggle(self):
        self.assertTrue(self.b.chatgpt_connected()); self.b.set_chatgpt(False)
        r = self.ask('¿cuál es la capital de Perú?'); self.assertIn('abstención', r['origin']); self.assertIn('desconectado', r['answer']); self.assertEqual(self.plan.calls, [])
        b2 = Bridge(LocalStore(self.p / 'historial.sqlite3', self.v), self.plan); self.assertFalse(b2.chatgpt_connected())  # se recuerda
        self.b.set_chatgpt(True); self.assertEqual(self.ask('¿cuál es la capital de Perú?')['origin'], 'ChatGPT')

    def test_multiline_runs_memory_commands_locally(self):
        self.b.core.teach_many(CURRICULO, 'APRENDER')
        r = self.ask('hola che\nrecordá que mi equipo es la Lenovo G475'); self.assertEqual(self.plan.calls, [])
        self.assertIn('Hola, Gonza', r['answer']); self.assertIn('¿Guardo en memoria', r['answer'])
        self.ask('sí'); self.assertEqual(self.ask('¿cuál es mi equipo?')['answer'], 'Tu equipo es la Lenovo G475.')
        r = self.ask('hola che\n¿cuál es la capital de Chile?')  # una parte local y otra externa
        self.assertEqual(self.plan.calls, ['¿cuál es la capital de Chile?']); self.assertIn('Hola, Gonza', r['answer']); self.assertIn('Respuesta de ChatGPT', r['answer'])

    def test_teacher_batch_cannot_take_gonzas_examples(self):
        c = self.b.core
        c.teach({'confirm': 'APRENDER', 'label': 'hola', 'answer': 'Hola gonza, como estas?', 'examples': ['hola', 'buenas', 'hola jarvis'], 'source': 'usuario'})
        prev = lotes114.preview(c, json.dumps(CURRICULO))
        self.assertTrue(any(r['status'].startswith('lo enseñaste vos') for b in prev for r in b['rows']))
        c.teach_many(CURRICULO, 'APRENDER')
        self.assertEqual(len(c.data['intents']['hola']['examples']), 3)
        self.assertEqual(self.ask('hola')['answer'], 'Hola gonza, como estas?')
        self.assertEqual(self.ask('hola')['origin'], 'Memoria de J.A.R.V.I.S. – V.I.E.R.N.E.S. · enseñado por vos')
        self.assertEqual(self.ask('qué onda')['origin'], 'Memoria de J.A.R.V.I.S. – V.I.E.R.N.E.S. · lote de J.A.R.V.I.S.')

    def test_ram_measured(self):
        from server import process_usage
        self.assertIsNotNone(process_usage()['ram_mb'])

class UpdateChannel(unittest.TestCase):
    def test_drive_folder_is_trusted_channel(self):
        import publicar114, actualizador114 as up
        tmp = Path(tempfile.mkdtemp()); drive = tmp / 'Mi unidad' / 'J.A.R.V.I.S-VIERNES' / 'ACTUALIZACIONES'; drive.mkdir(parents=True)
        src = tmp / 'src'; src.mkdir(); (src / 'server.py').write_text("VERSION='2.0.0-rc6'")
        os.environ['JV_DRIVE_DIR'] = str(drive)
        try:
            path, digest, n = publicar114.build(src, '2.0.0-rc6', 'prueba', None, drive)
            best, rejected = up.find(tmp / 'datos', '2.0.0-rc5')
            self.assertEqual(best['version'], '2.0.0-rc6'); self.assertTrue(best['trusted'])
            other = tmp / 'otra'; other.mkdir(); p2, _, _ = publicar114.build(src, '2.0.0-rc6', '', None, other)
            self.assertFalse(up.inspect(p2, '2.0.0-rc5')['trusted'])  # descargado a mano: hay que confirmar con el SHA-256
        finally:
            del os.environ['JV_DRIVE_DIR']

class Launcher(unittest.TestCase):
    def test_log_path_and_stop_other_without_server(self):
        import lanzador114
        d = Path(tempfile.mkdtemp())
        self.assertEqual(lanzador114.real_log_path(d), d / 'desktop113.log')
        self.assertFalse(lanzador114.stop_other(d, Vault(os.urandom(32)), wait=1))  # no hay otra versión abierta

    def test_vbs_detects_temp_and_is_ansi(self):
        b = (ROOT / 'INSTALAR-ACCESO-DIRECTO.vbs').read_bytes()
        b.decode('cp1252'); self.assertNotIn(b'\xc3', b)  # sin UTF-8 (evita «asociaciÃ³n»)
        self.assertIn(b'rar$', b); self.assertIn(b'JARVIS.pyw', b)

if __name__ == '__main__': unittest.main()
