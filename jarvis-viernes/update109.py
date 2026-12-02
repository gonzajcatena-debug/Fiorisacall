"""Signed differential updates from a locally synced private folder. Server must be closed.
Trust key is provisioned explicitly, outside the update folder; no network execution.
"""
import json,hashlib,os,shutil,sys,tempfile,re
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from secure109 import canon,un64,atomic
SAFE=re.compile(r'^[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*$')
def safe(name):
    if not isinstance(name,str) or not SAFE.fullmatch(name) or any(x in ('.','..') or x.endswith('.') or x.startswith('.') for x in name.split('/')):raise ValueError('Ruta inválida')
    if any(x.lower() in ('node_modules','__pycache__','data','historial.sqlite3','key.dpapi','oauth.enc') for x in name.split('/')):raise ValueError('Ruta protegida')
    return name
def digest(b):return hashlib.sha256(b).hexdigest()
def checked(root,name):
    p=root/safe(name)
    if any(x.is_symlink() for x in [p,*p.parents] if x!=root.parent) or not p.resolve().is_relative_to(root.resolve()):raise ValueError('Ruta no segura')
    return p
VERSION_RE = re.compile(r'(\d+)\.(\d+)(?:\.(\d+))?(?:-rc(\d+))?')
def version_tuple(v):
    """Ordena candidatas numéricas antes de la versión final."""
    m = VERSION_RE.fullmatch(v) if isinstance(v, str) else None
    if not m: raise ValueError('Versión inválida')
    a, b, c, rc = m.groups()
    return (int(a), int(b), int(c or 0), 0 if rc else 1, int(rc or 0))

def plan(root,source,key,current):
    root=Path(root);source=Path(source);signed=json.loads((source/'manifest.json').read_text());m=signed['manifest'];Ed25519PublicKey.from_public_bytes(key).verify(un64(signed['signature']),canon(m))
    if version_tuple(m['version']) <= version_tuple(current): return m['version'], {}
    if not isinstance(m['files'],dict) or not 1<=len(m['files'])<=300:raise ValueError('Manifiesto inválido')
    out={};names=set()
    for name,h in m['files'].items():
        if name.casefold() in names:raise ValueError('Ruta duplicada')
        names.add(name.casefold());dst=checked(root,name)
        if not re.fullmatch(r'[0-9a-f]{64}',h):raise ValueError('Hash inválido')
        if dst.is_file() and digest(dst.read_bytes())==h:continue
        src=checked(source/'files',name)
        if src.stat().st_size>20*1024*1024:raise ValueError('Archivo demasiado grande')
        b=src.read_bytes()
        if digest(b)!=h:raise ValueError('Hash no coincide: '+name)
        out[name]=b
    return m['version'],out
def rollback(root,backup):
    root=Path(root);backup=Path(backup);m=json.loads((backup/'rollback.json').read_text())
    for name,existed in m.items():
        p=checked(root,name)
        if existed:atomic(p,checked(backup/'files',name).read_bytes())
        elif p.exists():p.unlink()
def apply(root,changes,backup):
    root=Path(root);backup=Path(backup);backup.mkdir(parents=True,exist_ok=False);m={}
    for name in changes:
        p=checked(root,name);m[name]=p.exists()
        if p.exists():atomic(checked(backup/'files',name),p.read_bytes())
    atomic(backup/'rollback.json',canon(m))
    try:
        for name,b in changes.items():atomic(checked(root,name),b)
    except BaseException:rollback(root,backup);raise
if __name__=='__main__':
    from server import VERSION,ROOT,DATA_VERSION
    from datetime import datetime
    data=Path(os.getenv('LOCALAPPDATA',str(Path.home())))/'JarvisViernes'/DATA_VERSION
    # Same lock as launcher, held during update. No live changes.
    import msvcrt
    data.mkdir(parents=True,exist_ok=True);lock=(data/'servidor.lock').open('a+b');lock.seek(0,2)
    if not lock.tell():lock.write(b'0');lock.flush()
    lock.seek(0)
    try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
    except OSError:raise SystemExit('Cerrá JARVIS (Ctrl+C en su consola) antes de actualizar.')
    if '--rollback' not in sys.argv and not (data/'update-public.key').exists():
        # 1.10 VIERNES: todavía no hay clave de publicación; avisar en vez de mostrar un error técnico.
        raise SystemExit('Actualizador sin configurar: falta la clave pública update-public.key. Por ahora las versiones se instalan descomprimiendo el ZIP en una carpeta nueva.')
    if '--rollback' in sys.argv:
        backup=Path(input('Ruta de respaldo local: ').strip('" '));rollback(ROOT,backup);print('Recuperado; iniciá nuevamente.');sys.exit()
    key=(data/'update-public.key').read_bytes();source=Path(input('Carpeta sincronizada que contiene manifest.json: ').strip('" '));version,changes=plan(ROOT,source,key,VERSION);print(version,len(changes),'archivos modificados')
    if changes and input('Escribí ACTUALIZAR para aplicar: ')=='ACTUALIZAR':
        backup=data/'updates'/datetime.now().strftime('%Y%m%d-%H%M%S-%f');apply(ROOT,changes,backup);print('Respaldo:',backup,'; reiniciá con INICIAR_WINDOWS.bat')
