"""Chromium DOM + HTTP server through a test bridge (direct loopback navigation blocked by sandbox)."""
import asyncio,sys,tempfile,threading,os,json,base64
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from playwright.async_api import async_playwright
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from server import *
async def main():
 with tempfile.TemporaryDirectory() as tmp:
    server=ThreadingHTTPServer(('127.0.0.1',0),make_handler(Bridge(LocalStore(Path(tmp)/'db'),Providers(True))))
    threading.Thread(target=server.serve_forever,daemon=True).start();backend=f'http://127.0.0.1:{server.server_port}';errors=[]
    def forward(path,opts):
        data=opts.get('body');req=Request(backend+path,data=data.encode() if data else None,method=opts.get('method','GET'),headers=opts.get('headers',{}))
        try: response=urlopen(req,timeout=15)
        except HTTPError as e: response=e
        with response:return {'status':response.status,'text':response.read().decode()}
    async def fetch_bridge(source,path,opts):return await asyncio.to_thread(forward,path,opts)
    try:
      async with async_playwright() as p:
        opts={'args':['--no-sandbox']};
        if os.path.exists('/usr/bin/chromium'):opts['executable_path']='/usr/bin/chromium'
        b=await p.chromium.launch(**opts);pc=await b.new_page(viewport={'width':1280,'height':900});phone=await b.new_page(viewport={'width':390,'height':844})
        html=(ROOT/'index.html').read_text().replace('<link rel="stylesheet" href="/style.css">','<style>'+(ROOT/'style.css').read_text()+'</style>').replace('<script defer src="/app.js"></script>','').replace('/core.png','data:image/png;base64,'+base64.b64encode((ROOT/'core.png').read_bytes()).decode())
        for page in [pc,phone]:
            page.on('pageerror',lambda e:errors.append(str(e)));await page.expose_binding('testFetch',fetch_bridge);await page.set_content(html);await page.evaluate("() => {window.fetch=async(path,opts={})=>{let r=await window.testFetch(path,opts);return {ok:r.status<400,status:r.status,json:async()=>JSON.parse(r.text)}}}");await page.add_script_tag(content=(ROOT/'app.js').read_text());await page.get_by_text('Sincronizado',exact=True).wait_for();assert await page.locator('#quicktest').is_enabled();assert await page.locator('#jarvis-core img').evaluate('(x)=>x.complete && x.naturalWidth>0');assert await page.evaluate('document.documentElement.scrollWidth <= innerWidth');assert await page.locator('#mic').evaluate('(x)=>x.getBoundingClientRect().bottom < innerHeight');assert await page.locator('#viernes-core').evaluate('(x)=>x.getBoundingClientRect().bottom < innerHeight')
        await pc.locator('#question').fill('Escribiendo');assert await pc.locator('#jarvis-core').evaluate('(n)=>n.classList.contains("typing")');await asyncio.sleep(1.7);await pc.locator('#question').fill('');await asyncio.sleep(1.7);await pc.screenshot(path='VISTA-1.11-PC.png');await phone.screenshot(path='VISTA-1.11-MOVIL.png')
        for page,device in [(pc,'pc'),(phone,'phone')]:
            await page.evaluate('''() => {window.spoken=[];Object.defineProperty(window,'speechSynthesis',{configurable:true,value:{getVoices:()=>[],cancel:()=>{},speak:u=>{window.spoken.push(u.text);if(u.onstart)u.onstart();setTimeout(()=>{if(u.onend)u.onend()},40)}}});window.SpeechSynthesisUtterance=function(text){this.text=text}}''')
            await page.locator('#settings summary').click();await page.locator('#device').select_option(device);await page.locator('#speak').click()
        for dest,expected in [('pc',(1,0)),('phone',(0,1)),('both',(1,1))]:
            for page in [pc,phone]:await page.evaluate('window.spoken=[]')
            await pc.locator('#target').select_option('viernes');await pc.locator('#collaborate').uncheck();await pc.locator('#output').select_option(dest);await pc.locator('#question').fill('Audio prueba '+dest);await pc.locator('#send').click();await pc.get_by_text('Orden completada.').wait_for();await asyncio.sleep(2.2)
            assert (await pc.evaluate('spoken.length'),await phone.evaluate('spoken.length'))==expected, dest
        await pc.locator('#speak').click();await phone.locator('#speak').click()
        await phone.locator('#output').select_option('both');await phone.locator('#quicktest').click();await pc.get_by_text('INTERCAMBIO EN CURSO',exact=True).wait_for();await phone.get_by_text('Orden completada.').wait_for();await pc.get_by_text('VIERNES → J.A.R.V.I.S.',exact=True).wait_for();assert 'SIMULACIÓN' in await pc.locator('#history').inner_text();await pc.get_by_text('REPOSO',exact=True).first.wait_for();assert not errors,errors
        await b.close();print('Chromium DOM: destinos PC/teléfono/ambos con síntesis simulada, PC y móvil, imágenes, controles visibles, envío y sincronización, colaboración, reposo; sin errores JS. HTTP real vía puente de prueba. Navegación, CSP, micrófono y voz no verificados.')
    finally:server.shutdown();server.server_close()
asyncio.run(main())
