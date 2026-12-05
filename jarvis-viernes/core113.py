"""Owner-approved local learning. No network, no arbitrary execution."""
import ast, json, math, operator, re, threading, unicodedata, time
from pathlib import Path
from secure109 import atomic, canon

def norm(s):
    return ' '.join(re.findall(r'\w+', ''.join(c for c in unicodedata.normalize('NFKD',s.lower()) if not unicodedata.combining(c))))
# 1.13.1 VIERNES: palabras de relleno y el nombre del asistente no definen la intención
# ("buenas jarvis" = "buenas"). Palabras pesan 2, trigramas de letras 1 (tolera errores de tipeo).
FILLER={'jarvis','viernes','che','porfa','por','favor','eh','ey','hey','oye','a','el','la','los','las','un','una','me','te','de','que','y'}
def features(s):
    words=[w for w in norm(s).split() if w not in FILLER] or norm(s).split()
    f={'w:'+w:2.0 for w in words};padded=' '+' '.join(words)+' '
    for i in range(len(padded)-2):
        g=padded[i:i+3]
        if g.strip():f['c:'+g]=1.0
    return f
def dice(a,b):
    """Similitud de Dice ponderada (0 a 1): exige que pregunta y ejemplo se parezcan en los dos sentidos.
    Así "hola, ¿cuánto está el dólar?" no se confunde con el saludo "hola"."""
    if not a or not b:return 0.0
    inter=sum(min(a[k],b[k]) for k in a.keys()&b.keys())
    return 2*inter/(sum(a.values())+sum(b.values()))
THRESHOLD=0.5; MARGIN=0.08
class Core:
    def __init__(self,path,vault):
        self.path=Path(path);self.vault=vault;self.lock=threading.RLock();self.data={'intents':{},'history':[]};self._cache=None
        if self.path.exists():self.data=json.loads(vault.open(self.path.read_text(),b'jv-core-113'))
    def save(self,new):
        atomic(self.path,self.vault.seal(canon(new),b'jv-core-113').encode());self.data=new;self._cache=None
    def teach(self,b):
        if b.get('confirm')!='APRENDER':raise ValueError('Aprobación explícita necesaria.')
        label=b.get('label');answer=b.get('answer');examples=b.get('examples');source=b.get('source','usuario')
        if not isinstance(label,str) or not 1<=len(norm(label))<=100 or not isinstance(answer,str) or not 1<=len(answer.strip())<=4000 or not isinstance(examples,list) or not 1<=len(examples)<=30 or any(not isinstance(e,str) or not 1<=len(norm(e))<=500 for e in examples) or source not in ('usuario','jarvis','viernes'):raise ValueError('Lote inválido.')
        with self.lock:
            new=json.loads(json.dumps(self.data));old=new['intents'];key=norm(label)
            if len(old)>=100 and key not in old:raise ValueError('Límite de intenciones.')
            new['history']=(new['history']+[json.loads(json.dumps(old))])[-5:]
            merged={norm(e['text']):e for e in old.get(key,{}).get('examples',[])}
            for e in examples:merged[norm(e)]={'text':e,'source':source}
            if len(merged)>100:raise ValueError('Máximo 100 ejemplos por intención.')
            old[key]={'answer':answer.strip(),'examples':list(merged.values()),'updated':time.time()};self.save(new);return self.stats()
    def rollback(self,confirm):
        if confirm!='DESHACER':raise ValueError('Confirmación necesaria.')
        with self.lock:
            if not self.data['history']:raise ValueError('No hay aprendizaje para deshacer.')
            new=json.loads(json.dumps(self.data));new['intents']=new['history'].pop();self.save(new);return self.stats()
    def stats(self):
        with self.lock:return {'intents':len(self.data['intents']),'examples':sum(len(x['examples']) for x in self.data['intents'].values()),'rollback':bool(self.data['history'])}
    def answer(self,q):
        if norm(q).startswith('calcula '):
            try:return 'Resultado: '+str(calculate(re.sub(r'^\s*calcul[aá]\s+','',q,flags=re.I))), 'herramienta local'
            except (ValueError,SyntaxError,ArithmeticError,OverflowError):return None
        f=features(q)
        if not f:return None
        with self.lock:
            intents=self.data['intents']
            # 1.13.1 VIERNES: características precalculadas (antes se recalculaban todas en cada pregunta).
            if self._cache is None:self._cache={label:[features(e['text']) for e in entry['examples']] for label,entry in intents.items()}
            scores=sorted(((max((dice(f,x) for x in self._cache[label]),default=0.0),label) for label in intents),reverse=True)
            # Abstención: confianza baja o dos intenciones demasiado parecidas.
            if not scores or scores[0][0]<THRESHOLD or (len(scores)>1 and scores[0][0]-scores[1][0]<MARGIN):return None
            return intents[scores[0][1]]['answer'],'aprendido'
OPS={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv}
def calculate(s):
    if len(s)>120:raise ValueError('Expresión larga')
    tree=ast.parse(s.strip(),mode='eval')
    if sum(1 for _ in ast.walk(tree))>40:raise ValueError('Complejidad')
    def go(n):
        if isinstance(n,ast.Constant) and type(n.value) in (int,float):v=n.value
        elif isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.UAdd,ast.USub)):v=go(n.operand)*(-1 if isinstance(n.op,ast.USub) else 1)
        elif isinstance(n,ast.BinOp) and type(n.op) in OPS:v=OPS[type(n.op)](go(n.left),go(n.right))
        else:raise ValueError('Operación no permitida')
        if not math.isfinite(v) or abs(v)>1e12:raise ValueError('Resultado fuera de rango')
        return v
    return go(tree.body)
