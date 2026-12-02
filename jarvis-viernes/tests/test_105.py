import os,sys,tempfile,unittest,uuid
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from server import Bridge, LocalStore, Providers, Invalid
class Revision105(unittest.TestCase):
    def test_real_cap_persists_and_demo_unaffected(self):
        def transport(url,headers,payload):
            if 'openai.com' in url: return {'output':[{'type':'message','content':[{'type':'output_text','text':'ok'}]}]}
            return {'content':[{'type':'text','text':'review'}]}
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'OPENAI_API_KEY':'test','ANTHROPIC_API_KEY':'test','OPENAI_MODEL':'test','ANTHROPIC_MODEL':'test','MAX_REAL_TURNS_DAILY':'1'}):
            p=Path(d)/'db';b=Bridge(LocalStore(p),Providers(False,transport));q=lambda:{'question':'hola','target':'ambos','id':str(uuid.uuid4()),'collaborate':True}
            a=q();self.assertEqual(b.start(a)['status'],'done');self.assertEqual(b.start(a)['status'],'done');self.assertEqual(b.store.real_turns_today(),1)
            b=Bridge(LocalStore(p),Providers(False,transport));self.assertRaises(Invalid,b.start,q());self.assertEqual(Bridge(LocalStore(p),Providers(True)).start(q())['status'],'done')
