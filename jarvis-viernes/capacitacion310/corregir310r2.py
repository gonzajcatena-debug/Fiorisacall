"""3.1.0-R2 (V.I.E.R.N.E.S.): corrige la entrega R1 de los 6.500 ejercicios según la auditoría de JARVIS (mensaje 116).

La R1 no se pisa: este script lee la carpeta R1 (la de generar310.py) y escribe una carpeta R2 nueva.
  1. Examen: se reemplaza parte del examen calculable por ejercicios de ESTRUCTURA NUEVA (plantillas que no existen en la
     capacitación). Cada ítem de examen lleva examen_tipo: «transferencia» (misma estructura, datos nuevos),
     «estructura_nueva» o «dato_nuevo» (curados: entidad que no está en la capacitación). Se reportan aparte.
  2. Correcciones editoriales: GEN Ohm (tema excluido) reemplazado; watt en contexto no eléctrico; bisiesto, célula
     somática nucleada y Egipto con su matiz.
  3. Inglés: respuestas_aceptables y criterio de corrección (no penalizar traducciones naturales equivalentes).
  4. Conocimientos generales: fuente_url concreta en respuestas ambiguas o que pueden cambiar.
Uso: py -3 corregir310r2.py <carpeta_R1> <carpeta_R2>
"""
import json, math, random, sqlite3, sys
from fractions import Fraction
from pathlib import Path
import datetime as dt

from generar310 import fmt, norm, item, run_py, registro, escribir, tabla_ventas, NOMBRES, APELLIDOS, PRODUCTOS, CIUDADES, DIAS, FECHA

SEED = 3102
# Cuántos ítems de examen calculables se reemplazan por estructura nueva, por materia.
NUEVOS = {'programacion': 105, 'data_analyst': 90, 'matematicas': 60, 'data_entry': 40, 'logistica': 60, 'razonamiento_asistencia': 60}
PREF = {'matematicas': 'MAT', 'programacion': 'PRO', 'data_entry': 'DEN', 'data_analyst': 'DAN', 'ingles': 'ING', 'logistica': 'LOG',
        'conocimientos_generales': 'GEN', 'razonamiento_asistencia': 'RAZ'}


# ───────── Plantillas de ESTRUCTURA NUEVA (solo examen) ─────────
def pro_n(r):
    a, b, c = r.randrange(2, 20), r.randrange(2, 20), r.randrange(2, 9)
    xs = [r.randrange(1, 30) for _ in range(6)]
    t = r.randrange(15)
    code = [
        f'n = 0\nwhile True:\n    n += {c}\n    if n > {a * 3}:\n        break\nprint(n)',
        f'c = 0\nfor i in range({c}):\n    for j in range({b % 5 + 2}):\n        c += 1\nprint(c)',
        f'd = {{x: x * {c} for x in range(1, {c % 4 + 3})}}\nprint(d)',
        f't = "{r.choice(["banana", "remito remitido", "pallet al pallet", "factura facturada", "anana"])}"\nprint(t.count("{r.choice(["a", "e", "i", "o"])}"), t.replace(" ", "_"))',
        f'datos = {xs}\nfor i, v in enumerate(datos):\n    if v > {b}:\n        print(i, v)\n        break\nelse:\n    print("ninguno")',
        f'a = {xs[:3]}\nb = {xs[3:]}\nprint([x + y for x, y in zip(a, b)])',
        f'a = set({xs})\nb = set({[r.randrange(1, 30) for _ in range(6)]})\nprint(sorted(a & b), len(a | b))',
        f'def div(x, y):\n    try:\n        return x // y\n    except ZeroDivisionError:\n        return "error"\nprint(div({a * c}, {c}), div({a}, 0))',
        f'datos = {xs}\nprint(datos[::{c % 3 + 2}], datos[-2:])',
        f'items = {[(p, r.randrange(1, 50)) for p in r.sample(PRODUCTOS, 4)]}\nprint([p for p, q in sorted(items, key=lambda t: t[1])])',
        f'def precio(base, iva={r.choice([21, 10.5])}):\n    return round(base * (1 + iva / 100), 2)\nprint(precio({a * 100}), precio({b * 100}, 0))',
        f'v = {a * 1234.567:.3f}\nprint(f"{{v:.2f}}", f"{{v:,.0f}}")',
        f'def fib(n):\n    return n if n < 2 else fib(n - 1) + fib(n - 2)\nprint([fib(i) for i in range({c + 2})])',
        f'datos = {xs}\nprint(any(x > {b + 10} for x in datos), all(x > {c - 1} for x in datos))',
        f'print(list(map(lambda x: x % {c}, {xs})))',
    ][t]
    return item('¿qué imprime? (estructura nueva)', 3, f'¿Qué imprime este código de Python?\n{code}', run_py(code), 'Resultado obtenido ejecutando el código con Python 3.', 'python')


def dan_n(r):
    if r.random() < .67:
        filas = tabla_ventas(r)
        con = sqlite3.connect(':memory:')
        con.execute('CREATE TABLE ventas (id INTEGER, vendedor TEXT, ciudad TEXT, producto TEXT, cantidad INTEGER, precio INTEGER)')
        con.executemany('INSERT INTO ventas VALUES (?,?,?,?,?,?)', filas)
        u = r.choice([500, 800, 1000, 1200]); c = r.choice([f[2] for f in filas]); p = r.choice([f[3] for f in filas])
        qs = [
            (f"SELECT id, CASE WHEN precio >= {u} THEN 'alto' ELSE 'bajo' END FROM ventas ORDER BY id", f'clasificar cada venta como «alto» si el precio es ≥ {u} o «bajo» si no (por id)'),
            ('SELECT id FROM ventas WHERE precio > (SELECT AVG(precio) FROM ventas) ORDER BY id', 'los id de las ventas con precio mayor al promedio'),
            ('SELECT id, SUM(cantidad) OVER (PARTITION BY ciudad ORDER BY id) FROM ventas ORDER BY id', 'el acumulado de cantidad por ciudad, en orden de id (función de ventana con PARTITION BY)'),
            ('SELECT vendedor, ciudad, COUNT(*) FROM ventas GROUP BY vendedor, ciudad HAVING COUNT(*) > 1 ORDER BY vendedor, ciudad', 'qué combinaciones vendedor-ciudad tienen más de una venta'),
            ("SELECT COUNT(*) FROM ventas WHERE producto LIKE 'a%'", 'cuántas ventas son de productos que empiezan con «a»'),
            ('SELECT producto, MIN(precio) FROM ventas GROUP BY producto ORDER BY producto', 'el precio mínimo de cada producto'),
            ('SELECT id FROM ventas ORDER BY cantidad DESC, id LIMIT 2 OFFSET 1', 'los id del 2.º y 3.º puesto por cantidad'),
            (f"SELECT COUNT(*) FROM ventas WHERE ciudad IN ('{c}', 'Rosario') AND cantidad >= 5", f'cuántas ventas en {c} o Rosario tienen al menos 5 unidades'),
            (f'SELECT COUNT(*) FROM ventas WHERE precio BETWEEN {u - 300} AND {u + 300}', f'cuántas ventas tienen precio entre {u - 300} y {u + 300}'),
            (f"SELECT vendedor FROM ventas WHERE producto = '{p}' ORDER BY cantidad * precio DESC, vendedor LIMIT 1", f'quién hizo la venta de mayor importe de {p}'),
            ('SELECT id, cantidad - LAG(cantidad) OVER (ORDER BY id) FROM ventas ORDER BY id', 'la diferencia de cantidad con la venta anterior (LAG), por id'),
        ]
        sql, desc = r.choice(qs)
        res = con.execute(sql).fetchall(); con.close()
        ans = '; '.join(', '.join(fmt(x) if isinstance(x, (int, float)) else str(x) for x in row) for row in res) or '(sin filas)'
        tabla = '\n'.join(' | '.join(map(str, f)) for f in filas)
        pq = f'Tabla ventas (id | vendedor | ciudad | producto | cantidad | precio):\n{tabla}\n' + (f'¿Qué devuelve esta consulta?\n{sql}' if r.random() < .5 else f'Calculá {desc}.')
        return item('SQL (estructura nueva)', 3, pq, ans, f'Consulta: {sql}  (comprobada en SQLite)', 'sql', grupo=f'SQLN|{tabla}|{sql}')
    t = r.randrange(4)
    if t == 0:
        ps = [r.randrange(1, 10) for _ in range(4)]; ns = [r.randrange(50, 100) for _ in range(4)]
        v = round(sum(p * n for p, n in zip(ps, ns)) / sum(ps), 2)
        return item('promedio ponderado', 3, f'Notas {", ".join(map(str, ns))} con pesos {", ".join(map(str, ps))}. ¿Promedio ponderado? (2 decimales)', fmt(v), 'Σ(nota × peso) / Σpesos.', 'calculo')
    if t == 1:
        base = [r.randrange(1, 9) for _ in range(5)]; m = r.choice(base); xs = base + [m, m]; r.shuffle(xs)
        from collections import Counter
        c = Counter(xs); top = max(c.values()); modas = sorted(k for k, v in c.items() if v == top)
        return item('moda', 2, f'¿Cuál es la moda de: {", ".join(map(str, xs))}? (si hay varias, todas en orden)', ', '.join(map(str, modas)), 'Valor(es) que más se repite(n).', 'python')
    if t == 2:
        xs = [r.randrange(10, 99) for _ in range(6)]
        v = [round(sum(xs[i:i + 3]) / 3, 2) for i in range(4)]
        return item('promedio móvil', 3, f'Ventas semanales: {", ".join(map(str, xs))}. Calculá el promedio móvil de 3 semanas (2 decimales).', '; '.join(fmt(x) for x in v), 'Promedio de cada ventana de 3 valores consecutivos.', 'python')
    a, n = r.randrange(1000, 9000, 100), r.randrange(2, 6); b = round(a * r.uniform(1.1, 2.5))
    v = round(((b / a) ** (1 / n) - 1) * 100, 2)
    return item('crecimiento anual compuesto', 3, f'Las ventas pasaron de {fmt(a)} a {fmt(b)} en {n} años. ¿Tasa de crecimiento anual compuesta? (2 decimales)', f'{fmt(v)} %',
                '((final / inicial)^(1/n) − 1) × 100.', 'calculo')


def mat_n(r):
    t = r.randrange(7)
    if t == 0:
        p = r.choice([10, 20, 25, 50]); base = r.randrange(100, 9000, 20); final = base * (100 + p) // 100
        if base * (100 + p) % 100: return mat_n(r)
        return item('porcentaje inverso', 3, f'Después de un aumento del {p} %, un producto cuesta ${fmt(final)}. ¿Cuánto costaba antes?', f'${fmt(base)}', f'{fmt(final)} / (1 + {p}/100).', 'calculo')
    if t == 1:
        x, a, b = r.randrange(-10, 11), r.randrange(2, 8), r.randrange(-9, 10)
        return item('ecuaciones con paréntesis', 3, f'Resolvé: {a}(x {"+" if b >= 0 else "−"} {abs(b)}) = {a * (x + b)}', f'x = {x}', f'x {"+" if b >= 0 else "−"} {abs(b)} = {a * (x + b) // a}; x = {x}.', 'calculo')
    if t == 2:
        x1, x2 = r.randrange(-9, 10), r.randrange(-9, 10); s, p = -(x1 + x2), x1 * x2
        lo, hi = sorted((x1, x2))
        return item('ecuación cuadrática', 3, f'Resolvé: x² {"+" if s >= 0 else "−"} {abs(s)}x {"+" if p >= 0 else "−"} {abs(p)} = 0',
                    f'x = {lo}' if lo == hi else f'x = {lo} o x = {hi}', 'Por factorización o fórmula resolvente.', 'calculo')
    if t == 3:
        k = r.choice([1, 2, 3, 4, 5]); a, b = r.choice([(3, 4), (5, 12), (8, 15), (7, 24)])
        return item('Pitágoras', 2, f'Un triángulo rectángulo tiene catetos de {a * k} y {b * k} cm. ¿Cuánto mide la hipotenusa?', f'{fmt(math.hypot(a * k, b * k))} cm', 'h = √(a² + b²).', 'calculo')
    if t == 4:
        rr = r.randrange(1, 60)
        return item('perímetro del círculo', 2, f'¿Cuál es la longitud de una circunferencia de radio {rr} m? (π ≈ 3,14; 2 decimales)', f'{fmt(round(2 * 3.14 * rr, 2))} m', 'L = 2 × π × r.', 'calculo')
    if t == 5:
        p1, p2 = r.choice([10, 20, 25, 30]), r.choice([10, 20, 25, 50]); base = r.randrange(1000, 20000, 100)
        v = Fraction(base * (100 + p1) * (100 + p2), 10000)
        return item('aumentos sucesivos', 3, f'Un precio de ${fmt(base)} sube un {p1} % y después otro {p2} %. ¿Precio final?', f'${fmt(v)}', 'Se multiplica por (1 + p1) y por (1 + p2): no se suman los porcentajes.', 'calculo')
    l1, c1, l2, c2 = r.randrange(1, 20), r.randrange(100, 900, 10), r.randrange(1, 20), r.randrange(100, 900, 10)
    v = round((l1 * c1 + l2 * c2) / (l1 + l2), 2)
    return item('mezclas', 3, f'Se mezclan {l1} kg de café de ${c1}/kg con {l2} kg de ${c2}/kg. ¿Precio por kg de la mezcla? (2 decimales)', f'${fmt(v)}', 'Promedio ponderado por los kilos.', 'calculo')


def den_n(r):
    t = r.randrange(6); n, ap = r.choice(NOMBRES), r.choice(APELLIDOS)
    if t == 0:
        return item('formato de nombres', 2, f'Pasá «{n} {ap}» al formato «APELLIDO, Nombre».', f'{ap.upper()}, {n}', 'Apellido en mayúsculas, coma y nombre.', 'python', grupo=f'DENN0|{n}|{ap}')
    if t == 1:
        dom = r.choice(['correo.com.ar', 'empresa.com', 'proveedor.net', 'mail.org']); u = f'{norm(n)}.{norm(ap)}{r.randrange(1, 99)}'
        return item('extraer datos', 2, f'¿Cuál es el dominio del correo «{u}@{dom}»?', dom, 'Lo que está después de la @.', 'python')
    if t == 2:
        campos = [r.choice(['', n, ap, '', str(r.randrange(100)), '']) for _ in range(r.randrange(6, 10))]
        txt = ' | '.join(f'«{x}»' for x in campos)
        return item('control de calidad', 1, f'¿Cuántos campos vacíos hay en este registro? {txt}', campos.count(''), 'Se cuentan los campos sin texto.', 'python')
    if t == 3:
        v = round(r.uniform(10, 999999), 2)
        return item('formato de importes', 2, f'Escribí {v:.2f} (punto decimal) en formato argentino con 2 decimales y signo $.', '$ ' + f'{v:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.'),
                    'Miles con punto, decimales con coma.', 'python')
    if t == 4:
        x, lim = r.randrange(0, 200), r.randrange(50, 150)
        return item('fórmulas de planilla (SI)', 2, f'A1 vale {x}. ¿Qué da =SI(A1>={lim};"OK";"REVISAR")?', 'OK' if x >= lim else 'REVISAR', f'{x} {">=" if x >= lim else "<"} {lim}.', 'calculo')
    ps = [r.choice(PRODUCTOS[:4]) for _ in range(7)]; qs = [r.randrange(1, 50) for _ in ps]; k = r.choice(ps)
    return item('fórmulas de planilla (SUMAR.SI)', 3, f'A: {", ".join(ps)}. B: {", ".join(map(str, qs))}. ¿Qué da =SUMAR.SI(A:A;"{k}";B:B)?',
                sum(q for p, q in zip(ps, qs) if p == k), f'Se suman las cantidades de «{k}».', 'calculo')


def log_n(r):
    t = r.randrange(6)
    if t == 0:
        z = r.choice([(1.28, 90), (1.65, 95), (2.33, 99)]); s, l = r.randrange(5, 80), r.randrange(1, 16)
        v = round(z[0] * s * math.sqrt(l), 2)
        return item('stock de seguridad', 3, f'Nivel de servicio {z[1]} % (Z = {fmt(z[0])}), desvío de la demanda diaria {s} u., lead time {l} días. ¿Stock de seguridad? (2 decimales)',
                    f'{fmt(v)} unidades', 'SS = Z × σ × √L.', 'calculo')
    if t == 1:
        D_, Q, S, H = r.randrange(1000, 20000, 100), r.randrange(100, 2000, 50), r.randrange(500, 5000, 100), r.randrange(10, 200, 5)
        v = round(D_ / Q * S + Q / 2 * H, 2)
        return item('costo total de inventario', 3, f'Demanda anual {fmt(D_)}, pedidos de {fmt(Q)} u., costo por pedido ${fmt(S)}, mantener ${H} por u./año. ¿Costo anual de pedir + mantener? (2 decimales)',
                    f'${fmt(v)}', 'CT = (D/Q) × S + (Q/2) × H.', 'calculo')
    if t == 2:
        cap_p, cap_kg, kg = r.choice([24, 26, 28, 30, 33]), r.randrange(18000, 30001, 500), r.randrange(400, 1300, 50)
        v = min(cap_p, cap_kg // kg)
        return item('carga por peso y espacio', 3, f'Un camión admite {cap_p} pallets y {fmt(cap_kg)} kg. Cada pallet pesa {kg} kg. ¿Cuántos pallets se pueden cargar?', v,
                    f'Mínimo entre espacio ({cap_p}) y peso ({cap_kg} / {kg} = {cap_kg // kg}).', 'calculo')
    if t == 3:
        lineas, seg = r.randrange(20, 400), r.randrange(15, 120)
        v = round(lineas * seg / 3600, 2)
        return item('tiempo de picking', 2, f'Un operario arma {lineas} líneas de pedido a {seg} segundos por línea. ¿Cuántas horas tarda? (2 decimales)', f'{fmt(v)} h', 'líneas × segundos / 3600.', 'calculo')
    if t == 4:
        tot, oc = r.randrange(200, 5000), 0; oc = r.randrange(50, tot)
        return item('ocupación del depósito', 2, f'Un depósito tiene {fmt(tot)} posiciones y {fmt(oc)} ocupadas. ¿Porcentaje de ocupación? (2 decimales)', f'{fmt(round(oc / tot * 100, 2))} %', 'ocupadas / totales × 100.', 'calculo')
    l1, p1, l2, p2 = r.randrange(10, 100), r.randrange(100, 900), r.randrange(10, 100), r.randrange(100, 900)
    s = r.randrange(1, l1 + l2); c = min(s, l2) * p2 + max(0, s - l2) * p1
    return item('LIFO', 3, f'Stock: primer lote {l1} u. a ${p1}, segundo lote (más nuevo) {l2} u. a ${p2}. Salen {s} unidades por LIFO. ¿Costo de la salida?', f'${fmt(c)}',
                'LIFO consume primero el lote más nuevo.', 'calculo')


def raz_n(r):
    t = r.randrange(6)
    if t == 0:
        a = dt.date(2025, 1, 1) + dt.timedelta(days=r.randrange(700)); b = a + dt.timedelta(days=r.randrange(1, 200))
        return item('días entre fechas', 2, f'¿Cuántos días hay del {a:%d/%m/%Y} al {b:%d/%m/%Y}?', (b - a).days, 'Diferencia de fechas (sin contar el primer día).', 'python')
    if t == 1:
        a, s, m = r.randrange(1, 10), r.randrange(1, 6), r.choice([2, 3]); xs = [a]
        for i in range(5): xs.append(xs[-1] + s if i % 2 == 0 else xs[-1] * m)
        v = xs[-1] + s if 5 % 2 == 0 else xs[-1] * m
        return item('secuencias alternadas', 3, f'¿Qué número sigue? {", ".join(map(str, xs))}, …', v, f'Se alterna: +{s} y ×{m}.', 'calculo')
    if t == 2:
        p, q = r.choice([True, False]), r.choice([True, False]); f = r.choice(['p y q', 'p o q', 'no p', 'si p entonces q'])
        v = {'p y q': p and q, 'p o q': p or q, 'no p': not p, 'si p entonces q': (not p) or q}[f]
        return item('lógica proposicional', 2, f'Si p es {"verdadera" if p else "falsa"} y q es {"verdadera" if q else "falsa"}, ¿«{f}» es verdadera o falsa?',
                    'verdadera' if v else 'falsa', 'Tabla de verdad.', 'calculo')
    if t == 3:
        e, x, k = r.randrange(3, 20), r.randrange(2, 15), r.randrange(2, 5); H, P = e + x, (k + 1) * e + x
        return item('problemas de edades', 3, f'Hoy un padre tiene {P} años y su hijo {H}. ¿Hace cuántos años el padre tenía {k + 1} veces la edad del hijo?',
                    x, f'(P − x) = {k + 1}(H − x) ⇒ x = ({k + 1}H − P) / {k} = {x}.', 'calculo')
    if t == 4:
        a, b = r.randrange(2, 12), r.randrange(2, 12)
        return item('trabajo conjunto', 3, f'Una persona hace un inventario en {a} h y otra en {b} h. ¿Cuánto tardan juntas? (2 decimales)', f'{fmt(round(a * b / (a + b), 2))} h', 't = a × b / (a + b).', 'calculo')
    d = dt.date(2026, 1, 1) + dt.timedelta(days=r.randrange(365)); n = r.randrange(3, 120)
    return item('calendario (sumar días)', 2, f'Si hoy es {DIAS[d.weekday()]} {d:%d/%m/%Y}, ¿qué día de la semana será dentro de {n} días?', DIAS[(d + dt.timedelta(days=n)).weekday()],
                f'{n} días = {n // 7} semanas y {n % 7} días.', 'python')


GEN_NUEVO = {'programacion': pro_n, 'data_analyst': dan_n, 'matematicas': mat_n, 'data_entry': den_n, 'logistica': log_n, 'razonamiento_asistencia': raz_n}

# ───────── Correcciones editoriales ─────────
EDIT = {
    '¿Cuál es la unidad de la resistencia eléctrica?': dict(  # tema eléctrico excluido por Gonza
        pregunta='¿Cuál es la unidad de la presión en el Sistema Internacional?', respuesta='El pascal (Pa)',
        explicacion='Un pascal es 1 newton por metro cuadrado.', fuente='Sistema Internacional de Unidades (BIPM), fecha de corte 2026-12-03',
        fuente_url='https://www.bipm.org/en/measurement-units'),
    '¿Cuál es la unidad de la potencia en el Sistema Internacional?': dict(
        pregunta='¿Cuál es la unidad de la potencia mecánica en el Sistema Internacional (por ejemplo, la de un motor)?', respuesta='El watt (W)',
        explicacion='Un watt es 1 joule por segundo; la potencia de un motor también se expresa a veces en caballos de fuerza.'),
    '¿Cuánto tarda la Tierra en dar una vuelta alrededor del Sol, aproximadamente?': dict(
        explicacion='Por eso se agrega un 29 de febrero cada 4 años, salvo en los años seculares (terminados en 00) que no son divisibles por 400: 1900 no fue bisiesto y 2000 sí.'),
    '¿Cuántos cromosomas tiene normalmente una célula humana?': dict(
        pregunta='¿Cuántos cromosomas tiene normalmente una célula somática humana nucleada típica?',
        explicacion='Las células somáticas nucleadas típicas tienen 23 pares; los óvulos y espermatozoides tienen 23 y los glóbulos rojos maduros no tienen núcleo.'),
    '¿En qué continente está Egipto?': dict(
        respuesta='África (principalmente; la península del Sinaí está en Asia)', explicacion='Egipto está principalmente en África y su península del Sinaí está en Asia.'),
}
URLS = {  # página concreta para respuestas ambiguas o que pueden cambiar (a confirmar por JARVIS)
    '¿Cuál es la capital de Bolivia?': 'https://www.cia.gov/the-world-factbook/countries/bolivia/',
    '¿Cuál es la capital de Sudáfrica?': 'https://www.cia.gov/the-world-factbook/countries/south-africa/',
    '¿Cuál es la capital de Países Bajos?': 'https://www.cia.gov/the-world-factbook/countries/netherlands/',
    '¿Cuál es la montaña más alta del mundo sobre el nivel del mar?': 'https://www.britannica.com/place/Mount-Everest',
    '¿Cuál es el idioma con más hablantes nativos del mundo?': 'https://www.ethnologue.com/insights/ethnologue200/',
    '¿Cuál es la montaña más alta de América?': 'https://www.ign.gob.ar/NuestrasActividades/Geografia/DatosArgentina/AlturasMaximas',
}
ALT = {  # equivalencias aceptables de vocabulario (además del criterio general)
    'job': ['work'], 'shipment': ['delivery', 'dispatch'], 'order': ['request'], 'store': ['shop'], 'company': ['firm', 'business'],
    'boss': ['manager', 'chief'], 'resume': ['CV', 'curriculum vitae'], 'report': ['statement'], 'mistake': ['error'], 'car': ['automobile', 'auto'],
    'small': ['little'], 'big': ['large'], 'short': ['low'], 'fast': ['quick'], 'house': ['home'], 'street': ['road'], 'supplier': ['provider', 'vendor'],
    'customer': ['client'], 'data point': ['datum', 'piece of data'], 'spreadsheet': ['sheet', 'worksheet'], 'phone': ['telephone', 'cell phone'],
    'email': ['e-mail', 'mail'], 'purchase': ['buy'], 'sale': ['sell-off'], 'warehouse': ['depot', 'storehouse'], 'truck': ['lorry'],
    'to look for': ['to search for', 'to seek'], 'to finish': ['to end', 'to complete'], 'to start': ['to begin'], 'to save': ['to store', 'to keep'],
    'to delete': ['to erase', 'to remove'], 'to come back': ['to return', 'to go back'], 'to leave': ['to go out', 'to exit'], 'must': ['to have to', 'should'],
    'can': ['to be able to'], 'to charge': ['to collect'], 'to count': ['to number'], 'clothes': ['clothing'], 'shelf': ['rack'],
    'stock': ['inventory'], 'kitchen': ['cooking area'], 'money': ['cash'], 'trabajo': ['empleo', 'laburo'], 'cliente': ['comprador'],
}


def main(r1, r2):
    r1, r2 = Path(r1), Path(r2)
    (r2 / 'capacitacion').mkdir(parents=True, exist_ok=True); (r2 / 'examen-reservado').mkdir(parents=True, exist_ok=True)
    rnd = random.Random(SEED); cambios = []
    cap = {m: [] for m in PREF}; ex = {m: [] for m in PREF}
    for f in sorted((r1 / 'capacitacion').glob('*.jsonl')) + sorted((r1 / 'examen-reservado').glob('*.jsonl')):
        for l in f.read_text(encoding='utf-8').splitlines():
            x = json.loads(l); (cap if x['uso'] == 'capacitacion' else ex)[x['materia']].append(x)
    # Estructuras de la capacitación, para garantizar que las nuevas no existan ahí
    from verificar310 import estructura
    estr_cap = {estructura(x) for m in cap for x in cap[m]} - {None}
    vistos = {norm(x['pregunta']) for m in PREF for x in cap[m] + ex[m]}
    for m in PREF:
        for x in cap[m] + ex[m]:
            antes = json.dumps(x, ensure_ascii=False, sort_keys=True)
            e = EDIT.get(x['pregunta'])
            if e:
                for k, v in e.items(): x[k] = v
                x['validacion']['revision'] = 'pendiente (corregido en R2 según mensaje 116)'
            if x['pregunta'] in URLS: x['fuente_url'] = URLS[x['pregunta']]
            if m == 'ingles' and x['tema'] in ('vocabulario', 'frases', 'verbos irregulares', 'presente simple', 'pasado simple'):
                alts = [x['respuesta']] + ALT.get(x['respuesta'], [])
                if x['tema'] == 'verbos irregulares' and '/' in x['respuesta']: alts += [s.strip() for s in x['respuesta'].split('/')]
                x['respuestas_aceptables'] = list(dict.fromkeys(alts))
                x['criterio'] = ('Se acepta cualquier traducción natural que conserve el significado; la respuesta dada es una referencia.'
                                 if x['tema'] in ('vocabulario', 'frases') else 'Se acepta cualquiera de las formas listadas.')
            if x['uso'] == 'examen':
                x['examen_tipo'] = 'transferencia' if x['validacion']['metodo'] in ('calculo', 'python', 'sql') else 'dato_nuevo'
            x2 = {k: v for k, v in x.items() if k != 'examen_tipo'}  # la etiqueta de tipo de examen sola no cuenta como cambio
            if json.dumps(x2, ensure_ascii=False, sort_keys=True) != antes: cambios.append(x['id'])
        assert len({norm(x['pregunta']) for x in cap[m] + ex[m]}) == len(cap[m]) + len(ex[m]), f'{m}: repetidos tras editar'
        # Examen: reemplazo por estructura nueva
        n = NUEVOS.get(m, 0)
        if n:
            calc = [x for x in ex[m] if x['examen_tipo'] == 'transferencia']
            fuera = set(x['id'] for x in rnd.sample(calc, n))
            ex[m] = [x for x in ex[m] if x['id'] not in fuera]
            nuevos = []; intentos = 0
            while len(nuevos) < n:
                intentos += 1; assert intentos < n * 200, m
                it = GEN_NUEVO[m](rnd); k = norm(it['pregunta'])
                if k in vistos: continue
                reg = registro(it, f'{PREF[m]}-N{len(nuevos) + 1:04d}', m, 'examen'); reg['examen_tipo'] = 'estructura_nueva'
                if estructura(reg) in estr_cap: continue
                vistos.add(k); nuevos.append(reg)
            ex[m] += nuevos
            cambios += [f'{i} (retirado del examen)' for i in sorted(fuera)] + [f'{x["id"]} (nuevo)' for x in nuevos]
    tot_c = tot_e = 0; lineas = ['Materia | capacitación | examen | transferencia | estructura_nueva | dato_nuevo']
    for m in PREF:
        escribir(r2 / 'capacitacion', f'CAPACITACION-{m.upper()}', cap[m]); escribir(r2 / 'examen-reservado', f'EXAMEN-RESERVADO-{m.upper()}', ex[m])
        c = {t: sum(1 for x in ex[m] if x['examen_tipo'] == t) for t in ('transferencia', 'estructura_nueva', 'dato_nuevo')}
        lineas.append(f'{m} | {len(cap[m])} | {len(ex[m])} | {c["transferencia"]} | {c["estructura_nueva"]} | {c["dato_nuevo"]}')
        tot_c += len(cap[m]); tot_e += len(ex[m])
    assert tot_c == 5000 and tot_e == 1500
    lineas.append(f'TOTAL | {tot_c} | {tot_e}')
    (r2 / 'RESUMEN.txt').write_text('\n'.join(lineas) + '\n', encoding='utf-8')
    (r2 / 'IDS-MODIFICADOS-R2.txt').write_text('\n'.join(dict.fromkeys(cambios)) + '\n', encoding='utf-8')
    print('\n'.join(lineas)); print('IDs modificados/nuevos/retirados:', len(dict.fromkeys(cambios)))


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).parent)); main(sys.argv[1], sys.argv[2])
