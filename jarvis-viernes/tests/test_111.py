"""Streaming and encrypted-cache regression tests; no network."""
import os,sys,tempfile,threading,time,unittest,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from server import Bridge,LocalStore,Providers,ProviderError
from secure109 import Vault
class StreamProvider:
    demo=False;single_agent=True
    def __init__(self,fail=False):self.started=threading.Event();self.finish=threading.Event();self.fail=fail
    def ready(self):return True
    def ask_stream(self,who,task,context,delta):
        delta('Una primera frase. ');self.started.set()
        if not self.finish.wait(4):raise ProviderError('Timeout de prueba')
        if self.fail:raise ProviderError('Interrumpida')
        delta('La segunda.');return 'Una primera frase. La segunda.',{}
class Revision111(unittest.TestCase):
    def test_stream(self):
        for fail in [False,True]:
            with tempfile.TemporaryDirectory() as d:
                p=StreamProvider(fail);s=LocalStore(Path(d)/'db',Vault(os.urandom(32)));b=Bridge(s,p);ident=str(uuid.uuid4());q={'id':ident,'question':'test','target':'jarvis','collaborate':False,'output':'phone'};out=[]
                t=threading.Thread(target=lambda:out.append(b.start(q)));t.start()
                try:
                    self.assertTrue(p.started.wait(3));live=b.live();self.assertEqual(live['partial']['text'],'Una primera frase. ');self.assertEqual(live['partial']['output'],'phone');self.assertEqual(live['running'],ident);self.assertIsNone(s.get(ident)['answer'])
                finally:p.finish.set();t.join(5)
                self.assertFalse(t.is_alive());self.assertIsNone(b.live()['partial']);self.assertEqual(out[0]['status'],'error' if fail else 'done')
                if not fail:self.assertGreaterEqual(out[0]['timing']['provider_ms'],out[0]['timing']['first_text_ms'])
                else:self.assertIsNone(out[0]['answer'])
    def test_cache_invalidation(self):
        with tempfile.TemporaryDirectory() as d:
            s=LocalStore(Path(d)/'db',Vault(os.urandom(32)));r={'id':'x','created':'2026','question':'secret','status':'done'};s.create(r);self.assertEqual(s.recent(),[r]);s.recent()[0]['question']='mutated';self.assertEqual(s.recent(),[r]);r['question']='new';s.put(r);self.assertEqual(s.recent(),[r]);s.clear();self.assertEqual(s.recent(),[])
    def test_typing_privacy(self):
        with tempfile.TemporaryDirectory() as d:
            b=Bridge(LocalStore(Path(d)/'db'),Providers());sid=str(uuid.uuid4());b.presence({'session':sid,'state':'typing','draft':'private','device':'phone'});x=b.live()['presence'][0];self.assertEqual(x['state'],'typing');self.assertEqual(x['draft'],'');self.assertEqual(x['device'],'phone')
    def test_encrypted_queue(self):
        from cola111 import ReviewQueue
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'reviews.db';v=Vault(os.urandom(32));q=ReviewQueue(p,v);r=q.add('privado-123');self.assertNotIn(b'privado-123',p.read_bytes());q=ReviewQueue(p,v);self.assertEqual(q.list()[0]['status'],'esperando_viernes');self.assertRaises(ValueError,q.approve,r['id']);q.return_review(r['id'],'manual');self.assertRaises(ValueError,q.return_review,r['id'],'duplicado');self.assertEqual(q.approve(r['id'])['status'],'hecha')
if __name__=='__main__':unittest.main()
