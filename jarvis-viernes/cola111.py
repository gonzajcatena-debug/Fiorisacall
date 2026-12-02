"""Cola local cifrada, manual por ahora; nunca realiza llamadas a proveedores."""
import json,sqlite3,uuid,time
from pathlib import Path
from contextlib import contextmanager
from secure109 import canon
class ReviewQueue:
    def __init__(self,path,vault):
        self.path=Path(path);self.vault=vault
        if vault is None:raise ValueError('Se requiere cifrado para la cola')
        with self.conn() as c:c.execute('CREATE TABLE IF NOT EXISTS reviews(id TEXT PRIMARY KEY, body TEXT NOT NULL)')
    @contextmanager
    def conn(self):
        c=sqlite3.connect(self.path,timeout=10)
        try:
            with c: yield c
        finally:c.close()
    def _seal(self,x):return self.vault.seal(canon(x),('review:'+x['id']).encode())
    def _open(self,ident,body):return json.loads(self.vault.open(body,('review:'+ident).encode()))
    def add(self,text):
        if not isinstance(text,str) or not 1<=len(text.strip())<=12000:raise ValueError('Texto de revisión inválido')
        x={'id':str(uuid.uuid4()),'status':'esperando_viernes','created':time.time(),'text':text.strip(),'review':None,'max_iterations':1,'max_seconds':120,'auto_enabled':False}
        with self.conn() as c:
            c.execute('BEGIN IMMEDIATE')
            if c.execute('SELECT count(*) FROM reviews').fetchone()[0]>=200:raise ValueError('Cola llena; archivá tareas antes de agregar más.')
            c.execute('INSERT INTO reviews VALUES (?,?)',(x['id'],self._seal(x)))
        return x
    def list(self):
        with self.conn() as c:rows=c.execute('SELECT id,body FROM reviews ORDER BY rowid DESC').fetchall()
        return [self._open(*row) for row in rows]
    def return_review(self,ident,text):
        if not isinstance(text,str) or not 1<=len(text.strip())<=12000:raise ValueError('Revisión inválida')
        with self.conn() as c:
            c.execute('BEGIN IMMEDIATE');row=c.execute('SELECT body FROM reviews WHERE id=?',(ident,)).fetchone()
            if not row:raise ValueError('Tarea inexistente')
            x=self._open(ident,row[0])
            if x['status']!='esperando_viernes':raise ValueError('Tarea no admite otra revisión')
            x.update(status='esperando_aprobacion',review=text.strip());c.execute('UPDATE reviews SET body=? WHERE id=?',(self._seal(x),ident))
        return x
    def approve(self,ident):
        with self.conn() as c:
            c.execute('BEGIN IMMEDIATE');row=c.execute('SELECT body FROM reviews WHERE id=?',(ident,)).fetchone()
            if not row:raise ValueError('Tarea inexistente')
            x=self._open(ident,row[0])
            if x['status']!='esperando_aprobacion':raise ValueError('La tarea no está lista para aprobar')
            x['status']='hecha';c.execute('UPDATE reviews SET body=? WHERE id=?',(self._seal(x),ident))
        return x
