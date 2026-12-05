import json, tempfile, threading, time, unittest, uuid, sys, base64
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from server import Bridge, LocalStore, Providers, ThreadingHTTPServer, make_handler, J, V
class LiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.bridge=Bridge(LocalStore(Path(self.tmp.name)/'db'),Providers(True)); self.server=ThreadingHTTPServer(('127.0.0.1',0),make_handler(self.bridge,'test-secret')); threading.Thread(target=self.server.serve_forever,daemon=True).start(); self.base=f'http://127.0.0.1:{self.server.server_port}'; self.auth={'Authorization':'Basic '+base64.b64encode(b'jarvis:test-secret').decode()}
    def tearDown(self): self.server.shutdown();self.server.server_close();self.tmp.cleanup()
    def api(self,path,data=None,auth=True):
        h=dict(self.auth if auth else {}); h['Content-Type']='application/json'; req=Request(self.base+path,headers=h,data=json.dumps(data).encode() if data is not None else None); return json.load(urlopen(req,timeout=10))
    def test_presence_shared(self):
        sid=str(uuid.uuid4()); self.api('/api/presence',{'session':sid,'state':'listening','agent':J,'draft':'hola'}); a=self.api('/api/live')['presence'];self.assertEqual(a,[{'state':'listening','agent':J,'draft':'hola'}]);self.api('/api/presence',{'session':sid,'state':'speaking','agent':V,'draft':'private'});self.assertEqual(self.api('/api/live')['presence'][0]['draft'],'');self.api('/api/presence',{'session':sid,'state':'idle'});self.assertEqual(self.api('/api/live')['presence'],[])
    def test_expiration(self):
        sid=str(uuid.uuid4());self.api('/api/presence',{'session':sid,'state':'listening'});self.bridge.presences[sid]['expires']=time.monotonic()-1;self.assertEqual(self.api('/api/live')['presence'],[])
    def test_auth_and_validation(self):
        for path,data,auth,code in [('/api/live',None,False,401),('/api/presence',{'session':'bad','state':'listening'},True,400),('/api/presence',{'session':str(uuid.uuid4()),'state':'processing'},True,400)]:
            with self.assertRaises(HTTPError) as cm:self.api(path,data,auth)
            self.assertEqual(cm.exception.code,code)
    def test_two_clients_running(self):
        ident=str(uuid.uuid4());out=[];t=threading.Thread(target=lambda:out.append(self.api('/api/chat',{'id':ident,'question':'Compará opciones','target':'ambos','collaborate':True})));t.start(); observed=set(); deadline=time.monotonic()+5
        while t.is_alive() and time.monotonic()<deadline:
            x=self.api('/api/live');running=x['running'];
            if running==ident:
                turn=next(z for z in x['turns'] if z['id']==ident);observed.update(e['to'] for e in turn['events'] if e['kind']=='request')
            time.sleep(.10)
        t.join();self.assertEqual(observed,{J,V});self.assertEqual(out[0]['status'],'done');self.assertIsNone(self.api('/api/live')['running']);self.assertEqual(self.api('/api/live')['turns'][-1]['id'],ident)
    def test_image(self):
        with urlopen(Request(self.base+'/core.png',headers=self.auth)) as r:self.assertEqual(r.headers['Content-Type'],'image/png');self.assertEqual(r.read(8),b'\x89PNG\r\n\x1a\n')
if __name__=='__main__':unittest.main()
