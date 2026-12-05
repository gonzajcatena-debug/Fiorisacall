import json,tempfile,uuid,unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from server import Bridge,LocalStore,Providers,Invalid,J,V
from relay import scan
class Revision107(unittest.TestCase):
 def test_output_route_and_idempotence(self):
  with tempfile.TemporaryDirectory() as d:
   b=Bridge(LocalStore(Path(d)/'db'),Providers(True)); q={'id':str(uuid.uuid4()),'question':'hola','target':'jarvis','collaborate':False,'output':'pc'}
   x=b.start(q);self.assertEqual(x['output'],'pc');self.assertEqual(b.live()['turns'][-1]['output'],'pc');self.assertEqual(b.start(q)['id'],x['id']);self.assertRaises(Invalid,b.start,{**q,'output':'phone'});self.assertRaises(Invalid,b.start,{**q,'id':str(uuid.uuid4()),'output':'wrong'})
 def test_drive_import_no_provider_calls_duplicate_and_invalid(self):
  with tempfile.TemporaryDirectory() as d:
   b=Bridge(LocalStore(Path(d)/'db'),Providers(True));b.providers.ask=lambda *args: self.fail('unexpected provider');ident=str(uuid.uuid4());q={'kind':'display_reply','id':ident,'agent':V,'question':'hola','answer':'respuesta','output':'phone'};p=Path(d)/('JV-RESPUESTA-'+ident+'.json');p.write_text(json.dumps(q));self.assertEqual(scan(b,Path(d)),1);self.assertEqual(scan(b,Path(d)),0);x=b.live()['turns'][-1];self.assertEqual(x['source'],'drive_import');self.assertEqual(x['output'],'phone');self.assertEqual(b.store.real_turns_today(),0);self.assertRaises(Invalid,b.import_message,{**q,'kind':'execute'});self.assertEqual(b.store.get(ident)['answer'],'respuesta')
