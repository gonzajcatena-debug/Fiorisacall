"""Check early speech and partial text in Chromium with a controlled provider, no external calls."""
import asyncio,sys,tempfile,threading,os,json,base64
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from playwright.async_api import async_playwright
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from server import *
class Provider:
    demo=False;single_agent=True
    def __init__(self):self.finish=threading.Event()
    def ready(self):return True
    def ask_stream(self,who,task,ctx,delta):
        delta('Primera frase de prueba. ')
        if not self.finish.wait(12):raise ProviderError('Tiempo de prueba vencido')
        delta('Segunda frase de prueba.');return 'Primera frase de prueba. Segunda frase de prueba.',{}
async def main():
 with tempfile.TemporaryDirectory() as tmp:
    prov=Provider();bridge=Bridge(LocalStore(Path(tmp)/'db'),prov);server=ThreadingHTTPServer(('127.0.0.1',0),make_handler(bridge));threading.Thread(target=server.serve_forever,daemon=True).start();backend=f'http://127.0.0.1:{server.server_port}';errors=[]
    def forward(path,opts):
        data=opts.get('body');req=Request(backend+path,data=data.encode() if data else None,method=opts.get('method','GET'),headers=opts.get('headers',{}))
        try:r=urlopen(req,timeout=20)
        except HTTPError as e:r=e
        with r:return {'status':r.status,'text':r.read().decode()}
    async def fetch_bridge(source,path,opts):return await asyncio.to_thread(forward,path,opts)
    try:
      async with async_playwright() as p:
        opts={'args':['--no-sandbox']};
        if os.path.exists('/usr/bin/chromium'):opts['executable_path']='/usr/bin/chromium'
        b=await p.chromium.launch(**opts);pc=await b.new_page(viewport={'width':1024,'height':540});phone=await b.new_page(viewport={'width':390,'height':650},user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X)')
        html=(ROOT/'index.html').read_text().replace('<link rel="stylesheet" href="/style.css">','<style>'+(ROOT/'style.css').read_text()+'</style>').replace('<script defer src="/app.js"></script>','').replace('/core.png','data:image/png;base64,'+base64.b64encode((ROOT/'core.png').read_bytes()).decode())
        for page in [pc,phone]:
            page.on('pageerror',lambda e:errors.append(str(e)));await page.expose_binding('testFetch',fetch_bridge);await page.set_content(html)
            await page.evaluate('''() => {window.fetch=async(path,opts={})=>{let r=await window.testFetch(path,opts);return {ok:r.status<400,status:r.status,json:async()=>JSON.parse(r.text)}};window.spoken=[];Object.defineProperty(window,'speechSynthesis',{configurable:true,value:{getVoices:()=>[],cancel:()=>{},speak:u=>{window.spoken.push(u.text);if(u.onstart)u.onstart();setTimeout(()=>{if(u.onend)u.onend()},40)}}});window.SpeechSynthesisUtterance=function(text){this.text=text}}''')
            await page.add_script_tag(content=(ROOT/'app.js').read_text());await page.get_by_text('Sincronizado',exact=True).wait_for();assert await page.locator('#question').evaluate('(x)=>x.getBoundingClientRect().bottom < innerHeight');assert await page.locator('#mic').evaluate('(x)=>x.getBoundingClientRect().bottom < innerHeight');assert await page.locator('#viernes-core').evaluate('(x)=>x.getBoundingClientRect().bottom < innerHeight');await page.locator('#speak').click();await page.evaluate('window.spoken=[]')
        assert await phone.locator('#device').input_value()=='phone';assert await pc.locator('#device').input_value()=='pc'
        await pc.locator('#settings summary').click();await pc.locator('#output').select_option('both');await pc.locator('#settings summary').click();await pc.locator('#question').fill('Pregunta controlada');await pc.locator('#send').click();await pc.locator('#partial-answer').get_by_text('Primera frase de prueba.').wait_for();await pc.wait_for_function('spoken.length === 1');await phone.wait_for_function('spoken.length === 1');assert not prov.finish.is_set();assert bridge.live()['turns'][-1]['status']=='running'
        prov.finish.set();await pc.get_by_text('Orden completada.').wait_for();await pc.wait_for_function('spoken.length === 2');await phone.wait_for_function('spoken.length === 2');assert await pc.evaluate('spoken.join(\"\")')=='Primera frase de prueba. Segunda frase de prueba.';assert await phone.evaluate('spoken.join(\"\")')=='Primera frase de prueba. Segunda frase de prueba.';assert not errors,errors
        await b.close();print('Chromium: texto parcial y primera frase de audio SIMULADO antes de completar; dos clientes, detección PC/iPhone por UA, campo y núcleos visibles 1024x540 / 390x650. Sin duplicación en esta prueba. No red de proveedor ni voz física.')
    finally:prov.finish.set();server.shutdown();server.server_close()
asyncio.run(main())
