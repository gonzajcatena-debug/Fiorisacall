import json, tempfile, threading, unittest, sys, base64, uuid
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from server import Bridge, LocalStore, Providers, ThreadingHTTPServer, make_handler, now, VERSION
class RevisionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.store=LocalStore(Path(self.tmp.name)/'db');self.bridge=Bridge(self.store,Providers(True));self.server=ThreadingHTTPServer(('127.0.0.1',0),make_handler(self.bridge,'test-secret'));threading.Thread(target=self.server.serve_forever,daemon=True).start();self.url=f'http://127.0.0.1:{self.server.server_port}'
    def tearDown(self):self.server.shutdown();self.server.server_close();self.tmp.cleanup()
    def req(self,secret=None,path='/api/status'):
        headers={} if secret is None else {'Authorization':'Basic '+base64.b64encode(('jarvis:'+secret).encode()).decode()}
        try:
            with urlopen(Request(self.url+path,headers=headers),timeout=10) as r:return r.status,r.headers,r.read()
        except HTTPError as e:return e.code,e.headers,e.read()
    def test_lock_and_expiry(self):
        with patch('server.time.monotonic',return_value=1000):
            for _ in range(12):self.assertEqual(self.req()[0],401)
            for i in range(9):self.assertEqual(self.req('wrong%d'%i)[0],401)  # 1.10: intentos distintos
            self.assertEqual(self.req('test-secret')[0],200)
        with patch('server.time.monotonic',return_value=1050):
            self.assertEqual(self.req('wrong9')[0],401);self.assertEqual(self.req('test-secret')[0],429)
        with patch('server.time.monotonic',return_value=1649):self.assertEqual(self.req('test-secret')[0],429)
        with patch('server.time.monotonic',return_value=1650):self.assertEqual(self.req('test-secret')[0],200)
    def test_parallel_lock(self):
        with ThreadPoolExecutor(max_workers=6) as p: codes=list(p.map(lambda i:self.req('wrong%d'%i)[0],range(18)))  # 1.10: intentos distintos
        self.assertEqual(codes.count(401),10);self.assertEqual(codes.count(429),8);self.assertEqual(self.req('test-secret')[0],429)
    def test_restart_recovers_old_turn(self):
        uid=str(uuid.uuid4());rec={'id':uid,'created':'2000-01-01','status':'running','question':'test','target':'jarvis','collaborate':False,'demo':True,'events':[],'answer':None,'error':None};self.store.create(rec)
        for _ in range(35):self.store.create({**rec,'id':str(uuid.uuid4()),'created':now(),'status':'done'})
        b=Bridge(self.store,Providers(True));r=self.store.get(uid);self.assertEqual(r['status'],'error');self.assertIn('reinicio',r['error']);self.assertEqual(b.start({'id':uid,'question':'test','target':'jarvis','collaborate':False}),r);self.assertEqual(sum(x['status']=='done' for x in self.store.recent(40)),35)
    def test_cache(self):
        self.assertEqual(self.req(None,'/core.png')[0],401)
        self.assertEqual(self.req('test-secret','/core.png')[1]['Cache-Control'],'private, max-age=86400')
        self.assertEqual(self.req('test-secret')[1]['Cache-Control'],'no-store');self.assertEqual(VERSION,'2.0.0-rc4')
