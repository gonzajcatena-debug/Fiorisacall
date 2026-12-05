"""3.1.0 (V.I.E.R.N.E.S., orden de Gonza): genera los 6.500 ejercicios (5.000 de capacitación + 1.500 de examen reservado).

Reparto (mensaje 114 del buzón): capacitación/examen
  matemáticas 650/195, programación 750/225, data entry 400/120, data analyst 900/270,
  inglés 500/150, logística 600/180, conocimientos generales 600/180, razonamiento y asistencia 600/180.

Reglas:
  - JSONL UTF-8, hasta 500 entradas por archivo, identificadores únicos.
  - Los calculables se comprueban con Python o SQLite al generarlos (validacion.ok = true).
  - Los curados (datos de referencia) quedan con validacion.ok = null hasta la revisión de JARVIS.
  - Datos de personas y empresas: ficticios.
  - Examen en archivos EXAMEN-RESERVADO-* que NO se importan. Sin preguntas repetidas y sin reformulaciones
    cruzadas: cada ejercicio tiene un «grupo» (entidad o tema+números+respuesta) y un grupo va entero a un solo lado.
Uso: py -3 generar310.py <carpeta_salida>
"""
import contextlib, datetime as dt, io, json, math, random, re, sqlite3, sys, unicodedata
from fractions import Fraction
from pathlib import Path

import datos310 as D

FECHA = '2026-12-03'
SEED = 310
REPARTO = {  # materia: (prefijo, capacitación, examen)
    'matematicas': ('MAT', 650, 195), 'programacion': ('PRO', 750, 225), 'data_entry': ('DEN', 400, 120),
    'data_analyst': ('DAN', 900, 270), 'ingles': ('ING', 500, 150), 'logistica': ('LOG', 600, 180),
    'conocimientos_generales': ('GEN', 600, 180), 'razonamiento_asistencia': ('RAZ', 600, 180),
}
NOMBRES = ['Ana', 'Bruno', 'Carla', 'Diego', 'Elena', 'Facundo', 'Gabriela', 'Hernán', 'Inés', 'Julián', 'Karina', 'Lautaro',
           'Micaela', 'Nicolás', 'Olivia', 'Pablo', 'Romina', 'Santiago', 'Tamara', 'Ulises', 'Valeria', 'Walter', 'Ximena', 'Yamil', 'Zoe']
APELLIDOS = ['Pérez', 'Gómez', 'Rodríguez', 'Fernández', 'López', 'Díaz', 'Martínez', 'Sosa', 'Romero', 'Álvarez', 'Torres',
             'Ruiz', 'Ramírez', 'Flores', 'Acosta', 'Benítez', 'Medina', 'Herrera', 'Suárez', 'Aguirre']
EMPRESAS = ['Distribuidora Aurora', 'Logística Delta', 'Comercial Pampa', 'Almacenes Sur', 'Textil Norte', 'Ferretería Faro',
            'Bebidas Río', 'Electro Andes', 'Papelera Centro', 'Frigorífico Llanura']
PRODUCTOS = ['yerba', 'arroz', 'fideos', 'aceite', 'harina', 'azúcar', 'café', 'galletitas', 'jabón', 'detergente', 'lavandina', 'shampoo']
CIUDADES = ['Rosario', 'Córdoba', 'Mendoza', 'Salta', 'Neuquén', 'Mar del Plata', 'Tucumán', 'Bahía Blanca', 'Paraná', 'Posadas']
DIAS = ['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado', 'domingo']


def fmt(x, dec=2):
    """Número en formato argentino: miles con punto, decimales con coma; sin decimales si es entero."""
    if isinstance(x, Fraction): x = float(x)
    if isinstance(x, float) and abs(x - round(x)) < 1e-9: x = int(round(x))
    if isinstance(x, int): return f'{x:,}'.replace(',', '.')
    s = f'{x:,.{dec}f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
    return s.rstrip('0').rstrip(',') if ',' in s else s


def norm(s):
    s = unicodedata.normalize('NFKD', s.lower())
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9 ]+', ' ', s)).strip()


def nums(s):
    return tuple(sorted(re.findall(r'\d+', s)))


def item(tema, nivel, pregunta, respuesta, explicacion, metodo, grupo=None, fuente=None):
    it = {'tema': tema, 'nivel': nivel, 'pregunta': pregunta, 'respuesta': str(respuesta), 'explicacion': explicacion, 'metodo': metodo}
    it['grupo'] = grupo or f'{tema}|{nums(pregunta)}|{norm(str(respuesta))}'
    if fuente: it['fuente'] = fuente
    return it


def run_py(code):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(compile(code, '<ejercicio>', 'exec'), {'__builtins__': __builtins__})
    return buf.getvalue().rstrip('\n')


# ───────────────────────── MATEMÁTICAS ─────────────────────────
def mat(r):
    t = r.randrange(16)
    if t == 0:
        p = r.choice([5, 10, 12, 15, 20, 25, 30, 35, 40, 45, 60, 75]); n = r.randrange(20, 2000, 10)
        v = Fraction(p * n, 100)
        return item('porcentajes', 1, f'¿Cuánto es el {p} % de {fmt(n)}?', fmt(v), f'{fmt(n)} × {p} / 100 = {fmt(v)}.', 'calculo')
    if t == 1:
        precio = r.randrange(1000, 90000, 500); p = r.choice([10, 15, 20, 25, 30, 40])
        v = Fraction(precio * (100 - p), 100)
        return item('descuentos', 1, f'Un producto cuesta ${fmt(precio)} y tiene {p} % de descuento. ¿Cuánto se paga?', f'${fmt(v)}',
                    f'{fmt(precio)} × (1 − {p}/100) = {fmt(v)}.', 'calculo')
    if t == 2:
        a = r.randrange(2, 20); b = r.randrange(50, 900, 10); c = r.randrange(2, 40)
        v = Fraction(b * c, a)
        return item('regla de tres', 2, f'Si {a} cajas pesan {fmt(b)} kg, ¿cuánto pesan {c} cajas iguales?', f'{fmt(v)} kg',
                    f'Regla de tres directa: {fmt(b)} × {c} / {a} = {fmt(v)}.', 'calculo')
    if t == 3:
        w = r.randrange(2, 12); d = r.choice([6, 8, 10, 12, 15, 20, 24, 30]); w2 = r.randrange(2, 12)
        if w2 == w: w2 += 1
        v = Fraction(w * d, w2)
        return item('regla de tres inversa', 2, f'{w} operarios descargan un camión en {d} horas. ¿Cuánto tardan {w2} operarios al mismo ritmo?',
                    f'{fmt(v)} horas', f'Proporción inversa: {w} × {d} / {w2} = {fmt(v)}.', 'calculo')
    if t == 4:
        a, b, c, d = (r.randrange(1, 10) for _ in range(4)); op = r.choice('+-×÷')
        x, y = Fraction(a, b + 1), Fraction(c, d + 1)
        v = {'+': x + y, '-': x - y, '×': x * y, '÷': x / y}[op]
        return item('fracciones', 2, f'Calculá {a}/{b + 1} {op} {c}/{d + 1} (resultado como fracción irreducible).',
                    str(v.numerator) if v.denominator == 1 else f'{v.numerator}/{v.denominator}', f'Resultado simplificado: {v}.', 'calculo')
    if t == 5:
        x = r.randrange(-20, 21); a = r.choice([2, 3, 4, 5, 6, 7, 8, 9]); b = r.randrange(-30, 31); c = a * x + b
        sb = f'+ {b}' if b >= 0 else f'− {-b}'
        assert a * x + b == c
        return item('ecuaciones lineales', 2, f'Resolvé: {a}x {sb} = {c}', f'x = {x}', f'{a}x = {c} − ({b}) = {c - b}; x = {c - b}/{a} = {x}.', 'calculo')
    if t == 6:
        x, y = r.randrange(-9, 10), r.randrange(-9, 10)
        a1, b1, a2, b2 = r.randrange(1, 6), r.randrange(1, 6), r.randrange(1, 6), r.randrange(-5, 0)
        c1, c2 = a1 * x + b1 * y, a2 * x + b2 * y
        assert a1 * b2 - a2 * b1 != 0
        return item('sistemas 2x2', 3, f'Resolvé el sistema: {a1}x + {b1}y = {c1} ; {a2}x − {-b2}y = {c2}', f'x = {x}, y = {y}',
                    f'Por sustitución o igualación; verificación: {a1}·{x} + {b1}·{y} = {c1} y {a2}·{x} − {-b2}·{y} = {c2}.', 'calculo')
    if t == 7:
        a, b = r.randrange(6, 200), r.randrange(6, 200)
        if r.random() < .5:
            return item('MCD', 2, f'¿Cuál es el máximo común divisor de {a} y {b}?', math.gcd(a, b), f'MCD({a}, {b}) = {math.gcd(a, b)} (algoritmo de Euclides).', 'calculo')
        return item('mcm', 2, f'¿Cuál es el mínimo común múltiplo de {a} y {b}?', a * b // math.gcd(a, b),
                    f'mcm = {a} × {b} / MCD = {a * b // math.gcd(a, b)}.', 'calculo')
    if t == 8:
        xs = [r.randrange(1, 100) for _ in range(r.choice([5, 6, 7]))]
        k = r.choice(['promedio', 'mediana', 'rango'])
        s = sorted(xs)
        v = {'promedio': Fraction(sum(xs), len(xs)), 'rango': max(xs) - min(xs),
             'mediana': s[len(s) // 2] if len(s) % 2 else Fraction(s[len(s) // 2 - 1] + s[len(s) // 2], 2)}[k]
        return item('estadística', 2, f'¿Cuál es la {k} de estos datos: {", ".join(map(str, xs))}?' if k != 'rango' else
                    f'¿Cuál es el rango de estos datos: {", ".join(map(str, xs))}?', fmt(v),
                    f'Datos ordenados: {", ".join(map(str, s))}. {k.capitalize()} = {fmt(v)}.', 'calculo')
    if t == 9:
        f = r.choice(['rect', 'tri', 'circ', 'cubo'])
        a, b = r.randrange(2, 40), r.randrange(2, 40)
        if f == 'rect': return item('geometría', 1, f'¿Cuál es el área de un rectángulo de {a} m por {b} m?', f'{a * b} m²', f'{a} × {b} = {a * b}.', 'calculo')
        if f == 'tri': return item('geometría', 1, f'¿Cuál es el área de un triángulo de base {a} cm y altura {b} cm?', f'{fmt(Fraction(a * b, 2))} cm²', f'{a} × {b} / 2.', 'calculo')
        if f == 'circ': return item('geometría', 2, f'¿Cuál es el área de un círculo de radio {a} cm? (usá π ≈ 3,14 y redondeá a 2 decimales)',
                                    f'{fmt(round(3.14 * a * a, 2))} cm²', f'3,14 × {a}² = {fmt(round(3.14 * a * a, 2))}.', 'calculo')
        return item('geometría', 1, f'¿Cuál es el volumen de un cubo de {a} cm de lado?', f'{fmt(a ** 3)} cm³', f'{a}³ = {fmt(a ** 3)}.', 'calculo')
    if t == 10:
        c = r.randrange(10000, 500000, 1000); i = r.choice([2, 3, 4, 5, 6, 8, 10]); n = r.randrange(2, 6)
        if r.random() < .5:
            v = round(c * i / 100 * n, 2)
            return item('interés simple', 2, f'¿Qué interés simple genera ${fmt(c)} al {i} % anual durante {n} años?', f'${fmt(v)}',
                        f'I = C × i × n = {fmt(c)} × {i}/100 × {n}.', 'calculo')
        v = round(c * (1 + i / 100) ** n, 2)
        return item('interés compuesto', 3, f'¿En cuánto se convierte ${fmt(c)} al {i} % anual compuesto durante {n} años? (2 decimales)',
                    f'${fmt(v)}', f'M = C × (1 + i)^n = {fmt(c)} × {fmt(1 + i / 100, 4)}^{n}.', 'calculo')
    if t == 11:
        rojas, azules = r.randrange(1, 15), r.randrange(1, 15); v = Fraction(rojas, rojas + azules)
        return item('probabilidad', 2, f'En una caja hay {rojas} bolillas rojas y {azules} azules. ¿Probabilidad de sacar una roja?',
                    f'{v.numerator}/{v.denominator}' if v.denominator != 1 else '1', f'Casos favorables / posibles = {rojas}/{rojas + azules} = {v}.', 'calculo')
    if t == 12:
        k = r.choice([('km', 'm', 1000), ('m', 'cm', 100), ('kg', 'g', 1000), ('h', 'min', 60), ('l', 'ml', 1000), ('t', 'kg', 1000)])
        n = Fraction(r.randrange(1, 400), r.choice([1, 2, 4, 10]))
        return item('unidades', 1, f'¿Cuántos {k[1]} son {fmt(n)} {k[0]}?', f'{fmt(n * k[2])} {k[1]}', f'1 {k[0]} = {k[2]} {k[1]}.', 'calculo')
    if t == 13:
        a, b, c, d = (r.randrange(2, 15) for _ in range(4))
        e = f'{a} + {b} × {c} − {d}'; v = a + b * c - d
        if r.random() < .5: e = f'({a} + {b}) × {c} − {d}'; v = (a + b) * c - d
        assert eval(e.replace('×', '*').replace('−', '-')) == v
        return item('orden de operaciones', 1, f'Calculá: {e}', v, 'Primero paréntesis, después multiplicaciones, después sumas y restas.', 'calculo')
    if t == 14:
        a, b = r.randrange(100, 5000, 50), r.randrange(100, 5000, 50)
        if a == b: b += 50
        v = round((b - a) / a * 100, 2)
        return item('variación porcentual', 2, f'Un precio pasó de ${fmt(a)} a ${fmt(b)}. ¿Cuál fue la variación porcentual? (2 decimales)',
                    f'{fmt(v)} %', f'(nuevo − anterior) / anterior × 100 = ({fmt(b)} − {fmt(a)}) / {fmt(a)} × 100.', 'calculo')
    n = r.randrange(2, 30); e = r.choice([2, 3])
    if e == 3: n = r.randrange(2, 13)
    return item('potencias y raíces', 1, f'¿Cuál es la raíz {"cuadrada" if e == 2 else "cúbica"} de {fmt(n ** e)}?', n, f'{n}^{e} = {fmt(n ** e)}.', 'calculo')


# ───────────────────────── PROGRAMACIÓN ─────────────────────────
PRO_CONCEPTOS = [
    ('¿Qué tipo de dato devuelve len() en Python?', 'int', 'len() devuelve la cantidad de elementos como entero.'),
    ('¿Qué diferencia hay entre una lista y una tupla en Python?', 'La lista es mutable y la tupla es inmutable', 'A una tupla no se le pueden cambiar elementos.'),
    ('¿Qué palabra clave define una función en Python?', 'def', 'def nombre(parámetros):'),
    ('¿Qué hace la sentencia break dentro de un bucle?', 'Termina el bucle inmediatamente', 'El control sigue después del bucle.'),
    ('¿Qué hace la sentencia continue dentro de un bucle?', 'Salta a la siguiente iteración', 'No ejecuta el resto del cuerpo en esa vuelta.'),
    ('¿Qué estructura de Python guarda pares clave-valor?', 'El diccionario (dict)', 'Ejemplo: {"a": 1}.'),
    ('¿Qué estructura de Python no admite elementos repetidos?', 'El conjunto (set)', 'set([1, 1, 2]) queda {1, 2}.'),
    ('¿Para qué sirve try/except?', 'Para capturar y manejar excepciones (errores en tiempo de ejecución)', 'Evita que el programa se corte.'),
    ('¿Qué es una variable?', 'Un nombre que referencia un valor guardado en memoria', 'Se asigna con =.'),
    ('¿Qué operador de Python da el resto de una división?', '%', '7 % 3 da 1.'),
    ('¿Qué operador de Python hace la división entera?', '//', '7 // 3 da 2.'),
    ('¿Qué operador compara igualdad en Python?', '==', '= asigna; == compara.'),
    ('¿Qué valor booleano devuelve 3 > 5?', 'False', '3 no es mayor que 5.'),
    ('¿Qué es la recursión?', 'Una función que se llama a sí misma', 'Necesita un caso base para terminar.'),
    ('¿Qué hace import en Python?', 'Carga un módulo para usar sus funciones', 'Ejemplo: import math.'),
    ('¿Qué es un bucle infinito?', 'Un bucle cuya condición nunca se vuelve falsa', 'El programa no termina.'),
    ('¿Qué índice tiene el primer elemento de una lista en Python?', '0', 'Los índices empiezan en 0.'),
    ('¿Qué índice accede al último elemento de una lista en Python?', '-1', 'lista[-1] es el último.'),
    ('¿Qué método agrega un elemento al final de una lista?', 'append()', 'lista.append(x).'),
    ('¿Qué método quita espacios al principio y al final de un texto?', 'strip()', '"  hola ".strip() da "hola".'),
    ('¿Qué método pasa un texto a minúsculas?', 'lower()', '"HOLA".lower() da "hola".'),
    ('¿Qué método divide un texto en una lista?', 'split()', '"a,b".split(",") da ["a", "b"].'),
    ('¿Qué método une una lista de textos?', 'join()', '"-".join(["a", "b"]) da "a-b".'),
    ('¿Qué hace la función range(5)?', 'Genera los números 0, 1, 2, 3 y 4', 'Empieza en 0 y no incluye el 5.'),
    ('¿Qué es un comentario en Python y cómo se escribe?', 'Texto que no se ejecuta; empieza con #', 'Sirve para documentar.'),
    ('¿Qué es Git?', 'Un sistema de control de versiones', 'Guarda el historial de cambios del código.'),
    ('¿Qué hace git commit?', 'Guarda en el historial los cambios preparados', 'Con un mensaje que describe el cambio.'),
    ('¿Qué hace git push?', 'Sube los commits locales al repositorio remoto', 'Por ejemplo a GitHub.'),
    ('¿Qué hace git pull?', 'Trae y combina los cambios del repositorio remoto', 'Es fetch + merge.'),
    ('¿Qué es una API?', 'Una interfaz que permite que dos programas se comuniquen', 'Define qué pedidos se pueden hacer y qué devuelven.'),
    ('¿Qué formato de texto se usa mucho para intercambiar datos entre programas web?', 'JSON', 'JavaScript Object Notation.'),
    ('¿Qué código HTTP indica que el recurso no se encontró?', '404', '404 Not Found.'),
    ('¿Qué código HTTP indica éxito?', '200', '200 OK.'),
    ('¿Qué código HTTP indica error interno del servidor?', '500', '500 Internal Server Error.'),
    ('¿Qué método HTTP se usa normalmente para leer datos?', 'GET', 'GET no debería modificar datos.'),
    ('¿Qué método HTTP se usa normalmente para crear datos?', 'POST', 'Envía datos en el cuerpo.'),
    ('¿Qué es un algoritmo?', 'Una secuencia finita de pasos para resolver un problema', 'Debe terminar y dar un resultado.'),
    ('¿Qué complejidad tiene buscar un elemento recorriendo una lista sin ordenar?', 'O(n)', 'En el peor caso se revisan todos.'),
    ('¿Qué complejidad tiene la búsqueda binaria?', 'O(log n)', 'Divide el rango a la mitad en cada paso; requiere datos ordenados.'),
    ('¿Qué hace la función sorted()?', 'Devuelve una nueva lista ordenada', 'No modifica la original.'),
    ('¿Qué diferencia hay entre sort() y sorted()?', 'sort() ordena la lista en el lugar; sorted() devuelve una nueva', 'sort() devuelve None.'),
    ('¿Qué es una clase?', 'Un molde para crear objetos con atributos y métodos', 'Se define con class.'),
    ('¿Qué es __init__ en una clase de Python?', 'El método que inicializa cada objeto nuevo', 'Se ejecuta al crear la instancia.'),
    ('¿Qué hace with open(...) as f?', 'Abre un archivo y lo cierra solo al terminar el bloque', 'Es un administrador de contexto.'),
    ('¿Qué es una excepción ZeroDivisionError?', 'El error al dividir por cero', '1 / 0 la lanza.'),
    ('¿Qué es una excepción KeyError?', 'El error al pedir una clave que no existe en un diccionario', 'd["x"] sin "x".'),
    ('¿Qué es una excepción IndexError?', 'El error al acceder a un índice fuera de rango', 'lista[10] con 3 elementos.'),
    ('¿Qué hace la función int("42")?', 'Convierte el texto "42" en el entero 42', 'Falla si el texto no es un número.'),
    ('¿Qué hace la función str(42)?', 'Convierte el número 42 en el texto "42"', 'Útil para concatenar.'),
    ('¿Qué es una f-string?', 'Un texto con f delante que permite insertar expresiones entre llaves', 'f"Hola {nombre}".'),
    ('¿Qué hace lambda en Python?', 'Crea una función anónima de una sola expresión', 'lambda x: x * 2.'),
    ('¿Qué es una list comprehension?', 'Una forma compacta de crear listas', '[x * 2 for x in datos].'),
    ('¿Qué devuelve type(3.5)?', "<class 'float'>", '3.5 es un número de punto flotante.'),
    ('¿Qué es None en Python?', 'El valor que representa la ausencia de valor', 'Las funciones sin return devuelven None.'),
    ('¿Qué hace el operador in con una lista?', 'Indica si un elemento está en la lista', '3 in [1, 2, 3] es True.'),
    ('¿Qué es un entorno virtual en Python?', 'Una carpeta aislada con su propio intérprete y paquetes', 'Se crea con python -m venv.'),
    ('¿Con qué comando se instalan paquetes en Python?', 'pip install <paquete>', 'pip es el gestor de paquetes.'),
    ('¿Qué es el depurador (debugger)?', 'Una herramienta para ejecutar paso a paso y ver valores', 'Sirve para encontrar errores.'),
    ('¿Qué es una prueba unitaria?', 'Un test que verifica una parte pequeña del código de forma aislada', 'En Python: unittest o pytest.'),
    ('¿Qué significa que Python sea interpretado?', 'Que el código se ejecuta con un intérprete sin compilar a un ejecutable antes', 'Se compila a bytecode al vuelo.'),
]


def pro(r):
    t = r.randrange(14)
    a, b, c = r.randrange(2, 20), r.randrange(2, 20), r.randrange(2, 9)
    if t == 0: code = f'x = {a}\ny = {b}\nprint(x * y - {c})'
    elif t == 1: code = f'total = 0\nfor i in range({c}):\n    total += i * {a}\nprint(total)'
    elif t == 2: code = f'n = {a * c}\nwhile n > {b}:\n    n -= {c}\nprint(n)'
    elif t == 3:
        xs = [r.randrange(1, 50) for _ in range(5)]; code = f'datos = {xs}\nprint(max(datos) - min(datos))'
    elif t == 4:
        xs = [r.randrange(1, 30) for _ in range(6)]; code = f'datos = {xs}\nprint([x for x in datos if x % 2 == 0])'
    elif t == 5:
        w = r.choice(['depósito', 'logística', 'planilla', 'factura', 'proveedor', 'inventario', 'remito', 'camión'])
        code = f'p = "{w}"\nprint(p.upper()[:{c}])'
    elif t == 6: code = f'print({a * 3} // {c}, {a * 3} % {c})'
    elif t == 7:
        code = f'def f(n):\n    return n * {c} + {b}\nprint(f({a}))'
    elif t == 8:
        xs = [r.randrange(1, 20) for _ in range(5)]; code = f'datos = {xs}\ndatos.sort()\nprint(datos[{r.randrange(5)}])'
    elif t == 9:
        k = r.sample(PRODUCTOS, 3); v = [r.randrange(1, 90) for _ in k]
        code = f'stock = {dict(zip(k, v))}\nstock["{k[0]}"] += {c}\nprint(stock["{k[0]}"] + stock["{k[2]}"])'
    elif t == 10: code = f'x = {a}\nif x > {b}:\n    print("mayor")\nelif x == {b}:\n    print("igual")\nelse:\n    print("menor")'
    elif t == 11:
        w = r.choice(NOMBRES); code = f'n = "{w}"\nprint(len(n), n[::-1])'
    elif t == 12: code = f'def fact(n):\n    return 1 if n <= 1 else n * fact(n - 1)\nprint(fact({c}))'
    else:
        xs = [r.randrange(1, 9) for _ in range(6)]; code = f'datos = {xs}\nprint(sum(datos[{c % 3}:{c % 3 + 3}]))'
    if r.random() < .12:
        q = PRO_CONCEPTOS[r.randrange(len(PRO_CONCEPTOS))]
        return item('conceptos', 1, q[0], q[1], q[2], 'revision', grupo='PROC|' + q[0])
    out = run_py(code)
    return item('¿qué imprime?', 2, f'¿Qué imprime este código de Python?\n{code}', out, 'Resultado obtenido ejecutando el código con Python 3.', 'python')


# ───────────────────────── DATA ENTRY ─────────────────────────
def den(r):
    t = r.randrange(10)
    n, ap = r.choice(NOMBRES), r.choice(APELLIDOS)
    if t == 0:
        raw = r.choice([f'  {n.upper()}   {ap.lower()} ', f'{n.lower()} {ap.upper()}', f' {n.lower()}  {ap.lower()}'])
        return item('normalizar nombres', 1, f'Normalizá el nombre (espacios y mayúsculas): «{raw}»', f'{n} {ap}',
                    'Quitar espacios sobrantes y poner mayúscula inicial en cada palabra.', 'python', grupo=f'DEN0|{n}|{ap}|{raw}')
    if t == 1:
        area = r.choice(['11', '351', '341', '261', '381', '223']); num = ''.join(str(r.randrange(10)) for _ in range(10 - len(area)))
        raw = r.choice([f'({area}) {num[:-4]}-{num[-4:]}', f'{area}-{num}', f'+54 9 {area} {num}', f'0{area} 15 {num}'])
        return item('teléfonos', 2, f'Llevá este teléfono argentino al formato +54 9 <área> <número>, sin espacios extra: «{raw}»',
                    f'+54 9 {area} {num}', 'Se quitan 0 y 15 de discado local y se deja código de país, 9, área y número.', 'python')
    if t == 2:
        d = dt.date(2020, 1, 1) + dt.timedelta(days=r.randrange(2500))
        raw = r.choice([d.strftime('%d/%m/%Y'), d.strftime('%d-%m-%Y'), d.strftime('%d.%m.%y')])
        return item('fechas', 1, f'Pasá la fecha «{raw}» (día/mes/año) al formato ISO AAAA-MM-DD.', d.isoformat(), 'Se reordena: año, mes y día con ceros.', 'python')
    if t == 3:
        u = f'{norm(n)}.{norm(ap)}{r.randrange(1, 99)}'; dom = r.choice(['correo.com.ar', 'mail.com', 'empresa.com'])
        raw = f'  {u.upper()}@{dom.upper()} '
        return item('emails', 1, f'Normalizá el correo «{raw}» (sin espacios y en minúsculas).', f'{u}@{dom}', 'strip() + lower().', 'python')
    if t == 4:
        u = f'{norm(n)}{r.randrange(1, 99)}'
        cands = [(f'{u}@correo.com', 'Sí'), (f'{u}correo.com', 'No'), (f'{u}@correo', 'No'), (f'{u}@@correo.com', 'No'), (f'{u} @correo.com', 'No'),
                 (f'{u}.ventas@empresa.com.ar', 'Sí')]
        e, ok = r.choice(cands)
        valid = bool(re.fullmatch(r'[a-z0-9._-]+@[a-z0-9-]+(\.[a-z0-9-]+)+', e)); assert (ok == 'Sí') == valid
        return item('validar emails', 1, f'¿Es un correo con formato válido? «{e}» (Sí/No)', ok,
                    'Debe tener una sola @, sin espacios, y un dominio con punto.', 'python')
    if t == 5:
        base = r.sample([f'{x} {y}' for x in NOMBRES for y in APELLIDOS[:5]], r.randrange(4, 7))
        lst = base + r.sample(base, r.randrange(1, 4)); r.shuffle(lst)
        return item('duplicados', 2, f'¿Cuántos registros únicos hay en esta lista? {"; ".join(lst)}', len(set(lst)),
                    f'Hay {len(lst)} registros y {len(lst) - len(set(lst))} repetidos.', 'python')
    if t == 6:
        xs = [r.randrange(1, 500) for _ in range(r.randrange(4, 8))]; f = r.choice(['SUMA', 'PROMEDIO', 'MAX', 'MIN', 'CONTAR'])
        v = {'SUMA': sum(xs), 'PROMEDIO': Fraction(sum(xs), len(xs)), 'MAX': max(xs), 'MIN': min(xs), 'CONTAR': len(xs)}[f]
        return item('fórmulas de planilla', 1, f'Las celdas A1:A{len(xs)} tienen {", ".join(map(str, xs))}. ¿Qué da =' + f + f'(A1:A{len(xs)})? (2 decimales si hace falta)',
                    fmt(round(float(v), 2) if f == 'PROMEDIO' else v), f'{f} sobre los {len(xs)} valores.', 'calculo')
    if t == 7:
        xs = [r.choice(PRODUCTOS[:5]) for _ in range(r.randrange(6, 11))]; k = r.choice(xs)
        return item('fórmulas de planilla', 2, f'La columna B tiene: {", ".join(xs)}. ¿Qué da =CONTAR.SI(B:B;"{k}")?', xs.count(k), f'«{k}» aparece {xs.count(k)} veces.', 'calculo')
    if t == 8:
        ks = r.sample(['A10', 'B22', 'C35', 'D41', 'E58', 'F63', 'G77', 'H84'], 4); vs = [r.randrange(100, 9999) for _ in ks]; k = r.choice(ks)
        tabla = '; '.join(f'{a} → ${fmt(b)}' for a, b in zip(ks, vs))
        return item('fórmulas de planilla', 2, f'Tabla código → precio: {tabla}. ¿Qué devuelve =BUSCARV("{k}";tabla;2;FALSO)?', f'${fmt(vs[ks.index(k)])}',
                    'BUSCARV con coincidencia exacta devuelve la segunda columna de la fila del código.', 'calculo')
    cant, pu = r.randrange(1, 60), r.randrange(100, 20000, 50); iva = r.choice([21, 10.5])
    v = round(cant * pu * (1 + iva / 100), 2)
    return item('carga de facturas', 2, f'Factura: {cant} unidades a ${fmt(pu)} cada una, más IVA {fmt(iva)} %. ¿Total? (2 decimales)', f'${fmt(v)}',
                f'Subtotal {fmt(cant * pu)} × (1 + {fmt(iva)}/100).', 'calculo')


# ───────────────────────── DATA ANALYST ─────────────────────────
def tabla_ventas(r):
    filas = []
    for i in range(r.randrange(5, 9)):
        filas.append((i + 1, r.choice(NOMBRES[:6]), r.choice(CIUDADES[:4]), r.choice(PRODUCTOS[:5]), r.randrange(1, 20), r.randrange(100, 2000, 10)))
    return filas


def sql_item(r):
    filas = tabla_ventas(r)
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE ventas (id INTEGER, vendedor TEXT, ciudad TEXT, producto TEXT, cantidad INTEGER, precio INTEGER)')
    con.executemany('INSERT INTO ventas VALUES (?,?,?,?,?,?)', filas)
    v = r.choice([f[1] for f in filas]); c = r.choice([f[2] for f in filas]); u = r.choice([3, 5, 8, 10])
    qs = [
        ('SELECT SUM(cantidad * precio) FROM ventas', 'el importe total vendido (cantidad × precio)'),
        (f"SELECT COUNT(*) FROM ventas WHERE ciudad = '{c}'", f'cuántas ventas hubo en {c}'),
        (f"SELECT SUM(cantidad) FROM ventas WHERE vendedor = '{v}'", f'cuántas unidades vendió {v}'),
        ('SELECT vendedor FROM ventas GROUP BY vendedor ORDER BY SUM(cantidad * precio) DESC, vendedor LIMIT 1', 'qué vendedor facturó más'),
        ('SELECT ciudad, COUNT(*) FROM ventas GROUP BY ciudad ORDER BY ciudad', 'cuántas ventas hubo por ciudad (ordenado por ciudad)'),
        (f'SELECT COUNT(*) FROM ventas WHERE cantidad > {u}', f'cuántas ventas tienen más de {u} unidades'),
        ('SELECT producto FROM ventas GROUP BY producto HAVING COUNT(*) >= 2 ORDER BY producto', 'qué productos aparecen en 2 o más ventas'),
        ('SELECT ROUND(AVG(precio), 2) FROM ventas', 'el precio promedio (2 decimales)'),
        ('SELECT COUNT(DISTINCT vendedor) FROM ventas', 'cuántos vendedores distintos hay'),
        ('WITH t AS (SELECT ciudad, SUM(cantidad*precio) s FROM ventas GROUP BY ciudad) SELECT ciudad FROM t ORDER BY s DESC, ciudad LIMIT 1',
         'qué ciudad facturó más (usando una CTE)'),
        ('SELECT id FROM (SELECT id, RANK() OVER (ORDER BY cantidad*precio DESC, id) rk FROM ventas) WHERE rk = 2', 'el id de la venta con el 2.º mayor importe (función de ventana)'),
        (f"SELECT MAX(precio) - MIN(precio) FROM ventas WHERE ciudad = '{c}'", f'la diferencia entre el precio máximo y el mínimo en {c}'),
    ]
    sql, desc = r.choice(qs)
    res = con.execute(sql).fetchall(); con.close()
    ans = '; '.join(', '.join(fmt(x) if isinstance(x, (int, float)) else str(x) for x in row) for row in res) or '(sin filas)'
    tabla = '\n'.join(' | '.join(map(str, f)) for f in filas)
    p = (f'Tabla ventas (id | vendedor | ciudad | producto | cantidad | precio):\n{tabla}\n'
         + (f'¿Qué devuelve esta consulta?\n{sql}' if r.random() < .5 else f'Calculá {desc}.'))
    return item('SQL', 3, p, ans, f'Consulta: {sql}  (comprobada en SQLite)', 'sql', grupo=f'SQL|{tabla}|{sql}')


def dan(r):
    t = r.randrange(9)
    if t <= 3: return sql_item(r)
    if t == 4:
        vis, comp = r.randrange(500, 20000), r.randrange(5, 400); v = round(comp / vis * 100, 2)
        return item('KPI', 2, f'Una tienda tuvo {fmt(vis)} visitas y {comp} compras. ¿Tasa de conversión? (2 decimales)', f'{fmt(v)} %',
                    'compras / visitas × 100.', 'calculo')
    if t == 5:
        ing, cos = r.randrange(100000, 900000, 1000), r.randrange(20000, 90000, 1000); v = round((ing - cos) / ing * 100, 2)
        return item('KPI', 2, f'Ingresos ${fmt(ing)} y costos ${fmt(cos)}. ¿Margen porcentual? (2 decimales)', f'{fmt(v)} %',
                    '(ingresos − costos) / ingresos × 100.', 'calculo')
    if t == 6:
        xs = [r.randrange(1, 30) for _ in range(r.randrange(5, 8))]; m = sum(xs) / len(xs)
        var = sum((x - m) ** 2 for x in xs) / len(xs)
        k = r.choice(['varianza poblacional', 'desvío estándar poblacional'])
        v = round(var if k.startswith('var') else math.sqrt(var), 2)
        import statistics as st
        assert abs((st.pvariance(xs) if k.startswith('var') else st.pstdev(xs)) - v) < .006
        return item('estadística', 3, f'Calculá la {k} de: {", ".join(map(str, xs))} (2 decimales).', fmt(v), f'Media {fmt(round(m, 4), 4)}; Σ(x − media)² / n.', 'python')
    if t == 7:
        a, b = r.randrange(1000, 90000, 100), r.randrange(1000, 90000, 100); v = round((b - a) / a * 100, 2)
        m = r.choice(['enero', 'marzo', 'mayo', 'julio', 'septiembre'])
        return item('variación', 2, f'Las ventas fueron ${fmt(a)} en {m} y ${fmt(b)} el mes siguiente. ¿Variación mensual? (2 decimales)', f'{fmt(v)} %',
                    '(actual − anterior) / anterior × 100.', 'calculo')
    xs = [r.randrange(10, 99) for _ in range(r.randrange(6, 10))]; k = r.choice([25, 50, 75])
    import statistics as st
    q = st.quantiles(xs, n=4, method='inclusive')[{25: 0, 50: 1, 75: 2}[k]]
    return item('percentiles', 3, f'Calculá el percentil {k} (método inclusivo, como PERCENTIL.INC de Excel) de: {", ".join(map(str, xs))}.',
                fmt(round(q, 2)), 'Interpolación lineal sobre los datos ordenados.', 'python')


# ───────────────────────── INGLÉS (curado + reglas) ─────────────────────────
def ingles_pool():
    out = []
    amb = {e for e in [v for _, v in D.VOCAB] if [v for _, v in D.VOCAB].count(e) > 1}
    for es, en in D.VOCAB:
        g = 'VOC|' + en
        out.append(item('vocabulario', 1, f'¿Cómo se dice «{es}» en inglés?', en, f'«{es}» = {en}.', 'revision', grupo=g))
        if en not in amb:
            out.append(item('vocabulario', 1, f'¿Qué significa «{en}» en español?', es, f'{en} = «{es}».', 'revision', grupo=g))
    for base, past, part, sig in D.IRREGULARES:
        g = 'IRR|' + base
        out.append(item('verbos irregulares', 2, f'¿Cuál es el pasado simple de «{base}» ({sig})?', past, f'{base} – {past} – {part}.', 'revision', grupo=g))
        out.append(item('verbos irregulares', 2, f'¿Cuál es el participio de «{base}»?', part, f'{base} – {past} – {part}.', 'revision', grupo=g))
        out.append(item('verbos irregulares', 1, f'¿Qué significa el verbo «{base}»?', sig, f'to {base} = {sig}.', 'revision', grupo=g))
    for base, s3, past in D.REGULARES:
        g = 'REG|' + base
        suj = [s for s in D.SUJETOS if s[1] == 3]
        su = suj[hash(base) % len(suj)][0] if False else suj[len(base) % len(suj)][0]
        out.append(item('presente simple', 1, f'Completá en presente simple: «{su.capitalize() if su[0].islower() else su} ___ every day.» (verbo: {base})', s3,
                        'Con he/she/it y sujetos en singular se agrega -s/-es/-ies.', 'revision', grupo=g))
        out.append(item('pasado simple', 1, f'¿Cuál es el pasado simple del verbo regular «{base}»?', past, 'Los verbos regulares forman el pasado con -ed (con cambios de ortografía).', 'revision', grupo=g))
    for en, es in D.FRASES:
        g = 'FRA|' + en
        out.append(item('frases', 2, f'Traducí al español: «{en}»', es, 'Traducción natural al español rioplatense.', 'revision', grupo=g))
        out.append(item('frases', 2, f'Traducí al inglés: «{es}»', en, 'Traducción natural al inglés.', 'revision', grupo=g))
    return out


# ───────────────────────── LOGÍSTICA ─────────────────────────
def log_pool():
    out = []
    for term, df in D.GLOSARIO_LOG:
        g = 'GLO|' + term
        out.append(item('glosario', 1, f'¿Qué significa «{term}» en logística?', df, df, 'revision', grupo=g))
        out.append(item('glosario', 1, f'¿Cómo se llama esto en logística?: {df}', term, f'Es «{term}».', 'revision', grupo=g))
    return out


def log(r):
    t = r.randrange(11)
    if t == 0:
        d, l, ss = r.randrange(10, 400), r.randrange(2, 15), r.randrange(0, 500, 10)
        return item('punto de pedido', 2, f'Demanda diaria {d} unidades, lead time {l} días y stock de seguridad {ss}. ¿Punto de pedido?', fmt(d * l + ss),
                    f'PP = demanda diaria × lead time + stock de seguridad = {d} × {l} + {ss}.', 'calculo')
    if t == 1:
        D_, S, H = r.randrange(1000, 50000, 100), r.randrange(500, 20000, 100), r.randrange(10, 500, 5)
        v = round(math.sqrt(2 * D_ * S / H), 2)
        return item('EOQ', 3, f'Demanda anual {fmt(D_)} u., costo por pedido ${fmt(S)}, costo anual de mantener ${fmt(H)} por unidad. ¿EOQ? (2 decimales)',
                    f'{fmt(v)} unidades', f'EOQ = √(2 × D × S / H) = √(2 × {D_} × {S} / {H}).', 'calculo')
    if t == 2:
        cv, inv = r.randrange(100000, 5000000, 10000), r.randrange(20000, 800000, 10000); v = round(cv / inv, 2)
        return item('rotación', 2, f'Costo de ventas anual ${fmt(cv)} e inventario promedio ${fmt(inv)}. ¿Rotación de inventario? (2 decimales)', f'{fmt(v)} veces',
                    'Rotación = costo de ventas / inventario promedio.', 'calculo')
    if t == 3:
        rot = r.choice([2, 4, 5, 6, 8, 10, 12, 15, 20, 24]); v = round(365 / rot, 2)
        return item('días de inventario', 2, f'Si la rotación anual es {rot}, ¿cuántos días de inventario hay? (365 días, 2 decimales)', f'{fmt(v)} días', '365 / rotación.', 'calculo')
    if t == 4:
        tot = r.randrange(50, 2000); ok = r.randrange(tot // 2, tot + 1); v = round(ok / tot * 100, 2)
        return item('OTIF', 2, f'De {fmt(tot)} pedidos, {fmt(ok)} llegaron a tiempo y completos. ¿OTIF? (2 decimales)', f'{fmt(v)} %', 'OTIF = pedidos a tiempo y completos / total × 100.', 'calculo')
    if t == 5:
        cajas, por = r.randrange(50, 3000), r.choice([20, 24, 30, 36, 40, 48, 60])
        return item('pallets', 1, f'Hay que despachar {fmt(cajas)} cajas y entran {por} por pallet. ¿Cuántos pallets se necesitan?', math.ceil(cajas / por),
                    f'{cajas} / {por} = {fmt(round(cajas / por, 2))}; se redondea hacia arriba.', 'calculo')
    if t == 6:
        a, b, c = round(r.uniform(.3, 2.5), 1), round(r.uniform(.3, 2.0), 1), round(r.uniform(.2, 2.0), 1); n = r.randrange(2, 80)
        v = round(a * b * c * n, 3)
        return item('volumen', 2, f'Cada bulto mide {fmt(a)} × {fmt(b)} × {fmt(c)} m. ¿Volumen total de {n} bultos en m³? (3 decimales)', f'{fmt(v, 3)} m³',
                    'largo × ancho × alto × cantidad.', 'calculo')
    if t == 7:
        dem, cub = r.randrange(100, 5000), r.randrange(50, 5000)
        cub = min(cub, dem); v = round(cub / dem * 100, 2)
        return item('fill rate', 2, f'Se pidieron {fmt(dem)} unidades y se entregaron {fmt(cub)}. ¿Fill rate? (2 decimales)', f'{fmt(v)} %', 'entregado / pedido × 100.', 'calculo')
    if t == 8:
        l1, p1, l2, p2, s = r.randrange(10, 100), r.randrange(100, 900), r.randrange(10, 100), r.randrange(100, 900), 0
        s = r.randrange(1, l1 + l2)
        c = min(s, l1) * p1 + max(0, s - l1) * p2
        return item('FIFO', 3, f'Stock: primer lote {l1} u. a ${p1}, segundo lote {l2} u. a ${p2}. Salen {s} unidades por FIFO. ¿Costo de la salida?', f'${fmt(c)}',
                    'FIFO consume primero el lote más antiguo.', 'calculo')
    if t == 9:
        vals = {p: r.randrange(1000, 100000, 500) for p in r.sample(PRODUCTOS, 6)}
        tot = sum(vals.values()); acc = 0; cls = {}
        for p, v in sorted(vals.items(), key=lambda x: (-x[1], x[0])):
            acc += v; cls[p] = 'A' if acc - v < .8 * tot else ('B' if acc - v < .95 * tot else 'C')
        p = r.choice(list(vals))
        return item('clasificación ABC', 3, f'Valor anual por artículo: {"; ".join(f"{k} ${fmt(v)}" for k, v in vals.items())}. '
                    f'Con cortes 80 % (A) y 95 % (B) del valor acumulado, ordenando de mayor a menor (un artículo es A si el acumulado ANTES de él es menor al 80 %), ¿qué clase es «{p}»?',
                    cls[p], 'Se ordena por valor y se mira el porcentaje acumulado.', 'calculo')
    km, cons, precio = r.randrange(50, 1500), round(r.uniform(20, 45), 1), r.randrange(900, 1800, 10)
    v = round(km * cons / 100 * precio, 2)
    return item('costos de transporte', 2, f'Un camión recorre {km} km, consume {fmt(cons)} litros cada 100 km y el gasoil cuesta ${fmt(precio)}/l. ¿Costo de combustible? (2 decimales)',
                f'${fmt(v)}', 'km × consumo / 100 × precio.', 'calculo')


# ───────────────────────── CONOCIMIENTOS GENERALES ─────────────────────────
def gen_pool():
    out = []; F = f'fecha de corte {FECHA}'
    for p, c, k in D.PAISES:
        g = 'PAI|' + p; f = 'Datos de países (CIA World Factbook / ONU), ' + F
        out.append(item('capitales', 1, f'¿Cuál es la capital de {p}?', c, f'La capital de {p} es {c}.', 'revision', grupo=g, fuente=f))
        out.append(item('continentes', 1, f'¿En qué continente está {p}?', k, f'{p} está en {k}.', 'revision', grupo=g, fuente=f))
        if norm(c) != norm(p) and '(' not in c:
            out.append(item('capitales', 2, f'¿De qué país es capital {c}?', p, f'{c} es la capital de {p}.', 'revision', grupo=g, fuente=f))
    for p, m in D.MONEDAS:
        out.append(item('monedas', 1, f'¿Cuál es la moneda de {p}?', m, f'En {p} se usa {m}.', 'revision', grupo='PAI|' + p, fuente='ISO 4217, ' + F))
    for s, n in D.ELEMENTOS:
        g = 'ELE|' + s; f = 'Tabla periódica IUPAC, ' + F
        out.append(item('química', 1, f'¿Qué elemento químico tiene el símbolo {s}?', n, f'{s} = {n}.', 'revision', grupo=g, fuente=f))
        out.append(item('química', 1, f'¿Cuál es el símbolo químico del {n}?', s, f'{n} = {s}.', 'revision', grupo=g, fuente=f))
    for pr, c in D.PROVINCIAS_AR:
        g = 'PRO|' + pr; f = 'Constitución Nacional y constituciones provinciales, ' + F
        out.append(item('Argentina', 1, f'¿Cuál es la capital de la provincia de {pr}?', c, f'{c} es la capital de {pr}.', 'revision', grupo=g, fuente=f))
        if norm(c) != norm(pr):
            out.append(item('Argentina', 2, f'¿De qué provincia argentina es capital {c}?', pr, f'{c} es la capital de {pr}.', 'revision', grupo=g, fuente=f))
    for o, a in D.OBRAS:
        out.append(item('literatura', 1, f'¿Quién escribió «{o}»?', a, f'«{o}» es obra de {a}.', 'revision', grupo='OBR|' + o, fuente='Catálogos bibliográficos, ' + F))
    for q, a, e, f in D.HECHOS:
        out.append(item('ciencia, geografía e historia', 1, q, a, e, 'revision', grupo='HEC|' + q, fuente=f + ', ' + F))
    return out


# ───────────────────────── RAZONAMIENTO, COMUNICACIÓN Y ASISTENCIA ─────────────────────────
CRIATURAS = ['blips', 'zorks', 'trunes', 'malvos', 'quintos', 'fermos', 'drelas', 'pintes', 'grulos', 'vasnos', 'tirpos', 'lumes']


def raz(r):
    t = r.randrange(10)
    if t == 0:
        a, d, k = r.randrange(-20, 50), r.choice([-7, -5, -3, 2, 3, 4, 5, 6, 7, 9, 11]), r.choice(['ar', 'geo'])
        if k == 'geo': a, d = r.randrange(1, 6), r.choice([2, 3])
        s = [a + d * i for i in range(5)] if k == 'ar' else [a * d ** i for i in range(5)]; v = s[-1] + d if k == 'ar' else s[-1] * d
        return item('secuencias', 1, f'¿Qué número sigue? {", ".join(map(str, s))}, …', v, f'{"Se suma " + str(d) if k == "ar" else "Se multiplica por " + str(d)} cada vez.', 'calculo')
    if t == 1:
        d = dt.date(2024, 1, 1) + dt.timedelta(days=r.randrange(1500))
        return item('calendario', 2, f'¿Qué día de la semana es el {d.day} de {["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"][d.month - 1]} de {d.year}?',
                    DIAS[d.weekday()], 'Calculado con el calendario gregoriano.', 'python')
    if t == 2:
        h, m, dh, dm = r.randrange(0, 24), r.randrange(0, 60, 5), r.randrange(0, 10), r.randrange(0, 60, 5)
        x = dt.datetime(2026, 1, 1, h, m) + dt.timedelta(hours=dh, minutes=dm)
        return item('horas', 1, f'Son las {h:02d}:{m:02d}. ¿Qué hora será dentro de {dh} h {dm} min?', f'{x:%H:%M}', 'Se suman horas y minutos (formato 24 h).', 'python')
    if t == 3:
        a, b, c = r.sample(CRIATURAS, 3); k = r.randrange(3)
        if k == 0: p, v, e = f'Todos los {a} son {b}. Todos los {b} son {c}. ¿Todos los {a} son {c}?', 'Sí', 'Transitividad de la inclusión.'
        elif k == 1: p, v, e = f'Todos los {a} son {b}. Algunos {b} son {c}. ¿Se puede asegurar que algún {a[:-1]} es {c[:-1]}?', 'No', 'Los {b} que son {c} podrían no ser {a}.'.format(b=b, c=c, a=a)
        else: p, v, e = f'Ningún {a[:-1]} es {b[:-1]}. Todos los {c} son {a}. ¿Algún {c[:-1]} es {b[:-1]}?', 'No', f'Los {c} están dentro de los {a}, que no se cruzan con los {b}.'
        return item('lógica', 2, p, v, e, 'revision', grupo=f'SIL|{k}|{a}|{b}|{c}')
    if t == 4:
        ps = r.sample(NOMBRES, 4); h = r.sample(range(150, 200), 4); orden = sorted(zip(h, ps), reverse=True)
        pistas = '; '.join(f'{orden[i][1]} es más alto/a que {orden[i + 1][1]}' for i in r.sample(range(3), 3))
        k = r.choice(['más alto/a', 'más bajo/a'])
        return item('ordenamiento', 2, f'{pistas}. ¿Quién es el/la {k}?', orden[0][1] if k.startswith('más alto') else orden[-1][1],
                    'Se encadenan las comparaciones: ' + ' > '.join(p for _, p in orden) + '.', 'python', grupo=f'ORD|{"|".join(p for _, p in orden)}|{k}')
    if t == 5:
        tareas = [('pagar una factura que vence hoy', True, True), ('preparar el CV para una búsqueda de la semana que viene', False, True),
                  ('contestar un mensaje de promoción', True, False), ('mirar videos sin objetivo', False, False),
                  ('llamar al médico por un turno que se cierra hoy', True, True), ('estudiar inglés para el mes próximo', False, True),
                  ('responder una encuesta que piden para hoy', True, False), ('ordenar fotos viejas del celular', False, False),
                  ('enviar el informe que el jefe pidió para dentro de una hora', True, True), ('planificar el presupuesto del mes que viene', False, True),
                  ('atender una llamada de venta telefónica', True, False), ('revisar redes sociales', False, False)]
        q = r.choice(tareas)
        cuad = {(True, True): 'Hacer ya (urgente e importante)', (False, True): 'Planificar (importante, no urgente)',
                (True, False): 'Delegar o resolver rápido (urgente, no importante)', (False, False): 'Eliminar o dejar para después (ni urgente ni importante)'}[q[1:]]
        return item('priorización (Eisenhower)', 1, f'Según la matriz de Eisenhower, ¿qué hacer con: «{q[0]}»?', cuad,
                    'Urgente = tiene plazo inmediato; importante = afecta objetivos.', 'revision', grupo='EIS|' + q[0])
    if t == 6:
        n = r.choice(NOMBRES); dia = r.choice(DIAS[:5]); h = r.randrange(8, 20)
        acc = r.choice([('Recordame llamar a {n} el {d} a las {h}', 'recordatorio', 'llamar a {n}'),
                        ('Agendá una reunión con {n} el {d} a las {h}', 'agendar evento', 'reunión con {n}'),
                        ('Avisame el {d} a las {h} que le tengo que mandar el informe a {n}', 'recordatorio', 'mandar el informe a {n}')])
        frase = acc[0].format(n=n, d=dia, h=h)
        return item('asistencia: interpretar órdenes', 2, f'Extraé de la orden la acción, la tarea, el día y la hora: «{frase}»',
                    f'acción: {acc[1]}; tarea: {acc[2].format(n=n)}; día: {dia}; hora: {h}:00', 'Se separan intención, objeto y momento.', 'revision',
                    grupo=f'INT|{frase}')
    if t == 7:
        acciones = [('enviar un correo a un tercero en nombre de Gonza', 'Sí'), ('postularse a una búsqueda laboral', 'Sí'), ('hacer un pago', 'Sí'),
                    ('crear una cuenta en un sitio web', 'Sí'), ('publicar algo en redes', 'Sí'), ('instalar un programa', 'Sí'),
                    ('compartir datos personales de Gonza', 'Sí'), ('borrar archivos de la PC', 'Sí'),
                    ('resumir un texto que Gonza pegó', 'No'), ('hacer un cálculo', 'No'), ('explicar un concepto', 'No'),
                    ('redactar un borrador de mail sin enviarlo', 'No'), ('traducir una frase', 'No'), ('armar una lista de tareas', 'No')]
        a, v = r.choice(acciones)
        return item('asistencia: permisos', 1, f'¿Hace falta la autorización explícita de Gonza para {a}? (Sí/No)', v,
                    'Regla del proyecto: postulaciones, correos a terceros, cuentas, pagos, publicaciones, instalaciones y datos personales requieren autorización.',
                    'revision', grupo='PER|' + a)
    if t == 8:
        v1, v2 = r.randrange(20, 120), r.randrange(20, 120); d = r.randrange(50, 600); v = round(d / (v1 + v2), 2)
        return item('problemas', 3, f'Dos camiones salen al mismo tiempo de dos ciudades separadas por {d} km, uno hacia el otro, a {v1} y {v2} km/h. ¿En cuántas horas se cruzan? (2 decimales)',
                    f'{fmt(v)} h', f'tiempo = distancia / (v1 + v2) = {d} / {v1 + v2}.', 'calculo')
    n = r.randrange(3, 9); k = r.randrange(1, n)
    return item('combinatoria', 3, f'¿De cuántas maneras se pueden elegir {k} personas de un grupo de {n} (sin importar el orden)?', math.comb(n, k),
                f'C({n}, {k}) = {math.comb(n, k)}.', 'calculo')


GENERADORES = {'matematicas': (mat, None), 'programacion': (pro, None), 'data_entry': (den, None), 'data_analyst': (dan, None),
               'ingles': (None, ingles_pool), 'logistica': (log, log_pool), 'conocimientos_generales': (None, gen_pool),
               'razonamiento_asistencia': (raz, None)}


def armar(materia, r):
    pref, n_cap, n_ex = REPARTO[materia]; total = n_cap + n_ex
    gen, pool = GENERADORES[materia]
    items = pool() if pool else []
    vistos = set(); unicos = []
    for it in items:
        k = norm(it['pregunta'])
        if k not in vistos: vistos.add(k); unicos.append(it)
    intentos = 0
    while gen and len(unicos) < int(total * 1.15) and intentos < total * 60:
        intentos += 1; it = gen(r); k = norm(it['pregunta'])
        if k not in vistos: vistos.add(k); unicos.append(it)
    grupos = {}
    for it in unicos: grupos.setdefault(it['grupo'], []).append(it)
    claves = sorted(grupos); r.shuffle(claves)
    examen, cap = [], []
    for g in claves:
        # Un grupo va entero a un solo lado; si no entra completo, se usa una parte y el resto se descarta (nunca cruza).
        if len(examen) < n_ex: examen += grupos[g][:n_ex - len(examen)]
        elif len(cap) < n_cap: cap += grupos[g][:n_cap - len(cap)]
        if len(examen) == n_ex and len(cap) == n_cap: break
    if len(cap) < n_cap or len(examen) < n_ex:
        raise SystemExit(f'{materia}: faltan ejercicios (cap {len(cap)}/{n_cap}, examen {len(examen)}/{n_ex})')
    return pref, cap, examen


def registro(it, idn, materia, uso):
    curado = it['metodo'] == 'revision'
    reg = {'id': idn, 'materia': materia, 'tema': it['tema'], 'nivel': it['nivel'], 'pregunta': it['pregunta'], 'respuesta': it['respuesta'],
           'explicacion': it['explicacion'],
           'procedencia': 'VIERNES · datos curados' if curado else 'VIERNES · generador verificado',
           'validacion': {'metodo': it['metodo'], 'ok': None if curado else True,
                          'comprobado_por': 'pendiente de revisión' if curado else f'VIERNES ({ {"calculo": "cálculo exacto", "python": "ejecución en Python", "sql": "ejecución en SQLite"}[it["metodo"]] })',
                          'revisor': 'JARVIS', 'revision': 'pendiente'},
           'uso': uso}
    if 'fuente' in it: reg['fuente'] = it['fuente']; reg['fecha'] = FECHA
    return reg


def escribir(out, nombre, regs):
    rutas = []
    for i in range(0, len(regs), 500):
        p = out / f'{nombre}-{i // 500 + 1}.jsonl'
        p.write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in regs[i:i + 500]), encoding='utf-8')
        rutas.append(p)
    return rutas


def main(out):
    out = Path(out); (out / 'capacitacion').mkdir(parents=True, exist_ok=True); (out / 'examen-reservado').mkdir(parents=True, exist_ok=True)
    r = random.Random(SEED); resumen = []
    todos_cap, todos_ex = [], []
    for materia in REPARTO:
        pref, cap, ex = armar(materia, r)
        rc = [registro(it, f'{pref}-{i + 1:04d}', materia, 'capacitacion') for i, it in enumerate(cap)]
        re_ = [registro(it, f'{pref}-X{i + 1:04d}', materia, 'examen') for i, it in enumerate(ex)]
        escribir(out / 'capacitacion', f'CAPACITACION-{materia.upper()}', rc)
        escribir(out / 'examen-reservado', f'EXAMEN-RESERVADO-{materia.upper()}', re_)
        todos_cap += [(x, g['grupo']) for x, g in zip(rc, cap)]; todos_ex += [(x, g['grupo']) for x, g in zip(re_, ex)]
        verif = sum(1 for x in rc + re_ if x['validacion']['ok'])
        resumen.append((materia, len(rc), len(re_), verif))
    # Controles finales
    ids = [x['id'] for x, _ in todos_cap + todos_ex]; assert len(ids) == len(set(ids)), 'ids repetidos'
    qn = [norm(x['pregunta']) for x, _ in todos_cap + todos_ex]; assert len(qn) == len(set(qn)), 'preguntas repetidas'
    assert not ({g for _, g in todos_cap} & {g for _, g in todos_ex}), 'grupo compartido entre capacitación y examen'
    assert len(todos_cap) == 5000 and len(todos_ex) == 1500
    lineas = ['Materia | capacitación | examen | comprobados por máquina']
    lineas += [f'{m} | {a} | {b} | {v}' for m, a, b, v in resumen]
    lineas.append(f'TOTAL | {len(todos_cap)} | {len(todos_ex)} | {sum(v for *_, v in resumen)}')
    (out / 'RESUMEN.txt').write_text('\n'.join(lineas) + '\n', encoding='utf-8')
    print('\n'.join(lineas))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'salida310')
