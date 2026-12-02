import os,tempfile,uuid,unittest
from pathlib import Path
from secure109 import Vault
from core113 import Core,calculate
from server import Bridge,LocalStore
class Provider:
    demo=False;single_agent=True
    def __init__(self):self.calls=0
    def ready(self):return True
    def ask(self,*a):self.calls+=1;return 'externo',{}
class Test113(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name);self.v=Vault(os.urandom(32));self.ext=Provider();self.b=Bridge(LocalStore(self.p/'db',self.v),self.ext)
    def tearDown(self):self.tmp.cleanup()
    def ask(self,q,local=True):return self.b.start({'question':q,'id':str(uuid.uuid4()),'target':'jarvis','collaborate':False,'local_only':local})
    def teach(self,ans='Hola'):return self.b.core.teach({'confirm':'APRENDER','label':'saludo','answer':ans,'examples':['hola jarvis','buenas jarvis','hola querido jarvis']})
    def test_empty_learning_persistence_rollback(self):
        self.assertIsNone(self.b.core.answer('hola jarvis'));self.teach();self.assertEqual(self.b.core.answer('hola jarvis!')[0],'Hola');self.assertEqual(self.b.core.answer('hola querido jarvi')[0],'Hola');self.assertIsNone(self.b.core.answer('temperatura del sol'));self.assertNotIn('querido',(self.p/'core113.enc').read_text());self.assertEqual(Core(self.p/'core113.enc',self.v).answer('hola jarvis')[0],'Hola');self.teach('Saludos');self.assertEqual(self.b.core.answer('hola jarvis')[0],'Saludos');self.b.core.rollback('DESHACER');self.assertEqual(self.b.core.answer('hola jarvis')[0],'Hola')
    def test_no_external_local_origin(self):
        self.teach();self.assertEqual(self.ask('hola jarvis')['source'],'core_local');self.assertIn('abstención',self.ask('temperatura del sol')['origin']);self.assertEqual(self.ask('calculá (2+3)*4')['answer'],'Resultado: 20');self.assertEqual(self.ext.calls,0);self.assertEqual(self.ask('temperatura del sol',False)['origin'],'ChatGPT');self.assertEqual(self.ext.calls,1)
    def test_plan_over_five(self):
        for i in range(7):self.ask('pregunta inédita '+str(i),False)
        self.assertEqual(self.ext.calls,7)
    def test_no_approval(self):
        with self.assertRaises(ValueError):self.b.core.teach({'label':'x','answer':'x','examples':['x']})
        self.assertEqual(self.b.core.stats()['intents'],0)
    def test_arithmetic_no_exec(self):
        self.assertEqual(calculate('2+3*4'),14)
        with self.assertRaises(ValueError):calculate('__import__("os")')
        with self.assertRaises(ValueError):calculate('2**999999')
