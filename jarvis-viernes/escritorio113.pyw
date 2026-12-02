"""Windows application launcher: existing Chrome speech support, local authenticated server."""
import os,sys,subprocess,shutil,json,time,threading,webbrowser
from pathlib import Path
import tkinter as tk
from tkinter import messagebox
ROOT=Path(__file__).resolve().parent
DATA=Path(os.environ['LOCALAPPDATA'])/'JarvisViernes'/'1.09'
DATA.mkdir(parents=True,exist_ok=True)
root=tk.Tk();root.withdraw()
def launch():
    try:
        import cryptography,jwt
        from secure109 import Vault
        from server import VERSION
        # Endpoint metadata contains no credentials. Authentication code stays encrypted.
        endpoint=DATA/'desktop113.json';vault=Vault.windows(DATA/'key.dpapi')
        def open_app(url):
            chrome=next((str(p) for p in [Path(os.getenv('PROGRAMFILES','C:/Program Files'))/'Google/Chrome/Application/chrome.exe',Path(os.getenv('PROGRAMFILES(X86)','C:/Program Files (x86)'))/'Google/Chrome/Application/chrome.exe',Path(os.getenv('LOCALAPPDATA',''))/'Google/Chrome/Application/chrome.exe'] if p.is_file()),None) or shutil.which('chrome')
            if chrome:subprocess.Popen([chrome,'--app='+url,'--user-data-dir='+str(DATA/'chrome-app')])
            else:messagebox.showwarning('Jarvis','Chrome no encontrado. Se abrirá el navegador predeterminado; el dictado puede no funcionar.');webbrowser.open(url)
        # Verify active instance using authenticated status, not just a stale file.
        import urllib.request,base64
        def active():
            try:
                obj=json.loads(endpoint.read_text());port=int(obj['port']);url=f'http://127.0.0.1:{port}/';pw=vault.open((DATA/'desktop113-password.enc').read_text(),b'jv-desktop-password').decode()
                req=urllib.request.Request(url+'api/status',headers={'Authorization':'Basic '+base64.b64encode(('jarvis:'+pw).encode()).decode()})
                with urllib.request.urlopen(req,timeout=2) as r:status=json.load(r)
                if status['version']!=VERSION:return None
                return url,pw
            except Exception:return None
        state=active()
        if not state:
            endpoint.unlink(missing_ok=True)
            with (DATA/'desktop113.log').open('a',encoding='utf-8') as log:
                child=subprocess.Popen([sys.executable,str(ROOT/'iniciar.py'),'--desktop','--no-browser'],cwd=str(ROOT),stdout=log,stderr=log,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            # 1.13.1 VIERNES: en la Lenovo (AMD E-300, arranque en frío) Python + cifrado puede tardar más de 10 s.
            deadline=time.monotonic()+90
            while time.monotonic()<deadline:
                state=active()
                if state or child.poll() is not None:break
                time.sleep(.5)
            if not state:raise RuntimeError('No se inició el servidor 1.13. Cerrá las versiones anteriores y revisá desktop113.log. No se cerrarán procesos automáticamente.')
        url,pw=state;root.clipboard_clear();root.clipboard_append(pw);root.update();open_app(url)
        messagebox.showinfo('JARVIS–VIERNES '+VERSION,'Ventana de aplicación iniciada. Si pide acceso, usuario: jarvis. Código temporal: '+pw+'\nTambién está copiado mientras este aviso permanece abierto. No lo compartas.')
        root.clipboard_clear();root.update()
    except Exception as e:messagebox.showerror('JARVIS–VIERNES',str(e))
    finally:root.destroy()
launch()
