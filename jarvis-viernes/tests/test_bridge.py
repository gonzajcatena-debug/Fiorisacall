import os, sys, tempfile, unittest, uuid, threading, json, base64
from pathlib import Path
from unittest.mock import patch
from urllib.request import urlopen, Request
from urllib.error import HTTPError
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from server import *
class Fake(Providers):
    def __init__(self,fail=None): super().__init__(True); self.calls=[]; self.fail=fail
    def ask(self,who,task,context):
        self.calls.append((who,task,context))
        if task==self.fail: raise ProviderError('Falla simulada')
        return super().ask(who,task,context)
class BridgeTests(unittest.TestCase):
    def setUp(self): self.tmp=tempfile.TemporaryDirectory(); self.store=LocalStore(Path(self.tmp.name)/'data.db'); self.p=Fake(); self.b=Bridge(self.store,self.p)
    def tearDown(self): self.tmp.cleanup()
    def data(self,target='ambos',q='Diseñá un proyecto',collaborate=True): return {'id':str(uuid.uuid4()),'target':target,'question':q,'collaborate':collaborate}
    def test_01_jarvis_to_viernes(self):
        r=self.b.start(self.data('jarvis')); self.assertEqual(r['status'],'done'); self.assertEqual([c[:2] for c in self.p.calls],[(J,'draft'),(V,'review'),(J,'final')]); self.assertIn('proposal',self.p.calls[1][2]); self.assertIn('review',self.p.calls[2][2])
    def test_02_viernes_to_jarvis(self):
        r=self.b.start(self.data('viernes')); self.assertEqual([c[0] for c in self.p.calls],[V,J,V]); self.assertEqual(r['events'][-1]['from'],V)
    def test_03_direct(self): self.b.start(self.data('jarvis',collaborate=False)); self.assertEqual(len(self.p.calls),1)
    def test_04_auto_simple(self): self.b.start(self.data('auto','Hola')); self.assertEqual(len(self.p.calls),1)
    def test_05_auto_complex(self): self.b.start(self.data('auto','Compará opciones')); self.assertEqual(len(self.p.calls),3)
    def test_06_both(self): self.b.start(self.data('ambos',collaborate=False)); self.assertEqual(len(self.p.calls),3)
    def test_07_duplicate(self):
        d=self.data(); r=self.b.start(d); self.assertEqual(r,self.b.start(d)); self.assertEqual(len(self.p.calls),3)
    def test_08_conflict(self):
        d=self.data(); self.b.start(d); d['question']='otra'; self.assertRaises(Invalid,self.b.start,d)
    def test_09_invalid(self):
        for q in ['', ' ', 'a'*60001,123,None]: self.assertRaises(Invalid,self.b.start,self.data(q=q))
        for target in ['otro',[],None]: self.assertRaises(Invalid,self.b.start,self.data(target=target))
    def test_10_persistence(self):
        d=self.data(); r=self.b.start(d); self.assertEqual(LocalStore(self.store.path).get(d['id']),r)
    def test_11_context(self):
        self.b.start(self.data('jarvis','primera',False)); self.b.start(self.data('viernes','segunda',False)); self.assertEqual(self.p.calls[-1][2]['history'][0]['question'],'primera')
    def test_12_failure(self):
        self.p.fail='review'; d=self.data(); r=self.b.start(d); self.assertEqual(r['status'],'error'); self.assertEqual(len(self.p.calls),2); self.assertEqual(self.b.start(d)['status'],'error'); self.assertEqual(len(self.p.calls),2)
    def test_13_lock(self):
        self.b.lock.acquire()
        try: self.assertRaises(Invalid,self.b.start,self.data())
        finally: self.b.lock.release()
    def test_14_demo_marker(self): self.assertTrue(self.b.start(self.data())['demo']); self.assertIn('SIMULACIÓN',self.b.start(self.data())['answer'])
    def test_15_provider_payloads(self):
        seen=[]
        def transport(url,headers,payload):
            seen.append((url,headers,payload)); return {'output':[{'type':'message','content':[{'type':'output_text','text':'openai ok'}]}],'usage':{'input_tokens':10}} if 'openai.com' in url else {'content':[{'type':'text','text':'anthropic ok'}],'usage':{'input_tokens':20}}
        with patch.dict(os.environ,{'OPENAI_API_KEY':'fake','ANTHROPIC_API_KEY':'fake','OPENAI_MODEL':'model1','ANTHROPIC_MODEL':'model2'}):
            p=Providers(False,transport); r=Bridge(self.store,p).start(self.data()); self.assertEqual(r['answer'],'openai ok'); self.assertEqual(len(seen),3); self.assertFalse(seen[0][2]['store']); self.assertEqual(seen[1][2]['model'],'model2'); self.assertIn('openai ok',seen[1][2]['messages'][0]['content']); self.assertIn('anthropic ok',seen[2][2]['input'])
    def test_16_missing_config(self):
        with patch.dict(os.environ,{},clear=True): self.assertRaises(Invalid,Bridge(self.store,Providers(False)).start,self.data())
    def test_17_http(self):
        s=ThreadingHTTPServer(('127.0.0.1',0),make_handler(self.b,'secret')); threading.Thread(target=s.serve_forever,daemon=True).start(); base=f'http://127.0.0.1:{s.server_port}'
        auth={'Authorization':'Basic '+base64.b64encode(b'jarvis:secret').decode()}
        try:
            with self.assertRaises(HTTPError) as cm: urlopen(base+'/api/history'); self.assertEqual(cm.exception.code,401)
            with urlopen(Request(base+'/api/status',headers=auth)) as f: self.assertEqual(json.load(f)['version'],VERSION); self.assertIn('frame-ancestors',f.headers['Content-Security-Policy'])
            for path,ctype in [('/', 'text/html'),('/app.js','application/javascript'),('/style.css','text/css')]:
                with urlopen(Request(base+path,headers=auth)) as f: self.assertIn(ctype,f.headers['Content-Type']); self.assertTrue(f.read())
            d=self.data(); req=Request(base+'/api/chat',headers={**auth,'Content-Type':'application/json'},data=encode(d).encode()); self.assertEqual(json.load(urlopen(req))['status'],'done')
            self.assertEqual(json.load(urlopen(Request(base+'/api/turn/'+d['id'],headers=auth)))['id'],d['id'])
            with self.assertRaises(HTTPError) as cm: urlopen(Request(base+'/api/chat',headers={**auth,'Content-Type':'text/plain'},data=b'x')); self.assertEqual(cm.exception.code,415)
        finally: s.shutdown(); s.server_close()
if __name__=='__main__': unittest.main()
