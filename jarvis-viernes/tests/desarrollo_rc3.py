"""Conjunto de DESARROLLO de VIERNES para calibrar la RC3 (no es un examen).
Se usa para ajustar umbrales y elegir paráfrasis de entrenamiento. Los exámenes oficiales (examen114.py)
se corren una sola vez al final y no se usan para ajustar nada. Se escribió sin leer el examen de J.A.R.V.I.S."""
POSITIVOS = [
    # despedida
    ('bueno, me tengo que ir yendo', 'despedida'), ('chau chau', 'despedida'), ('nos vemos más tarde', 'despedida'),
    ('me despido por hoy', 'despedida'), ('hablamos después jarvis', 'despedida'), ('ya me voy, hasta luego', 'despedida'),
    # agradecimiento
    ('te agradezco mucho', 'agradecimiento'), ('gracias por darme una mano', 'agradecimiento'), ('muchísimas gracias', 'agradecimiento'),
    ('qué grande, gracias', 'agradecimiento'), ('te lo agradezco de verdad', 'agradecimiento'), ('gracias, de diez', 'agradecimiento'),
    # qué podés hacer
    ('qué cosas podés hacer por mí', 'qué podés hacer'), ('en qué me podés dar una mano', 'qué podés hacer'), ('para qué te puedo usar', 'qué podés hacer'),
    ('qué tipo de cosas resolvés', 'qué podés hacer'), ('decime qué sabés hacer', 'qué podés hacer'), ('cuáles son las cosas que hacés', 'qué podés hacer'),
    # ayuda memoria
    ('cómo hago para que te acuerdes de un dato', 'ayuda memoria'), ('vos guardás lo que te cuento', 'ayuda memoria'), ('podés memorizar cosas mías', 'ayuda memoria'),
    ('cómo te pido que anotes algo', 'ayuda memoria'), ('cómo funciona eso de recordar', 'ayuda memoria'), ('cómo hago que olvides un dato', 'ayuda memoria'),
    # ayuda corrección
    ('qué hago si me contestaste cualquiera', 'ayuda corrección'), ('cómo te aviso que la respuesta está mal', 'ayuda corrección'), ('cómo arreglo un error tuyo', 'ayuda corrección'),
    ('si entendiste mal, qué hago', 'ayuda corrección'), ('cómo te corrijo cuando le errás', 'ayuda corrección'), ('cómo hago que no repitas esa respuesta', 'ayuda corrección'),
]
# Frases que NO son de ninguna intención y comparten palabras con ellas (trampas).
NEGATIVOS = [
    'gracias a dios llegó el viernes', 'dame una mano con la mudanza', 'me dijeron que mañana llueve', 'el viernes me voy de viaje',
    'qué hago de comer hoy', 'me olvidé las llaves', 'recordame comprar pan', 'qué podés decirme del clima', 'nos vemos en el cine a las 8',
    'mi hermano se equivocó de colectivo', 'cuánto sale arreglar el auto', 'te mando un saludo a tu familia', 'qué cosas hay para hacer en Rosario',
    'cómo corrijo una falta de ortografía', 'la memoria ram de mi compu', 'quién ganó el mundial 86', 'hacé una lista de compras',
    'cómo se hace un asado', 'gracias por nada', 'chau, se cortó la luz otra vez',
]
