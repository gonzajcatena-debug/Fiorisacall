"""Pruebas 1.08 (VIERNES): Host permitido, buzón >500 archivos, caché del buzón, historial sin textos importados."""
import json,os,tempfile,threading,time,uuid,unittest,sys,http.client
from pathlib import Path
from http.server import ThreadingHTTPServer
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from server import Bridge,LocalStore,Providers,make_handler,J,V
import relay

def msg(k,txt='x'): return {'kind':'display_reply','id':k,'agent':V,'question':txt,'answer':txt,'output':'pc'}

class Revision108(unittest.TestCase):
    def setUp(self):
        self.d=tempfile.TemporaryDirectory(); self.p=Path(self.d.name)
    def tearDown(self): self.d.cleanup()

    def get(self,port,host):
        c=http.client.HTTPConnection('127.0.0.1',port,timeout=5); c.request('GET','/api/status',headers={'Host':host}); r=c.getresponse(); r.read(); return r.status

    def test_host_header(self):
        b=Bridge(LocalStore(self.p/'db'),Providers(True))
        s=ThreadingHTTPServer(('127.0.0.1',0),make_handler(b,'')); threading.Thread(target=s.serve_forever,daemon=True).start()
        try:
            port=s.server_port
            for h in (f'127.0.0.1:{port}',f'localhost:{port}','[::1]:%d'%port): self.assertEqual(self.get(port,h),200,h)
            self.assertEqual(self.get(port,f'atacante.example:{port}'),421)
            os.environ['JV_ALLOWED_HOSTS']='pc.tailnet.ts.net'
            try: self.assertEqual(self.get(port,'pc.tailnet.ts.net'),200)
            finally: os.environ.pop('JV_ALLOWED_HOSTS',None)
        finally: s.shutdown(); s.server_close()

    def test_new_file_imported_with_more_than_500(self):
        b=Bridge(LocalStore(self.p/'db'),Providers(True)); box=self.p/'box'; box.mkdir(); old=time.time()-3600
        for _ in range(510):
            k=str(uuid.uuid4()); f=box/f'JV-RESPUESTA-{k}.json'; f.write_text(json.dumps(msg(k,'viejo'))); os.utime(f,(old,old))
        cache={}; relay.scan(b,box,cache)
        k='00000000-0000-4000-8000-000000000001'  # ordena último alfabéticamente
        (box/f'JV-RESPUESTA-{k}.json').write_text(json.dumps(msg(k,'NUEVO')))
        self.assertEqual(relay.scan(b,box,cache),1); self.assertEqual(b.store.get(k)['answer'],'NUEVO')

    def test_cache_skips_unchanged_and_retries_partial(self):
        b=Bridge(LocalStore(self.p/'db'),Providers(True)); k=str(uuid.uuid4()); f=self.p/f'JV-RESPUESTA-{k}.json'
        f.write_text('{"kind":"display_re')  # Drive a mitad de la descarga
        cache={}; self.assertEqual(relay.scan(b,self.p,cache),0)
        calls=[]; orig=Path.read_text
        Path.read_text=lambda self,*a,**kw:(calls.append(self.name),orig(self,*a,**kw))[1]
        try: relay.scan(b,self.p,cache)
        finally: Path.read_text=orig
        self.assertEqual(calls,[])  # sin cambios: no se relee
        time.sleep(0.02); f.write_text(json.dumps(msg(k,'completo'))); os.utime(f,(time.time()+5,time.time()+5))
        self.assertEqual(relay.scan(b,self.p,cache),1)

    def test_imported_text_not_sent_to_apis(self):
        sent=[]
        def transport(url,h,payload):
            sent.append(json.dumps(payload,ensure_ascii=False))
            return {'output':[{'type':'message','content':[{'type':'output_text','text':'ok'}]}],'content':[{'type':'text','text':'ok'}]}
        keys=dict(OPENAI_API_KEY='x',ANTHROPIC_API_KEY='x',OPENAI_MODEL='m',ANTHROPIC_MODEL='m'); saved={k:os.environ.get(k) for k in keys}; os.environ.update(keys)
        try:
            b=Bridge(LocalStore(self.p/'db'),Providers(False,transport=transport))
            b.import_message({**msg(str(uuid.uuid4()),'q'),'answer':'TEXTO-DEL-BUZON'})
            b.start({'id':str(uuid.uuid4()),'question':'hola','target':'jarvis','collaborate':False,'output':'pc'})
            self.assertTrue(sent); self.assertNotIn('TEXTO-DEL-BUZON',''.join(sent))
        finally:
            for k,v in saved.items():
                if v is None: os.environ.pop(k,None)
                else: os.environ[k]=v
if __name__=='__main__': unittest.main()
