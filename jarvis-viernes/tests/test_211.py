"""Regresiones de revisión cruzada: llegada tardía, conflicto y reinicio."""
import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agente210 import Agent

class UpdateAnnouncementTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.p = Path(self.tmp.name)
        self.name = 'JARVIS-VIERNES-2.1.1.zip'
        self.info = dict(name=self.name, sha256='a'*64, version='2.1.1')
        self.agent = Agent(self.p, find_update=lambda:(self.info, []))
    def tearDown(self): self.tmp.cleanup()
    def scan(self): self.agent.run_once(only=['actualizaciones'])
    def announce(self, *hashes): self.agent.state['anuncios'][self.name.lower()] = list(hashes)
    def active(self): return [e for e in self.agent.state['events'] if e['estado'] != 'descartado']
    def test_late_matching_announcement(self):
        self.scan(); self.assertIn('pendiente', self.active()[0]['title']); self.assertEqual(len(self.active()),1)
        self.announce('a'*64); self.scan(); self.scan()
        self.assertEqual(len(self.active()),2); self.assertIn('lista para instalar',self.active()[0]['title'])
    def test_late_mismatch(self):
        self.scan(); self.announce('b'*64); self.scan()
        self.assertTrue(self.agent.blocked_zip(self.name, 'a'*64)); self.assertEqual(len(self.active()),1)
        self.assertIn('NO COINCIDE',self.active()[0]['title'])
    def test_conflict_revokes_previous_ready(self):
        self.announce('a'*64); self.scan(); self.announce('a'*64,'b'*64); self.scan()
        self.assertEqual(len(self.active()),1); self.assertIn('CONFLICTO', self.active()[0]['title'])
        self.assertTrue(self.agent.blocked_zip(self.name,'a'*64)); self.assertTrue(self.agent.blocked_zip(self.name,'b'*64))
    def test_restart_does_not_duplicate(self):
        self.announce('a'*64); self.scan(); self.agent=Agent(self.p,find_update=lambda:(self.info,[])); self.scan()
        self.assertEqual(len(self.active()),2)

if __name__ == '__main__': unittest.main()
