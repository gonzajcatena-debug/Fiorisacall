"""Pruebas 1.11.1 (VIERNES): mensajes de la cola de revisiones, límite diario sin doble descifrado, streaming parcial."""
import os,sys,json,uuid,time,base64,tempfile,threading,unittest,http.client
from pathlib import Path
from http.server import ThreadingHTTPServer
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from server import Bridge,LocalStore,make_handler
from secure109 import Vault

class Stream:
    demo=False;single_agent=True
    def ready(self):return True
    def ask(self,*a):return self.ask_stream(*a,lambda t:None)
    def ask_stream(self,who,task,ctx,cb):
        out=''
        for w in ('Hola. ','Segunda frase. ','Fin.'):cb(w);out+=w;time.sleep(0.05)
        return out,{}

class Revision1111(unittest.TestCase):
    def setUp(self):
        self.b=Bridge(LocalStore(Path(tempfile.mkdtemp())/'db',Vault(os.urandom(32))),Stream())
    def post(self,body):
        s=ThreadingHTTPServer(('127.0.0.1',0),make_handler(self.b,'p'*24));threading.Thread(target=s.serve_forever,daemon=True).start()
        try:
            c=http.client.HTTPConnection('127.0.0.1',s.server_port,timeout=5)
            c.request('POST','/api/reviews',body=json.dumps(body),headers={'Content-Type':'application/json','Authorization':'Basic '+base64.b64encode(b'jarvis:'+b'p'*24).decode()})
            r=c.getresponse();return r.status,json.loads(r.read())
        finally:s.shutdown();s.server_close()
    def test_review_errors_are_readable(self):
        self.assertEqual(self.post({'action':'approve','id':str(uuid.uuid4())}),(400,{'error':'Tarea inexistente.'}))
        self.assertEqual(self.post({'action':'approve','id':5}),(400,{'error':'Tarea inexistente.'}))
        code,x=self.post({'action':'add','text':'revisar'});self.assertEqual(code,200)
        self.assertEqual(self.post({'action':'approve','id':x['id']}),(400,{'error':'La tarea no está lista para aprobar.'}))
    def test_partial_matches_final_and_clears(self):
        seen=set();t=threading.Thread(target=lambda:self.b.start({'id':str(uuid.uuid4()),'question':'hola','target':'jarvis','collaborate':False,'output':'pc'}));t.start()
        while t.is_alive():
            p=self.b.live()['partial']
            if p:seen.add(p['text'])
            time.sleep(0.01)
        live=self.b.live();final=live['turns'][-1]['answer']
        self.assertIsNone(live['partial']);self.assertEqual(final,'Hola. Segunda frase. Fin.')
        self.assertTrue(seen and all(final.startswith(x) for x in seen))
    def test_daily_limit_counts_real_turns(self):
        for i in range(5):self.b.start({'id':str(uuid.uuid4()),'question':'q%d'%i,'target':'jarvis','collaborate':False,'output':'pc'})
        self.assertEqual(self.b.store.real_turns_today(),5)
if __name__=='__main__':unittest.main()
