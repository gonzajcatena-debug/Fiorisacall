"""Optional private synced folder. Receives text only; never executes commands or calls a model.

1.08 VIERNES:
- Se procesan primero los archivos más nuevos (por fecha de modificación), no por orden alfabético del UUID.
  Antes, con más de 500 archivos, un mensaje nuevo podía quedar fuera del escaneo para siempre.
- Los archivos ya procesados (mismo nombre, tamaño y fecha) no se vuelven a leer en cada vuelta:
  menos uso de disco y CPU en la PC del usuario (AMD E-300).
"""
import json,time
from pathlib import Path
from server import Invalid

MAX_FILES=500

def scan(bridge,folder,cache=None):
    """Importa respuestas nuevas. `cache` (dict opcional) evita releer archivos sin cambios."""
    if cache is None: cache={}
    count=0
    entries=[]
    for p in folder.glob('JV-RESPUESTA-*.json'):
        try:
            if p.is_symlink() or not p.is_file(): continue
            st=p.stat()
            entries.append((st.st_mtime,p,st.st_size))
        except OSError: continue
    entries.sort(key=lambda e:e[0],reverse=True)
    for mtime,p,size in entries[:MAX_FILES]:
        key=(size,mtime)
        if cache.get(p.name)==key: continue
        try:
            if size>100000: cache[p.name]=key; continue
            data=json.loads(p.read_text(encoding='utf-8-sig'))
            cache[p.name]=key
            if not isinstance(data,dict) or p.name != 'JV-RESPUESTA-'+str(data.get('id'))+'.json': continue
            if bridge.import_message(data): count+=1
        except (ValueError,Invalid,TypeError):
            cache[p.name]=key  # archivo inválido: no reintentar hasta que cambie
        except OSError:
            continue  # Drive todavía descargando/bloqueado: reintentar en la próxima vuelta
    if len(cache)>4*MAX_FILES:
        alive={p.name for _,p,_ in entries}
        for name in list(cache):
            if name not in alive: cache.pop(name,None)
    return count

def run_relay(bridge,folder):
    print('Buzón de respuestas (solo texto, sin ejecución):',folder,flush=True)
    cache={}
    while True:
        try:
            if folder.is_dir(): scan(bridge,folder,cache)
        except Exception as e:  # el hilo del buzón nunca debe morir en silencio
            print('Buzón: error de lectura, se reintenta en 2 s:',type(e).__name__,flush=True)
        time.sleep(2)
