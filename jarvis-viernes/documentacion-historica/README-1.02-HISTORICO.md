# J.A.R.V.I.S. – VIERNES 1.02
**Prototipo local privado para Windows.** Actualización sobre 1.0.0.2-REVISION-TESTS. No usa APIs pagas al iniciarlo con el archivo BAT. No instala servicios ni requiere dependencias Python externas para la simulación.

## Instalación y primera prueba
1. Descargá el ZIP y elegí Extraer todo en Windows. No lo ejecutes desde el ZIP ni desde la vista previa de Drive.
2. Si no tenés Python 3, instalalo desde https://www.python.org/downloads/windows/ (marcá Add Python to PATH). Si ya lo tenés, seguí.
3. Dentro de la carpeta extraída, doble clic en `INICIAR_WINDOWS.bat`. Dejá esa consola abierta. Si Windows pregunta, no autorices acceso público a la red.
4. Abrí Chrome o Edge en http://127.0.0.1:8080. La aplicación corre en tu PC. El texto MODO SIMULACIÓN confirma que no hay llamadas pagas. Si el puerto está ocupado, cerrá el servidor anterior antes de volver a iniciar.
5. Abrí otra pestaña o ventana en la misma dirección. En una escribí `Comparen dos alternativas para mi proyecto` y enviá a LOS DOS. Mirá cómo la otra muestra los mensajes, el enlace y el estado de cada núcleo. El servidor registra los eventos de simulación; no son respuestas reales de los modelos. La consulta tarda unos dos segundos deliberadamente en simulación, para observar los estados.
6. En la ventana que usarás como pantalla de PC, activá “Lectura en esta pantalla”. Las nuevas respuestas completadas se leerán con la voz española disponible en Windows (si el navegador lo permite). Para detenerla, pulsá Detener voz. No es todavía la voz de la película.
7. Para cerrar el servidor, pulsá Ctrl+C en la consola. El historial SQLite queda en la carpeta extraída. No lo subas a Drive si contiene datos privados que no querés compartir. Esta versión exporta manualmente JSON; la subida automática es la etapa 1.2.

## iPhone y PC: arquitectura y alcance
La PC debe quedar encendida y ejecutar el servidor. El iPhone debe abrir la MISMA aplicación en Safari mediante un enlace HTTPS privado. El botón de dictado es experimental: cuando el reconocimiento web inicia, publica el estado ESCUCHANDO y la transcripción parcial al servidor; ambos clientes consultan el estado aproximadamente cada 500 ms (más latencia de red). Al terminar, el usuario revisa el texto y toca Enviar. Si Safari no admite el reconocimiento, usá el micrófono del teclado para dictar; en ese caso la PC recibe el texto al enviarlo, no mientras dictás. La síntesis de voz opcional en la PC reproduce la respuesta textual y publica HABLANDO cuando el navegador reporta que empieza la reproducción. No se transmite el sonido original del micrófono, no se mide su volumen y no se sincroniza la animación con cada fonema. El reconocimiento de voz del navegador puede usar servicios del fabricante; no usarlo para información sensible sin revisar su privacidad. No funciona con la pantalla bloqueada garantizada.

**No conectar el teléfono por IP pública ni abrir puertos del router.** Se mantiene el servidor en 127.0.0.1. El siguiente paso es autorizar y configurar Tailscale Serve como proxy HTTPS privado (Windows+iPhone, cuenta privada del usuario). Antes de habilitar ese acceso, definir una contraseña fuerte única mediante la variable de entorno APP_PASSWORD, y verificar que el proxy sólo sea accesible por el propietario. El usuario de autenticación básica es `jarvis`. No compartir la contraseña, no ponerla en el ZIP ni en Drive. La instalación y configuración de Tailscale, el dictado real en Safari y la reproducción efectiva en Windows requieren pruebas presenciales. No se han ejecutado ni activado aquí. No usar Funnel ni exponer públicamente el servidor.

## Cambios 1.02
- Integra las cuatro correcciones de VIERNES 1.1.1.
- Bloqueo por IP atómico, diez minutos desde el décimo fallo; detrás de un proxy local puede afectar a todos los clientes. Reiniciar el proceso borra el contador.
- Recupera todos los turnos SQLite interrumpidos sin reenviar. No se aplica recuperación automática en Firestore: requiere coordinación entre instancias.
- Demo HTML independiente incluida; no sincroniza con Windows y necesita un navegador que ejecute JS.

## Cambios 1.1
- Núcleos azul y ámbar con la imagen de referencia del proyecto, anillos y partículas CSS/Canvas. Estados derivados de eventos reales del servidor y eventos del cliente (escucha, síntesis de voz); las respuestas siguen siendo simuladas. El orbe ámbar es una variante visual por filtro CSS.
- API local /api/live: historial, turno activo y estados de clientes. /api/presence: eventos de escucha/habla con vencimiento automático de 5 s si el cliente se desconecta. No almacena audio.
- Interfaz adaptable, sincronización entre pestañas/clientes, dictado experimental y lectura opcional. No es un EXE ni una instalación nativa; es una web local que se lanza desde Windows.
- Preserva el servidor SQLite y lógica de colaboración de la base. El código de integraciones reales existe en la base, pero el BAT fuerza simulación. No configurar APIs hasta autorizar presupuesto, límites y pruebas. El código previo se conserva en Drive sin modificaciones.

## Pruebas y revisión de VIERNES
`python -m unittest discover -s tests -p test_bridge.py` (17 pruebas de regresión)
`python -m unittest discover -s tests -p test_live.py` (5 pruebas de sincronización y seguridad)
`node --check app.js` (si está instalado Node.js)
La prueba `tests/browser_test.py` requiere Playwright + Chromium; sirve para verificar dos ventanas y ancho móvil. Revisá también la experiencia real de voz y seguridad antes de activar acceso remoto. Ver RESULTADOS.txt.

El sistema no envía órdenes al ChatGPT/Claude comerciales ni tiene acceso automático a sus conversaciones. Los intercambios reales requieren APIs configuradas o un mecanismo de tareas externo autorizado. No habilitar modo real en esta etapa. La referencia visual y los nombres son para el prototipo privado; para publicación usar identidad propia.
