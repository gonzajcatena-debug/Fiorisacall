"""3.0.5: V.I.E.R.N.E.S. por la suscripción de Claude (claude304.py) y preguntas de V.I.E.R.N.E.S. a la IA propia por el buzón."""
import json, os, stat, subprocess, sys, tempfile, time, unittest, uuid
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from server import Bridge, LocalStore, ProviderError
from router300 import Router
import claude304
from claude304 import ClaudePlan, clean_env, explain, find_cli, enable
from agente210 import Agent, Idle

ROOT = Path(__file__).resolve().parents[1]

class Res:
    def __init__(self, out='', err='', code=0): self.stdout = out; self.stderr = err; self.returncode = code

def ok_json(text='Hola, Gonza.'): return json.dumps({'type': 'result', 'subtype': 'success', 'is_error': False, 'result': text, 'usage': {'input_tokens': 3, 'output_tokens': 4, 'x': 'no'}})

class PlanFake:
    demo = False; single_agent = True
    def __init__(self): self.calls = []
    def ready(self): return True
    def ask(self, who, task, ctx): self.calls.append(ctx); return 'chatgpt', {}

def fake_cli(folder):
    """Un «claude» falso de verdad (proceso aparte) que registra lo que recibe."""
    p = Path(folder) / 'claude'
    p.write_text('#!' + sys.executable + '\n' + r'''
import json, os, sys
q = sys.stdin.read()
log = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'log.json')  # JV_TEST_LOG no llega: el entorno se filtra
json.dump({'argv': sys.argv[1:], 'q': q, 'env': sorted(os.environ), 'cwd': os.getcwd(), 'files': os.listdir('.')}, open(log, 'w'))
mode = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mode')).read().strip()
if mode == 'ok': print(json.dumps({'type': 'result', 'is_error': False, 'result': 'Respuesta de Claude: ' + str(len(q))}))
elif mode == 'login': print('Invalid API key · Please run /login', file=sys.stderr); sys.exit(1)
elif mode == 'limit': print(json.dumps({'type': 'result', 'is_error': True, 'result': 'Claude usage limit reached'})); sys.exit(1)
elif mode == 'basura': print('<html>hola</html>')
elif mode == 'vacio': print(json.dumps({'type': 'result', 'is_error': False, 'result': '   '}))
elif mode == 'lento':
    import time; time.sleep(5)
''', encoding='utf-8')
    p.chmod(p.stat().st_mode | stat.S_IEXEC)
    return p

class Claude304(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root = Path(self.tmp.name)
        self.bin = self.root / 'bin'; self.bin.mkdir(); self.cli = fake_cli(self.bin)
        self.env = {'PATH': str(self.bin) + os.pathsep + os.environ.get('PATH', ''), 'HOME': str(self.root), 'USERPROFILE': str(self.root),
                    'ANTHROPIC_API_KEY': 'sk-no', 'ANTHROPIC_AUTH_TOKEN': 'no', 'CLAUDE_CODE_OAUTH_TOKEN': 'no', 'CLAUDE_CODE_USE_BEDROCK': '1',
                    'AWS_SECRET_ACCESS_KEY': 'no', 'OPENAI_API_KEY': 'no', 'JV_TEST_LOG': str(self.root / 'log.json')}
        self.mode('ok')
    def mode(self, m): (self.bin / 'mode').write_text(m)
    def log(self): return json.loads((self.root / 'log.json').read_text())
    def plan(self, enabled=True):
        data = self.root / 'data'; data.mkdir(exist_ok=True)
        if enabled: (data / 'claude304.json').write_text(json.dumps({'enabled': True, 'cli': str(self.cli)}))
        return ClaudePlan(data, self.env)

    # ---- entorno y comando
    def test_env_sin_claves(self):
        e = clean_env(self.env)
        for k in ('ANTHROPIC_API_KEY', 'ANTHROPIC_AUTH_TOKEN', 'CLAUDE_CODE_OAUTH_TOKEN', 'CLAUDE_CODE_USE_BEDROCK', 'AWS_SECRET_ACCESS_KEY', 'OPENAI_API_KEY', 'JV_TEST_LOG'): self.assertNotIn(k, e)
        self.assertEqual(e['USERPROFILE'], str(self.root)); self.assertEqual(e['DISABLE_AUTOUPDATER'], '1')
    def test_comando_sin_herramientas(self):
        c = self.plan().command('claude')
        self.assertEqual(c[:2], ['claude', '-p']); self.assertEqual(c[c.index('--tools') + 1], ''); self.assertEqual(c[c.index('--max-turns') + 1], '1')
        self.assertIn('--strict-mcp-config', c); self.assertIn('--system-prompt', c); self.assertNotIn('--model', c)
        self.env['JV_CLAUDE_MODEL'] = 'sonnet'; self.assertIn('sonnet', self.plan().command('claude'))
        self.env['JV_CLAUDE_MODEL'] = 'x; rm -rf /'; self.assertNotIn('--model', self.plan().command('claude'))
        self.assertNotIn('--bare', c); self.assertNotIn('--dangerously-skip-permissions', c)
    def test_ready_solo_con_conexion(self):
        self.assertFalse(self.plan(enabled=False).ready())
        p = self.plan(); self.assertTrue(p.ready())
        (p.data / 'claude304.json').write_text('{roto'); self.assertFalse(p.ready())
        (p.data / 'claude304.json').write_text(json.dumps({'enabled': False})); self.assertFalse(p.ready())
        (p.data / 'claude304.json').write_text('[1,2]'); self.assertFalse(p.ready())
    def test_find_cli(self):
        self.assertEqual(find_cli(self.env), str(self.cli))
        self.assertIsNone(find_cli({'PATH': str(self.root / 'nada'), 'USERPROFILE': str(self.root / 'nada')}))

    # ---- proceso real (claude falso)
    def test_pregunta_real_por_stdin(self):
        q = 'ñandú «comillas» "dobles" & | > % ^ ' + 'x' * 60000
        text, usage = self.plan().ask(q)
        self.assertEqual(text, 'Respuesta de Claude: ' + str(len(q)))
        lg = self.log(); self.assertEqual(lg['q'], q); self.assertEqual(lg['files'], [])
        for k in ('ANTHROPIC_API_KEY', 'CLAUDE_CODE_OAUTH_TOKEN', 'OPENAI_API_KEY'): self.assertNotIn(k, lg['env'])
        self.assertIn('', lg['argv']); self.assertNotIn(q[:20], ' '.join(lg['argv']))  # la pregunta no va en la línea de comandos
    def test_errores_explicados(self):
        p = self.plan()
        for m, frase in (('login', 'CONECTAR_CLAUDE'), ('limit', 'límite'), ('basura', 'no respondió'), ('vacio', 'no respondió')):
            self.mode(m)
            with self.assertRaises(ProviderError) as cm: p.ask('hola')
            self.assertIn(frase, str(cm.exception), m)
    def test_timeout(self):
        self.mode('lento'); old = claude304.TIMEOUT; claude304.TIMEOUT = 1
        try:
            with self.assertRaises(ProviderError) as cm: self.plan().ask('hola')
            self.assertIn('tardó', str(cm.exception))
        finally: claude304.TIMEOUT = old
    def test_sin_programa(self):
        p = self.plan(); (p.data / 'claude304.json').write_text(json.dumps({'enabled': True, 'cli': str(self.root / 'no-existe')}))
        p.env = {'PATH': str(self.root / 'nada'), 'USERPROFILE': str(self.root / 'nada')}
        self.assertFalse(p.ready())
        with self.assertRaises(ProviderError): p.ask('hola')
    def test_pregunta_vacia(self):
        with self.assertRaises(ProviderError): self.plan().ask('  ')
    def test_salida_rara(self):
        p = self.plan()
        for out in ('', '{}', 'null', json.dumps({'result': 5}), json.dumps({'is_error': True, 'result': 'x'}), 'x' * 3_000_000):
            p.run = lambda *a, **k: Res(out)
            with self.assertRaises(ProviderError, msg=out[:30]): p.ask('hola')
        p.run = lambda *a, **k: Res('aviso previo\n' + ok_json('bien'))
        self.assertEqual(p.ask('hola')[0], 'bien')
        def boom(*a, **k): raise OSError('no')
        p.run = boom
        with self.assertRaises(ProviderError): p.ask('hola')
    def test_enable(self):
        data = self.root / 'd2'
        self.assertTrue(enable(data, self.env, verbose=False)); self.assertTrue(json.loads((data / 'claude304.json').read_text())['enabled'])
        self.mode('login'); data3 = self.root / 'd3'
        self.assertFalse(enable(data3, self.env, verbose=False)); self.assertFalse((data3 / 'claude304.json').exists())
        self.assertFalse(enable(self.root / 'd4', {'PATH': str(self.root / 'nada'), 'USERPROFILE': str(self.root / 'nada')}, verbose=False))
    def test_explain(self):
        self.assertIn('CONECTAR_CLAUDE', explain('401 Unauthorized', 1)); self.assertIn('límite', explain('rate_limit 429', 1))
        self.assertIn('internet', explain('getaddrinfo ENOTFOUND', 1)); self.assertIn('código 7', explain('???', 7))

    # ---- ruta en la app
    def router(self, claude):
        self.p = PlanFake(); self.b = Bridge(LocalStore(self.root / 'db'), self.p); self.b.data_dir = self.root / 'data'
        self.r = Router(self.b, {}, worker=lambda q: ('own', {}), anthropic=lambda q: self.fail('nunca la API paga'), claude=claude); self.b.router300 = self.r
        return self.r
    def d(self, mode, q='Explicá un algoritmo'): return {'id': str(uuid.uuid4()), 'target': 'jarvis', 'question': q, 'collaborate': False, 'route300': mode}
    def test_ruta_viernes_por_plan(self):
        r = self.router(self.plan())
        self.assertEqual(r.statuses()['viernes']['state'], 'configured')
        x = self.b.start(self.d('viernes'))
        self.assertEqual(x['status'], 'done'); self.assertEqual(x['route300_used'], 'viernes'); self.assertTrue(x['answer'].startswith('Respuesta de Claude'))
        self.assertEqual(self.log()['q'], 'Explicá un algoritmo'); self.assertEqual(self.p.calls, [])
        self.assertEqual(r.statuses()['viernes']['state'], 'available')
        self.assertFalse((self.root / 'data' / 'anthropic300-day.json').exists())  # no gasta el cupo pago
    def test_ruta_viernes_error_con_motivo(self):
        r = self.router(self.plan()); self.mode('limit')
        x = self.b.start(self.d('viernes')); self.assertEqual(x['status'], 'error'); self.assertIn('límite', x['error']); self.assertIn('No se reintentó', x['error'])
        self.assertEqual(self.p.calls, [])  # no se pasó a ChatGPT
        self.assertTrue(r.statuses()['viernes']['last_failure'])
        self.mode('ok'); x = self.b.start(self.d('viernes')); self.assertEqual(x['status'], 'done'); self.assertFalse(r.statuses()['viernes']['last_failure'])
    def test_sin_conexion_no_usa_claude(self):
        self.router(self.plan(enabled=False)); x = self.b.start(self.d('viernes'))
        self.assertEqual(x['route300_kind'], 'abstention'); self.assertFalse((self.root / 'log.json').exists())
    def test_solo_memoria_bloquea(self):
        self.router(self.plan()); d = self.d('viernes'); d['local_only'] = True
        from server import Invalid
        with self.assertRaises(Invalid): self.b.start(d)
        self.assertFalse((self.root / 'log.json').exists())
    def test_auto_puede_elegir_viernes_sin_costo(self):
        r = self.router(self.plan()); a = r.availability(); self.assertTrue(a['viernes']); self.assertTrue(a['chatgpt'])
    def test_privacidad_solo_pregunta_actual(self):
        self.router(self.plan())
        self.b.start(self.d('viernes', 'primera pregunta privada')); self.b.start(self.d('viernes', 'segunda'))
        self.assertEqual(self.log()['q'], 'segunda')


class Buzon304(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root = Path(self.tmp.name)
        self.buz = self.root / 'J.A.R.V.I.S-VIERNES'; self.buz.mkdir(); self.t = time.time()
        self.answers = {'hola': ('Hola, Gonza.', 'Memoria · saludo')}
        self.a = Agent(self.root / 'data', None, '3.0.5', buzon_dirs=[self.buz], clock=lambda: self.t, responder=lambda q: self.answers.get(q))
    def put(self, name, text, age=120):
        p = self.buz / name; p.write_text(text, encoding='utf-8'); os.utime(p, (self.t - age, self.t - age)); return p
    def out(self, tag): return (self.buz / f'JV-CORE - RESPUESTAS - {tag}.txt').read_text(encoding='utf-8')
    def test_contesta(self):
        self.put('JV-CORE - PREGUNTAS - prueba1.txt', '# comentario\nP: hola\n\nqué hora es en Marte\n')
        self.assertEqual(self.a.run_once(only=['jvcore'])['jvcore'], 'ok')
        o = self.out('prueba1'); self.assertIn('P1: hola', o); self.assertIn('R1: Hola, Gonza.  [Memoria · saludo]', o)
        self.assertIn('R2: (sin respuesta aprobada en la memoria)', o); self.assertIn('no se consultó ChatGPT, Claude ni Colab', o)
        self.assertEqual([e['title'] for e in self.a.state['events'] if e['func'] == 'jvcore'], ['Contesté las preguntas «prueba1»'])
        self.assertFalse([p for p in self.buz.iterdir() if p.name.endswith('.tmp')])
    def test_no_pisa_ni_repite(self):
        self.put('JV-CORE - PREGUNTAS - x.txt', 'hola'); self.put('JV-CORE - RESPUESTAS - x.txt', 'MIA')
        self.a.run_once(only=['jvcore']); self.assertEqual(self.out('x'), 'MIA')
        self.put('JV-CORE - PREGUNTAS - y.txt', 'hola'); self.a.run_once(only=['jvcore']); first = self.out('y')
        (self.buz / 'JV-CORE - RESPUESTAS - y.txt').unlink(); self.a.run_once(only=['jvcore'])
        self.assertFalse((self.buz / 'JV-CORE - RESPUESTAS - y.txt').exists())  # ya contestado: no lo rehace
        self.put('JV-CORE - PREGUNTAS - y.txt', 'hola\nhola', age=60); self.a.run_once(only=['jvcore'])
        self.assertIn('P2: hola', self.out('y'))  # cambió el archivo: contesta de nuevo
    def test_espera_que_drive_termine(self):
        self.put('JV-CORE - PREGUNTAS - z.txt', 'hola', age=5); self.a.run_once(only=['jvcore'])
        self.assertFalse((self.buz / 'JV-CORE - RESPUESTAS - z.txt').exists())
    def test_nombres_raros_ignorados(self):
        for n in ('JV-CORE - PREGUNTAS - ../x.txt'.replace('/', '_'), 'JV-CORE - PREGUNTAS - a b.txt', 'JV-CORE - PREGUNTAS - .txt', 'jv-core - preguntas - a.txt', 'JV-CORE - PREGUNTAS - ' + 'a' * 41 + '.txt'):
            self.put(n, 'hola')
        self.a.run_once(only=['jvcore']); self.assertFalse([p for p in self.buz.iterdir() if 'RESPUESTAS' in p.name])
    def test_limites(self):
        self.put('JV-CORE - PREGUNTAS - grande.txt', 'hola\n' * 20000); self.a.run_once(only=['jvcore'])
        self.assertFalse((self.buz / 'JV-CORE - RESPUESTAS - grande.txt').exists())
        self.put('JV-CORE - PREGUNTAS - muchas.txt', 'y' * 1500 + '\n' + '\n'.join(f'p{i} ' + 'z' * 950 for i in range(60))); self.a.run_once(only=['jvcore'])
        o = self.out('muchas'); self.assertIn('P50:', o); self.assertNotIn('P51:', o); self.assertLess(max(len(l) for l in o.splitlines()), 1100)
    def test_ocupado_reintenta(self):
        def busy(q): raise TimeoutError()
        self.a.responder = busy; self.put('JV-CORE - PREGUNTAS - b.txt', 'hola')
        self.assertIn('en espera', self.a.run_once(only=['jvcore'])['jvcore']); self.assertFalse((self.buz / 'JV-CORE - RESPUESTAS - b.txt').exists())
        self.a.responder = lambda q: self.answers.get(q); self.a.run_once(only=['jvcore']); self.assertIn('R1: Hola', self.out('b'))
    def test_error_de_una_pregunta_no_frena(self):
        def resp(q):
            if q == 'rompe': raise ValueError('x')
            return self.answers.get(q)
        self.a.responder = resp; self.put('JV-CORE - PREGUNTAS - e.txt', 'rompe\nhola'); self.a.run_once(only=['jvcore'])
        o = self.out('e'); self.assertIn('R1: (error al consultar: ValueError)', o); self.assertIn('R2: Hola', o)
    def test_sin_responder_queda_en_espera(self):
        self.a.responder = None; self.assertIn('en espera', self.a.run_once(only=['jvcore'])['jvcore'])
    def test_interruptor(self):
        self.a.toggle('jvcore', False); self.put('JV-CORE - PREGUNTAS - off.txt', 'hola'); self.assertEqual(self.a.run_once()['jvcore'], 'apagada')
        self.assertFalse((self.buz / 'JV-CORE - RESPUESTAS - off.txt').exists())
    def test_no_es_un_mensaje_numerado(self):
        self.put('JV-CORE - PREGUNTAS - m.txt', 'hola'); self.a.run_once(); self.assertEqual(self.a.state['files'], {})


class SoloLectura304(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        from secure109 import Vault
        self.b = Bridge(LocalStore(Path(self.tmp.name) / 'db', Vault(os.urandom(32))), PlanFake())
    def test_no_aprende_ni_confirma(self):
        core = self.b.core; self.assertIsNotNone(core)
        for q in ('recordá que mi clave es 1234', 'cuando diga hola respondé chau', 'olvidá lo de mi auto', 'sí', 'no', 'dale', 'olvidá eso'):
            self.assertIn('solo lectura', self.b.readonly_answer(q)[1], q)
        for q in ('', '   '): self.assertIsNone(self.b.readonly_answer(q))
        self.assertIsNone(core.pending)
        facts = json.dumps(core.data.get('facts', {}))
        self.assertNotIn('1234', facts)
    def test_respeta_propuesta_pendiente_de_gonza(self):
        h = self.b.core.handle('recordá que mi color favorito es el azul'); self.assertIn('Guardo', h['answer'])
        pend = self.b.core.pending; self.assertIsNotNone(pend)
        self.b.readonly_answer('hola'); self.b.readonly_answer('qué hora es')
        self.assertIs(self.b.core.pending, pend)
        self.assertIn('guardé', self.b.core.handle('sí')['answer'])  # Gonza todavía puede confirmar
    def test_contesta_memoria(self):
        self.b.core.teach({'confirm': 'APRENDER', 'label': 'hola', 'answer': 'Hola, Gonza. ¿En qué te ayudo?', 'examples': ['hola', 'buenas', 'hola jarvis'], 'source': 'jarvis'})
        r = self.b.readonly_answer('hola'); self.assertEqual(r[0], 'Hola, Gonza. ¿En qué te ayudo?'); self.assertTrue(r[1])

    def test_buzon_no_publica_memoria_privada_ni_cambia_el_contexto(self):
        core = self.b.core
        core.handle('recordá que mi color favorito es violeta')
        core.handle('sí')
        core.teach({'confirm': 'APRENDER', 'label': 'saludo', 'answer': 'Saludo privado',
                    'examples': ['hola'], 'source': 'usuario'})
        core.handle('hola')
        last = core.last
        for question in ('qué recordás', 'cuál es mi color favorito', 'hola', 'por qué respondiste eso'):
            self.assertIsNone(self.b.readonly_answer(question), question)
        self.assertIsNotNone(self.b.readonly_answer('qué hora es'))
        self.assertIs(core.last, last)


class Archivos304(unittest.TestCase):
    def test_bat(self):
        b = (ROOT / 'CONECTAR_CLAUDE.bat').read_bytes()
        self.assertIn(b'\r\n', b); self.assertIn(b'https://claude.ai/install.ps1', b); self.assertIn(b'choice /c SN', b); self.assertIn(b'call "%CL%"', b); self.assertIn(b'claude304.py', b)
        self.assertNotIn(b'ANTHROPIC_API_KEY', b)
        self.assertIn(b'--desconectar', (ROOT / 'DESCONECTAR_CLAUDE.bat').read_bytes())
    def test_iniciar_conecta_el_agente(self):
        s = (ROOT / 'iniciar.py').read_text(encoding='utf-8'); self.assertIn('responder=responder', s); self.assertIn('bridge.readonly_answer(q)', s)
    def test_version(self):
        from server import VERSION; self.assertEqual(VERSION, '3.1.1')

if __name__ == '__main__': unittest.main()
