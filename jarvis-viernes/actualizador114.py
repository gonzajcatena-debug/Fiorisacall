"""1.14 VIERNES: actualizar desde la interfaz, sin BAT ni consola.

Cómo llega una versión nueva: Gonza descarga de su Drive el ZIP JARVIS-VIERNES-<versión>.zip (link del BUZÓN) a Descargas.
Jarvis lo detecta y muestra la franja «Hay una nueva versión (X) · Actualizar».

Verificación antes de tocar nada:
  - ZIP sano: sin rutas absolutas ni «..», sin enlaces, ≤ 400 entradas, ≤ 150 MB descomprimido, sin bombas de compresión.
  - MANIFIESTO-ACTUALIZACION.json con la versión y el SHA-256 de cada archivo; cada archivo tiene que coincidir.
  - La versión tiene que ser más nueva que la instalada (no hay downgrade).
  - Si existe la clave pública de publicación (update-public.key en la carpeta de datos), la firma Ed25519 es obligatoria.
    Sin clave configurada, Gonza confirma pegando el SHA-256 del ZIP publicado en el BUZÓN (canal autenticado de su Drive).
Aplicación (proceso auxiliar, con el servidor cerrado): respaldo de los archivos que cambian → reemplazo atómico →
arranque de la versión nueva → prueba de salud (/api/status con la versión nueva, hasta 120 s) → si falla, vuelta atrás
automática y se arranca la anterior. Los datos de %LOCALAPPDATA% (historial, autorización, Core, preferencias) nunca se tocan.
"""
import io, hashlib, json, os, re, stat, subprocess, sys, time, zipfile
from datetime import datetime
from pathlib import Path
from secure109 import canon, un64, atomic
from update109 import safe, apply as apply_files, rollback as rollback_files, version_tuple

MANIFEST = 'MANIFIESTO-ACTUALIZACION.json'; SIGNATURE = 'MANIFIESTO-ACTUALIZACION.sig'; PRODUCT = 'JARVIS-VIERNES'
MAX_ZIP = 60 * 1024 * 1024; MAX_TOTAL = 150 * 1024 * 1024; MAX_ENTRIES = 400; MAX_RATIO = 120
NAME = re.compile(r'^JARVIS-VIERNES-\d+\.\d+(?:\.\d+)?[A-Za-z0-9_.-]*\.zip$', re.I)  # incluye JARVIS-VIERNES-2.0.0-rc3.zip

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''): h.update(chunk)
    return h.hexdigest()

BUZON = 'J.A.R.V.I.S-VIERNES'
def drive_dirs():
    """rc5: carpeta ACTUALIZACIONES del buzón, sincronizada por Google Drive para escritorio (G:\\Mi unidad\\… o similar).
    Es la cuenta privada de Gonza: los paquetes que aparecen acá se consideran de canal confiable (no hace falta pegar el SHA-256)."""
    out = []
    if os.getenv('JV_DRIVE_DIR'): out.append(Path(os.environ['JV_DRIVE_DIR']))
    if os.name == 'nt':
        for letter in 'GHIJKLMNOPQRSTUVWXYZDEF':
            for mine in ('Mi unidad', 'My Drive'):
                out.append(Path(f'{letter}:/') / mine / BUZON / 'ACTUALIZACIONES')
    home = Path.home()
    for mine in ('Mi unidad', 'My Drive', 'Google Drive/Mi unidad', 'Google Drive/My Drive'):
        out.append(home / mine / BUZON / 'ACTUALIZACIONES')
    seen = []; res = []
    for d in out:
        try:
            if d.is_dir() and str(d).lower() not in seen: seen.append(str(d).lower()); res.append(d)
        except OSError: pass
    return res

def search_dirs(data):
    home = Path.home(); dirs = drive_dirs() + [Path(data) / 'actualizaciones', home / 'Downloads', home / 'Descargas', home / 'Desktop', home / 'Escritorio']
    if os.getenv('JV_UPDATE_DIR'): dirs.insert(0, Path(os.environ['JV_UPDATE_DIR']))
    return [d for d in dirs if d.is_dir()]

def trusted(path):
    try: return any(Path(path).resolve().parent == d.resolve() for d in drive_dirs())
    except OSError: return False

def package_bytes(path):
    try:
        with Path(path).open('rb') as file:
            payload = file.read(MAX_ZIP + 1)
    except OSError as exc:
        raise ValueError('No se pudo leer el ZIP.') from exc
    if len(payload) > MAX_ZIP:
        raise ValueError('El ZIP es demasiado grande.')
    return payload


def inspect(zip_path, current, key=None):
    """Valida el paquete sin extraer nada. Devuelve un resumen o lanza ValueError con un motivo claro."""
    zip_path = Path(zip_path)
    payload = package_bytes(zip_path)
    try: z = zipfile.ZipFile(io.BytesIO(payload))
    except zipfile.BadZipFile: raise ValueError('El ZIP está dañado o incompleto (¿terminó la descarga?).') from None
    with z:
        infos = z.infolist()
        if len(infos) > MAX_ENTRIES: raise ValueError('Demasiados archivos en el paquete.')
        total = 0; names = {}
        for i in infos:
            n = i.filename
            if n.startswith(('/', '\\')) or '\\' in n or ':' in n or any(p == '..' for p in n.split('/')): raise ValueError('Ruta peligrosa en el ZIP: ' + n)
            if stat.S_ISLNK(i.external_attr >> 16): raise ValueError('El ZIP contiene enlaces simbólicos.')
            total += i.file_size
            if i.compress_size and i.file_size / i.compress_size > MAX_RATIO and i.file_size > 1 << 20: raise ValueError('Compresión sospechosa en ' + n)
            if not i.is_dir(): names[n] = i
        if total > MAX_TOTAL: raise ValueError('El paquete descomprimido es demasiado grande.')
        manifests = [n for n in names if n == MANIFEST or (n.endswith('/' + MANIFEST) and n.count('/') == 1)]
        if len(manifests) != 1: raise ValueError('El ZIP no trae ' + MANIFEST + ': no es un paquete actualizable.')
        prefix = manifests[0][:-len(MANIFEST)]
        try: m = json.loads(z.read(manifests[0]).decode('utf-8'))
        except (ValueError, UnicodeError): raise ValueError('Manifiesto ilegible.') from None
        if not isinstance(m, dict) or m.get('producto') != PRODUCT or not isinstance(m.get('files'), dict) or not 1 <= len(m['files']) <= 300: raise ValueError('Manifiesto inválido.')
        version = m.get('version')
        if version_tuple(version) <= version_tuple(current): raise ValueError(f'La versión {version} no es más nueva que la instalada ({current}).')
        signed = False
        if key is not None:
            sig_name = prefix + SIGNATURE
            if sig_name not in names: raise ValueError('Falta la firma del manifiesto y este equipo exige paquetes firmados.')
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
            from cryptography.exceptions import InvalidSignature
            try: Ed25519PublicKey.from_public_bytes(key).verify(un64(z.read(sig_name).decode().strip()), canon(m))
            except (InvalidSignature, ValueError): raise ValueError('La firma del manifiesto NO es válida. No se instala nada.') from None
            signed = True
        seen = set()
        for name, h in m['files'].items():
            safe(name)
            if name.casefold() in seen: raise ValueError('Ruta duplicada en el manifiesto.')
            seen.add(name.casefold())
            if not isinstance(h, str) or not re.fullmatch(r'[0-9a-f]{64}', h): raise ValueError('Hash inválido en el manifiesto.')
            entry = names.get(prefix + name)
            if entry is None: raise ValueError('Falta en el ZIP: ' + name)
            if hashlib.sha256(z.read(entry)).hexdigest() != h: raise ValueError('El archivo no coincide con su SHA-256: ' + name)
        notes = m.get('notas', '')
        return {'file': str(zip_path), 'name': zip_path.name, 'version': version, 'files': len(m['files']), 'notes': notes[:2000] if isinstance(notes, str) else '',
                'signed': signed, 'trusted': trusted(zip_path), 'sha256': hashlib.sha256(payload).hexdigest(), 'prefix': prefix, 'size': len(payload)}

def find(data, current, key=None):
    """La versión válida más nueva entre los ZIP descargados. Los inválidos se informan sin instalar nada."""
    best = None; rejected = []
    for d in search_dirs(data):
        try: candidates = [p for p in d.iterdir() if p.is_file() and NAME.match(p.name)]
        except OSError: continue
        for p in sorted(candidates)[-20:]:
            try:
                info = inspect(p, current, key)
                if best is None or version_tuple(info['version']) > version_tuple(best['version']): best = info
            except ValueError as e:
                if 'no es más nueva' not in str(e): rejected.append({'name': p.name, 'reason': str(e)})
    return best, rejected[:5]

def stage(info, data):
    """Extrae SOLO los archivos del manifiesto (ya verificados) a una carpeta de preparación."""
    staging = Path(data) / 'updates' / ('staging-' + info['version'] + '-' + datetime.now().strftime('%Y%m%d-%H%M%S'))
    payload = package_bytes(info['file'])
    if hashlib.sha256(payload).hexdigest() != info['sha256']:
        raise ValueError('El ZIP cambió durante la preparación. Volvé a buscar la actualización.')
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        m = json.loads(z.read(info['prefix'] + MANIFEST).decode('utf-8'))
        for name, h in m['files'].items():
            b = z.read(info['prefix'] + safe(name))
            if hashlib.sha256(b).hexdigest() != h: raise ValueError('El ZIP cambió durante la preparación: ' + name)
            atomic(staging / 'files' / name, b)
        atomic(staging / 'manifest.json', canon(m))
    return staging

def result_path(data): return Path(data) / 'updates' / 'ultimo-resultado.json'
def write_result(data, **kw): atomic(result_path(data), json.dumps({**kw, 'time': time.time()}, ensure_ascii=False).encode())
def last_result(data):
    try: return json.loads(result_path(data).read_text(encoding='utf-8'))
    except (OSError, ValueError): return None

def spawn(args):
    """Lanza este archivo como proceso independiente (sin consola) que sobrevive al cierre del servidor."""
    exe = sys.executable
    if os.name == 'nt':
        w = Path(exe).with_name('pythonw.exe'); exe = str(w) if w.is_file() else exe
        flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0) | getattr(subprocess, 'DETACHED_PROCESS', 0) | getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0)
        return subprocess.Popen([exe, str(Path(__file__).resolve()), *args], cwd=str(Path(__file__).resolve().parent), creationflags=flags, close_fds=True)
    return subprocess.Popen([exe, str(Path(__file__).resolve()), *args], cwd=str(Path(__file__).resolve().parent), start_new_session=True, close_fds=True)

def _wait_lock(data, seconds=60):
    from lanzador114 import try_lock
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        lock = try_lock(Path(data) / 'servidor.lock')
        if lock: return lock
        time.sleep(.5)
    return None

def run_apply(plan, start=None, health_timeout=120):
    """Proceso auxiliar. start(version) arranca el servidor y devuelve True si respondió con esa versión."""
    root, data, staging, backup = Path(plan['root']), Path(plan['data']), Path(plan['staging']), Path(plan['backup'])
    version, previous = plan['version'], plan['previous']
    lock = _wait_lock(data)
    if lock is None:
        write_result(data, ok=False, version=version, previous=previous, message='El servidor anterior no se cerró a tiempo. No se cambió nada.'); return False
    try:
        if plan.get('approved'):  # rc7: opción C — verificar la firma local de «Aprobar e instalar» antes de tocar nada
            from aprobacion116 import verify
            verify(staging, data, version)
        m = json.loads((staging / 'manifest.json').read_text(encoding='utf-8'))
        changes = {}
        for name, h in m['files'].items():
            b = (staging / 'files' / safe(name)).read_bytes()
            if hashlib.sha256(b).hexdigest() != h: raise ValueError('Archivo preparado alterado: ' + name)
            dst = root / name
            if not (dst.is_file() and hashlib.sha256(dst.read_bytes()).hexdigest() == h): changes[name] = b
        apply_files(root, changes, backup)  # hace respaldo y, si algo falla a mitad de camino, vuelve atrás solo
    except Exception as e:
        lock.close(); write_result(data, ok=False, version=version, previous=previous, message='No se pudo aplicar: ' + str(e) + '. Se conservó la versión ' + previous + '.'); return False
    lock.close()
    start = _guarded(start or _start_and_check)
    if start(version, data, health_timeout):
        write_result(data, ok=True, version=version, previous=previous, backup=str(backup), changed=len(changes), message=f'Actualizado de {previous} a {version}. Tus datos no se tocaron.'); return True
    lock = _wait_lock(data, 30)
    try: rollback_files(root, backup)
    finally:
        if lock: lock.close()
    start(previous, data, health_timeout)
    write_result(data, ok=False, version=version, previous=previous, message=f'La versión {version} no pasó la prueba de salud. Se volvió automáticamente a {previous}.'); return False

def run_revert(plan, start=None, health_timeout=120):
    data, root, backup = Path(plan['data']), Path(plan['root']), Path(plan['backup'])
    lock = _wait_lock(data)
    if lock is None: write_result(data, ok=False, version=plan['previous'], previous=plan['current'], message='El servidor no se cerró a tiempo. No se cambió nada.'); return False
    try: rollback_files(root, backup)
    finally: lock.close()
    ok = _guarded(start or _start_and_check)(plan['previous'], data, health_timeout)
    write_result(data, ok=ok, version=plan['previous'], previous=plan['current'], reverted=True, message=('Volviste a la versión ' + plan['previous'] + '.') if ok else 'Se restauraron los archivos, pero la versión anterior no respondió. Abrí el icono de nuevo.'); return ok

def _guarded(start):
    """Una excepción en la prueba de salud cuenta como «no pasó»: nunca deja la instalación a medias."""
    def run(version, data, timeout):
        try: return bool(start(version, data, timeout))
        except Exception as e:
            try:
                with (Path(data) / 'updates' / 'actualizador.log').open('a', encoding='utf-8') as f: f.write(f'{datetime.now():%Y-%m-%d %H:%M:%S} arranque {version}: {e!r}\n')
            except OSError: pass
            return False
    return run

def _start_and_check(version, data, timeout):
    """Arranca el servidor con los archivos que hay en disco y comprueba /api/status. Si responde, abre la ventana."""
    from secure109 import Vault
    import lanzador114
    vault = Vault.windows(Path(data) / 'key.dpapi')
    (Path(data) / 'desktop113.json').unlink(missing_ok=True)
    child = lanzador114.start_server(Path(data))
    if lanzador114.wait_active(Path(data), vault, child, version, timeout):
        launcher = lanzador114.ROOT / 'JARVIS.pyw'
        exe = Path(sys.executable).with_name('pythonw.exe') if os.name == 'nt' else Path(sys.executable)
        subprocess.Popen([str(exe if exe.is_file() else sys.executable), str(launcher)], cwd=str(lanzador114.ROOT))
        return True
    try: child.terminate()
    except OSError: pass
    return False

if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] in ('--aplicar', '--volver'):
        plan = json.loads(Path(sys.argv[2]).read_text(encoding='utf-8'))
        (run_apply if sys.argv[1] == '--aplicar' else run_revert)(plan)
    else:
        raise SystemExit('Uso interno de JARVIS: el actualizador se maneja desde la interfaz (Configuración → Actualizar).')
