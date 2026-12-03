"""3.1.1: capacitación (saber310.py): vista previa, aprobación, importación reanudable, recuperación prudente y examen reservado."""
import json, os, sys, tempfile, threading, time, unittest, uuid
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from secure109 import Vault
from server import Bridge, LocalStore, ThreadingHTTPServer, make_handler, MEM, VERSION
import saber310
from saber310 import Saber, parse_lines, grade

ROOT = Path(__file__).resolve().parents[1]


def rec(i, pregunta, respuesta, materia='conocimientos_generales', uso='capacitacion', ok=None, **kw):
    x = {'id': i, 'materia': materia, 'tema': 't', 'nivel': 1, 'pregunta': pregunta, 'respuesta': respuesta, 'explicacion': 'porque sí',
         'procedencia': 'VIERNES', 'validacion': {'metodo': 'revision' if ok is None else 'calculo', 'ok': ok, 'revisor': 'JARVIS'}, 'uso': uso}
    x.update(kw); return json.dumps(x, ensure_ascii=False)


CAP = '\n'.join([
    rec('GEN-0001', '¿Cuál es la capital de Mongolia?', 'Ulán Bator', ok=True),
    rec('GEN-0002', '¿Qué elemento químico tiene el símbolo Fe?', 'hierro', ok=True),
    rec('MAT-0001', '¿Cuánto es el 15 % de 200?', '30', materia='matematicas', ok=True),
    rec('PRO-0001', '¿Qué imprime este código de Python?\nx = 3\nprint(x * 2)', '6', materia='programacion', ok=True),
    rec('ING-0001', '¿Cómo se dice «casa» en inglés?', 'house', materia='ingles', respuestas_aceptables=['house', 'home']),
    rec('RAZ-0001', 'Pasá «Ana Pérez» al formato APELLIDO, Nombre.', 'PÉREZ, Ana', materia='razonamiento_asistencia', ok=True),
])


class Unidad310(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.p = Path(self.tmp.name); self.v = Vault(os.urandom(32))
        self.s = Saber(self.p, self.v)

    def importar(self, pend=False):
        self.s.stage_add(CAP, 'CAPACITACION-PRUEBA-1.jsonl'); return self.s.approve('IMPORTAR', pend)

    def test_vista_previa_sin_importar_nada(self):
        r = self.s.stage_add(CAP + '\n{roto\n' + rec('X', 'a', 'b'), 'CAPACITACION-X.jsonl')
        self.assertEqual((r['aceptados'], r['rechazados']), (6, 2))
        pv = self.s.preview()['tanda']; self.assertEqual(pv['total'], 6); self.assertEqual(pv['verificados'], 5); self.assertEqual(pv['cantidad_errores'], 2)
        self.assertEqual(pv['materias']['conocimientos_generales']['total'], 2)
        self.assertEqual(self.s.items, {}); self.assertIsNone(self.s.find('¿Cuál es la capital de Mongolia?'))
        self.assertFalse((self.p / 'saber310.enc').exists())

    def test_aprobacion_exige_IMPORTAR(self):
        self.s.stage_add(CAP, 'c.jsonl')
        for w in ('', 'importar', 'SI', None): self.assertRaises(ValueError, self.s.approve, w)
        self.assertEqual(self.s.items, {})

    def test_examen_nunca_se_importa(self):
        ex = rec('GEN-X0001', '¿Cuál es la capital de Perú?', 'Lima', uso='examen', ok=None)
        ok, bad = parse_lines(ex, 'capacitacion', 'CAPACITACION-1.jsonl'); self.assertEqual(ok, []); self.assertIn('EXAMEN', bad[0][1])
        ok, bad = parse_lines(CAP, 'capacitacion', 'EXAMEN-RESERVADO-MATEMATICAS-1.jsonl'); self.assertEqual(ok, []); self.assertIn('EXAMEN', bad[0][1])
        self.s.stage_add(ex, 'x.jsonl'); self.assertEqual(self.s.preview()['tanda']['total'], 0)

    def test_importa_solo_verificados_por_defecto(self):
        p = self.importar(); self.assertEqual(p['ejercicios'], 5); self.assertNotIn('ING-0001', self.s.items)
        self.assertIsNone(self.s.stage); self.assertFalse((self.p / 'saber310-tanda.enc').exists())
        self.s.stage_add(CAP, 'c.jsonl'); self.assertEqual(self.s.approve('IMPORTAR', True)['ejercicios'], 6)

    def test_cifrado_y_persistente(self):
        self.importar(); raw = (self.p / 'saber310.enc').read_text()
        self.assertNotIn('Mongolia', raw); self.assertTrue(raw.startswith('jv1:'))
        s2 = Saber(self.p, self.v); self.assertEqual(len(s2.items), 5); self.assertEqual(s2.find('capital de Mongolia')['respuesta'], 'Ulán Bator')
        self.assertRaises(Exception, Saber, self.p, Vault(os.urandom(32)))

    def test_recuperacion_semantica_y_prudente(self):
        self.importar()
        self.assertEqual(self.s.find('che, ¿cuál es la capital de Mongolia?')['id'], 'GEN-0001')
        self.assertEqual(self.s.find('decime la capital de mongolia')['id'], 'GEN-0001')
        self.assertEqual(self.s.find('cuanto es el 15 % de 200')['id'], 'MAT-0001')
        self.assertIsNone(self.s.find('¿Cuánto es el 15 % de 300?'))       # otros números: no contesta el resultado de otro ejercicio
        self.assertIsNone(self.s.find('Pasá «Juan Gómez» al formato APELLIDO, Nombre.'))  # otro texto entre comillas
        self.assertIsNone(self.s.find('¿Qué imprime este código de Python?\nx = 4\nprint(x * 2)'))  # código: solo exacto
        self.assertEqual(self.s.find('¿Qué imprime este código de Python?\nx = 3\nprint(x * 2)')['respuesta'], '6')
        self.assertIsNone(self.s.find('¿Cuál es la capital de Francia?')); self.assertIsNone(self.s.find('hola')); self.assertIsNone(self.s.find(''))

    def test_no_confunde_ejercicios_parecidos(self):
        # Casos reales de la prueba piloto con los 5.000 (antes daban respuestas equivocadas)
        cap = '\n'.join([rec('GEN-0003', '¿Qué elemento químico tiene el símbolo Y?', 'itrio', ok=True),
                         rec('MAT-0002', 'En una caja hay 2 bolillas rojas y 3 azules. ¿Probabilidad de sacar una roja?', '2/5', materia='matematicas', ok=True),
                         rec('MAT-0003', 'Calculá: (10 + 6) × 4 − 13', '51', materia='matematicas', ok=True),
                         rec('RAZ-0002', '¿Qué número sigue? -45, -38, -31, -24, -17, …', '-10', materia='razonamiento_asistencia', ok=True),
                         rec('RAZ-0003', 'Todos los zorks son trunes. Algunos trunes son tirpos. ¿Se puede asegurar que algún zork es tirpo?', 'No', materia='razonamiento_asistencia', ok=True),
                         rec('DEN-0001', 'La columna B tiene: arroz, harina, aceite, arroz, aceite, harina. ¿Qué da =CONTAR.SI(B:B;"harina")?', '2', materia='data_entry', ok=True)])
        self.s.stage_add(cap, 'c.jsonl'); self.s.approve('IMPORTAR')
        for q in ('¿Qué elemento químico tiene el símbolo Al?', 'En una caja hay 3 bolillas rojas y 2 azules. ¿Probabilidad de sacar una roja?',
                  'Calculá: 10 + 6 × 4 − 13', '¿Qué número sigue? 45, 38, 31, 24, 17, …',
                  'Todos los zorks son trunes. Todos los trunes son tirpos. ¿Todos los zorks son tirpos?',
                  'La columna B tiene: arroz, harina, harina, aceite, arroz, aceite. ¿Qué da =CONTAR.SI(B:B;"harina")?'):
            self.assertIsNone(self.s.find(q), q)
        self.assertEqual(self.s.find('¿Qué elemento químico tiene el símbolo Y?')['respuesta'], 'itrio')
        self.assertEqual(self.s.find('decime qué elemento químico tiene el símbolo Y')['respuesta'], 'itrio')

    def test_el_chat_junta_espacios(self):
        self.s.stage_add(rec('DEN-0002', 'Normalizá el correo «  ANA.PEREZ1@MAIL.COM » (sin espacios y en minúsculas).', 'ana.perez1@mail.com', materia='data_entry', ok=True), 'c.jsonl')
        self.s.approve('IMPORTAR')
        self.assertEqual(self.s.find('Normalizá el correo « ANA.PEREZ1@MAIL.COM » (sin espacios y en minúsculas).')['id'], 'DEN-0002')
        self.assertIsNone(self.s.find('Normalizá el correo « ANA.PEREZ2@MAIL.COM » (sin espacios y en minúsculas).'))

    def test_importacion_reanudable(self):
        old = saber310.BATCH; saber310.BATCH = 2; self.addCleanup(setattr, saber310, 'BATCH', old)
        self.s.stage_add(CAP, 'c.jsonl')
        self.s.stage['approved'] = True; self.s._save_stage()
        real = saber310.atomic; calls = {'n': 0}
        def corta(path, data):
            if Path(path).name == 'saber310.enc':
                calls['n'] += 1
                if calls['n'] == 2: raise OSError('corte de luz')
            return real(path, data)
        saber310.atomic = corta
        try: self.assertRaises(OSError, self.s.resume)
        finally: saber310.atomic = real
        s2 = Saber(self.p, self.v)                    # «se reinició la PC»
        self.assertEqual(len(s2.items), 2); self.assertTrue(s2.progress()['tanda_aprobada']); self.assertEqual(s2.progress()['avance'], [2, 5])
        p = s2.resume(); self.assertEqual(p['ejercicios'], 5); self.assertIsNone(s2.stage)

    def test_reimportar_no_duplica(self):
        self.importar(); self.importar(); self.assertEqual(len(self.s.items), 5)

    def test_cancelar_y_borrar(self):
        self.s.stage_add(CAP, 'c.jsonl'); self.s.cancel(); self.assertIsNone(self.s.preview()['tanda']); self.assertEqual(self.s.items, {})
        self.importar(); self.assertRaises(ValueError, self.s.remove_all, 'borrar'); self.s.remove_all('BORRAR')
        self.assertEqual(self.s.items, {}); self.assertIsNone(self.s.find('capital de Mongolia'))

    def test_correccion(self):
        self.assertEqual(grade('Ulán Bator', [], 'Ulán Bator — es la capital'), 'acierto')
        self.assertEqual(grade('ulan bator', [], 'ULÁN BATOR'), 'acierto')
        self.assertEqual(grade('$1.250,5', [], '$1.250,50'), 'acierto')
        self.assertEqual(grade('house', ['house', 'home'], 'home'), 'acierto')
        self.assertEqual(grade('No', [], 'No — porque no'), 'acierto')
        self.assertEqual(grade('No', [], 'Sí — no corresponde'), 'error')
        self.assertEqual(grade('30', [], '31'), 'error'); self.assertEqual(grade('30', [], None), 'abstencion')
        self.assertEqual(grade('==', [], '== — = asigna'), 'acierto'); self.assertEqual(grade('//', [], '=='), 'error'); self.assertEqual(grade('[]', [], '[] — vacío'), 'acierto')

    def test_examen_antes_despues_sin_guardar_preguntas(self):
        ex = '\n'.join([rec('GEN-X0001', '¿Cuál es la capital de Mongolia?', 'Ulán Bator', uso='examen', examen_tipo='dato_nuevo'),
                        rec('GEN-X0002', '¿Cuál es la capital de Bolivia?', 'Sucre', uso='examen', examen_tipo='dato_nuevo'),
                        rec('MAT-X0001', '¿Cuánto es el 15 % de 200?', '30', materia='matematicas', uso='examen', examen_tipo='transferencia')])
        self.s.exam_add(ex, 'EXAMEN-RESERVADO-1.jsonl')
        responder = lambda q: (self.s.answer(q) or [None])[0]
        a = self.s.exam_run('antes', responder); self.assertEqual((a['aciertos'], a['abstenciones']), (0, 3))
        self.assertEqual(self.s.exam_stage, [])           # el examen sale de la RAM al terminar
        self.importar(); self.s.exam_add(ex, 'EXAMEN-RESERVADO-1.jsonl')
        d = self.s.exam_run('despues', responder)
        self.assertEqual((d['aciertos'], d['errores'], d['abstenciones']), (2, 0, 1)); self.assertEqual(d['por_materia']['matematicas'], {'acierto': 1})
        self.assertEqual(d['preguntas_del_examen_en_memoria'], 2)
        raw = Vault.open(self.v, (self.p / 'saber310-examenes.enc').read_text(), saber310.AAD_EXAMS).decode()
        self.assertNotIn('Bolivia', raw); self.assertNotIn('Sucre', raw)  # solo conteos
        self.assertEqual(len(Saber(self.p, self.v).exams), 2)
        self.assertRaises(ValueError, self.s.exam_run, 'antes', responder)  # sin examen cargado
        self.assertRaises(ValueError, self.s.exam_run, 'otra', responder)

    def test_limites(self):
        self.assertRaises(ValueError, self.s.stage_add, '\n'.join(rec(f'GEN-{i:04d}', f'p{i}', 'r', ok=True) for i in range(saber310.MAX_STAGE + 1)), 'c.jsonl')
        ok, bad = parse_lines(rec('GEN-0001', 'x' * 2001, 'r'), 'capacitacion'); self.assertEqual(ok, []); self.assertIn('largo', bad[0][1])


class Bridge310(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.p = Path(self.tmp.name); self.v = Vault(os.urandom(32))
        class Plan:
            demo = False; single_agent = True; calls = []
            def ready(self): return True
            def ask(self, who, task, ctx): self.calls.append(ctx['question']); return 'ChatGPT: ' + ctx['question'], {}
        self.plan = Plan(); self.b = Bridge(LocalStore(self.p / 'historial.sqlite3', self.v), self.plan)
        self.b.saber.stage_add(CAP, 'c.jsonl'); self.b.saber.approve('IMPORTAR')

    def test_responde_en_el_chat_sin_chatgpt(self):
        r = self.b.start({'question': '¿Cuál es la capital de Mongolia?', 'id': str(uuid.uuid4()), 'target': 'jarvis', 'collaborate': False, 'local_only': True})
        self.assertIn('Ulán Bator', r['answer']); self.assertEqual(r['origin'], MEM + ' · capacitación (conocimientos_generales)'); self.assertEqual(self.plan.calls, [])

    def test_examen_local_usa_capacitacion_buzon_no(self):
        self.assertIsNone(self.b.readonly_answer('capital de Mongolia'))
        a = self.b.readonly_answer('capital de Mongolia', include_training=True); self.assertIn('Ulán Bator', a[0]); self.assertIn('capacitación', a[1])
        self.assertIn('solo lectura', self.b.readonly_answer('recordá que la capital de Mongolia es X')[1])


class Http310(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.p = Path(self.tmp.name); self.v = Vault(os.urandom(32))
        class Plan:
            demo = False; single_agent = True
            def ready(self): return True
        self.b = Bridge(LocalStore(self.p / 'historial.sqlite3', self.v), Plan())
        self.srv = ThreadingHTTPServer(('127.0.0.1', 0), make_handler(self.b, '')); threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.base = f'http://127.0.0.1:{self.srv.server_port}'
    def tearDown(self): self.srv.shutdown(); self.srv.server_close(); self.tmp.cleanup()
    def call(self, path, data=None):
        req = Request(self.base + path, data=json.dumps(data).encode() if data is not None else None, headers={'Content-Type': 'application/json', 'Host': '127.0.0.1'})
        try:
            with urlopen(req) as r: return r.status, (json.loads(r.read()) if path.startswith('/api') else r.read())
        except HTTPError as e: return e.code, json.loads(e.read())
    def wait(self, key):
        for _ in range(200):
            s = self.call('/api/cap310')[1]
            if not s[key]: return s
            time.sleep(.05)
        self.fail('no terminó')

    def test_flujo_completo_por_http(self):
        s, x = self.call('/api/cap310'); self.assertEqual(s, 200); self.assertTrue(x['enabled']); self.assertEqual(x['ejercicios'], 0)
        self.assertEqual(self.call('/api/cap310', {'action': 'stage', 'name': 'CAPACITACION-1.jsonl', 'text': CAP})[1]['aceptados'], 6)
        self.assertEqual(self.call('/api/cap310')[1]['tanda']['total'], 6)
        s, x = self.call('/api/cap310', {'action': 'approve', 'confirm': 'importar'}); self.assertEqual(s, 400)
        self.assertEqual(self.call('/api/cap310', {'action': 'approve', 'confirm': 'IMPORTAR'})[0], 200)
        x = self.wait('importando'); self.assertEqual(x['ejercicios'], 5); self.assertIsNone(x['tanda'])
        ex = rec('GEN-X0001', '¿Cuál es la capital de Mongolia?', 'Ulán Bator', uso='examen')
        self.assertEqual(self.call('/api/cap310', {'action': 'exam_add', 'name': 'EXAMEN-RESERVADO-1.jsonl', 'text': ex})[1]['cargadas'], 1)
        self.assertEqual(self.call('/api/cap310', {'action': 'exam_run', 'label': 'despues'})[0], 200)
        x = self.wait('examen_en_curso'); self.assertEqual(x['examenes'][-1]['aciertos'], 1); self.assertEqual(x['examen_cargado'], 0)
        self.assertEqual(self.call('/api/cap310', {'action': 'nada'})[0], 400)
        self.assertEqual(self.call('/api/cap310', {'action': 'remove', 'confirm': 'BORRAR'})[1]['ejercicios'], 0)

    def test_archivos_de_la_pagina(self):
        s, js = self.call('/cap310.js'); self.assertEqual(s, 200); self.assertIn(b'/api/cap310', js)
        html = (ROOT / 'index.html').read_text(encoding='utf-8')
        for i in ('cap310', 'cap-files', 'cap-confirm', 'cap-exam-files', 'cap-results', 'src="/cap310.js"'): self.assertIn(i, html)
        self.assertEqual(VERSION, '3.1.3')


if __name__ == '__main__': unittest.main()
