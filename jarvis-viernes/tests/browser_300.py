"""Chromium DOM and real local HTTP handlers; all inference simulated."""
import asyncio,sys,tempfile,threading,os,json
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from playwright.async_api import async_playwright
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from server import Bridge,LocalStore,ThreadingHTTPServer,make_handler,ROOT
from router300 import Router
class Fake:
    demo=False;single_agent=True
    def __init__(self):self.entered=threading.Event();self.finish=threading.Event();self.calls=0
    def ready(self):return True
    def ask(self,*args):self.calls+=1;self.entered.set();self.finish.wait(10);return 'Respuesta controlada',{}
async def main():
    with tempfile.TemporaryDirectory() as tmp:
        prov=Fake();bridge=Bridge(LocalStore(Path(tmp)/'db'),prov);bridge.router300=Router(bridge,env={});server=ThreadingHTTPServer(('127.0.0.1',0),make_handler(bridge));threading.Thread(target=server.serve_forever,daemon=True).start();backend=f'http://127.0.0.1:{server.server_port}';errors=[]
        def forward(path,opts):
            data=opts.get('body');req=Request(backend+path,data=data.encode() if data else None,method=opts.get('method','GET'),headers=opts.get('headers',{}))
            try:r=urlopen(req,timeout=20)
            except HTTPError as e:r=e
            with r:return {'status':r.status,'text':r.read().decode()}
        async def fetch_bridge(source,path,opts):return await asyncio.to_thread(forward,path,opts)
        try:
            async with async_playwright() as p:
                opts={'args':['--no-sandbox']}
                if os.path.exists('/usr/bin/chromium'):opts['executable_path']='/usr/bin/chromium'
                browser=await p.chromium.launch(**opts)
                html=(ROOT/'index.html').read_text().replace('<link rel="stylesheet" href="/style.css">','<style>'+(ROOT/'style.css').read_text()+'</style>')
                for script in ['app.js','learn114.js','jobs202.js','agente210.js','nube213.js']:html=html.replace(f'<script defer src="/{script}"></script>','')
                pages=[]
                for size in [{'width':1024,'height':540},{'width':390,'height':844}]:
                    page=await browser.new_page(viewport=size);pages.append(page);page.on('pageerror',lambda e:errors.append(str(e)));await page.expose_binding('testFetch',fetch_bridge);await page.set_content(html)
                    await page.evaluate('''() => {window.fetch=async(path,opts={})=>{let r=await window.testFetch(path,opts);return {ok:r.status<400,status:r.status,json:async()=>JSON.parse(r.text)}}}''')
                    for script in ['app.js','learn114.js','jobs202.js','agente210.js','nube213.js']:await page.add_script_tag(content=(ROOT/script).read_text())
                    await page.get_by_text('Sincronizado',exact=True).wait_for();assert await page.locator('#route300').input_value()=='auto';assert await page.evaluate('document.documentElement.scrollWidth <= innerWidth');assert await page.locator('#question').evaluate('(x)=>x.getBoundingClientRect().bottom < innerHeight')
                pc,phone=pages
                await pc.locator('#route300').select_option('chatgpt');await pc.locator('#question').fill('Consulta de prueba');await pc.locator('#send').click();await pc.locator('[data-route=chatgpt][data-state=processing]').wait_for();await phone.locator('[data-route=chatgpt][data-state=processing]').wait_for();assert prov.entered.is_set();prov.finish.set();await pc.get_by_text('Orden completada.',exact=True).wait_for();await pc.locator('[data-route=chatgpt][data-state=available]').wait_for();await pc.locator('#route300-good').click();await pc.get_by_text('Valoración guardada.',exact=True).wait_for();assert bridge.store.recent(1)[0]['route300_rating']==1
                await pc.locator('#route300').select_option('viernes');await pc.locator('#question').fill('No autorizado');await pc.locator('#send').click();await pc.get_by_text('Orden completada.',exact=True).wait_for();assert bridge.store.recent(1)[0]['route300_kind']=='abstention';assert prov.calls==1;assert not errors,errors
                # Simulated server state: only the actually selected cloud animates; own maps to blue.
                for route,wanted in [('chatgpt',['processing','idle']),('viernes',['idle','processing']),('own',['processing','idle'])]:
                    got=await pc.evaluate('''route=>{let id='test';showState({turns:[{id,status:'running',route300:'auto',route300_used:route,events:[]}],running:id,presence:[]});return ['jarvis','viernes'].map(k=>['processing','idle'].find(s=>document.getElementById(k+'-core').classList.contains(s)))}''',route)
                    assert got==wanted,(route,got)
                got=await pc.evaluate('''()=>{showState({turns:[],running:null,presence:[{state:'speaking',agent:J},{state:'speaking',agent:V}]});return ['jarvis','viernes'].map(k=>document.getElementById(k+'-core').classList.contains('speaking'))}''')
                assert got==[True,True],got
                await pc.evaluate('''()=>{const id='collab';showState({turns:[{id,status:'running',target:'ambos',events:[{kind:'request',to:J,text:'Preparar propuesta'}]}],running:id,presence:[]})}''')
                assert await pc.evaluate("document.querySelector('.stage').dataset.collaboration")=='true'
                assert await pc.evaluate('jvNube.j.activa() && jvNube.v.activa()')
                await pc.evaluate('''()=>showState({turns:[],running:null,presence:[]})''')
                assert await pc.evaluate("document.querySelector('.stage').dataset.collaboration")=='false'
                await browser.close();print('Chromium 1024x540 / 390x844: selector, indicador de procesamiento en dos clientes, valoración, rechazo de proveedor no autorizado, sin desbordamiento horizontal ni errores JS. Proveedores de prueba; no red externa ni voz física.')
        finally:prov.finish.set();server.shutdown();server.server_close()
if __name__=='__main__':asyncio.run(main())
