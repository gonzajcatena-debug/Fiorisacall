"""Regression tests for audit findings: no external providers, no real secrets."""
import os, sys, json, time, uuid, tempfile, threading, unittest, subprocess
from pathlib import Path
from unittest.mock import patch
from cryptography.fernet import Fernet
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from server import Bridge, LocalStore, Invalid, ProviderError
from router300 import Router, worker_environment, clean_text, category
from colab300 import Client, cleanup_expired, write_message, HEARTBEAT, PROTOCOL
class Fake:
    demo=False;single_agent=True
    def ready(self):return True
    def ask(self,*a):return 'test',{}
class AuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.p=Path(self.tmp.name)
        self.b=Bridge(LocalStore(self.p/'db'),Fake());self.r=Router(self.b,env={});self.b.router300=self.r
    def data(self,**kw):return dict(id=str(uuid.uuid4()),question='ficticio',target='jarvis',collaborate=False,route300='chatgpt',**kw)
    def test_concurrent_paid_processes(self):
        # Actual separate processes contend for the same persistent daily marker.
        code='''from pathlib import Path
from types import SimpleNamespace
from router300 import Router
from server import ProviderError
import sys,time
r=Router(SimpleNamespace(store=SimpleNamespace(path=sys.argv[1])),env={})
while not Path(sys.argv[2]).exists():time.sleep(.01)
try:r.reserve_paid();print('reserved')
except ProviderError:print('blocked')
'''
        ps=[subprocess.Popen([sys.executable,'-c',code,str(self.p/'db'),str(self.p/'go')],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for _ in range(4)]
        try:
            (self.p/'go').touch();out=[p.communicate(timeout=10) for p in ps]
            self.assertTrue(all(p.returncode==0 for p in ps),out)
            self.assertEqual(sorted(x[0].strip() for x in out),['blocked']*3+['reserved'])
        finally:
            for p in ps:
                if p.poll() is None:p.kill();p.communicate()
    def test_corrupt_marker_fails_closed(self):
        self.r.paid_marker().write_text('broken');self.assertRaises(ProviderError,self.r.reserve_paid)
    def test_paid_hard_disabled(self):
        self.r.env.update(JV_ALLOW_PAID_ANTHROPIC='SI',JV_ALLOW_PAID_AUTO='SI',ANTHROPIC_API_KEY='fake',ANTHROPIC_MODEL='fake')
        self.assertFalse(self.r.paid_ready());self.assertRaises(ProviderError,self.r.ask_anthropic,'ficticio')
    def test_target_idempotency(self):
        d=self.data();self.b.start(d);self.assertRaises(Invalid,self.b.start,dict(d,target='viernes'))
        self.assertRaises(Invalid,self.b.start,dict(d,collaborate=True))
    def test_invalid_direct_input(self):self.assertRaises(Invalid,self.r.run,None)
    def test_worker_switch_no_request(self):
        key=Fernet.generate_key();box=Fernet(key);c=Client(self.p,key,timeout=.1)
        write_message(self.p/HEARTBEAT,box,{'kind':'heartbeat','worker':'a'*32});binding=c.worker()
        write_message(self.p/HEARTBEAT,box,{'kind':'heartbeat','worker':'b'*32})
        self.assertRaises(RuntimeError,c.generate,'ficticio',expected_worker=binding);self.assertFalse(list(self.p.glob('request-*.jv3')))
    def test_worker_selection_bound(self):
        class C:
            def worker(self):return 'a'*32
            def generate(self,q,expected_worker):
                self.expected=expected_worker;raise RuntimeError('changed')
        c=C();self.r.colab_client=lambda:c
        self.r.local_path=lambda:self.p
        binding=self.r.own_binding();self.assertRaises(RuntimeError,self.r.local_generate,'test',binding);self.assertEqual(c.expected,'a'*32)
    def test_expired_cleanup_only_authenticated(self):
        box=Fernet(Fernet.generate_key());old=int(time.time())-400
        def make(i,kind,key,ts):
            p=self.p/f'{kind}-{i}.jv3';p.write_bytes(key.encrypt_at_time(json.dumps(dict(protocol=PROTOCOL,kind=kind,id=i)).encode(),ts));os.utime(p,(ts,ts));return p
        expired=make('a'*32,'request',box,old);fresh=make('b'*32,'reply',box,int(time.time()));foreign=make('c'*32,'request',Fernet(Fernet.generate_key()),old)
        unrelated=self.p/'private.txt';unrelated.write_text('test')
        self.assertEqual(cleanup_expired(self.p,box),1);self.assertFalse(expired.exists());self.assertTrue(all(p.exists() for p in (fresh,foreign,unrelated)))
    def test_late_stream_callback_ignored(self):
        callbacks=[]
        def stream(who,task,ctx,delta):callbacks.append(delta);delta('valid');return 'answer',{}
        self.b.providers.ask_stream=stream
        d=self.data();self.b.start(d);callbacks[0]('late');self.assertIsNone(self.b.partial)
        def next_stream(who,task,ctx,delta):
            callbacks[0]('wrong');delta('new');self.assertEqual(self.b.partial['text'],'new');return 'answer2',{}
        self.b.providers.ask_stream=next_stream;self.b.start(self.data());self.assertIsNone(self.b.partial)
    def test_partial_only_current_turn(self):
        self.b.partial={'id':'unknown','text':'old'};self.assertIsNone(self.b.live()['partial'])
    def test_subprocess_error_sanitized(self):
        with patch('router300.subprocess.run',side_effect=subprocess.CalledProcessError(1,['secret'],stderr='secret')):
            with self.assertRaises(RuntimeError) as cm:self.r.local_generate('test',('local',self.p,None))
            self.assertNotIn('secret',str(cm.exception));self.assertIsNone(cm.exception.__cause__)
    def test_environment_allowlist(self):
        with patch.dict(os.environ,{'CUSTOM_CREDENTIAL':'fake','ANTHROPIC_API_KEY':'fake','HTTP_PROXY':'fake','PATH':'path'}):
            e=worker_environment();self.assertNotIn('CUSTOM_CREDENTIAL',e);self.assertNotIn('ANTHROPIC_API_KEY',e);self.assertNotIn('HTTP_PROXY',e);self.assertEqual(e['PATH'],'path');self.assertEqual(e['HF_HUB_OFFLINE'],'1')
    def test_control_characters_and_bilingual_category(self):
        self.assertEqual(clean_text('a\x00b\n'),'ab\n');self.assertEqual(category('write code'),'codigo');self.assertEqual(category('review proposal'),'analisis')
if __name__=='__main__':unittest.main()
