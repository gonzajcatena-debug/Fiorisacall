"""J.V. CORE Generativo 0.1. Offline memory + optional local inference; no action execution."""
from __future__ import annotations
import json, os, re, sqlite3, unicodedata, time, threading
from pathlib import Path
from dataclasses import dataclass, asdict
from contextlib import closing
from datetime import datetime, timezone

VERSION = '0.1.2'
SCHEMA = 3  # 0.1.2: agrupación matemática y Unicode canónico; migración con conflicto seguro
DEFAULT_MODEL = 'Qwen/Qwen2.5-1.5B-Instruct'

def utc():
    return datetime.now(timezone.utc).isoformat()

def clean(value, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f'Texto no vacío, máximo {limit} caracteres.')
    return value.strip()

# 0.1.1 (VIERNES): la ñ se conserva («año» ≠ «ano») y los símbolos de operación y signo son palabras
# («17 × 23» ≠ «17 + 23», «-5» ≠ «5»). Sigue quitando tildes, mayúsculas y puntuación.
OPS = {'+': '+', '-': '-', '−': '-', '×': '*', '*': '*', '·': '*', '/': '/', '÷': '/', '=': '=', '%': '%', '^': '^', '<': '<', '>': '>', '(': '(', ')': ')', '[': '[', ']': ']', '{': '{', '}': '}'}
TOKEN = re.compile(r'\d+(?:[.,]\d+)*|[^\W\d_]+|[' + re.escape(''.join(OPS)) + r']')

def key(text):
    text = unicodedata.normalize('NFC', clean(text, 2000).casefold())
    text = ''.join('ñ' if c == 'ñ' else ''.join(d for d in unicodedata.normalize('NFKD', c) if not unicodedata.combining(d)) for c in text)
    return ' '.join(OPS.get(t, t) for t in TOKEN.findall(text))

def lesson_id_ok(value):
    if type(value) is not int or value < 1: raise ValueError('Identificador de propuesta inválido.')
    return value

class Memory:
    """SQLite in a private directory. One writer transaction per change; no external sync."""
    def __init__(self, path):
        self.path = Path(path).expanduser()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as db, db:
            db.executescript('''CREATE TABLE IF NOT EXISTS lessons(
             id INTEGER PRIMARY KEY, question TEXT NOT NULL, normalized TEXT NOT NULL,
             answer TEXT NOT NULL, source TEXT NOT NULL, status TEXT NOT NULL,
             created TEXT NOT NULL, decided TEXT);
             CREATE UNIQUE INDEX IF NOT EXISTS active_lesson ON lessons(normalized) WHERE status='active';
             CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, lesson_id INTEGER NOT NULL,
             action TEXT NOT NULL, at TEXT NOT NULL);''')
            # Serializar migración; ninguna colisión puede elegir una respuesta por azar.
            db.execute('BEGIN IMMEDIATE')
            old_schema = db.execute('PRAGMA user_version').fetchone()[0]
            if old_schema > SCHEMA:
                raise ValueError('Base creada por una versión más nueva de J.V. CORE.')
            if old_schema < SCHEMA:
                rows = db.execute('SELECT id,question,status FROM lessons').fetchall()
                updated = [(r['id'], key(r['question']), r['status']) for r in rows]
                groups = {}
                for ident, norm, status in updated:
                    if status == 'active': groups.setdefault(norm, []).append(ident)
                db.execute('DROP INDEX IF EXISTS active_lesson')
                for ident, norm, status in updated:
                    db.execute('UPDATE lessons SET normalized=? WHERE id=?', (norm, ident))
                    if status == 'active' and len(groups[norm]) > 1:
                        db.execute("UPDATE lessons SET status='revoked',decided=? WHERE id=?", (utc(),ident))
                        db.execute('INSERT INTO events(lesson_id,action,at) VALUES(?,?,?)',(ident,'migration_conflict',utc()))
                db.execute("CREATE UNIQUE INDEX active_lesson ON lessons(normalized) WHERE status='active'")
                db.execute(f'PRAGMA user_version={SCHEMA}')
        try: self.path.chmod(0o600)
        except OSError: pass
    def _connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        return db
    def propose(self, question, answer, source='usuario'):
        question, answer, source = clean(question,2000),clean(answer,4000),clean(source,200)
        normalized = key(question)
        if not normalized: raise ValueError('Pregunta sin palabras.')
        with closing(self._connect()) as db, db:
            cur = db.execute('INSERT INTO lessons(question,normalized,answer,source,status,created) VALUES(?,?,?,?,?,?)',
                             (question,normalized,answer,source,'pending',utc()))
            return cur.lastrowid
    def decide(self, lesson_id, *, approve=False):
        if type(approve) is not bool: raise ValueError('Aprobación debe ser booleana.')
        lesson_id = lesson_id_ok(lesson_id)
        with closing(self._connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT * FROM lessons WHERE id=? AND status=?',(lesson_id,'pending')).fetchone()
            if row is None: raise ValueError('No existe propuesta pendiente.')
            if approve:
                db.execute("UPDATE lessons SET status='superseded',decided=? WHERE normalized=? AND status='active'",(utc(),row['normalized']))
            action = 'active' if approve else 'rejected'
            db.execute('UPDATE lessons SET status=?,decided=? WHERE id=?',(action,utc(),lesson_id))
            db.execute('INSERT INTO events(lesson_id,action,at) VALUES(?,?,?)',(lesson_id,action,utc()))
    def lookup(self, question):
        with closing(self._connect()) as db:
            row = db.execute("SELECT * FROM lessons WHERE normalized=? AND status='active'",(key(question),)).fetchone()
            return dict(row) if row else None
    def history(self):
        with closing(self._connect()) as db:
            return [dict(x) for x in db.execute('SELECT * FROM lessons ORDER BY id')]
    def forget(self, question):
        # Logical revocation: history retained for audit; not secure erasure.
        with closing(self._connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            rows = db.execute("SELECT id FROM lessons WHERE normalized=? AND status IN ('active','pending')",(key(question),)).fetchall()
            for row in rows:
                db.execute("UPDATE lessons SET status='revoked',decided=? WHERE id=?",(utc(),row['id']))
                db.execute('INSERT INTO events(lesson_id,action,at) VALUES(?,?,?)',(row['id'],'revoked',utc()))
            return len(rows)
    def backup(self, target):
        target = Path(target)
        if target.exists(): raise FileExistsError('No se sobrescribe respaldo.')
        target.parent.mkdir(parents=True,exist_ok=True)
        os.close(os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))  # 0.1.1: creación exclusiva y privada desde el inicio
        with closing(self._connect()) as src, closing(sqlite3.connect(target)) as dst:
            src.backup(dst)
        try: target.chmod(0o600)
        except OSError: pass
        return target

class HFBackend:
    """Weights run on this runtime. Download only if explicitly permitted by caller."""
    def __init__(self, model_id=DEFAULT_MODEL, *, allow_download=False, max_input=2048, max_new=256, max_time=60.0):
        import torch
        from transformers import AutoTokenizer, AutoModelForCausalLM
        self.torch = torch
        self.model_id = model_id
        self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        self.tokenizer = AutoTokenizer.from_pretrained(model_id,trust_remote_code=False,local_files_only=not allow_download)
        self.model = AutoModelForCausalLM.from_pretrained(model_id,trust_remote_code=False,
            local_files_only=not allow_download,use_safetensors=True,
            torch_dtype=torch.float16 if self.device=='cuda' else torch.float32).to(self.device).eval()
        self.max_input, self.max_new, self.max_time = max_input,max_new,max_time
        self.lock = threading.Lock()
    def generate(self, question):
        if not isinstance(question,str) or not question.strip() or len(question)>4000:
            raise ValueError('Consulta fuera del límite del prototipo.')
        messages = [{'role':'system','content':'Sos J.A.R.V.I.S. – V.I.E.R.N.E.S., un asistente experimental. Respondé en español. Reconocé incertidumbre, no inventes fuentes ni afirmes ejecutar acciones. No tenés herramientas externas.'},{'role':'user','content':question}]
        prompt = self.tokenizer.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
        data = self.tokenizer(prompt,return_tensors='pt',add_special_tokens=False)
        if data['input_ids'].shape[1]>self.max_input:
            raise ValueError('Entrada supera el contexto del prototipo.')
        data = {k:v.to(self.device) for k,v in data.items()}
        with self.lock, self.torch.inference_mode():
            out = self.model.generate(**data,max_new_tokens=self.max_new,max_time=self.max_time,do_sample=False,
                pad_token_id=self.tokenizer.eos_token_id)
        return self.tokenizer.decode(out[0,data['input_ids'].shape[1]:],skip_special_tokens=True).strip()

@dataclass(frozen=True)
class Reply:
    text: str
    origin: str
    model: str | None = None
    lesson_id: int | None = None
    source: str | None = None
    elapsed_ms: float = 0

class Core:
    def __init__(self, memory, backend=None): self.memory,self.backend=memory,backend
    def ask(self, question):
        question=clean(question,2000); start=time.perf_counter()
        def result(text,origin,**kw):
            return Reply(text,origin,elapsed_ms=round((time.perf_counter()-start)*1000,2),**kw)
        row=self.memory.lookup(question)
        if row: return result(row['answer'],'memoria_aprobada',lesson_id=row['id'],source=row['source'])
        if self.backend is None: return result('No tengo una respuesta aprobada y el modelo generativo está desactivado.','abstencion')
        try:
            answer=clean(self.backend.generate(question),20000)
            return result(answer,'modelo_no_verificado',model=self.backend.model_id)
        except Exception:
            return result('No pude generar una respuesta. Revisá el modelo y el entorno.','error_modelo',model=self.backend.model_id)
    def ask_json(self, question): return json.dumps(asdict(self.ask(question)),ensure_ascii=False)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description='J.V. CORE Generativo: sin acciones externas.')
    p.add_argument('--db',default=str(Path.home()/'.jvcore-generativo'/'memory.sqlite3'))
    p.add_argument('--model',default=None);p.add_argument('--allow-download',action='store_true')
    sub=p.add_subparsers(dest='action',required=True)
    a=sub.add_parser('ask');a.add_argument('question')
    a=sub.add_parser('propose');a.add_argument('question');a.add_argument('answer');a.add_argument('--source',default='usuario')
    a=sub.add_parser('decide');a.add_argument('id',type=int);a.add_argument('--approve',action='store_true')
    a=sub.add_parser('forget');a.add_argument('question')
    sub.add_parser('history')
    a=sub.add_parser('backup');a.add_argument('target')
    args=p.parse_args(); mem=Memory(args.db)
    if args.action=='ask': print(Core(mem,HFBackend(args.model,allow_download=args.allow_download) if args.model else None).ask_json(args.question))
    elif args.action=='propose': print(mem.propose(args.question,args.answer,args.source))
    elif args.action=='decide': mem.decide(args.id,approve=args.approve); print('Decisión registrada.')
    elif args.action=='forget': print(mem.forget(args.question))
    elif args.action=='history': print(json.dumps(mem.history(),ensure_ascii=False,indent=2))
    elif args.action=='backup': print(mem.backup(args.target))
