"""3.0.2 dictado largo: Chromium DOM and real local HTTP handlers; all inference simulated."""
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
                page=await browser.new_page(viewport={'width':1024,'height':540});page.on('pageerror',lambda e:errors.append(str(e)));await page.expose_binding('testFetch',fetch_bridge)
                FAKE=("""() => {
                  Object.defineProperty(window,'isSecureContext',{get:()=>true}); window.__recs=[];
                  class FakeRec{constructor(){window.__recs.push(this);this.starts=0;}start(){this.starts++;setTimeout(()=>this.onstart&&this.onstart(),10)}stop(){setTimeout(()=>this.onend&&this.onend(),10)}abort(){this.stop()}}
                  window.SpeechRecognition=FakeRec;
                }""")
                await page.set_content(html); await page.evaluate(FAKE)
                await page.evaluate('''() => {window.fetch=async(path,opts={})=>{let r=await window.testFetch(path,opts);return {ok:r.status<400,status:r.status,json:async()=>JSON.parse(r.text)}}}''')
                for script in ['app.js','learn114.js','jobs202.js','agente210.js','nube213.js']:await page.add_script_tag(content=(ROOT/script).read_text())
                await page.get_by_text('Sincronizado',exact=True).wait_for()
                await page.evaluate("document.getElementById('auto-send').checked=false")
                await page.locator('#mic').click(); await page.wait_for_timeout(200)
                res=lambda t,final:page.evaluate(f"(()=>{{const r=window.__recs.at(-1);const item=[{{transcript:{t!r}}}];item.isFinal={str(final).lower()};r.onresult({{results:[item]}})}})()")
                await res('hola jarvis esto es una prueba',True)
                # El navegador corta solo a los 2 s (como en la Lenovo): debe reanudar, no terminar.
                await page.wait_for_timeout(2000); await page.evaluate("window.__recs.at(-1).onend()"); await page.wait_for_timeout(300)
                r1=await page.evaluate("[window.__recs.at(-1).starts, document.getElementById('mic').textContent]")
                await res('de dictado largo',True); await page.wait_for_timeout(1500)
                mid=await page.evaluate("document.getElementById('mic').textContent")
                # 3.0.3: 10 s de silencio: termina solo (antes no termina, aunque el navegador avise «no-speech»).
                await page.wait_for_timeout(5000); await page.evaluate("window.__recs.at(-1).onerror&&window.__recs.at(-1).onerror({error:'no-speech'})")
                await page.wait_for_timeout(3500); assert 'Terminar' in await page.evaluate("document.getElementById('mic').textContent")  # a los 8,5 s sigue escuchando
                await page.wait_for_timeout(2000)
                fin=await page.evaluate("[document.getElementById('mic').textContent, document.getElementById('question').value]")
                print('reanudo',r1,'mientras habla',mid,'final',fin,'errores',errors)
                assert r1[0]==2 and 'Terminar' in r1[1] and 'Terminar' in mid and 'Hablar' in fin[0] and 'prueba de dictado largo' in fin[1] and not errors
                # Botón Terminar corta en el acto.
                await page.locator('#mic').click(); await page.wait_for_timeout(200); await page.locator('#mic').click(); await page.wait_for_timeout(200)
                assert 'Hablar' in await page.evaluate("document.getElementById('mic').textContent")
                print('dictado 3.0.3 OK')
                await browser.close()
        finally:
            server.shutdown()
asyncio.run(main())
