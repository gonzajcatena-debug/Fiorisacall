"""Pruebas 1.10 (VIERNES): bloqueo por pestaña vieja, inferencia del plan con transporte simulado (sin red)."""
import io,json,os,sys,time,base64,tempfile,threading,unittest,http.client
from pathlib import Path
from http.server import ThreadingHTTPServer
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import plan109
from secure109 import Vault
from server import Bridge,LocalStore,Providers,make_handler,ProviderError,J,VERSION,DATA_VERSION

class FakeResp(io.BytesIO):
    def __enter__(self):return self
    def __exit__(self,*a):self.close()

def sse(*events):return FakeResp(b''.join(b'data: '+json.dumps(e).encode()+b'\n\n' for e in events))

class Revision110(unittest.TestCase):
    def test_version_and_data_folder(self):
        self.assertEqual(VERSION,'2.0.0-rc3');self.assertEqual(DATA_VERSION,'1.09')

    def test_old_tab_does_not_lock_out(self):
        b=Bridge(LocalStore(Path(tempfile.mkdtemp())/'db'),Providers(True));pw='nuevo-'+'x'*24
        s=ThreadingHTTPServer(('127.0.0.1',0),make_handler(b,pw));threading.Thread(target=s.serve_forever,daemon=True).start()
        def get(p):
            c=http.client.HTTPConnection('127.0.0.1',s.server_port,timeout=5);c.request('GET','/api/live',headers={'Authorization':'Basic '+base64.b64encode(('jarvis:'+p).encode()).decode()});r=c.getresponse();r.read();return r.status
        try:
            for _ in range(30):self.assertEqual(get('codigo-viejo'),401)
            self.assertEqual(get(pw),200)                 # la pestaña vieja ya no bloquea
            for i in range(10):get('intento-%d'%i)         # 10 intentos distintos sí bloquean
            self.assertEqual(get(pw),429)
        finally:s.shutdown();s.server_close()

    def make_plan(self):
        p=plan109.Plan(tempfile.mkdtemp(),Vault(os.urandom(32)))
        p.save({'access_token':'tok','refresh_token':'r','scope':plan109.SCOPE,'client_id':'oaiapp_x','expires':time.time()+3600})
        return p

    def test_plan_stream_and_model_cached(self):
        p=self.make_plan();calls=[]
        def fake(req,timeout=0):
            calls.append(req.full_url)
            if req.full_url.endswith('/models'):return FakeResp(json.dumps({'models':[{'slug':'oculto','visibility':'hide'},{'slug':'m1','visibility':'list'}]}).encode())
            body=json.loads(req.data);self.assertEqual(body['model'],'m1');self.assertFalse(body['store']);self.assertTrue(body['stream']);self.assertEqual(body['input'][0]['role'],'user')
            return sse({'type':'response.output_text.delta','delta':'Hola '},{'type':'response.output_text.delta','delta':'Gonza'},{'type':'response.completed'})
        orig=plan109.request.urlopen;plan109.request.urlopen=fake
        try:
            self.assertEqual(p.ask(J,'direct',{'question':'hola','history':[]})[0],'Hola Gonza')
            p.ask(J,'direct',{'question':'otra','history':[]})
        finally:plan109.request.urlopen=orig
        self.assertEqual(sum(u.endswith('/models') for u in calls),1)

    def test_plan_usage_limit_message_and_no_fake_answer(self):
        p=self.make_plan();p.model='m1'
        orig=plan109.request.urlopen
        plan109.request.urlopen=lambda req,timeout=0:sse({'type':'response.output_text.delta','delta':'parcial'},{'type':'response.failed','response':{'error':{'code':'subscription_sharing_usage_limit_exceeded'}}})
        try:
            with self.assertRaises(ProviderError) as e:p.ask(J,'direct',{'question':'hola','history':[]})
            self.assertIn('límite de uso',str(e.exception))
            plan109.request.urlopen=lambda req,timeout=0:sse({'type':'response.output_text.delta','delta':'cortado'})
            with self.assertRaises(ProviderError):p.ask(J,'direct',{'question':'hola','history':[]})  # sin response.completed no hay respuesta
        finally:plan109.request.urlopen=orig

    def test_viernes_refused_in_plan(self):
        with self.assertRaises(ProviderError):self.make_plan().ask('VIERNES','direct',{})
if __name__=='__main__':unittest.main()
