"""Optional private Drive-synced mailbox for a live Colab runtime. No public tunnel.
Both endpoints must use the same dedicated folder and a separately supplied Fernet key.
No mounting, downloading, cloud APIs or background process is performed on import.
"""
import json, time, uuid, os, re, tempfile, threading, unicodedata
from pathlib import Path
from cryptography.fernet import Fernet, InvalidToken
PROTOCOL=1; TTL=180; MAX_FILE=65536; HEARTBEAT='worker300.jv3'
ID=re.compile(r'^[0-9a-f]{32}$')
MAIL_FILE=re.compile(r'^(request|reply)-([0-9a-f]{32})\.jv3$')
MAX_ENTRIES=2000

def clean_text(text):
    return ''.join(c for c in text if c in '\n\t' or unicodedata.category(c) not in ('Cc','Cs'))[:16000]

def mailbox_files(folder):
    # Fail closed on an unexpectedly large/non-dedicated directory. No recursive traversal.
    paths=[]
    with os.scandir(folder) as entries:
        for i,entry in enumerate(entries):
            if i>=MAX_ENTRIES:raise RuntimeError('Buzón demasiado grande; revisar carpeta privada.')
            if MAIL_FILE.fullmatch(entry.name) and entry.is_file(follow_symlinks=False):paths.append(Path(entry.path))
    return paths

def cleanup_expired(folder,box,paths=None):
    # Only remove authenticated, exact-protocol mailbox files with expired signed timestamp
    # AND old local mtime. Never remove unknown, corrupt, foreign-key or conflicted files.
    now=time.time();removed=0
    for p in mailbox_files(folder) if paths is None else paths:
        match=MAIL_FILE.fullmatch(p.name)
        if not match:continue
        try:
            if p.is_symlink() or now-p.stat().st_mtime<TTL+60:continue
            with p.open('rb') as f:raw=f.read(MAX_FILE+1)
            if len(raw)>MAX_FILE or now-box.extract_timestamp(raw)<TTL+60:continue
            msg=json.loads(box.decrypt(raw))
            if not isinstance(msg,dict) or msg.get('protocol')!=PROTOCOL or msg.get('kind')!=match[1] or msg.get('id')!=match[2]:continue
            p.unlink(missing_ok=True);removed+=1
        except (OSError,InvalidToken,ValueError,UnicodeError):continue
    return removed

def atomic_write(path,data):
    fd,tmp=tempfile.mkstemp(prefix='.jv300-',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def read_message(path,box,ttl):
    try:
        if path.is_symlink():return None
        with path.open('rb') as f:raw=f.read(MAX_FILE+1)
        if len(raw)>MAX_FILE:return None
        msg=json.loads(box.decrypt(raw,ttl=ttl))
        return msg if isinstance(msg,dict) and msg.get('protocol')==PROTOCOL else None
    except (OSError,InvalidToken,ValueError,UnicodeError):return None

def write_message(path,box,msg):
    raw=box.encrypt(json.dumps({'protocol':PROTOCOL,**msg},ensure_ascii=False).encode())
    if len(raw)>MAX_FILE:raise ValueError('Mensaje demasiado grande')
    atomic_write(path,raw)

class Client:
    def __init__(self,folder,key,timeout=TTL,poll=.5):
        self.folder=Path(folder);self.box=Fernet(key);self.timeout=min(float(timeout),TTL);self.poll=max(.05,poll)
    def worker(self):
        m=read_message(self.folder/HEARTBEAT,self.box,60)
        if m and m.get('kind')=='heartbeat' and isinstance(m.get('worker'),str) and ID.fullmatch(m['worker']):return m['worker']
        return None
    def generate(self,q,expected_worker=None):
        worker=self.worker()
        if not worker or (expected_worker is not None and worker!=expected_worker):raise RuntimeError('Sesión de Colab no disponible o cambió; sin reenvío.')
        if not isinstance(q,str) or not 1<=len(q)<=2000:raise ValueError('Consulta fuera del límite de Colab')
        ident=uuid.uuid4().hex;req=self.folder/f'request-{ident}.jv3';resp=self.folder/f'reply-{ident}.jv3'
        try:
            write_message(req,self.box,{'kind':'request','worker':worker,'id':ident,'question':q})
            deadline=time.monotonic()+self.timeout
            while time.monotonic()<deadline:
                m=read_message(resp,self.box,TTL)
                if m and m.get('kind')=='reply' and m.get('worker')==worker and m.get('id')==ident:
                    if m.get('ok') is not True or not isinstance(m.get('text'),str) or not m['text'].strip():raise RuntimeError('Colab no pudo generar')
                    text=clean_text(m['text'])
                    if not text.strip():raise RuntimeError('Respuesta vacía.')
                    return text
                time.sleep(self.poll)
            raise TimeoutError('Colab no respondió; sin reenvío')
        finally:
            for p in (req,resp):
                try:p.unlink(missing_ok=True)
                except OSError:pass

def serve(folder,key,generate,stop=None,max_seconds=1800,poll=.5):
    """Run explicitly in the current notebook. One active worker/folder; Stop interrupts.
    A session ID binds requests to this runtime; stale requests cannot run on restart.
    """
    folder=Path(folder)
    if not folder.is_dir():raise ValueError('Creá y elegí primero una carpeta privada dedicada.')
    box=Fernet(key)
    # Advisory only on eventually consistent Drive: never run two workers in one folder.
    if Client(folder,key).worker():raise RuntimeError('Ya existe una sesión reciente; no iniciar otro worker.')
    worker=uuid.uuid4().hex;stop=stop or threading.Event();seen=set();end=time.monotonic()+min(max_seconds,3600);last=-1e9;last_cleanup=-1e9;reason='tiempo o detención solicitada'
    try:
        while not stop.is_set() and time.monotonic()<end:
            if time.monotonic()-last>=5:
                current=read_message(folder/HEARTBEAT,box,60)
                if current and current.get('worker')!=worker:return 'otra sesión detectada; sin reenvío'
                write_message(folder/HEARTBEAT,box,{'kind':'heartbeat','worker':worker});last=time.monotonic()
            # Bound directory scanning and inference; only authenticated, session-bound requests.
            paths=mailbox_files(folder)
            if time.monotonic()-last_cleanup>=15:
                cleanup_expired(folder,box,paths);last_cleanup=time.monotonic()
            for req in paths:
                if not req.name.startswith('request-'):continue
                ident=req.stem.removeprefix('request-')
                if not ID.fullmatch(ident) or ident in seen:continue
                msg=read_message(req,box,TTL)
                if not msg or msg.get('kind')!='request' or msg.get('worker')!=worker or msg.get('id')!=ident:continue
                q=msg.get('question')
                if not isinstance(q,str) or not 1<=len(q)<=2000:continue
                if len(seen)>=500:return 'límite de 500 consultas alcanzado; reiniciar manualmente'
                seen.add(ident)
                try:
                    text=generate(q)
                    if not isinstance(text,str) or not text.strip():raise ValueError('empty')
                    text=clean_text(text)
                    if not text.strip():raise ValueError('empty')
                    result={'ok':True,'text':text}
                except Exception:result={'ok':False,'text':''}
                # Avoid writing a late reply after the requester removed its file.
                if read_message(req,box,TTL)==msg:write_message(folder/f'reply-{ident}.jv3',box,{'kind':'reply','worker':worker,'id':ident,**result})
                break
            stop.wait(max(.05,poll))
        return reason
    finally:
        m=read_message(folder/HEARTBEAT,box,60)
        if m and m.get('worker')==worker:
            try:(folder/HEARTBEAT).unlink(missing_ok=True)
            except OSError:pass
