"""1.14 VIERNES: herramientas locales deterministas de J.V. Core.
Sin red, sin ejecutar código: la aritmética se evalúa recorriendo un AST acotado.
Cada herramienta devuelve un texto o None (si no corresponde, Core sigue con la memoria y las intenciones)."""
import ast, math, operator, re, unicodedata
from datetime import datetime

def plain(s):
    """Minúsculas y sin tildes, pero conservando números y símbolos (+ - * / % ( ) , .)."""
    return ''.join(c for c in unicodedata.normalize('NFKD', s.lower()) if not unicodedata.combining(c)).strip()

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Mod: operator.mod}

def calculate(s):
    if len(s) > 160: raise ValueError('Expresión larga')
    tree = ast.parse(s.strip(), mode='eval')
    if sum(1 for _ in ast.walk(tree)) > 60: raise ValueError('Complejidad')
    def go(n):
        if isinstance(n, ast.Constant) and type(n.value) in (int, float): v = n.value
        elif isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.UAdd, ast.USub)): v = go(n.operand) * (-1 if isinstance(n.op, ast.USub) else 1)
        elif isinstance(n, ast.BinOp) and type(n.op) in OPS: v = OPS[type(n.op)](go(n.left), go(n.right))
        elif isinstance(n, ast.BinOp) and isinstance(n.op, ast.Pow):
            base, exp = go(n.left), go(n.right)
            if abs(exp) > 12 or abs(base) > 1e6: raise ValueError('Potencia fuera de rango')
            v = base ** exp
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'sqrt' and len(n.args) == 1 and not n.keywords:
            x = go(n.args[0])
            if x < 0: raise ValueError('Raíz de número negativo')
            v = math.sqrt(x)
        else: raise ValueError('Operación no permitida')
        if isinstance(v, complex) or not math.isfinite(v) or abs(v) > 1e12: raise ValueError('Resultado fuera de rango')
        return v
    return go(tree.body)

def fmt(v):
    if isinstance(v, float) and v.is_integer() and abs(v) < 1e15: v = int(v)
    if isinstance(v, int): return f'{v:,}'.replace(',', '.') if abs(v) >= 10000 else str(v)
    return f'{v:.10g}'.replace('.', ',')

NUM = r'-?\d+(?:[.,]\d+)?'
def num(s): return float(s.replace(',', '.'))

CALC_START = re.compile(r'^(?:(?:jarvis|viernes)[ ,:]+)?(?:calcula(?:me)?|cuanto es|cuanto da|cuanto son|resolve|resolveme)\s+(.+?)[?¿!. ]*$')
def to_expression(t):
    t = t.replace('¿', '').replace('?', '')
    t = re.sub(r'\b(?:el|la|los|las|un|una)\b', ' ', t)
    t = re.sub(r'raiz(?: cuadrada)? de\s*(' + NUM + r'|\([^()]*\))', r'sqrt(\1)', t)
    t = re.sub(r'(' + NUM + r'|\))\s*al cuadrado', r'(\1)**2', t)
    t = re.sub(r'(' + NUM + r'|\))\s*al cubo', r'(\1)**3', t)
    t = re.sub(r'(' + NUM + r')\s*(?:%|por ciento)\s*de\s*(' + NUM + r')', r'(\1*\2/100)', t)
    for word, sym in ((r'\bmultiplicado por\b', '*'), (r'\bdividido(?: por| en)?\b', '/'), (r'\bpor\b', '*'), (r'(?<=\d)\s*x\s*(?=\d)', '*'),
                      (r'\bmas\b', '+'), (r'\bmenos\b', '-'), (r'\belevado a\b', '**'), (r'\bsobre\b', '/'), (r'\bmod\b', '%'), (r'\^', '**')):
        t = re.sub(word, sym, t)
    t = re.sub(r'(?<=\d),(?=\d)', '.', t)  # coma decimal
    if re.search(r'[^0-9+\-*/%(). sqrt]', t): raise ValueError('Texto no aritmético')
    return t

def tool_calc(q):
    m = CALC_START.match(plain(q))
    if not m: return None
    try:
        return 'Resultado: ' + fmt(calculate(to_expression(m.group(1))))
    except (ValueError, SyntaxError, ArithmeticError, OverflowError, TypeError):
        return None

DAYS = ['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado', 'domingo']
MONTHS = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
HOUR = re.compile(r'^(?:(?:jarvis|viernes)[ ,:]+)?(?:que hora es|que hora tenes|me (?:decis|das) la hora|decime la hora|hora actual|que horas son)\W*$')
DATE = re.compile(r'^(?:(?:jarvis|viernes)[ ,:]+)?(?:que dia es hoy|que dia es|que fecha es hoy|que fecha es|en que fecha estamos|que dia estamos|fecha de hoy|decime la fecha)\W*$')
def tool_time(q, now=None):
    t = plain(q).replace('¿', '').strip(' ?!.')
    now = now or datetime.now()
    if HOUR.match(t): return f'Son las {now:%H:%M} (hora de esta computadora).'
    if DATE.match(t): return f'Hoy es {DAYS[now.weekday()]} {now.day} de {MONTHS[now.month-1]} de {now.year}.'
    return None

# Conversión de unidades: factor a una unidad base por magnitud.
UNITS = {
    'km': ('largo', 1000), 'kilometro': ('largo', 1000), 'kilometros': ('largo', 1000), 'm': ('largo', 1), 'metro': ('largo', 1), 'metros': ('largo', 1),
    'cm': ('largo', .01), 'centimetro': ('largo', .01), 'centimetros': ('largo', .01), 'mm': ('largo', .001), 'milimetro': ('largo', .001), 'milimetros': ('largo', .001),
    'milla': ('largo', 1609.344), 'millas': ('largo', 1609.344), 'pulgada': ('largo', .0254), 'pulgadas': ('largo', .0254), 'pie': ('largo', .3048), 'pies': ('largo', .3048),
    'kg': ('peso', 1000), 'kilo': ('peso', 1000), 'kilos': ('peso', 1000), 'kilogramo': ('peso', 1000), 'kilogramos': ('peso', 1000), 'g': ('peso', 1), 'gramo': ('peso', 1), 'gramos': ('peso', 1),
    'libra': ('peso', 453.59237), 'libras': ('peso', 453.59237), 'tonelada': ('peso', 1e6), 'toneladas': ('peso', 1e6),
    'l': ('volumen', 1), 'litro': ('volumen', 1), 'litros': ('volumen', 1), 'ml': ('volumen', .001), 'mililitro': ('volumen', .001), 'mililitros': ('volumen', .001),
    'h': ('tiempo', 3600), 'hora': ('tiempo', 3600), 'horas': ('tiempo', 3600), 'min': ('tiempo', 60), 'minuto': ('tiempo', 60), 'minutos': ('tiempo', 60),
    's': ('tiempo', 1), 'segundo': ('tiempo', 1), 'segundos': ('tiempo', 1), 'dia': ('tiempo', 86400), 'dias': ('tiempo', 86400),
    'kmh': ('velocidad', 1/3.6), 'km/h': ('velocidad', 1/3.6), 'm/s': ('velocidad', 1),
}
TEMP = {'c': 'C', 'celsius': 'C', 'grados': 'C', 'grados celsius': 'C', 'f': 'F', 'fahrenheit': 'F', 'grados fahrenheit': 'F', 'k': 'K', 'kelvin': 'K'}
CONV = re.compile(r'^(?:(?:jarvis|viernes)[ ,:]+)?(?:converti|convertime|pasa|pasame|cuant[oa]s? (?:son|es|hay en)|a cuant[oa]s? equivalen)\s+(' + NUM + r')\s*([a-z/ ]+?)\s+(?:a|en)\s+([a-z/ ]+?)\W*$')
def tool_convert(q):
    m = CONV.match(plain(q).replace('¿', '').strip(' ?!.'))
    if not m: return None
    value, a, b = num(m.group(1)), m.group(2).strip(), m.group(3).strip()
    if a in TEMP and b in TEMP:
        x, y = TEMP[a], TEMP[b]
        c = value if x == 'C' else (value - 32) * 5 / 9 if x == 'F' else value - 273.15
        out = c if y == 'C' else c * 9 / 5 + 32 if y == 'F' else c + 273.15
        if x == y: return None
        return f'{fmt(round(value, 6))} °{x} = {fmt(round(out, 4))} °{y}'
    if a in UNITS and b in UNITS and UNITS[a][0] == UNITS[b][0]:
        out = value * UNITS[a][1] / UNITS[b][1]
        return f'{fmt(round(value, 6))} {a} = {fmt(round(out, 6))} {b}'
    return None

def run(q):
    """Devuelve (texto, nombre de herramienta) o None."""
    for name, fn in (('calculadora', tool_calc), ('fecha y hora', tool_time), ('conversión', tool_convert)):
        out = fn(q)
        if out: return out, name
    return None
