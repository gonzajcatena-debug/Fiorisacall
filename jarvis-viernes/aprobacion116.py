"""rc7 (VIERNES): opción C elegida por Gonza — «Aprobar e instalar» con firma local.

- La primera vez se crea en la Lenovo una clave Ed25519 propia. La privada queda cifrada con DPAPI (Vault) en la carpeta de datos;
  la pública queda al lado para que el proceso auxiliar del actualizador pueda verificar.
- Cuando Gonza toca «Aprobar e instalar», el servidor firma {versión, SHA-256 del ZIP, manifiesto preparado} y deja la firma en la
  carpeta de preparación. Antes de copiar un solo archivo, el actualizador verifica esa firma: si algo cambió entre el clic y la
  instalación (o nadie aprobó), no instala nada.
- Cada aprobación queda registrada en updates/aprobaciones.json (versión, SHA-256, fecha).
Ningún secreto sale de la PC ni pasa por Drive.
"""
import json, time
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.exceptions import InvalidSignature
from secure109 import atomic, canon, b64, un64, raw_private, raw_public

KEY_FILE = 'aprobacion-local.enc'; PUB_FILE = 'aprobacion-local.pub'; AAD = b'jv-aprobacion-local-116'

def local_key(data, vault):
    data = Path(data); p = data / KEY_FILE
    if p.exists():
        k = Ed25519PrivateKey.from_private_bytes(vault.open(p.read_text(), AAD))
    else:
        k = Ed25519PrivateKey.generate(); atomic(p, vault.seal(raw_private(k), AAD).encode())
    atomic(data / PUB_FILE, raw_public(k))
    return k

def _read_manifest(staging):
    return json.loads((Path(staging) / 'manifest.json').read_text(encoding='utf-8'))

def _payload(manifest, version, sha256):
    return canon({'version': version, 'sha256': sha256, 'manifest': manifest})

def approve(staging, data, vault, version, sha256):
    k = local_key(data, vault)
    record = {'version': version, 'sha256': sha256, 'time': time.time(), 'signature': b64(k.sign(_payload(_read_manifest(staging), version, sha256)))}
    atomic(Path(staging) / 'aprobacion.json', json.dumps(record).encode())
    log = Path(data) / 'updates' / 'aprobaciones.json'
    try: history = json.loads(log.read_text(encoding='utf-8'))
    except (OSError, ValueError): history = []
    atomic(log, json.dumps((history + [{k2: record[k2] for k2 in ('version', 'sha256', 'time')}])[-50:], ensure_ascii=False).encode())
    return record

def verify(staging, data, version):
    """Lanza ValueError si falta la aprobación o no coincide con lo preparado."""
    rec_path = Path(staging) / 'aprobacion.json'; pub_path = Path(data) / PUB_FILE
    if not rec_path.exists() or not pub_path.exists(): raise ValueError('Falta tu aprobación para esta versión.')
    rec = json.loads(rec_path.read_text(encoding='utf-8'))
    if rec.get('version') != version: raise ValueError('La aprobación es de otra versión.')
    manifest = _read_manifest(staging)
    try: Ed25519PublicKey.from_public_bytes(pub_path.read_bytes()).verify(un64(rec['signature']), _payload(manifest, version, rec['sha256']))
    except (InvalidSignature, ValueError, KeyError): raise ValueError('La firma de tu aprobación no coincide con lo preparado. No se instala nada.') from None
    return manifest
