"""Pruebas 1.13.1 (VIERNES): Core generaliza a variantes nuevas sin falsos positivos; examen separado del entrenamiento."""
import os,sys,time,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core113 import Core
from secure109 import Vault

TRAIN={'saludo':(['hola','hola jarvis','buenas','buen día jarvis','hola jarvis viernes'],'Hola Gonzalo, ¿cómo estás?'),
       'nombre':(['cómo te llamás','cuál es tu nombre','quién sos'],'Me llamo Jarvis Viernes.')}
# Examen: frases que Core nunca vio (separadas del entrenamiento).
EXAM_POS={'buenas jarvis':'saludo','hola che':'saludo','buenas tardes':'saludo','buen dia':'saludo',
          'como te llamas':'nombre','decime tu nombre':'nombre','quien sos vos':'nombre','cual es tu nombre jarvis':'nombre'}
EXAM_NEG=['hola, ¿cuánto está el dólar hoy?','hola jarvis, dibujame un cuadrado','¿qué hora es?','jarvis, apagá la luz',
          'hola, poné música','contame un chiste jarvis','quién ganó el partido','cual es la capital de francia',
          'como hago un flan','nombre de la capital de italia','sos un genio','temperatura del sol']

class Core1131(unittest.TestCase):
    def setUp(self):
        self.c=Core(Path(tempfile.mkdtemp())/'core.enc',Vault(os.urandom(32)))
        for label,(ex,ans) in TRAIN.items():self.c.teach({'confirm':'APRENDER','label':label,'answer':ans,'examples':ex})
        self.answers={label:ans for label,(ex,ans) in TRAIN.items()}
    def test_generalizes_to_new_phrases(self):
        ok=sum((self.c.answer(q) or (None,))[0]==self.answers[l] for q,l in EXAM_POS.items())
        self.assertGreaterEqual(ok,7,f'acierto {ok}/{len(EXAM_POS)}')
    def test_no_false_positives(self):
        wrong=[q for q in EXAM_NEG if self.c.answer(q)]
        self.assertEqual(wrong,[])
    def test_single_intent_does_not_capture_everything(self):
        c=Core(Path(tempfile.mkdtemp())/'core.enc',Vault(os.urandom(32)))
        c.teach({'confirm':'APRENDER','label':'saludo','answer':'Hola','examples':TRAIN['saludo'][0]})
        self.assertEqual([q for q in EXAM_NEG if c.answer(q)],[])
    def test_fast_with_many_intents(self):
        for i in range(60):self.c.teach({'confirm':'APRENDER','label':'tema %d'%i,'answer':'x','examples':['frase de prueba numero %d variante %d'%(i,j) for j in range(20)]})
        self.c.answer('hola');t=time.perf_counter()
        for _ in range(10):self.c.answer('buenas tardes jarvis')
        self.assertLess((time.perf_counter()-t)/10,0.05)
if __name__=='__main__':unittest.main()
