# Prompt único para Gemini (por tandas)

Cómo usarlo:
1. Charla nueva en Gemini. Copiá TODO el bloque de abajo y mandalo.
2. Gemini hace las imágenes de a una, en orden, hasta que se le acabe el límite.
3. Al final te dice «LLEGUÉ HASTA EL N». Guardá las imágenes y pasámelas todas juntas (seleccionás varias en la galería y las mandás de una vez).
4. Para la próxima tanda, mandá el mismo bloque pero cambiá la primera línea: «EMPEZÁ EN: 11» (el número que sigue).

```
EMPEZÁ EN: 1

Vas a generar imágenes de anatomía, UNA POR EJERCICIO, en orden, empezando por el número de arriba y siguiendo con el siguiente, sin saltear ninguno y sin repetir ninguno. Cada imagen tiene que ser distinta: cambian el título y los músculos pintados.

Hacé todas las que puedas en esta respuesta. Si se te va a terminar el límite, cortá en la última imagen TERMINADA: no empieces una que no vas a poder terminar.

Debajo de cada imagen escribí una línea con su número y nombre de archivo, por ejemplo: «27 – 27-dominadas-polea.png».

Al final de todo escribí, en una línea aparte: «LLEGUÉ HASTA EL N» (N = el último número terminado) y, si hiciste los 42, «✅ COMPLETADO».

ESTILO (igual en todas):
- Vertical 3:4, fondo azul marino oscuro con grilla técnica tenue.
- Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista.
- Dos vistas lado a lado: «VISTA ANTERIOR (Frente)» a la izquierda y «VISTA POSTERIOR (Espalda)» a la derecha.
- En ROJO intenso SOLO los músculos ROJO del ejercicio; en CELESTE SOLO los músculos CELESTE. El resto en gris. El color cubre exactamente esos músculos, anatómicamente correcto, con las fibras visibles.
- Arriba: «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: <nombre>». Entre los dos cuerpos, dos miniaturas chicas del ejercicio (inicio y final, con flecha).
- Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» + músculos rojos; cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» + músculos celestes.
- Texto en español sin errores, letra blanca sans-serif, sin marcas de agua.

LISTA (número. archivo | ejercicio | ROJO | CELESTE):
1. 01-press-inclinado-smith | Press inclinado en Smith | ROJO: pecho alto (haz clavicular) | CELESTE: deltoides anterior, tríceps
2. 02-press-plano-mancuerna | Press plano con mancuerna | ROJO: pecho medio | CELESTE: deltoides anterior, tríceps
3. 03-pec-deck | Pec deck (aperturas en máquina) | ROJO: pecho medio | CELESTE: pecho alto, deltoides anterior
4. 04-vuelos-laterales-polea | Vuelos laterales en polea | ROJO: deltoides lateral | CELESTE: trapecio superior, supraespinoso
5. 05-vuelos-laterales-mancuerna | Vuelos laterales con mancuerna | ROJO: deltoides lateral | CELESTE: trapecio superior, deltoides anterior
6. 06-triceps-cuerda | Extensión de tríceps en cuerda (polea alta) | ROJO: tríceps (cabeza lateral y medial) | CELESTE: tríceps cabeza larga, antebrazo
7. 07-triceps-unilateral-cuerda | Extensión de tríceps a un brazo en polea | ROJO: tríceps (las tres cabezas) | CELESTE: antebrazo
8. 08-remo-menton-smith | Remo al mentón en Smith | ROJO: deltoides lateral, trapecio superior | CELESTE: deltoides anterior, bíceps
9. 09-remo-hammer | Remo en máquina Hammer | ROJO: espalda media (romboides, trapecio medio), dorsal bajo | CELESTE: deltoides posterior, bíceps, redondo mayor
10. 10-jalon-supino | Jalón agarre supino | ROJO: dorsal ancho (alto y bajo) | CELESTE: bíceps, redondo mayor, trapecio inferior
11. 11-pullover-polea | Pullover con polea | ROJO: dorsal ancho, redondo mayor | CELESTE: tríceps cabeza larga, pecho bajo
12. 12-vuelos-posteriores-polea | Vuelos posteriores con polea | ROJO: deltoides posterior | CELESTE: romboides, trapecio medio
13. 13-curl-banco-inclinado | Curl de bíceps en banco inclinado | ROJO: bíceps (cabeza larga) | CELESTE: braquial, braquiorradial
14. 14-curl-scott | Curl Scott (predicador) | ROJO: bíceps (cabeza corta), braquial | CELESTE: braquiorradial
15. 15-crunch-polea | Crunch en polea (arrodillado) | ROJO: recto abdominal | CELESTE: oblicuos
16. 16-elevacion-piernas-colgado | Elevación de piernas colgado | ROJO: recto abdominal (parte baja), psoas/flexores de cadera | CELESTE: oblicuos, antebrazos (agarre)
17. 17-prensa-45 | Prensa 45 grados | ROJO: cuádriceps, glúteo mayor | CELESTE: aductores, isquiotibiales
18. 18-sentadilla-multipower | Sentadilla en multipower (Smith) | ROJO: cuádriceps, glúteo mayor | CELESTE: aductores, erectores espinales, abdomen
19. 19-tijeras | Tijeras (estocada estática) | ROJO: cuádriceps, glúteo mayor | CELESTE: glúteo medio, aductores, isquiotibiales
20. 20-curl-femoral-acostado | Curl femoral acostado | ROJO: isquiotibiales | CELESTE: gemelos
21. 21-elevacion-talones | Elevación de talones (sentado / en máquina) | ROJO: gemelos y sóleo | CELESTE: ninguno
22. 22-reverse-fly-pec-deck | Reverse fly en pec deck | ROJO: deltoides posterior | CELESTE: romboides, trapecio medio
23. 23-peso-muerto-rumano-mancuernas | Peso muerto rumano con mancuernas | ROJO: isquiotibiales, glúteo mayor | CELESTE: erectores espinales, trapecio, antebrazos
24. 24-hip-thrust-barra | Hip thrust con barra | ROJO: glúteo mayor | CELESTE: isquiotibiales, glúteo medio, cuádriceps
25. 25-press-convergente | Press convergente en máquina | ROJO: pecho medio y bajo | CELESTE: deltoides anterior, tríceps
26. 26-remo-un-brazo-polea-baja | Remo a un brazo con polea baja | ROJO: dorsal bajo, espalda media | CELESTE: bíceps, deltoides posterior, redondo mayor
27. 27-dominadas-polea | Dominadas en polea / asistidas | ROJO: dorsal ancho (alto y bajo), redondo mayor | CELESTE: bíceps, braquiorradial, trapecio medio e inferior
28. 28-cruce-poleas | Cruce de poleas | ROJO: pecho medio y bajo | CELESTE: deltoides anterior
29. 29-curl-barra-z | Curl con barra Z | ROJO: bíceps | CELESTE: braquial, braquiorradial
30. 30-extension-francesa-polea | Extensión francesa en polea (por encima de la cabeza) | ROJO: tríceps (cabeza larga) | CELESTE: tríceps lateral y medial
31. 31-elevacion-talones-pie | Elevación de talones de pie | ROJO: gemelos | CELESTE: sóleo
32. 32-curl-martillo | Curl martillo con mancuernas | ROJO: braquial, braquiorradial | CELESTE: bíceps
33. 33-hip-thrust-maquina | Hip thrust en máquina | ROJO: glúteo mayor | CELESTE: isquiotibiales, glúteo medio
34. 34-hack-pendular | Hack pendular | ROJO: cuádriceps, glúteo mayor | CELESTE: aductores
35. 35-extension-cuadriceps | Extensión de cuádriceps (sillón) | ROJO: cuádriceps | CELESTE: ninguno
36. 36-curl-femoral-sentado | Curl femoral sentado | ROJO: isquiotibiales | CELESTE: gemelos
37. 37-estocadas-caminadas | Estocadas caminadas | ROJO: glúteo mayor, cuádriceps | CELESTE: glúteo medio, aductores, isquiotibiales
38. 38-patada-gluteo-maquina | Patada de glúteo en máquina | ROJO: glúteo mayor | CELESTE: isquiotibiales, glúteo medio
39. 39-crunch-maquina | Crunch en máquina | ROJO: recto abdominal | CELESTE: oblicuos
40. 40-fondos-asistidos | Fondos asistidos en máquina | ROJO: tríceps, pecho bajo | CELESTE: deltoides anterior
41. 41-abduccion-maquina | Abducción de cadera en máquina | ROJO: glúteo medio y menor | CELESTE: tensor de la fascia lata, glúteo mayor (parte superior)
42. 42-aduccion-maquina | Aducción de cadera en máquina | ROJO: aductores | CELESTE: grácil, pectíneo
```

---

# Plan B: un bloque por ejercicio

Si el prompt único repite imágenes, usá estos bloques de a uno.

## 1/42 · 01-press-inclinado-smith

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Press inclinado en Smith.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): pecho alto (haz clavicular).
Pintá en CELESTE SOLO estos músculos (secundarios): deltoides anterior, tríceps.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Press inclinado en Smith». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» pecho alto (haz clavicular) · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» deltoides anterior, tríceps.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 1/42 – 01-press-inclinado-smith.png
```

## 2/42 · 02-press-plano-mancuerna

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Press plano con mancuerna.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): pecho medio.
Pintá en CELESTE SOLO estos músculos (secundarios): deltoides anterior, tríceps.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Press plano con mancuerna». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» pecho medio · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» deltoides anterior, tríceps.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 2/42 – 02-press-plano-mancuerna.png
```

## 3/42 · 03-pec-deck

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Pec deck (aperturas en máquina).
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): pecho medio.
Pintá en CELESTE SOLO estos músculos (secundarios): pecho alto, deltoides anterior.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Pec deck (aperturas en máquina)». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» pecho medio · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» pecho alto, deltoides anterior.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 3/42 – 03-pec-deck.png
```

## 4/42 · 04-vuelos-laterales-polea

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Vuelos laterales en polea.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): deltoides lateral.
Pintá en CELESTE SOLO estos músculos (secundarios): trapecio superior, supraespinoso.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Vuelos laterales en polea». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» deltoides lateral · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» trapecio superior, supraespinoso.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 4/42 – 04-vuelos-laterales-polea.png
```

## 5/42 · 05-vuelos-laterales-mancuerna

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Vuelos laterales con mancuerna.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): deltoides lateral.
Pintá en CELESTE SOLO estos músculos (secundarios): trapecio superior, deltoides anterior.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Vuelos laterales con mancuerna». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» deltoides lateral · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» trapecio superior, deltoides anterior.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 5/42 – 05-vuelos-laterales-mancuerna.png
```

## 6/42 · 06-triceps-cuerda

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Extensión de tríceps en cuerda (polea alta).
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): tríceps (cabeza lateral y medial).
Pintá en CELESTE SOLO estos músculos (secundarios): tríceps cabeza larga, antebrazo.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Extensión de tríceps en cuerda (polea alta)». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» tríceps (cabeza lateral y medial) · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» tríceps cabeza larga, antebrazo.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 6/42 – 06-triceps-cuerda.png
```

## 7/42 · 07-triceps-unilateral-cuerda

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Extensión de tríceps a un brazo en polea.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): tríceps (las tres cabezas).
Pintá en CELESTE SOLO estos músculos (secundarios): antebrazo.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Extensión de tríceps a un brazo en polea». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» tríceps (las tres cabezas) · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» antebrazo.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 7/42 – 07-triceps-unilateral-cuerda.png
```

## 8/42 · 08-remo-menton-smith

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Remo al mentón en Smith.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): deltoides lateral, trapecio superior.
Pintá en CELESTE SOLO estos músculos (secundarios): deltoides anterior, bíceps.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Remo al mentón en Smith». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» deltoides lateral, trapecio superior · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» deltoides anterior, bíceps.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 8/42 – 08-remo-menton-smith.png
```

## 9/42 · 09-remo-hammer

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Remo en máquina Hammer.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): espalda media (romboides, trapecio medio), dorsal bajo.
Pintá en CELESTE SOLO estos músculos (secundarios): deltoides posterior, bíceps, redondo mayor.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Remo en máquina Hammer». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» espalda media (romboides, trapecio medio), dorsal bajo · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» deltoides posterior, bíceps, redondo mayor.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 9/42 – 09-remo-hammer.png
```

## 10/42 · 10-jalon-supino

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Jalón agarre supino.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): dorsal ancho (alto y bajo).
Pintá en CELESTE SOLO estos músculos (secundarios): bíceps, redondo mayor, trapecio inferior.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Jalón agarre supino». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» dorsal ancho (alto y bajo) · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» bíceps, redondo mayor, trapecio inferior.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 10/42 – 10-jalon-supino.png
```

## 11/42 · 11-pullover-polea

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Pullover con polea.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): dorsal ancho, redondo mayor.
Pintá en CELESTE SOLO estos músculos (secundarios): tríceps cabeza larga, pecho bajo.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Pullover con polea». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» dorsal ancho, redondo mayor · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» tríceps cabeza larga, pecho bajo.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 11/42 – 11-pullover-polea.png
```

## 12/42 · 12-vuelos-posteriores-polea

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Vuelos posteriores con polea.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): deltoides posterior.
Pintá en CELESTE SOLO estos músculos (secundarios): romboides, trapecio medio.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Vuelos posteriores con polea». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» deltoides posterior · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» romboides, trapecio medio.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 12/42 – 12-vuelos-posteriores-polea.png
```

## 13/42 · 13-curl-banco-inclinado

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Curl de bíceps en banco inclinado.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): bíceps (cabeza larga).
Pintá en CELESTE SOLO estos músculos (secundarios): braquial, braquiorradial.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Curl de bíceps en banco inclinado». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» bíceps (cabeza larga) · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» braquial, braquiorradial.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 13/42 – 13-curl-banco-inclinado.png
```

## 14/42 · 14-curl-scott

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Curl Scott (predicador).
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): bíceps (cabeza corta), braquial.
Pintá en CELESTE SOLO estos músculos (secundarios): braquiorradial.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Curl Scott (predicador)». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» bíceps (cabeza corta), braquial · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» braquiorradial.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 14/42 – 14-curl-scott.png
```

## 15/42 · 15-crunch-polea

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Crunch en polea (arrodillado).
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): recto abdominal.
Pintá en CELESTE SOLO estos músculos (secundarios): oblicuos.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Crunch en polea (arrodillado)». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» recto abdominal · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» oblicuos.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 15/42 – 15-crunch-polea.png
```

## 16/42 · 16-elevacion-piernas-colgado

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Elevación de piernas colgado.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): recto abdominal (parte baja), psoas/flexores de cadera.
Pintá en CELESTE SOLO estos músculos (secundarios): oblicuos, antebrazos (agarre).
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Elevación de piernas colgado». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» recto abdominal (parte baja), psoas/flexores de cadera · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» oblicuos, antebrazos (agarre).
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 16/42 – 16-elevacion-piernas-colgado.png
```

## 17/42 · 17-prensa-45

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Prensa 45 grados.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): cuádriceps, glúteo mayor.
Pintá en CELESTE SOLO estos músculos (secundarios): aductores, isquiotibiales.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Prensa 45 grados». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» cuádriceps, glúteo mayor · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» aductores, isquiotibiales.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 17/42 – 17-prensa-45.png
```

## 18/42 · 18-sentadilla-multipower

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Sentadilla en multipower (Smith).
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): cuádriceps, glúteo mayor.
Pintá en CELESTE SOLO estos músculos (secundarios): aductores, erectores espinales, abdomen.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Sentadilla en multipower (Smith)». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» cuádriceps, glúteo mayor · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» aductores, erectores espinales, abdomen.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 18/42 – 18-sentadilla-multipower.png
```

## 19/42 · 19-tijeras

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Tijeras (estocada estática).
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): cuádriceps, glúteo mayor.
Pintá en CELESTE SOLO estos músculos (secundarios): glúteo medio, aductores, isquiotibiales.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Tijeras (estocada estática)». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» cuádriceps, glúteo mayor · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» glúteo medio, aductores, isquiotibiales.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 19/42 – 19-tijeras.png
```

## 20/42 · 20-curl-femoral-acostado

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Curl femoral acostado.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): isquiotibiales.
Pintá en CELESTE SOLO estos músculos (secundarios): gemelos.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Curl femoral acostado». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» isquiotibiales · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» gemelos.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 20/42 – 20-curl-femoral-acostado.png
```

## 21/42 · 21-elevacion-talones

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Elevación de talones (sentado / en máquina).
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): gemelos y sóleo.
Pintá en CELESTE SOLO estos músculos (secundarios): ninguno.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Elevación de talones (sentado / en máquina)». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» gemelos y sóleo · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» ninguno.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 21/42 – 21-elevacion-talones.png
```

## 22/42 · 22-reverse-fly-pec-deck

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Reverse fly en pec deck.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): deltoides posterior.
Pintá en CELESTE SOLO estos músculos (secundarios): romboides, trapecio medio.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Reverse fly en pec deck». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» deltoides posterior · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» romboides, trapecio medio.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 22/42 – 22-reverse-fly-pec-deck.png
```

## 23/42 · 23-peso-muerto-rumano-mancuernas

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Peso muerto rumano con mancuernas.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): isquiotibiales, glúteo mayor.
Pintá en CELESTE SOLO estos músculos (secundarios): erectores espinales, trapecio, antebrazos.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Peso muerto rumano con mancuernas». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» isquiotibiales, glúteo mayor · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» erectores espinales, trapecio, antebrazos.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 23/42 – 23-peso-muerto-rumano-mancuernas.png
```

## 24/42 · 24-hip-thrust-barra

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Hip thrust con barra.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): glúteo mayor.
Pintá en CELESTE SOLO estos músculos (secundarios): isquiotibiales, glúteo medio, cuádriceps.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Hip thrust con barra». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» glúteo mayor · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» isquiotibiales, glúteo medio, cuádriceps.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 24/42 – 24-hip-thrust-barra.png
```

## 25/42 · 25-press-convergente

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Press convergente en máquina.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): pecho medio y bajo.
Pintá en CELESTE SOLO estos músculos (secundarios): deltoides anterior, tríceps.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Press convergente en máquina». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» pecho medio y bajo · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» deltoides anterior, tríceps.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 25/42 – 25-press-convergente.png
```

## 26/42 · 26-remo-un-brazo-polea-baja

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Remo a un brazo con polea baja.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): dorsal bajo, espalda media.
Pintá en CELESTE SOLO estos músculos (secundarios): bíceps, deltoides posterior, redondo mayor.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Remo a un brazo con polea baja». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» dorsal bajo, espalda media · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» bíceps, deltoides posterior, redondo mayor.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 26/42 – 26-remo-un-brazo-polea-baja.png
```

## 27/42 · 27-dominadas-polea

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Dominadas en polea / asistidas.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): dorsal ancho (alto y bajo), redondo mayor.
Pintá en CELESTE SOLO estos músculos (secundarios): bíceps, braquiorradial, trapecio medio e inferior.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Dominadas en polea / asistidas». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» dorsal ancho (alto y bajo), redondo mayor · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» bíceps, braquiorradial, trapecio medio e inferior.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 27/42 – 27-dominadas-polea.png
```

## 28/42 · 28-cruce-poleas

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Cruce de poleas.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): pecho medio y bajo.
Pintá en CELESTE SOLO estos músculos (secundarios): deltoides anterior.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Cruce de poleas». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» pecho medio y bajo · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» deltoides anterior.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 28/42 – 28-cruce-poleas.png
```

## 29/42 · 29-curl-barra-z

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Curl con barra Z.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): bíceps.
Pintá en CELESTE SOLO estos músculos (secundarios): braquial, braquiorradial.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Curl con barra Z». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» bíceps · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» braquial, braquiorradial.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 29/42 – 29-curl-barra-z.png
```

## 30/42 · 30-extension-francesa-polea

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Extensión francesa en polea (por encima de la cabeza).
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): tríceps (cabeza larga).
Pintá en CELESTE SOLO estos músculos (secundarios): tríceps lateral y medial.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Extensión francesa en polea (por encima de la cabeza)». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» tríceps (cabeza larga) · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» tríceps lateral y medial.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 30/42 – 30-extension-francesa-polea.png
```

## 31/42 · 31-elevacion-talones-pie

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Elevación de talones de pie.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): gemelos.
Pintá en CELESTE SOLO estos músculos (secundarios): sóleo.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Elevación de talones de pie». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» gemelos · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» sóleo.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 31/42 – 31-elevacion-talones-pie.png
```

## 32/42 · 32-curl-martillo

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Curl martillo con mancuernas.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): braquial, braquiorradial.
Pintá en CELESTE SOLO estos músculos (secundarios): bíceps.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Curl martillo con mancuernas». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» braquial, braquiorradial · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» bíceps.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 32/42 – 32-curl-martillo.png
```

## 33/42 · 33-hip-thrust-maquina

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Hip thrust en máquina.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): glúteo mayor.
Pintá en CELESTE SOLO estos músculos (secundarios): isquiotibiales, glúteo medio.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Hip thrust en máquina». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» glúteo mayor · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» isquiotibiales, glúteo medio.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 33/42 – 33-hip-thrust-maquina.png
```

## 34/42 · 34-hack-pendular

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Hack pendular.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): cuádriceps, glúteo mayor.
Pintá en CELESTE SOLO estos músculos (secundarios): aductores.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Hack pendular». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» cuádriceps, glúteo mayor · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» aductores.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 34/42 – 34-hack-pendular.png
```

## 35/42 · 35-extension-cuadriceps

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Extensión de cuádriceps (sillón).
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): cuádriceps.
Pintá en CELESTE SOLO estos músculos (secundarios): ninguno.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Extensión de cuádriceps (sillón)». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» cuádriceps · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» ninguno.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 35/42 – 35-extension-cuadriceps.png
```

## 36/42 · 36-curl-femoral-sentado

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Curl femoral sentado.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): isquiotibiales.
Pintá en CELESTE SOLO estos músculos (secundarios): gemelos.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Curl femoral sentado». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» isquiotibiales · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» gemelos.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 36/42 – 36-curl-femoral-sentado.png
```

## 37/42 · 37-estocadas-caminadas

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Estocadas caminadas.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): glúteo mayor, cuádriceps.
Pintá en CELESTE SOLO estos músculos (secundarios): glúteo medio, aductores, isquiotibiales.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Estocadas caminadas». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» glúteo mayor, cuádriceps · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» glúteo medio, aductores, isquiotibiales.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 37/42 – 37-estocadas-caminadas.png
```

## 38/42 · 38-patada-gluteo-maquina

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Patada de glúteo en máquina.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): glúteo mayor.
Pintá en CELESTE SOLO estos músculos (secundarios): isquiotibiales, glúteo medio.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Patada de glúteo en máquina». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» glúteo mayor · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» isquiotibiales, glúteo medio.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 38/42 – 38-patada-gluteo-maquina.png
```

## 39/42 · 39-crunch-maquina

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Crunch en máquina.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): recto abdominal.
Pintá en CELESTE SOLO estos músculos (secundarios): oblicuos.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Crunch en máquina». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» recto abdominal · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» oblicuos.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 39/42 – 39-crunch-maquina.png
```

## 40/42 · 40-fondos-asistidos

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Fondos asistidos en máquina.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): tríceps, pecho bajo.
Pintá en CELESTE SOLO estos músculos (secundarios): deltoides anterior.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Fondos asistidos en máquina». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» tríceps, pecho bajo · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» deltoides anterior.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 40/42 – 40-fondos-asistidos.png
```

## 41/42 · 41-abduccion-maquina

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Abducción de cadera en máquina.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): glúteo medio y menor.
Pintá en CELESTE SOLO estos músculos (secundarios): tensor de la fascia lata, glúteo mayor (parte superior).
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Abducción de cadera en máquina». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» glúteo medio y menor · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» tensor de la fascia lata, glúteo mayor (parte superior).
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 41/42 – 41-abduccion-maquina.png
```

## 42/42 · 42-aduccion-maquina

```
Generá UNA sola imagen nueva, distinta de las anteriores de esta charla.
Ejercicio: Aducción de cadera en máquina.
Infografía vertical 3:4, fondo azul marino oscuro con grilla técnica tenue. Cuerpo humano masculino atlético SIN PIEL, estilo atlas de anatomía (écorché): se ven las fibras de cada músculo, tendones y fascias, en gris plateado realista. Dos vistas lado a lado: frente a la izquierda y espalda a la derecha, con las leyendas «VISTA ANTERIOR (Frente)» y «VISTA POSTERIOR (Espalda)».
Pintá en ROJO intenso SOLO estos músculos (principales): aductores.
Pintá en CELESTE SOLO estos músculos (secundarios): grácil, pectíneo.
Todo el resto del cuerpo en gris, sin color. Que el color cubra exactamente esos músculos, anatómicamente correcto, con las fibras visibles a través del color.
Arriba el título «ANÁLISIS DE ACTIVACIÓN MUSCULAR» y debajo «Ejercicio: Aducción de cadera en máquina». Entre los dos cuerpos, dos miniaturas chicas de este ejercicio (posición inicial y final, con flecha).
Abajo la leyenda: cuadrado rojo «TRABAJO PRINCIPAL:» aductores · cuadrado celeste «TRABAJO SECUNDARIO (ayuda):» grácil, pectíneo.
Texto en español sin errores, letra blanca sans-serif. Sin marcas de agua.
Debajo de la imagen escribí, en una línea aparte, exactamente: ✅ COMPLETADO 42/42 – 42-aduccion-maquina.png
```
