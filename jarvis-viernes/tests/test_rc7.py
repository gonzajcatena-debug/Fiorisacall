"""rc7 (VIERNES): opción C — «Aprobar e instalar» firmado con una clave local de la PC."""
import json, os, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from secure109 import Vault
import actualizador114 as up, publicar114, aprobacion116

class Approval(unittest.TestCase):
    def setUp(self):
        t = Path(tempfile.mkdtemp()); self.root = t / 'inst'; self.data = t / 'datos'; src = t / 'src'
        for d in (self.root, self.data, src): d.mkdir()
        (self.root / 'app.js').write_text('viejo'); (src / 'app.js').write_text('nuevo')
        self.zip, _, _ = publicar114.build(src, '2.0.0-rc8', '', None, t)
        self.info = up.inspect(self.zip, '2.0.0-rc7'); self.st = up.stage(self.info, self.data); self.v = Vault(os.urandom(32))
    def plan(self, approved=True):
        return {'root': str(self.root), 'data': str(self.data), 'staging': str(self.st), 'backup': str(self.data / 'updates' / 'r'), 'version': '2.0.0-rc8', 'previous': '2.0.0-rc7', 'approved': approved}

    def test_approved_update_installs(self):
        aprobacion116.approve(self.st, self.data, self.v, '2.0.0-rc8', self.info['sha256'])
        self.assertTrue(up.run_apply(self.plan(), start=lambda v, d, t: True)); self.assertEqual((self.root / 'app.js').read_text(), 'nuevo')
        self.assertEqual(json.loads((self.data / 'updates' / 'aprobaciones.json').read_text())[-1]['version'], '2.0.0-rc8')
        self.assertNotIn(b'PRIVATE', (self.data / 'aprobacion-local.enc').read_bytes())  # la privada queda cifrada

    def test_without_approval_nothing_changes(self):
        self.assertFalse(up.run_apply(self.plan(approved=False), start=lambda v, d, t: True)); self.assertEqual((self.root / 'app.js').read_text(), 'viejo')
        self.assertIn('aprobación', up.last_result(self.data)['message'])

    def test_tampering_after_click_is_rejected(self):
        aprobacion116.approve(self.st, self.data, self.v, '2.0.0-rc8', self.info['sha256'])
        m = json.loads((self.st / 'manifest.json').read_text()); m['files']['extra.py'] = 'a' * 64; (self.st / 'manifest.json').write_text(json.dumps(m))
        self.assertFalse(up.run_apply(self.plan(), start=lambda v, d, t: True)); self.assertEqual((self.root / 'app.js').read_text(), 'viejo')

    def test_same_key_reused(self):
        k1 = aprobacion116.local_key(self.data, self.v); k2 = aprobacion116.local_key(self.data, self.v)
        from secure109 import raw_public
        self.assertEqual(raw_public(k1), raw_public(k2))

class ApproveEndpoint(unittest.TestCase):
    def test_click_signs_and_spawns_helper(self):
        import threading, base64, shutil
        from unittest.mock import patch
        from urllib.request import Request, urlopen
        from server import Bridge, LocalStore, ThreadingHTTPServer, make_handler, VERSION
        t = Path(tempfile.mkdtemp()); data = t / 'datos'; (data / 'actualizaciones').mkdir(parents=True); src = t / 'src'; src.mkdir(); (src / 'app.js').write_text('x')
        next_version = str(up.version_tuple(VERSION)[0] + 1) + '.0.0'
        z, _, _ = publicar114.build(src, next_version, '', None, data / 'actualizaciones')
        v = Vault(os.urandom(32)); b = Bridge(LocalStore(data / 'historial.sqlite3', v), type('P', (), {'demo': False, 'ready': lambda s: True})())
        b.data_dir = data; b.shutdown_callback = lambda: None
        srv = ThreadingHTTPServer(('127.0.0.1', 0), make_handler(b, 'clave')); threading.Thread(target=srv.serve_forever, daemon=True).start(); url = f'http://127.0.0.1:{srv.server_port}'
        info = up.inspect(z, VERSION)
        with patch('actualizador114.spawn') as sp:
            body = json.dumps({'file': str(z), 'sha256': info['sha256'], 'confirm': 'ACTUALIZAR', 'approve': True}).encode()
            r = Request(url + '/api/update/apply', data=body, method='POST', headers={'Content-Type': 'application/json', 'Origin': url, 'Authorization': 'Basic ' + base64.b64encode(b'jarvis:clave').decode()})
            with urlopen(r, timeout=10) as res: self.assertEqual(res.status, 200)
            plan = json.loads((data / 'updates' / 'plan.json').read_text()); sp.assert_called_once()
            aprobacion116.verify(plan['staging'], data, next_version)
        srv.shutdown(); srv.server_close()

if __name__ == '__main__': unittest.main()
