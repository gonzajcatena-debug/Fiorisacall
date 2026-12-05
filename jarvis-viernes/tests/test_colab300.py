import os,sys,tempfile,threading,time,unittest
from pathlib import Path
from cryptography.fernet import Fernet
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from colab300 import Client,serve,write_message,HEARTBEAT
class ColabTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.p=Path(self.tmp.name);self.key=Fernet.generate_key();self.stop=threading.Event();self.calls=[];self.thread=None
    def tearDown(self):
        self.stop.set()
        if self.thread:self.thread.join(3)
    def start(self):
        self.thread=threading.Thread(target=serve,args=(self.p,self.key,self.gen,self.stop),kwargs={'poll':.05},daemon=True);self.thread.start();self.client=Client(self.p,self.key,timeout=2,poll=.05)
        deadline=time.monotonic()+2
        while not self.client.worker() and time.monotonic()<deadline:time.sleep(.05)
        self.assertTrue(self.client.worker())
    def gen(self,q):self.calls.append(q);return 'control:'+q
    def test_roundtrip(self):
        self.start();self.assertEqual(self.client.generate('dato ficticio'),'control:dato ficticio');self.assertEqual(self.calls,['dato ficticio']);self.assertFalse(list(self.p.glob('request-*.jv3')));self.assertFalse(list(self.p.glob('reply-*.jv3')))
    def test_wrong_key(self):
        self.start();c=Client(self.p,Fernet.generate_key(),timeout=.1);self.assertIsNone(c.worker());self.assertRaises(RuntimeError,c.generate,'test');self.assertEqual(self.calls,[])
    def test_stale_session(self):
        self.start();i='a'*32;write_message(self.p/f'request-{i}.jv3',Fernet(self.key),{'kind':'request','worker':'b'*32,'id':i,'question':'stale'});time.sleep(.2);self.assertEqual(self.calls,[])
    def test_tampered(self):
        self.start();(self.p/('request-'+'c'*32+'.jv3')).write_bytes(b'not encrypted');time.sleep(.2);self.assertEqual(self.calls,[])
    def test_timeout(self):
        write_message(self.p/HEARTBEAT,Fernet(self.key),{'kind':'heartbeat','worker':'a'*32});c=Client(self.p,self.key,timeout=.2,poll=.05);self.assertRaises(TimeoutError,c.generate,'test');self.assertFalse(list(self.p.glob('request-*.jv3')))
if __name__=='__main__':unittest.main()
