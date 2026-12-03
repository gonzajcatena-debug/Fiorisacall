"""3.0.1 REV. VIERNES-ORBES: reposo late, se transforma solo la nube activa, y si están las dos se entrelazan y luego se separan."""
import asyncio, os, sys
from pathlib import Path
from playwright.async_api import async_playwright
ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ.get('ORBES_CAPTURAS', '')) if os.environ.get('ORBES_CAPTURAS') else None
async def main():
    async with async_playwright() as p:
        opts = {'args': ['--no-sandbox']}
        for exe in ('/usr/bin/chromium', '/usr/bin/google-chrome'):
            if os.path.exists(exe): opts['executable_path'] = exe; break
        b = await p.chromium.launch(**opts); errors = []
        html = (ROOT / 'index.html').read_text(encoding='utf-8').replace('<link rel="stylesheet" href="/style.css">', '<style>' + (ROOT / 'style.css').read_text(encoding='utf-8') + '</style>')
        for s in ['app.js', 'learn114.js', 'jobs202.js', 'agente210.js', 'nube213.js']: html = html.replace(f'<script defer src="/{s}"></script>', '')
        for size in [{'width': 1024, 'height': 540}, {'width': 390, 'height': 844}]:
            pg = await b.new_page(viewport=size); pg.on('pageerror', lambda e: errors.append(str(e)))
            await pg.set_content(html); await pg.add_script_tag(content=(ROOT / 'nube213.js').read_text(encoding='utf-8'))
            setc = lambda j, v: pg.evaluate(f"""() => {{ for (const [id, st] of [['jarvis-core', '{j}'], ['viernes-core', '{v}']]) {{ const c = document.getElementById(id); c.classList.remove('idle','processing','speaking'); c.classList.add(st); }} }}""")
            # Reposo: las dos laten, ninguna enlazada.
            await pg.wait_for_timeout(1500); assert await pg.evaluate('jvNube.enlace.fuerza()') == 0
            if OUT: await pg.screenshot(path=str(OUT / f"{size['width']}-1-reposo.png"))
            # Solo JARVIS: cambia de forma, VIERNES sigue en esfera, sin enlace.
            await setc('processing', 'idle'); await pg.wait_for_timeout(2500)
            e = await pg.evaluate('[jvNube.j.estado().forma, jvNube.v.estado().forma, jvNube.enlace.fuerza()]')
            assert e[0] != 'esfera' and e[1] == 'esfera' and e[2] == 0, e
            # Las dos: se entrelazan, formas distintas, enlace fuerte y núcleos desplazados hacia el centro.
            await setc('processing', 'processing'); formas = set()
            for _ in range(10):
                await pg.wait_for_timeout(700); f = await pg.evaluate('[jvNube.j.estado().forma, jvNube.v.estado().forma]'); assert f[0] != f[1], f; formas.update(f)
            assert len(formas) >= 4, formas
            assert await pg.evaluate('jvNube.enlace.fuerza()') > .9
            dj = await pg.evaluate("getComputedStyle(document.querySelector('#jarvis-core .core-visual')).transform")
            assert dj != 'none', dj
            if OUT: await pg.screenshot(path=str(OUT / f"{size['width']}-2-entrelazadas.png"))
            # Pausa inmediata mientras ambos siguen activos.
            await pg.evaluate("window.motionPaused=true; document.getElementById('motion').click()")
            await pg.wait_for_timeout(150); assert await pg.evaluate('jvNube.enlace.fuerza()') == 0
            assert await pg.evaluate("document.querySelector('#jarvis-core .core-visual').style.transform") == ''
            await pg.evaluate("window.motionPaused=false; document.getElementById('motion').click()")
            await pg.wait_for_timeout(2500); assert await pg.evaluate('jvNube.enlace.fuerza()') > .8
            # Termina la respuesta: se separan solas.
            await setc('idle', 'idle'); await pg.wait_for_timeout(6000)
            assert await pg.evaluate('jvNube.enlace.fuerza()') == 0
            assert await pg.evaluate("document.querySelector('#jarvis-core .core-visual').style.transform") == ''
            if OUT: await pg.screenshot(path=str(OUT / f"{size['width']}-3-separadas.png"))
            assert await pg.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert not errors, errors
        await b.close(); print('browser_301_orbes OK')
asyncio.run(main())
