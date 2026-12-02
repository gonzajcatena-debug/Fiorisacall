"""Exámenes independientes de J.V. Core (regla del MENSAJE 43: quien escribe el entrenamiento no escribe el examen).

EXAMEN_VIERNES_CURRICULO_JARVIS: escrito por VIERNES para el lote LOTE-curriculo-JARVIS-1.14.json (autor J.A.R.V.I.S.).
Ninguna frase de este archivo está en el lote de entrenamiento (lo verifica tests/test_114.py).
El examen del lote de VIERNES (LOTE-VIERNES-1.14.json) lo tiene que escribir J.A.R.V.I.S.: queda pendiente a propósito.
"""
EXAMEN_VIERNES_CURRICULO_JARVIS = {
    'nombre': 'Currículo J.A.R.V.I.S. 1.14', 'autor': 'viernes',
    'positivos': [
        ('holaa', 'saludo'), ('buenas buenas', 'saludo'), ('hola jarvis cómo andás', 'saludo'), ('qué tal jarvis', 'saludo'),
        ('buen día che', 'saludo'), ('hola, buenas tardes', 'saludo'), ('qué onda jarvis', 'saludo'),
        ('vos quién sos', 'identidad'), ('perdón, cuál era tu nombre', 'identidad'), ('decime cómo te llamás', 'identidad'),
        ('con quién hablo', 'identidad'), ('quién me está respondiendo', 'identidad'), ('presentate por favor', 'identidad'),
        ('cómo activo el modo local', 'ayuda modo local'), ('qué hace solo core', 'ayuda modo local'), ('quiero usar el modo local', 'ayuda modo local'),
        ('cómo uso core sin consultas externas', 'ayuda modo local'), ('dónde se activa solo core', 'ayuda modo local'),
        ('cómo hago para enseñarte', 'ayuda para enseñar'), ('cómo te enseño algo nuevo', 'ayuda para enseñar'), ('cómo cargo una intención', 'ayuda para enseñar'),
        ('dónde está el botón de enseñar', 'ayuda para enseñar'), ('cómo entreno a core', 'ayuda para enseñar'),
        ('ayudame a organizar el día', 'organizar el día'), ('cómo organizo la jornada', 'organizar el día'), ('quiero planificar mi día', 'organizar el día'),
        ('cómo ordeno mis pendientes de hoy', 'organizar el día'), ('armemos un plan para hoy', 'organizar el día'),
    ],
    # Frases que NO son ninguna de esas intenciones: Core tiene que abstenerse (y dejar pasar a ChatGPT).
    'negativos': [
        'hola, ¿cuánto está el dólar hoy?', 'hola jarvis, dibujame un cuadrado', 'jarvis, apagá la luz', 'hola, poné música',
        'contame un chiste', 'quién ganó el partido de ayer', 'cuál es la capital de Francia', 'cómo hago un flan',
        'nombre de la capital de Italia', 'temperatura del sol', 'quién es el presidente de Brasil', 'cómo organizo una fiesta de cumpleaños',
        'cómo se enseña matemática a un chico', 'qué es el modo avión', 'buenas prácticas de programación en python',
        'cómo instalo una impresora', 'resumime las noticias', 'cómo se llama la esposa de messi',
    ],
}
EXAMENES = {'curriculo-jarvis': EXAMEN_VIERNES_CURRICULO_JARVIS}
