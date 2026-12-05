"""3.1.2/3.1.3 VIERNES (+ correcciones de Gemini): nunca más «Cerrá la instancia anterior», Reiniciar/Apagar, Conectar V.I.E.R.N.E.S., voz local y órdenes por voz."""
import io, json, os, shutil, subprocess, sys, tempfile, threading, time, unittest, zipfile
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from secure109 import Vault
import lanzador114 as L
import server as S
import voz312
from server import Bridge, LocalStore, ThreadingHTTPServer, make_handler, VERSION
from test_310 import CAP, rec
EXAM = rec('GEN-X0001', '¿Cuál es la capital de Perú?', 'Lima', uso='examen')

ROOT = Path(__file__).resolve().parents[1]


class Instancia312(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.d = Path(self.tmp.name)

    def test_archivo_de_instancia(self):
        L.write_instance(self.d, {'pid': 4242, 'version': '3.1.5'}); self.assertEqual(L.instance_info(self.d)['pid'], 4242)
        L.clear_instance(self.d, 1); self.assertIsNotNone(L.instance_info(self.d))  # otro pid: no lo borra
        L.clear_instance(self.d, 4242); self.assertIsNone(L.instance_info(self.d))
        (self.d / L.INSTANCE_FILE).write_text('{roto'); self.assertIsNone(L.instance_info(self.d))

    def test_candado(self):
        self.assertFalse(L.lock_busy(self.d)); lock = L.try_lock(self.d / 'servidor.lock'); self.assertTrue(L.lock_busy(self.d))
        threading.Timer(.3, lock.close).start(); self.assertTrue(L.wait_lock_free(self.d, 5))

    def test_colgado_se_cierra_con_permiso(self):
        lock = L.try_lock(self.d / 'servidor.lock'); L.write_instance(self.d, {'pid': 999999})
        killed = []; asked = []
        orig = (L.active, L.kill_pids, L.server_pids)
        L.active = lambda *a, **k: None; L.server_pids = lambda: [999999, 5]
        L.kill_pids = lambda pids: (killed.append(pids), lock.close())
        try:
            kind, _ = L.recover(self.d, None, lambda info, pids: asked.append(pids) or True, wait=1)
        finally: L.active, L.kill_pids, L.server_pids = orig
        self.assertEqual(kind, 'free'); self.assertEqual(killed, [[999999]]); self.assertEqual(asked, [[999999]])

    def test_colgado_sin_permiso_no_mata_nada(self):
        lock = L.try_lock(self.d / 'servidor.lock'); self.addCleanup(lock.close); L.write_instance(self.d, {'pid': 999999})
        orig = (L.active, L.kill_pids, L.server_pids); killed = []
        L.active = lambda *a, **k: None; L.kill_pids = killed.append; L.server_pids = lambda: [999999]
        try: kind, why = L.recover(self.d, None, lambda info, pids: False, wait=1)
        finally: L.active, L.kill_pids, L.server_pids = orig
        self.assertEqual(kind, 'blocked'); self.assertEqual(killed, []); self.assertIn('No se cerró', why)

    def test_pid_viejo_de_otro_programa_no_se_mata(self):
        lock = L.try_lock(self.d / 'servidor.lock'); self.addCleanup(lock.close); L.write_instance(self.d, {'pid': 777})
        orig = (L.active, L.kill_pids, L.server_pids); killed = []
        L.active = lambda *a, **k: None; L.server_pids = lambda: [888]; L.kill_pids = lambda p: (killed.append(p), lock.close())
        try: kind, _ = L.recover(self.d, None, lambda info, pids: True, wait=1)
        finally: L.active, L.kill_pids, L.server_pids = orig
        self.assertEqual(killed, [[888]]); self.assertEqual(kind, 'free')

    def test_lento_pero_vivo_no_se_mata(self):
        lock = L.try_lock(self.d / 'servidor.lock'); self.addCleanup(lock.close)
        calls = []; orig = (L.active, L.kill_pids)
        L.active = lambda *a, **k: calls.append(1) or (('http://x/', 'pw') if len(calls) > 2 else None)
        L.kill_pids = lambda p: self.fail('no debe matar un servidor que responde')
        try: kind, state = L.recover(self.d, None, lambda *a: self.fail('no debe preguntar'), wait=10)
        finally: L.active, L.kill_pids = orig
        self.assertEqual((kind, state), ('active', ('http://x/', 'pw')))

    @unittest.skipIf(os.name == 'nt', 'prueba de proceso real para Linux (en Windows usa taskkill)')
    def test_proceso_real_colgado_se_cierra(self):
        # Un «servidor» real que toma el candado y no responde nunca (como el de la Lenovo que obligó a reiniciar la PC).
        fake = self.d / 'iniciar.py'
        fake.write_text(f'import sys,time; sys.path.insert(0,{str(ROOT)!r}); from lanzador114 import try_lock\n'
                        f'l=try_lock({str(self.d / "servidor.lock")!r}); print("ok",flush=True); time.sleep(120)\n')
        child = subprocess.Popen([sys.executable, str(fake)], stdout=subprocess.PIPE, text=True); self.addCleanup(child.kill)
        self.assertEqual(child.stdout.readline().strip(), 'ok'); self.assertTrue(L.lock_busy(self.d))
        L.write_instance(self.d, {'pid': child.pid})
        self.assertIn(child.pid, L.server_pids())
        kind, _ = L.recover(self.d, None, lambda info, pids: True, wait=1)
        self.assertEqual(kind, 'free'); self.assertFalse(L.lock_busy(self.d)); child.wait(5); self.assertIsNotNone(child.poll())

    def test_abre_el_que_ya_corre(self):
        orig = (L.active, L.start_server); L.active = lambda *a, **k: ('http://127.0.0.1:1/', 'pw')
        L.start_server = lambda *a: self.fail('no debe arrancar otro servidor')
        try: self.assertEqual(L.open_or_start(self.d, None, '3.1.5', None), ('http://127.0.0.1:1/', 'pw'))
        finally: L.active, L.start_server = orig

    def test_timeout_mas_largo_y_textos(self):
        import inspect
        self.assertGreaterEqual(inspect.signature(L.active).parameters['timeout'].default, 6)
        src = (ROOT / 'lanzador114.py').read_text(encoding='utf-8')
        self.assertNotIn('Probá reiniciar la computadora', src); self.assertIn('Retomar importación', src)
        ini = (ROOT / 'iniciar.py').read_text(encoding='utf-8')
        self.assertIn('write_instance(', ini); self.assertIn('clear_instance(data,os.getpid())', ini)
        self.assertIn("'--esperar'", src)


class Http312(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.p = Path(self.tmp.name); self.v = Vault(os.urandom(32))
        class Plan:
            demo = False; single_agent = True
            def ready(self): return True
        self.b = Bridge(LocalStore(self.p / 'historial.sqlite3', self.v), Plan()); self.b.data_dir = self.p
        self.srv = ThreadingHTTPServer(('127.0.0.1', 0), make_handler(self.b, '')); threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.base = f'http://127.0.0.1:{self.srv.server_port}'
    def tearDown(self): self.srv.shutdown(); self.srv.server_close(); self.tmp.cleanup()
    def call(self, path, data=None, raw=None, ctype='application/json'):
        body = raw if raw is not None else (json.dumps(data).encode() if data is not None else None)
        req = Request(self.base + path, data=body, headers={'Content-Type': ctype, 'Host': '127.0.0.1'})
        try:
            with urlopen(req) as r: return r.status, (json.loads(r.read()) if path.startswith('/api') else r.read())
        except HTTPError as e: return e.code, json.loads(e.read())

    def test_version_y_archivos(self):
        self.assertEqual(VERSION, '3.1.5')
        for f in ('comandos312.js', 'voz312.js', 'panel312.js'):
            s, js = self.call('/' + f); self.assertEqual(s, 200); self.assertTrue(js)
        s, html = self.call('/'); html = html.decode()
        for x in ('VERSIÓN 3.1.5', '/comandos312.js', '/voz312.js', '/panel312.js', 'id="app312-restart"', 'id="voz312"', 'id="claude312-connect"', 'id="orbe312-allow"'):
            self.assertIn(x, html)
        self.assertNotIn('checked', html[html.index('id="orbe312-allow"') - 40:html.index('id="orbe312-allow"') + 40])  # modo orbe apagado por defecto

    def test_reiniciar_solo_en_escritorio_y_sin_trabajo_en_curso(self):
        s, x = self.call('/api/restart', {'confirm': 'REINICIAR'}); self.assertEqual(s, 400)
        done = threading.Event(); self.b.shutdown_callback = done.set
        s, x = self.call('/api/restart', {'confirm': 'reiniciar'}); self.assertEqual(s, 400)
        self.b.saber.importing = True
        s, x = self.call('/api/restart', {'confirm': 'REINICIAR'}); self.assertEqual(s, 400); self.assertIn('importación', x['error'])
        self.b.saber.importing = False
        spawned = []; orig = L.spawn_launcher; L.spawn_launcher = spawned.append
        try: s, x = self.call('/api/restart', {'confirm': 'REINICIAR'})
        finally: L.spawn_launcher = orig
        self.assertEqual(s, 200); self.assertEqual(spawned, [['--esperar']]); self.assertTrue(done.wait(3))
        self.assertTrue(self.call('/api/app312')[1]['escritorio'])

    def test_314_gana_el_trabajo_y_el_cierre_se_rechaza(self):
        from server import cap310_action
        self.b.saber.stage_add(CAP, 'CAPACITACION-PRUEBA-1.jsonl')
        gate = threading.Event(); real = self.b.saber.resume
        self.b.saber.resume = lambda: (gate.wait(5), real())
        cap310_action(self.b, {'action': 'approve', 'confirm': 'IMPORTAR'})  # trabajo admitido primero
        done = threading.Event(); self.b.shutdown_callback = done.set
        for path, conf in (('/api/restart', 'REINICIAR'), ('/api/shutdown', 'APAGAR')):
            s, x = self.call(path, {'confirm': conf}); self.assertEqual(s, 400); self.assertIn('importación', x['error'])
        self.assertFalse(done.is_set()); gate.set()

    def test_314_gana_el_cierre_y_el_trabajo_se_rechaza(self):
        from server import cap310_action, reserve_close, Invalid
        self.b.saber.stage_add(CAP, 'CAPACITACION-PRUEBA-1.jsonl'); self.b.saber.exam_add(EXAM, 'EXAMEN-RESERVADO-1.jsonl')
        self.assertIsNone(reserve_close(self.b))  # cierre reservado primero
        for data in ({'action': 'approve', 'confirm': 'IMPORTAR'}, {'action': 'exam_run', 'label': 'antes'}, {'action': 'resume'}):
            with self.assertRaises(Invalid) as e: cap310_action(self.b, data)
            self.assertIn('cerrando', str(e.exception))
        self.assertFalse(self.b.saber.importing); self.assertIsNone(self.b.saber.exam_running); self.assertIsNone(getattr(self.b.saber, 'api_job', None))

    def test_314_carrera_nunca_admite_los_dos(self):
        from server import cap310_action, reserve_close, release_close, Invalid
        for _ in range(60):
            sab = self.b.saber; sab.api_job = None; sab.closing = False
            sab.stage_add(CAP, 'CAPACITACION-PRUEBA-1.jsonl') if not sab.stage else None
            hold = threading.Event(); orig = sab.resume; sab.resume = lambda: hold.wait(5)
            res = {}; go = threading.Barrier(2)
            def job():
                go.wait()
                try: cap310_action(self.b, {'action': 'approve', 'confirm': 'IMPORTAR'} if not sab.stage.get('approved') else {'action': 'resume'}); res['job'] = True
                except Invalid: res['job'] = False
            def close():
                go.wait(); res['close'] = reserve_close(self.b) is None
            t1 = threading.Thread(target=job); t2 = threading.Thread(target=close); t1.start(); t2.start(); t1.join(); t2.join()
            self.assertNotEqual(res['job'], res['close'], res)  # exactamente uno gana
            hold.set(); sab.resume = orig
            for _ in range(100):
                if not getattr(sab, 'api_job', None): break
                time.sleep(.01)
            release_close(self.b)

    def _revert_ready(self):
        import actualizador114 as up
        from server import VERSION as V
        orig = (up.last_result, up.spawn); self.addCleanup(lambda: (setattr(up, 'last_result', orig[0]), setattr(up, 'spawn', orig[1])))
        up.last_result = lambda d: {'ok': True, 'backup': str(self.p / 'respaldo'), 'previous': '3.1.5', 'version': V}
        spawned = []; up.spawn = spawned.append
        return up, spawned

    def test_315_doble_cierre_el_segundo_se_rechaza_sin_soltar_el_primero(self):
        from server import cap310_action, Invalid
        self.b.saber.stage_add(CAP, 'CAPACITACION-PRUEBA-1.jsonl')
        up, spawned = self._revert_ready(); done = threading.Event(); self.b.shutdown_callback = done.set
        orig = L.spawn_launcher; L.spawn_launcher = lambda a: None
        try: s, x = self.call('/api/restart', {'confirm': 'REINICIAR'})
        finally: L.spawn_launcher = orig
        self.assertEqual(s, 200); self.assertTrue(self.b.saber.closing)
        for path, conf in (('/api/shutdown', 'APAGAR'), ('/api/restart', 'REINICIAR'), ('/api/update/revert', 'VOLVER')):
            s, x = self.call(path, {'confirm': conf}); self.assertEqual(s, 400, path); self.assertIn('ya se está cerrando', x['error'])
            self.assertTrue(self.b.saber.closing, path)  # el segundo pedido NO libera la reserva del primero
        self.assertEqual(spawned, []); self.assertFalse((self.p / 'updates' / 'plan.json').exists())
        with self.assertRaises(Invalid): cap310_action(self.b, {'action': 'approve', 'confirm': 'IMPORTAR'})  # capacitación sigue bloqueada
        self.assertFalse(self.b.saber.importing)

    def test_315_apagar_primero_y_despues_reiniciar(self):
        done = threading.Event(); self.b.shutdown_callback = done.set
        s, x = self.call('/api/shutdown', {'confirm': 'APAGAR'}); self.assertEqual(s, 200)
        s, x = self.call('/api/restart', {'confirm': 'REINICIAR'}); self.assertEqual(s, 400); self.assertIn('ya se está cerrando', x['error'])
        self.assertTrue(self.b.saber.closing)

    def test_315_actualizacion_rechazada_no_escribe_plan(self):
        up, spawned = self._revert_ready(); self.b.shutdown_callback = threading.Event().set
        self.b.saber.importing = True
        s, x = self.call('/api/update/revert', {'confirm': 'VOLVER'}); self.assertEqual(s, 400); self.assertIn('importación', x['error'])
        self.b.saber.importing = False
        self.assertFalse((self.p / 'updates' / 'plan.json').exists()); self.assertEqual(spawned, [])
        self.assertFalse(getattr(self.b.saber, 'closing', False))

    def test_315_falla_al_lanzar_libera_todo_y_se_puede_reintentar(self):
        up, spawned = self._revert_ready(); done = threading.Event(); self.b.shutdown_callback = done.set
        def boom(args): raise OSError('no se pudo')
        up.spawn = boom
        s, x = self.call('/api/update/revert', {'confirm': 'VOLVER'}); self.assertEqual(s, 400); self.assertIn('No se pudo preparar o iniciar', x['error'])
        self.assertFalse(self.b.saber.closing); self.assertTrue(self.b.lock.acquire(blocking=False)); self.b.lock.release(); self.assertFalse(done.is_set())
        from server import cap310_action
        self.b.saber.stage_add(CAP, 'CAPACITACION-PRUEBA-1.jsonl'); cap310_action(self.b, {'action': 'cancel'})  # la capacitación vuelve a admitirse
        up.spawn = spawned.append
        s, x = self.call('/api/update/revert', {'confirm': 'VOLVER'}); self.assertEqual(s, 200); self.assertEqual(len(spawned), 1); self.assertTrue(done.wait(3))
        self.assertTrue((self.p / 'updates' / 'plan.json').exists())

    def test_315_dos_cierres_simultaneos_gana_uno(self):
        from server import reserve_close, release_close
        for _ in range(60):
            res = []; go = threading.Barrier(2)
            def close(): go.wait(); res.append(reserve_close(self.b) is None)
            ts = [threading.Thread(target=close) for _ in range(2)]; [t.start() for t in ts]; [t.join() for t in ts]
            self.assertEqual(sorted(res), [False, True]); release_close(self.b)

    def test_apagar_tambien_espera_importacion(self):
        done = threading.Event(); self.b.shutdown_callback = done.set; self.b.saber.importing = True
        s, x = self.call('/api/shutdown', {'confirm': 'APAGAR'}); self.assertEqual(s, 400); self.assertIn('importación', x['error']); self.assertFalse(done.is_set())
        self.b.saber.importing = False
        s, x = self.call('/api/shutdown', {'confirm': 'APAGAR'}); self.assertEqual(s, 200); self.assertTrue(done.wait(3))

    def test_conectar_viernes_estado(self):
        class Fake:
            def __init__(s, cli, enabled): s._cli = cli; s._en = enabled; s.asked = []
            def cli(s): return s._cli
            def config(s): return {'enabled': s._en}
            def ready(s): return bool(s._cli and s._en)
            def marker(s): return self.p / 'claude304.json'
            def ask(s, q): s.asked.append(q); return 'LISTO', {}
        self.b.router300._claude = Fake(None, False)
        x = self.call('/api/claude312')[1]; self.assertEqual(x['paso'], 'instalar'); self.assertFalse(x['instalado'])
        s, x = self.call('/api/claude312', {'action': 'test'}); self.assertEqual(s, 400)
        f = Fake('/bin/claude', False); self.b.router300._claude = f
        self.assertEqual(self.call('/api/claude312')[1]['paso'], 'sesion')
        s, x = self.call('/api/claude312', {'action': 'test'}); self.assertEqual(s, 200)
        for _ in range(100):
            if not self.b.claude312_state.get('probando'): break
            time.sleep(.02)
        self.assertEqual(f.asked, ['Respondé solamente con la palabra: LISTO']); self.assertTrue((self.p / 'claude304.json').is_file())
        f._en = True; self.assertEqual(self.call('/api/claude312')[1]['paso'], 'lista')
        s, x = self.call('/api/claude312', {'action': 'otra'}); self.assertEqual(s, 400)

    def test_voz_sin_instalar_no_disponible(self):
        self.b.voice = voz312.Voice(self.p, self.v); self.b.voice.vosk_installed = lambda: False
        x = self.call('/api/voz')[1]; self.assertEqual(x['motor'], 'no_disponible')
        s, x = self.call('/api/voz', {'action': 'start'}); self.assertEqual(s, 400); self.assertIn('INSTALAR_VOZ.bat', x['error'])

    def test_audio_binario(self):
        self.b.voice = voz312.Voice(self.p, self.v, loader=fake_models)
        sid = self.call('/api/voz', {'action': 'start'})[1]['sesion']
        s, x = self.call('/api/voz/audio?s=' + sid, raw=b'\0\0' * 100, ctype='application/json'); self.assertEqual(s, 415)
        s, x = self.call('/api/voz/audio?s=' + sid, raw=b'\0\0' * 100, ctype='application/octet-stream'); self.assertEqual(s, 200); self.assertEqual(x['parcial'], 'jar')
        s, x = self.call('/api/voz/audio?s=' + sid, raw=b'\1\0' * 100, ctype='application/octet-stream'); self.assertEqual(x['finales'][0]['texto'], 'jarvis anda a job hunter')
        s, x = self.call('/api/voz/audio?s=' + sid, raw=b'\0' * (voz312.MAX_CHUNK + 2), ctype='application/octet-stream'); self.assertEqual(s, 413)
        s, x = self.call('/api/voz/audio?s=malo', raw=b'\0\0', ctype='application/octet-stream'); self.assertEqual(s, 400)


class FakeRec:
    def __init__(self, model, rate, spk=None): self.n = 0
    def AcceptWaveform(self, b): return b[:1] == b'\1'
    def Result(self): return json.dumps({'text': 'jarvis anda a job hunter', 'spk': [1.0, 0.0, 0.5]})
    def PartialResult(self): return json.dumps({'partial': 'jar'})
    def FinalResult(self): return json.dumps({'text': ''})

def fake_models(): return ('modelo', 'hablante', FakeRec)


class Voz312(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.p = Path(self.tmp.name); self.v = Vault(os.urandom(32))
        self.voice = voz312.Voice(self.p, self.v, loader=fake_models)

    def test_perfil_cifrado_y_reconocimiento(self):
        sid = self.voice.start('enroll')['sesion']
        for _ in range(2): self.voice.feed(sid, b'\1\0' * 10)
        self.assertRaises(ValueError, self.voice.stop, sid, True)  # faltan frases
        sid = self.voice.start('enroll')['sesion']
        for _ in range(3): self.voice.feed(sid, b'\1\0' * 10)
        r = self.voice.stop(sid, save=True); self.assertTrue(r['ok']); self.assertEqual(r['muestras'], 3)
        raw = (self.p / voz312.PROFILE_FILE).read_text(); self.assertNotIn('0.5', raw)  # cifrado
        self.assertTrue(self.voice.status()['perfil'])
        sid = self.voice.start()['sesion']; f = self.voice.feed(sid, b'\1\0')['finales'][0]
        self.assertTrue(f['es_gonza']); self.assertEqual(f['similitud'], 1.0)
        FakeRec.Result = lambda s: json.dumps({'text': 'jarvis apagate', 'spk': [-1.0, 0.2, -0.5]})
        try: f = self.voice.feed(sid, b'\1\0')['finales'][0]
        finally: FakeRec.Result = lambda s: json.dumps({'text': 'jarvis anda a job hunter', 'spk': [1.0, 0.0, 0.5]})
        self.assertFalse(f['es_gonza'])
        self.voice.forget_profile(); self.assertFalse(self.voice.status()['perfil'])

    def test_audio_invalido(self):
        sid = self.voice.start()['sesion']
        self.assertRaises(ValueError, self.voice.feed, sid, b'\0')  # impar
        self.assertRaises(ValueError, self.voice.feed, 'otra', b'\0\0')
        self.assertRaises(ValueError, self.voice.start, 'grabar-todo')

    def test_umbral_calibrado(self):
        self.assertEqual(voz312.calibrate([[1.0, 0.0]] * 3), voz312.THRESHOLD)  # muestras iguales: tope
        self.assertEqual(voz312.calibrate([[1.0, 0.0], [-1.0, 0.1], [0.0, 1.0]]), voz312.THRESHOLD_MIN)  # muy distintas: piso
        mid = voz312.calibrate([[1.0, 0.0], [-0.2, 1.0]]); self.assertTrue(voz312.THRESHOLD_MIN < mid < voz312.THRESHOLD)
        self.assertRaises(ValueError, self.voice.save_profile, [[1.0, 2.0], [1.0], [float('nan'), 1.0]])

    def test_sesion_mas_vieja_se_desaloja(self):
        a = self.voice.start()['sesion']; time.sleep(.01); b = self.voice.start()['sesion']; time.sleep(.01)
        self.voice.feed(a, b'\0\0'); time.sleep(.01); c = self.voice.start()['sesion']
        self.assertIn(a, self.voice.sessions); self.assertNotIn(b, self.voice.sessions); self.assertIn(c, self.voice.sessions)

    def test_coseno(self):
        self.assertAlmostEqual(voz312.cosine([1, 0], [1, 0]), 1.0); self.assertAlmostEqual(voz312.cosine([1, 0], [0, 1]), 0.0); self.assertEqual(voz312.cosine([], [1]), 0.0)

    def test_instalador_descarga_y_rechaza_zip_trucho(self):
        def mkzip(names):
            b = io.BytesIO()
            with zipfile.ZipFile(b, 'w') as z:
                for n in names: z.writestr(n, 'x')
            return b.getvalue()
        class Resp(io.BytesIO):
            def __enter__(s): return s
            def __exit__(s, *a): s.close()
        good = lambda url, timeout: Resp(mkzip([url.rsplit('/', 1)[1][:-4] + '/conf/model.conf']))
        voz312.install(self.p, opener=good, out=lambda *a: None)
        self.assertTrue(self.voice.models_present()); self.assertTrue(self.voice.speaker_present())
        p2 = self.p / 'otra'; bad = lambda url, timeout: Resp(mkzip(['../../fuera.txt']))
        self.assertRaises(SystemExit, voz312.install, p2, opener=bad, out=lambda *a: None)
        self.assertFalse((self.p / 'fuera.txt').exists())
        p3 = self.p / 'trunco'; broken = lambda url, timeout: Resp(b'PK\x03\x04 no es un zip')
        self.assertRaises(SystemExit, voz312.install, p3, opener=broken, out=lambda *a: None)
        self.assertEqual([x for x in (p3 / voz312.FOLDER).iterdir()], [])  # no deja modelos a medias


@unittest.skipUnless(shutil.which('node'), 'node no instalado')
class Comandos312(unittest.TestCase):
    def parse(self, *frases):
        code = "const {parse}=require(process.argv[1]);console.log(JSON.stringify(JSON.parse(process.argv[2]).map(parse)))"
        out = subprocess.run(['node', '-e', code, str(ROOT / 'comandos312.js'), json.dumps(frases)], capture_output=True, text=True, timeout=30)
        return json.loads(out.stdout)

    def test_solo_con_la_palabra_al_principio(self):
        r = self.parse('Mañana es viernes, tengo que ir al gimnasio', 'hola jarvis cómo estás', 'Che Jarvis andá', '')
        self.assertEqual([x['kind'] for x in r], ['none'] * 4)

    def test_ordenes_de_pantalla(self):
        r = self.parse('Jarvis, andá a Hub Hunter', 'Jarvis abrí la capacitación', 'Jarvis cerrá todo', 'Jarvis bajá', 'Jarvis subí',
                       'Jarvis elegí ChatGPT', 'Viernes elegí Claude', 'Jarvis leé la última respuesta', 'Jarvis apagá el micrófono',
                       'Jarvis mostrame la pantalla secundaria', 'Jarvis volvé', 'Jarvis modo silencioso')
        got = [(x['action'], x.get('section') or x.get('dir') or x.get('route') or x.get('on')) for x in r]
        self.assertEqual(got, [('go', 'jobs'), ('go', 'cap'), ('close', 'all'), ('scroll', 'down'), ('scroll', 'up'), ('route', 'chatgpt'),
                               ('route', 'viernes'), ('read', None), ('mic_off', None), ('orb', False), ('orb', True), ('silent', True)])

    def test_preguntas_van_a_quien_se_nombra(self):
        a, b = self.parse('Viernes, ¿qué opinás de esta versión?', 'Jarvis ¿cuánto es 2 más 2?')
        self.assertEqual((a['kind'], a['route'], a['text']), ('question', 'viernes', '¿qué opinás de esta versión?'))
        self.assertEqual((b['route'], b['text']), ('chatgpt', '¿cuánto es 2 más 2?'))

    def test_sensibles_nunca_por_voz(self):
        for x in self.parse('Jarvis apagate', 'Jarvis borrá el historial', 'Jarvis instalá la actualización', 'Jarvis aprobá', 'Jarvis postulame', 'Viernes mandale el mail'):
            self.assertEqual(x['action'], 'sensitive')


class Interfaz312(unittest.TestCase):
    def test_avisos_de_archivos_cruzados(self):
        js = (ROOT / 'cap310.js').read_text(encoding='utf-8')
        self.assertIn("/^EXAMEN/i.test(f.name)", js); self.assertIn("/^CAPACITACION/i.test(f.name)", js); self.assertIn('No se envió nada', js)
        css = (ROOT / 'style.css').read_text(encoding='utf-8'); self.assertIn('summary,button', css); self.assertIn('cursor:pointer', css)
        html = (ROOT / 'index.html').read_text(encoding='utf-8'); self.assertIn('Shift', html); self.assertIn('Cerrar esta ventana NO apaga Jarvis', html)

    def test_voz_manos_libres_solo_local_y_verificada(self):
        js = (ROOT / 'voz312.js').read_text(encoding='utf-8')
        self.assertNotIn('SpeechRecognition', js)
        self.assertIn("st.motor !== 'local' || !st.perfil", js)
        self.assertIn('meta.es_gonza !== true', js); self.assertIn('speechSynthesis.speaking', js); self.assertIn("case 'sensitive'", js)
        self.assertIn('El dictado web puede enviar audio', (ROOT / 'app.js').read_text(encoding='utf-8'))

    def test_instalar_voz_bat(self):
        bat = (ROOT / 'INSTALAR_VOZ.bat').read_text(encoding='utf-8'); self.assertIn('vosk', bat); self.assertIn('voz312.py --instalar', bat)


if __name__ == '__main__': unittest.main()
