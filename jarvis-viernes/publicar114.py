"""Para quien publica una versión (J.A.R.V.I.S. o VIERNES), no para el uso diario.

    python publicar114.py <carpeta-del-paquete> <versión> [--notas "texto"] [--clave privada.key] [--salida carpeta]

Genera MANIFIESTO-ACTUALIZACION.json (SHA-256 de cada archivo), opcionalmente la firma Ed25519, y el ZIP
JARVIS-VIERNES-<versión>.zip con una carpeta raíz. Imprime el SHA-256 del ZIP: hay que publicarlo en el BUZÓN,
porque sin clave de publicación configurada Gonza confirma la actualización pegando ese valor.
    python publicar114.py --nueva-clave <archivo>   crea un par de claves (la privada NUNCA va a Drive).
"""
import argparse, hashlib, json, sys, zipfile
from pathlib import Path
from secure109 import canon, b64

SKIP_DIRS = {'__pycache__', '.git', 'node_modules'}
SKIP_FILES = {'MANIFIESTO-ACTUALIZACION.json', 'MANIFIESTO-ACTUALIZACION.sig'}

def files_of(folder):
    out = []
    for p in sorted(folder.rglob('*')):
        rel = p.relative_to(folder)
        if p.is_file() and not any(part in SKIP_DIRS or part.startswith('.') for part in rel.parts) and rel.name not in SKIP_FILES and p.suffix not in ('.pyc', '.zip'):
            out.append(rel.as_posix())
    return out

def build(folder, version, notes='', private_key=None, out_dir=None):
    folder = Path(folder).resolve(); names = files_of(folder)
    manifest = {'producto': 'JARVIS-VIERNES', 'version': version, 'notas': notes, 'files': {n: hashlib.sha256((folder / n).read_bytes()).hexdigest() for n in names}}
    top = 'JARVIS-VIERNES-' + version
    zip_path = Path(out_dir or folder.parent) / (top + '.zip')
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for n in names: z.write(folder / n, top + '/' + n)
        z.writestr(top + '/MANIFIESTO-ACTUALIZACION.json', json.dumps(manifest, ensure_ascii=False, indent=1))
        if private_key is not None:
            z.writestr(top + '/MANIFIESTO-ACTUALIZACION.sig', b64(private_key.sign(canon(manifest))))
    return zip_path, hashlib.sha256(zip_path.read_bytes()).hexdigest(), len(names)

if __name__ == '__main__':
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    if len(sys.argv) == 3 and sys.argv[1] == '--nueva-clave':
        k = Ed25519PrivateKey.generate(); from secure109 import raw_private, raw_public
        Path(sys.argv[2]).write_bytes(raw_private(k)); Path(sys.argv[2] + '.pub').write_bytes(raw_public(k))
        print('Privada:', sys.argv[2], '(guardala fuera de Drive) · Pública:', sys.argv[2] + '.pub', '(va a %LOCALAPPDATA%\\JarvisViernes\\1.09\\update-public.key)'); sys.exit()
    a = argparse.ArgumentParser(); a.add_argument('carpeta'); a.add_argument('version'); a.add_argument('--notas', default=''); a.add_argument('--clave'); a.add_argument('--salida')
    x = a.parse_args()
    key = Ed25519PrivateKey.from_private_bytes(Path(x.clave).read_bytes()) if x.clave else None
    path, digest, n = build(x.carpeta, x.version, x.notas, key, x.salida)
    print(f'{path}\n{n} archivos · firmado: {"sí" if key else "no"}\nSHA-256 del ZIP: {digest}')
