"""Optional two-browser test; requires Playwright and Chromium."""
import sys,tempfile,threading,os
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from server import *
with tempfile.TemporaryDirectory() as tmp:
    server=ThreadingHTTPServer(('127.0.0.1',0),make_handler(Bridge(LocalStore(Path(tmp)/'db'),Providers(True))))
    threading.Thread(target=server.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{server.server_port}'
    try:
        with sync_playwright() as p:
            opts={'args':['--no-sandbox']};
            if os.path.exists('/usr/bin/chromium'):opts['executable_path']='/usr/bin/chromium'
            browser=p.chromium.launch(**opts);pc=browser.new_page(viewport={'width':1280,'height':900});phone=browser.new_page(viewport={'width':390,'height':844});errs=[]
            for page in (pc,phone):
                page.on('pageerror',lambda e:errs.append(str(e)));page.goto(url);page.get_by_text('Sincronizado',exact=True).wait_for()
            assert phone.evaluate('document.documentElement.scrollWidth <= innerWidth')
            phone.locator('#question').fill('Comparen opciones');phone.locator('#send').click();pc.get_by_text('Comparen opciones',exact=True).first.wait_for();phone.get_by_text('Orden completada.').wait_for();pc.get_by_text('VIERNES → J.A.R.V.I.S.',exact=True).wait_for();assert 'SIMULACIÓN' in pc.locator('#history').inner_text()
            pc.screenshot(path='JARVIS-VIERNES-1.02-vista.png',full_page=True);assert not errs,errs;browser.close();print('Dos navegadores sincronizados, pantalla móvil y JS OK')
    finally:server.shutdown();server.server_close()
