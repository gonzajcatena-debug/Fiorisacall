import os,sys,tempfile,unittest,uuid,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from secure109 import Vault,Identity,canon,b64,raw_public
from server import LocalStore,Bridge,Invalid,J
from plan109 import Plan
from update109 import plan,apply,rollback,digest
from cryptography.exceptions import InvalidTag,InvalidSignature
from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.hazmat.primitives import serialization
class Test109(unittest.TestCase):
    def test_vault(self):
        v=Vault(os.urandom(32));a=v.seal(b'secreto',b'a');self.assertEqual(v.open(a,b'a'),b'secreto');self.assertNotEqual(a,v.seal(b'secreto',b'a'))
        with self.assertRaises(InvalidTag):v.open(a,b'b')
        with self.assertRaises(InvalidTag):Vault(os.urandom(32)).open(a,b'a')
    def test_identity(self):
        a,b=Identity(),Identity();seen=set();m=a.envelope('a','b',b,b'texto');self.assertEqual(b.receive(m,'a','b',a,seen),b'texto')
        with self.assertRaises(ValueError):b.receive(m,'a','b',a,seen)
        m['body']+='X'
        with self.assertRaises(InvalidSignature):b.receive(m,'a','b',a,set())
        m=b.envelope('b','a',a,b'vuelta');self.assertEqual(a.receive(m,'b','a',b,set()),b'vuelta')
    def test_sqlite(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'db';s=LocalStore(path,Vault(os.urandom(32)));r={'id':'x','created':'2026','question':'very-secret-content','status':'done'};s.create(r);self.assertEqual(s.get('x'),r);self.assertNotIn(b'very-secret-content',path.read_bytes());s.clear();self.assertIsNone(s.get('x'))
    def test_backup(self):
        v=Vault(os.urandom(32));b=v.backup(b'private history','a long recovery phrase');self.assertEqual(v.restore(b,'a long recovery phrase'),b'private history')
        with self.assertRaises(InvalidTag):v.restore(b,'wrong recovery phrase')
    def test_plan_locked(self):
        with tempfile.TemporaryDirectory() as d:
            p=Plan(d,Vault(os.urandom(32)));self.assertFalse(p.ready());b=Bridge(LocalStore(Path(d)/'db'),p)
            with self.assertRaises(Invalid):b.start({'id':str(uuid.uuid4()),'question':'hi','target':'viernes','collaborate':False})
            with self.assertRaises(Invalid):b.start({'id':str(uuid.uuid4()),'question':'hi','target':'jarvis','collaborate':False})
    def test_update(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);root=p/'root';root.mkdir();src=p/'src';(src/'files').mkdir(parents=True);(root/'a.txt').write_bytes(b'old');(src/'files'/'a.txt').write_bytes(b'new');k=ed25519.Ed25519PrivateKey.generate();pub=raw_public(k);m={'version':'1.10','files':{'a.txt':digest(b'new')}}
            (src/'manifest.json').write_bytes(canon({'manifest':m,'signature':b64(k.sign(canon(m)))}));_,changes=plan(root,src,pub,'1.09');apply(root,changes,p/'backup');self.assertEqual((root/'a.txt').read_bytes(),b'new');self.assertEqual(plan(root,src,pub,'1.09')[1],{});rollback(root,p/'backup');self.assertEqual((root/'a.txt').read_bytes(),b'old');(src/'files'/'a.txt').write_bytes(b'evil')
            with self.assertRaises(ValueError):plan(root,src,pub,'1.09')
if __name__=='__main__':unittest.main()
