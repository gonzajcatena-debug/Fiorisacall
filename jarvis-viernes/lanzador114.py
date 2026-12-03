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

def active(data, vault, version=None, timeout=6):
    """(url, código) si hay un servidor nuestro respondiendo (y de la versión pedida), si no None.
    3.1.2: espera hasta 6 s (antes 2 s). En la Lenovo, con una importación o un examen grande, el servidor tarda en contestar
    y el icono creía que no había ninguno, borraba sus datos de conexión y chocaba con el candado («Cerrá la instancia anterior»)."""
    try:
        obj = json.loads((data / 'desktop113.json').read_text()); port = int(obj['port']); url = f'http://127.0.0.1:{port}/'
        pw = vault.open((data / 'desktop113-password.enc').read_text(), b'jv-desktop-password').decode()
        req = urllib.request.Request(url + 'api/status', headers={'Authorization': _auth(pw)})
        with urllib.request.urlopen(req, timeout=timeout) as r: status = json.load(r)
        if version and status['version'] != version: return None
        return url, pw
    except Exception:
        return None

# ---------- 3.1.2 VIERNES: instancia que quedó abierta (nunca más reiniciar la PC) ----------
INSTANCE_FILE = 'instancia312.json'

def write_instance(data, info):
    from secure109 import atomic
    atomic(Path(data) / INSTANCE_FILE, json.dumps({**info, 'time': time.time()}).encode())

def clear_instance(data, pid):
    p = Path(data) / INSTANCE_FILE
    try:
        if json.loads(p.read_text()).get('pid') == pid: p.unlink()
    except (OSError, ValueError): pass

def instance_info(data):
    try:
        x = json.loads((Path(data) / INSTANCE_FILE).read_text())
        return x if isinstance(x, dict) and isinstance(x.get('pid'), int) and x['pid'] > 0 else None
    except (OSError, ValueError): return None

def lock_busy(data):
    lock = try_lock(Path(data) / 'servidor.lock')
    if lock: lock.close(); return False
    return True

def wait_lock_free(data, seconds):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if not lock_busy(data): return True
        time.sleep(.5)
    return not lock_busy(data)

def server_pids():
    """PIDs de servidores de Jarvis (iniciar.py) que estén corriendo, por si el archivo de instancia no está."""
    pids = []
    try:
        if os.name == 'nt':
            cmd = ['powershell', '-NoProfile', '-Command',
                   "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*iniciar.py*' } | ForEach-Object { $_.ProcessId }"]
            out = subprocess.run(cmd, capture_output=True, text=True, timeout=20, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)).stdout
            pids = [int(x) for x in out.split() if x.strip().isdigit()]
        else:
            for d in Path('/proc').iterdir():
                if d.name.isdigit():
                    try:
                        if b'iniciar.py' in (d / 'cmdline').read_bytes(): pids.append(int(d.name))
                    except OSError: pass
    except Exception: pass
    return [p for p in pids if p != os.getpid()]

def kill_pids(pids):
    for pid in pids:
        try:
            if os.name == 'nt':
                subprocess.run(['taskkill', '/PID', str(pid), '/T', '/F'], capture_output=True, timeout=20, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            else:
                import signal; os.kill(pid, signal.SIGKILL)
        except Exception: pass

def recover(data, vault, ask, wait=20):
    """El candado está tomado pero el icono no ve el servidor. Espera a que conteste; si no, ofrece cerrarlo y libera el candado.
    Devuelve ('active', state) si apareció, ('free', None) si quedó libre, o ('blocked', motivo) si Gonza no quiso o no se pudo."""
    deadline = time.monotonic() + wait
    while time.monotonic() < deadline:
        state = active(data, vault)
        if state: return 'active', state
        if not lock_busy(data): return 'free', None
        time.sleep(1)
    info = instance_info(data); running = server_pids()
    # Solo se cierra un proceso que de verdad es un servidor de Jarvis (iniciar.py): un PID viejo podría ser otro programa.
    pids = [info['pid']] if info and info['pid'] in running else running
    if not pids: return ('free', None) if wait_lock_free(data, 5) else ('blocked', 'No encontré el proceso de Jarvis que quedó abierto. Abrí el Administrador de tareas (Ctrl + Shift + Esc), finalizá «Python» y abrí el icono de nuevo.')
    if not ask(info, pids): return 'blocked', 'No se cerró la instancia anterior.'
    kill_pids(pids)
    if wait_lock_free(data, 20): return 'free', None
    return 'blocked', 'No se pudo cerrar la instancia anterior. Abrí el Administrador de tareas (Ctrl + Shift + Esc), finalizá «Python» y abrí el icono de nuevo.'

def spawn_launcher(args):
    """Abre el icono (JARVIS.pyw) como proceso independiente: lo usa «Reiniciar Jarvis»."""
    exe = sys.executable; launcher = ROOT / 'JARVIS.pyw'
    if os.name == 'nt':
        w = Path(exe).with_name('pythonw.exe'); exe = str(w) if w.is_file() else exe
        flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0) | getattr(subprocess, 'DETACHED_PROCESS', 0) | getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0)
        return subprocess.Popen([exe, str(launcher), *args], cwd=str(ROOT), creationflags=flags, close_fds=True)
    return subprocess.Popen([exe, str(launcher), *args], cwd=str(ROOT), start_new_session=True, close_fds=True)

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

def ask_close(messagebox):
    def ask(info, pids):
        quien = f' (proceso {pids[0]})' if pids else ''
        return messagebox.askyesno('JARVIS–VIERNES', 'Jarvis ya está abierto pero no responde' + quien + '.\n\n'
                                   '¿Cerrarlo y volver a abrirlo?\n\nNo se pierde la memoria, el historial ni la sesión de ChatGPT. '
                                   'Si estaba importando ejercicios, lo ya importado queda guardado y después tocás «Retomar importación».')
    return ask

def open_or_start(data, vault, version, ask):
    """3.1.2: el icono SIEMPRE abre Jarvis. Si ya corre, usa ese; si quedó colgado, ofrece cerrarlo; nunca pide reiniciar la PC."""
    state = active(data, vault, version)
    if state: return state
    stop_other(data, vault)  # rc5: cierra sola la versión anterior que haya quedado abierta
    if lock_busy(data):
        kind, value = recover(data, vault, ask)
        if kind == 'active':
            if active(data, vault, version): return value
            stop_other(data, vault)
            if lock_busy(data) and recover(data, vault, ask, wait=5)[0] != 'free':
                raise RuntimeError('Hay otra versión de Jarvis abierta que no se cerró. Abrí el Administrador de tareas (Ctrl + Shift + Esc), finalizá «Python» y abrí el icono de nuevo.')
        elif kind == 'blocked':
            raise RuntimeError(value)
    (data / 'desktop113.json').unlink(missing_ok=True)
    child = start_server(data)
    state = wait_active(data, vault, child, version)
    if not state:
        raise RuntimeError('Jarvis ' + version + ' no terminó de arrancar.\n\nQué hacer: esperá un minuto y abrí el icono de nuevo. '
                           'Si vuelve a pasar, mandale a V.I.E.R.N.E.S. una foto de este aviso y el registro:\n' + str(real_log_path(data)))
    return state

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
        if '--esperar' in sys.argv: wait_lock_free(data, 45)  # 3.1.2: «Reiniciar Jarvis» espera a que se apague el anterior
        state = open_or_start(data, vault, VERSION, ask_close(messagebox))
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
