"""1.14 VIERNES: funciones del lanzador de escritorio, compartidas por JARVIS.pyw y por el actualizador.

Recordar este equipo: el lanzador (único que puede leer el código temporal, protegido con DPAPI) pide al servidor un pase
de un solo uso válido 60 s y abre la ventana con /entrar?pase=…; el servidor lo canjea por una cookie HttpOnly,
SameSite=Strict, que vive en el perfil propio de Chrome. No se guarda ninguna contraseña en Chrome ni en disco sin cifrar.
"""
import base64, json, os, shutil, subprocess, sys, time, urllib.request, webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_VERSION = '1.09'
REMEMBER_FILE = 'recordar-equipo.enc'; REMEMBER_AAD = b'jv-recordar-equipo-114'

def data_dir():
    d = Path(os.getenv('LOCALAPPDATA', str(Path.home()))) / 'JarvisViernes' / DATA_VERSION
    d.mkdir(parents=True, exist_ok=True); return d

def try_lock(path):
    """Candado exclusivo no bloqueante (Windows: msvcrt; otros: fcntl). Devuelve el archivo abierto o None."""
    f = Path(path).open('a+b'); f.seek(0, 2)
    if not f.tell(): f.write(b'0'); f.flush()
    f.seek(0)
    try:
        if os.name == 'nt':
            import msvcrt; msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl; fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return f
    except OSError:
        f.close(); return None

def remembered(data, vault):
    p = data / REMEMBER_FILE
    try: return json.loads(vault.open(p.read_text(), REMEMBER_AAD)).get('remember') is True
    except (OSError, ValueError, KeyError): return False
def set_remembered(data, vault, value):
    from secure109 import atomic
    p = data / REMEMBER_FILE
    if value: atomic(p, vault.seal(json.dumps({'remember': True, 'since': time.time()}).encode(), REMEMBER_AAD).encode())
    else: p.unlink(missing_ok=True)

def _auth(pw): return 'Basic ' + base64.b64encode(('jarvis:' + pw).encode()).decode()

def active(data, vault, version=None):
    """(url, código) si hay un servidor nuestro respondiendo (y de la versión pedida), si no None."""
    try:
        obj = json.loads((data / 'desktop113.json').read_text()); port = int(obj['port']); url = f'http://127.0.0.1:{port}/'
        pw = vault.open((data / 'desktop113-password.enc').read_text(), b'jv-desktop-password').decode()
        req = urllib.request.Request(url + 'api/status', headers={'Authorization': _auth(pw)})
        with urllib.request.urlopen(req, timeout=2) as r: status = json.load(r)
        if version and status['version'] != version: return None
        return url, pw
    except Exception:
        return None

def stop_other(data, vault, wait=40):
    """rc5: si quedó abierta otra versión (oculta, sin ventana), le pide que se apague y espera a que suelte el candado."""
    state = active(data, vault)
    if not state: return False
    url, pw = state
    try:
        req = urllib.request.Request(url + 'api/shutdown', data=b'{"confirm":"APAGAR"}', method='POST',
                                     headers={'Authorization': _auth(pw), 'Content-Type': 'application/json', 'Origin': url.rstrip('/')})
        urllib.request.urlopen(req, timeout=5).close()
    except Exception:
        pass
    deadline = time.monotonic() + wait
    while time.monotonic() < deadline:
        lock = try_lock(data / 'servidor.lock')
        if lock: lock.close(); return True
        time.sleep(.5)
    return False

def real_log_path(data):
    """rc5: con el Python de Microsoft Store, AppData\\Local se redirige a Packages\\PythonSoftwareFoundation…\\LocalCache\\Local."""
    log = data / 'desktop113.log'
    if 'WindowsApps' in sys.executable or 'PythonSoftwareFoundation' in sys.executable:
        base = Path(os.getenv('LOCALAPPDATA', str(Path.home()))) / 'Packages'
        for p in sorted(base.glob('PythonSoftwareFoundation.Python*')) if base.is_dir() else []:
            cand = p / 'LocalCache' / 'Local' / 'JarvisViernes' / DATA_VERSION / 'desktop113.log'
            if cand.exists(): return cand
        return Path(str(base / 'PythonSoftwareFoundation.Python…' / 'LocalCache' / 'Local' / 'JarvisViernes' / DATA_VERSION / 'desktop113.log'))
    return log

def start_server(data, python=None):
    with (data / 'desktop113.log').open('a', encoding='utf-8') as log:
        return subprocess.Popen([python or sys.executable, str(ROOT / 'iniciar.py'), '--desktop', '--no-browser'], cwd=str(ROOT), stdout=log, stderr=log,
                                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))

def wait_active(data, vault, child, version=None, timeout=90):
    """1.13.1: en la Lenovo en frío el arranque puede tardar; se espera hasta 90 s."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        state = active(data, vault, version)
        if state or child.poll() is not None: return state
        time.sleep(.5)
    return None

def ticket(url, pw):
    req = urllib.request.Request(url + 'api/launch-ticket', data=b'{}', method='POST',
                                 headers={'Authorization': _auth(pw), 'Content-Type': 'application/json', 'Origin': url.rstrip('/')})
    with urllib.request.urlopen(req, timeout=5) as r: return json.load(r)['ticket']

def chrome_path():
    for p in [Path(os.getenv('PROGRAMFILES', 'C:/Program Files')) / 'Google/Chrome/Application/chrome.exe',
              Path(os.getenv('PROGRAMFILES(X86)', 'C:/Program Files (x86)')) / 'Google/Chrome/Application/chrome.exe',
              Path(os.getenv('LOCALAPPDATA', '')) / 'Google/Chrome/Application/chrome.exe']:
        if p.is_file(): return str(p)
    return shutil.which('chrome')

def open_window(data, url):
    chrome = chrome_path()
    if chrome: subprocess.Popen([chrome, '--app=' + url, '--user-data-dir=' + str(data / 'chrome-app')]); return True
    webbrowser.open(url); return False

def launch():
    """Flujo completo del icono JARVIS-VIERNES (ventana propia, sin consola)."""
    import tkinter as tk
    from tkinter import messagebox
    root = tk.Tk(); root.withdraw()
    try:
        try:
            import cryptography, jwt  # noqa: F401
        except ImportError:
            raise RuntimeError('Faltan bibliotecas. Ejecutá EJECUTAR-JARVIS-VIERNES.bat una vez (instala las dependencias) y volvé a abrir el icono.')
        from secure109 import Vault
        from server import VERSION
        data = data_dir(); vault = Vault.windows(data / 'key.dpapi')
        state = active(data, vault, VERSION)
        if not state:
            stop_other(data, vault)  # rc5: cierra sola la versión anterior que haya quedado abierta
            (data / 'desktop113.json').unlink(missing_ok=True)
            child = start_server(data)
            state = wait_active(data, vault, child, VERSION)
            if not state:
                raise RuntimeError('No se inició el servidor ' + VERSION + '. Probá reiniciar la computadora y abrir el icono de nuevo.\n\nRegistro: ' + str(real_log_path(data)))
        url, pw = state
        remember = remembered(data, vault)
        if not remember:
            remember = messagebox.askyesno('JARVIS–VIERNES ' + VERSION, '¿Recordar este equipo?\n\nSí: de ahora en más Jarvis entra directo, sin pedirte el código temporal. Solo funciona con tu usuario de Windows en esta computadora.\n\nNo: se usa el código temporal como hasta ahora.\n\nPodés revocarlo cuando quieras en Configuración → Olvidar este equipo.')
            if remember: set_remembered(data, vault, True)
        if remember:
            if not open_window(data, url + 'entrar?pase=' + ticket(url, pw)):
                messagebox.showwarning('Jarvis', 'Chrome no encontrado: se abrió el navegador predeterminado y el dictado puede no funcionar.')
            return
        root.clipboard_clear(); root.clipboard_append(pw); root.update()
        if not open_window(data, url): messagebox.showwarning('Jarvis', 'Chrome no encontrado: se abrió el navegador predeterminado y el dictado puede no funcionar.')
        messagebox.showinfo('JARVIS–VIERNES ' + VERSION, 'Ventana de aplicación iniciada. Si pide acceso, usuario: jarvis. Código temporal: ' + pw + '\nTambién está copiado mientras este aviso permanece abierto. No lo compartas.')
        root.clipboard_clear(); root.update()
    except Exception as e:
        messagebox.showerror('JARVIS–VIERNES', str(e))
    finally:
        root.destroy()
