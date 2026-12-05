import os,sys,tempfile,unittest,uuid,threading,json
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from server import Bridge,LocalStore,Invalid,J,ProviderError,Providers
from router300 import Router,select,category
class PlanFake:
    demo=False;single_agent=True
    def __init__(self,ready=True):self.ok=ready;self.calls=[];self.fail=False
    def ready(self):return self.ok
    def ask(self,who,task,ctx):
        self.calls.append(ctx)
        if self.fail:raise ProviderError('fake failure')
        return 'respuesta de prueba',{'input_tokens':4}
class RouterTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.p=PlanFake();self.b=Bridge(LocalStore(self.root/'db'),self.p);self.env={};self.calls=[]
        self.r=Router(self.b,self.env,worker=lambda q:self.call('own',q),anthropic=lambda q:self.call('viernes',q));self.b.router300=self.r
    def call(self,p,q):self.calls.append((p,q));return p+' test',{}
    def d(self,mode='auto',q='Explicá un algoritmo',**kw):return {'id':str(uuid.uuid4()),'target':'jarvis','question':q,'collaborate':False,'route300':mode,**kw}
    def enable_own(self):
        self.env.update(JV_ENABLE_LOCAL_GENERATION='SI',JV_LOCAL_MODEL_DIR=str(self.root));(self.root/'config.json').write_text('{}');(self.root/'model.safetensors').touch()
    def enable_paid(self):self.env.update(JV_ALLOW_PAID_ANTHROPIC='SI',ANTHROPIC_API_KEY='test-only',ANTHROPIC_MODEL='test-model')
    def test_default_plan(self):
        r=self.b.start(self.d());self.assertEqual(r['route300_used'],'chatgpt');self.assertEqual(r['status'],'done');self.assertEqual(self.p.calls,[{'question':'Explicá un algoritmo','history':[]}]);self.assertEqual(self.r.statuses()['chatgpt']['state'],'available')
    def test_no_paid_by_default_even_key(self):
        self.env.update(ANTHROPIC_API_KEY='dummy',ANTHROPIC_MODEL='dummy');r=self.b.start(self.d('viernes'));self.assertEqual(r['route300_kind'],'abstention');self.assertEqual(self.calls,[])
    def test_manual_no_fallback(self):
        self.p.fail=True;r=self.b.start(self.d('chatgpt'));self.assertEqual(r['status'],'error');self.assertEqual(len(self.p.calls),1);self.assertEqual(self.calls,[]);self.assertEqual(self.r.statuses()['chatgpt']['state'],'configured')
    def test_paid_only_manual(self):
        self.enable_paid();self.p.ok=False;r=self.b.start(self.d());self.assertEqual(r['route300_kind'],'abstention');self.assertFalse(self.calls)
        r=self.b.start(self.d('viernes'));self.assertEqual(r['route300_used'],'viernes');self.assertEqual(len(self.calls),1)
        self.b.store.clear();r=self.b.start(self.d('viernes'));self.assertEqual(r['route300_kind'],'abstention');self.assertEqual(len(self.calls),1)
    def test_own_manual_no_network(self):
        self.enable_own();r=self.b.start(self.d('own'));self.assertEqual(r['route300_used'],'own');self.assertIn('experimental',r['origin']);self.assertEqual(self.p.calls,[])
    def test_no_download(self):
        self.env.update(JV_ENABLE_LOCAL_GENERATION='SI',JV_LOCAL_MODEL_DIR='Qwen/Qwen2.5-1.5B-Instruct');r=self.b.start(self.d('own'));self.assertEqual(r['route300_kind'],'abstention');self.assertFalse(self.calls)
    def test_memory_first(self):
        self.b.local_answer=lambda q:([{'answer':'Respuesta aprobada','origin':'memoria'}],'');r=self.b.start(self.d());self.assertEqual(r['answer'],'Respuesta aprobada');self.assertEqual(r['route300_kind'],'memory');self.assertFalse(self.p.calls)
    def test_local_only(self):
        self.enable_own();self.enable_paid();self.assertRaises(Invalid,self.b.start,self.d('chatgpt',local_only=True));r=self.b.start(self.d(local_only=True));self.assertEqual(r['route300_kind'],'abstention');self.assertFalse(self.calls);self.assertFalse(self.p.calls)
    def test_duplicate_and_conflict(self):
        d=self.d('chatgpt');r=self.b.start(d);self.assertEqual(self.b.start(d),r);self.assertEqual(len(self.p.calls),1);self.assertRaises(Invalid,self.b.start,dict(d,route300='own'))
    def test_ratings_learning(self):
        self.enable_own();self.assertEqual(select(['own','chatgpt'],'codigo',[])[0],'chatgpt')
        for m in ('own','chatgpt'):
            for i in range(3):
                r=self.b.start(self.d(m,q='Código Python'));self.r.rate({'id':r['id'],'rating':1 if m=='own' else -1})
        r=self.b.start(self.d(q='Código JavaScript'));self.assertEqual(r['route300_used'],'own');self.assertIn('Valoraciones',r['route300_reason'])
    def test_rating_validation(self):
        r=self.b.start(self.d());self.assertRaises(Invalid,self.r.rate,{'id':r['id'],'rating':True});self.assertRaises(Invalid,self.r.rate,{'id':'not found','rating':1})
    def test_status_processing(self):
        self.enable_own();entered=threading.Event();release=threading.Event();result=[]
        def worker(q):entered.set();release.wait(3);return 'test',{}
        self.r.worker=worker;t=threading.Thread(target=lambda:result.append(self.b.start(self.d('own'))));t.start()
        try:
            self.assertTrue(entered.wait(2));self.assertEqual(self.r.statuses()['own']['state'],'processing');self.assertRaises(Invalid,self.b.start,self.d('chatgpt'))
        finally:release.set();t.join(3)
        self.assertEqual(result[0]['status'],'done');self.assertEqual(self.r.statuses()['own']['state'],'available')
    def test_legacy_demo(self):
        self.b.providers=Providers(True);r=self.b.start(self.d('chatgpt'));self.assertEqual(r['route300_kind'],'abstention');self.assertFalse(self.calls)
    def test_disconnected_plan(self):
        self.b.set_chatgpt(False);r=self.b.start(self.d('chatgpt'));self.assertEqual(r['route300_kind'],'abstention');self.assertEqual(self.r.statuses()['chatgpt']['state'],'disconnected');self.assertFalse(self.p.calls)
    def test_invalid_mode(self):
        for m in ('other',[],None):self.assertRaises(Invalid,self.b.start,self.d(m))
    def test_no_history_leak(self):
        r=self.b.start(self.d('chatgpt','private first'));self.b.start(self.d('chatgpt','second'));self.assertEqual(self.p.calls[-1],{'question':'second','history':[]})
    def test_own_failure(self):
        self.enable_own();self.r.worker=lambda q: (_ for _ in ()).throw(RuntimeError('SECRET'));r=self.b.start(self.d('own'));self.assertEqual(r['status'],'error');self.assertNotIn('SECRET',r['error']);self.assertFalse(self.p.calls)
    def test_paid_auto_separate_flag(self):
        self.enable_paid();self.env['JV_ALLOW_PAID_AUTO']='SI';self.p.ok=False;r=self.b.start(self.d());self.assertEqual(r['route300_used'],'viernes')
if __name__=='__main__':unittest.main()
