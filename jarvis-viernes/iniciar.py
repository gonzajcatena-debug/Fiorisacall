"""Windows personal local launcher; API keys never used."""
import os,sys,webbrowser,secrets,threading,json
from pathlib import Path
from http.server import ThreadingHTTPServer
from server import Bridge,LocalStore,Providers,make_handler,VERSION,DATA_VERSION
try:
    from secure109 import Vault,Identity,atomic
    from plan109 import Plan
except ImportError:
    # 1.10 VIERNES: mensaje claro en vez de un error técnico si no se ejecutó PREPARAR_WINDOWS.bat.
    raise SystemExit('Faltan bibliotecas. Ejecutá primero PREPARAR_WINDOWS.bat (una sola vez, con internet) y volvé a intentar.')

def main():
    if '--real' in sys.argv:raise SystemExit('Modo API paga deshabilitado desde 1.09.')
    data=Path(os.getenv('LOCALAPPDATA',str(Path.home())))/'JarvisViernes'/DATA_VERSION;data.mkdir(parents=True,exist_ok=True)
    from lanzador114 import try_lock
    lock=try_lock(data/'servidor.lock')
    if lock is None:raise SystemExit('Cerrá la instancia anterior.')
    # 3.1.2 VIERNES: el candado deja dicho qué proceso lo tiene, para que el icono pueda conectarse o recuperarlo (nunca reiniciar la PC).
    from lanzador114 import write_instance,clear_instance
    write_instance(data,{'pid':os.getpid(),'version':VERSION,'desktop':'--desktop' in sys.argv})
    vault=Vault.windows(data/'key.dpapi');plan=Plan(data,vault)
    for name in ('jarvis','viernes'):Identity.load(data/(name+'.enc'),vault,name)
    if '--logout' in sys.argv:
        if input('Escribí CERRAR para revocar la autorización: ')!='CERRAR':return
        confirmed=plan.logout();print('Sesión local cerrada. '+('Revocación confirmada.' if confirmed else 'Revocación remota no confirmada; revisá Ajustes de ChatGPT.'));return
    if '--guided' in sys.argv and not plan.ready():
        if input('ChatGPT no autorizado. Escribí CONECTAR para iniciar sesión oficial: ').strip().upper()=='CONECTAR':
            try:plan.login();print('Autorización verificada.')
            except Exception:print('No se completó la autorización. Volvé a ejecutar el lanzador.');return
        else:
            # 1.11.1 VIERNES: antes se cerraba sin explicar nada.
            print('No se conectó ChatGPT. Para probar sin conexión usá PRUEBA_LOCAL.bat (simulación, sin costo).');return
    if '--login' in sys.argv:
        try:plan.login();print('Autorización verificada. Abrí INICIAR_WINDOWS.bat para consultar. No se hizo inferencia.')
        except Exception:print('No se completó la autorización. No se enviaron consultas ni se habilitó facturación.')
        return
    store=LocalStore(data/'historial.sqlite3',vault)
    demo='--demo' in sys.argv
    provider=Providers(True) if demo else plan
    bridge=Bridge(store,provider)
    bridge.data_dir=data  # 1.14: recordar/olvidar este equipo y actualizador
    # 2.1.0: Agente de J.A.R.V.I.S. – V.I.E.R.N.E.S. (cartero sin IA; revisa cada 10 min mientras la app está abierta)
    try:
        import actualizador114 as up
        from agente210 import Agent
        key=data/'update-public.key'
        # 3.0.4: V.I.E.R.N.E.S. le pregunta a la IA propia por el buzón; contesta SOLO la memoria/herramientas locales.
        def responder(q):
            # Si hay una consulta en curso, el agente lo intenta en la próxima vuelta (no responde a medias).
            if not bridge.lock.acquire(timeout=20):raise TimeoutError()
            try:return bridge.readonly_answer(q)
            finally:bridge.lock.release()
        bridge.agent=Agent(data,vault,VERSION,jobs=bridge.jobs,find_update=lambda:up.find(data,VERSION,key.read_bytes() if key.is_file() else None),responder=responder)
        bridge.agent.start()
    except Exception as e:print('Agente no iniciado:',e.__class__.__name__,flush=True)
    # Local-only. Remote access requires a separately authenticated private HTTPS proxy.
    password=secrets.token_urlsafe(24)
    desktop='--desktop' in sys.argv
    if desktop:atomic(data/'desktop113-password.enc',vault.seal(password.encode(),b'jv-desktop-password').encode())
    else:print('Usuario: jarvis | Código privado temporal:',password,flush=True)
    if os.getenv('JV_ALLOWED_HOSTS'):print('Hosts adicionales: sólo mediante proxy HTTPS privado y autenticado.')
    try:server=ThreadingHTTPServer(('127.0.0.1',8080),make_handler(bridge,password))
    except OSError:server=ThreadingHTTPServer(('127.0.0.1',0),make_handler(bridge,password))
    bridge.shutdown_callback=server.shutdown
    if desktop:atomic(data/'desktop113.json',json.dumps({'port':server.server_port,'version':VERSION}).encode())
    write_instance(data,{'pid':os.getpid(),'version':VERSION,'desktop':desktop,'port':server.server_port})
    url=f'http://127.0.0.1:{server.server_port}/';print(VERSION,'SIMULACIÓN explícita' if demo else 'CHATGPT PLAN (sin API paga)',url,flush=True)
    if not demo and not plan.ready():print('Para conectar: cerrar servidor y ejecutar CONECTAR_CHATGPT.bat.')
    if '--no-browser' not in sys.argv:threading.Timer(.3,lambda:webbrowser.open(url)).start()
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:
        server.server_close();clear_instance(data,os.getpid());lock.close()
        if desktop:
            (data/'desktop113.json').unlink(missing_ok=True)
            (data/'desktop113-password.enc').unlink(missing_ok=True)
if __name__=='__main__':main()
