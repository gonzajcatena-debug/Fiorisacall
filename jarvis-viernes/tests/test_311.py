import unittest, tempfile, os
from pathlib import Path
from secure109 import Vault
from saber310 import Saber, grade, parse_lines
from test_310 import rec
from server import cap310_action, Invalid
from unittest.mock import patch
from types import SimpleNamespace
class Regression311(unittest.TestCase):
    def test_false_positives(self):
        for e,a in [('3.5','35'),('10 kg','10 m'),('París','No es París'),('a+b','a-b'),('True','False')]:
            self.assertEqual(grade(e,[],a),'error',(e,a))
        self.assertEqual(grade('$1.250,5',[],'$1.250,50'),'acierto')
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.s=Saber(Path(self.tmp.name),Vault(os.urandom(32)))
    def test_mixed_exam(self):
        text=rec('GEN-0001','a','b',ok=True)+'\n'+rec('GEN-X0001','c','d',uso='examen')
        self.assertEqual(parse_lines(text,'capacitacion')[0],[])
    def test_exam_unique(self):
        x=rec('GEN-X0001','c','d',uso='examen');r=self.s.exam_add(x+'\n'+x)
        self.assertEqual((r['aceptados'],r['rechazados'],r['cargadas']),(1,1,1))
    def test_api_limit(self):
        self.s.stage_add(rec('GEN-0001','a','b',ok=True))
        with patch('saber310.MAX_ITEMS',0):
            with self.assertRaises(Invalid):cap310_action(SimpleNamespace(saber=self.s),{'action':'approve','confirm':'IMPORTAR'})
        self.assertFalse(self.s.stage['approved'])
    def test_exam_blocks_mutation(self):
        self.s.exam_running={'total':1}
        with self.assertRaises(ValueError):self.s.remove_all('BORRAR')
        with self.assertRaises(ValueError):self.s.stage_add(rec('GEN-0001','a','b',ok=True))

    def test_conflicting_matches(self):
        self.s.stage_add(rec('GEN-0001','capital de Mongolia','Ulán Bator',ok=True)+'\n'+rec('GEN-0002','capital de Mongolia','otra',ok=True))
        self.s.approve('IMPORTAR'); self.assertIsNone(self.s.find('capital de Mongolia'))
    def test_job_reserved(self):
        self.s.api_job='exam'
        with self.assertRaises(Invalid):cap310_action(SimpleNamespace(saber=self.s),{'action':'remove','confirm':'BORRAR'})
