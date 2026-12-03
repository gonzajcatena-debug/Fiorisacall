"""3.1.0: verificación independiente de los ejercicios generados (la puede correr JARVIS).
Vuelve a ejecutar los «¿qué imprime?» y las consultas SQL a partir del TEXTO de la pregunta, controla ids, repetidos,
cantidades y que el examen no comparta preguntas con la capacitación. Uso: py -3 verificar310.py <carpeta_salida>"""
import contextlib, glob, io, json, re, sqlite3, sys, unicodedata
from pathlib import Path

def norm(s):
    s = unicodedata.normalize('NFKD', s.lower()); s = ''.join(c for c in s if not unicodedata.combining(c))
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9 ]+', ' ', s)).strip()

def estructura(x):
    """Forma del ejercicio sin los datos: AST de Python con constantes reemplazadas, o SQL con literales reemplazados."""
    import ast
    q = x['pregunta']
    if x['validacion']['metodo'] == 'python' and q.startswith('¿Qué imprime este código de Python?\n'):
        t = ast.parse(q.split('\n', 1)[1])
        for n in ast.walk(t):
            if isinstance(n, ast.Constant): n.value = 0
            if isinstance(n, ast.JoinedStr): n.values = []
        return 'PY|' + ast.dump(t)
    if x['validacion']['metodo'] == 'sql':
        m = re.search(r'Consulta: (.*)  \(comprobada', x['explicacion'])
        return 'SQL|' + re.sub(r"'[^']*'|\b\d+\b", '?', m.group(1))
    return None

def fmt(x):
    from generar310 import fmt as f
    return f(x)

def main(out):
    out = Path(out); errores = []; regs = {}
    for f in sorted(glob.glob(str(out / '*' / '*.jsonl'))):
        lineas = Path(f).read_text(encoding='utf-8').splitlines()
        if len(lineas) > 500: errores.append(f'{f}: más de 500 entradas')
        for l in lineas:
            x = json.loads(l); regs.setdefault(x['uso'], []).append(x)
            if ('EXAMEN-RESERVADO' in f) != (x['uso'] == 'examen'): errores.append(f'{x["id"]}: uso no coincide con el archivo')
    todos = regs.get('capacitacion', []) + regs.get('examen', [])
    if len(regs.get('capacitacion', [])) != 5000 or len(regs.get('examen', [])) != 1500: errores.append('cantidades distintas de 5000/1500')
    ids = [x['id'] for x in todos]; qs = [norm(x['pregunta']) for x in todos]
    if len(set(ids)) != len(ids): errores.append('ids repetidos')
    if len(set(qs)) != len(qs): errores.append('preguntas repetidas')
    py = sq = 0
    for x in todos:
        if x['validacion']['metodo'] == 'python' and x['pregunta'].startswith('¿Qué imprime este código de Python?\n'):
            code = x['pregunta'].split('\n', 1)[1]; buf = io.StringIO()
            with contextlib.redirect_stdout(buf): exec(code, {})
            py += 1
            if buf.getvalue().rstrip('\n') != x['respuesta']: errores.append(f'{x["id"]}: salida distinta')
        if x['validacion']['metodo'] == 'sql':
            m = re.search(r'Consulta: (.*)  \(comprobada', x['explicacion']); filas = re.findall(r'^(\d+) \| (.+?) \| (.+?) \| (.+?) \| (\d+) \| (\d+)$', x['pregunta'], re.M)
            con = sqlite3.connect(':memory:'); con.execute('CREATE TABLE ventas (id INTEGER, vendedor TEXT, ciudad TEXT, producto TEXT, cantidad INTEGER, precio INTEGER)')
            con.executemany('INSERT INTO ventas VALUES (?,?,?,?,?,?)', [(int(a), b, c, d, int(e), int(f)) for a, b, c, d, e, f in filas])
            res = con.execute(m.group(1)).fetchall(); con.close(); sq += 1
            ans = '; '.join(', '.join(fmt(v) if isinstance(v, (int, float)) else str(v) for v in row) for row in res) or '(sin filas)'
            if ans != x['respuesta']: errores.append(f'{x["id"]}: SQL distinto')
    ec = {estructura(x) for x in regs.get('capacitacion', [])} - {None}
    tipos = {}
    for x in regs.get('examen', []):
        e = estructura(x); t = x.get('examen_tipo', '-')
        k = (t, 'comparte estructura' if e in ec else ('estructura propia' if e else 'sin estructura de código'))
        tipos[k] = tipos.get(k, 0) + 1
        if t == 'estructura_nueva' and e in ec: errores.append(f'{x["id"]}: «estructura nueva» que existe en capacitación')
    for k in sorted(tipos): print(f'Examen {k[0]} · {k[1]}: {tipos[k]}')
    print(f'Registros: {len(todos)} | re-ejecutados Python: {py} | SQL: {sq} | errores: {len(errores)}')
    for e in errores[:30]: print(' -', e)
    return not errores

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).parent)); raise SystemExit(0 if main(sys.argv[1]) else 1)
