"""Encrypted portable history export, explicit restore to a separate JSON file."""
import os,getpass,json,sys
from pathlib import Path
from secure109 import Vault,atomic,canon
from server import LocalStore,DATA_VERSION
if __name__=='__main__':
    data=Path(os.getenv('LOCALAPPDATA',str(Path.home())))/'JarvisViernes'/DATA_VERSION;p=Path(input('Archivo de respaldo .jvbackup: ').strip('" '));pw=getpass.getpass('Frase de recuperación (mínimo 16 caracteres): ')
    if '--restore' in sys.argv:
        # Restore into encrypted local file, not plaintext.
        raw=Vault.restore(p.read_bytes(),pw);v=Vault.windows(data/'key.dpapi');atomic(data/'historial-recuperado.enc',v.seal(raw,b'restored-history').encode());print('Respaldo autenticado y recuperado en historial-recuperado.enc; importación a sesión pendiente.')
    else:
        if pw!=getpass.getpass('Repetí frase: '):raise SystemExit('No coincide')
        v=Vault.windows(data/'key.dpapi');s=LocalStore(data/'historial.sqlite3',v);atomic(p,v.backup(canon(s.recent(100000)),pw));print('Respaldo cifrado. Guardá la frase fuera de Drive.')
