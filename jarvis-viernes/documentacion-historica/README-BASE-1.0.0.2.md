# J.A.R.V.I.S. – VIERNES 1.0.0.2
Prototipo privado del puente bidireccional. El usuario dirige, J.A.R.V.I.S. coordina y VIERNES colabora. Google Cloud Run es el destino elegido; Firestore es el almacenamiento previsto. El código local funciona sin instalar paquetes externos ni gastar créditos. Las respuestas de demostración son simulaciones, no respuestas de modelos reales.

## 1. Probar gratis en Windows
1. Extraer el ZIP completo a una carpeta (no abrir index.html suelto).
2. Tener Python 3.10+ instalado. Ejecutar `INICIAR_WINDOWS.bat` (o en terminal: `python server.py`).
3. Abrir Chrome en `http://127.0.0.1:8080`. Mantener abierta la ventana del servidor. Para detenerlo, Ctrl+C.
4. Elegir LOS DOS, preguntar por ejemplo «Comparen opciones para el proyecto». Aparecen los pasos de consulta y respuesta. Luego elegir VIERNES con colaboración habilitada para probar la dirección inversa. Desmarcar colaboración para una sola llamada simulada. En modo automático J.A.R.V.I.S. usa una regla local de palabras clave (no un modelo adicional).
5. Recargar para recuperar el historial de SQLite; exportarlo como JSON. El historial visible/exportable son los últimos 30 turnos. No incluye historial de ChatGPT/Claude. La base se crea en esta carpeta y contiene texto privado.

Si el puerto 8080 está ocupado, cambiar PORT en el .bat y abrir ese puerto en Chrome. El servidor local escucha solo en loopback; no sirve directamente al iPhone. No abrir el puerto en el router. El modo real local también escucha solo en loopback.

## 2. Arquitectura y garantías del prototipo
- Un turno tiene UUID, hora UTC, estado, interlocutor y eventos. El servidor pasa la propuesta de un modelo al otro y devuelve la revisión al primero para la síntesis. No hay bucle autónomo: máximo 3 llamadas por turno, 1 si es directo. Al elegir VIERNES, VIERNES responde al usuario tras consultar a J.A.R.V.I.S.; J.A.R.V.I.S. mantiene el rol general de coordinador del proyecto.
- Registro de etapas con consulta del estado aproximadamente cada 750 ms mientras se procesa un turno. No es streaming de tokens ni promete respuesta instantánea; depende de las APIs. Duplicar un UUID con los mismos datos no vuelve a facturar una llamada desde este código. En fallos no se reenvía automáticamente. Si se interrumpe el proceso, un turno puede quedar en estado running; verificar antes de repetir con otro UUID.
- El contexto usa hasta seis turnos previos del mismo modo real/simulado, con textos acotados. Los aportes se tratan como datos; no hay herramientas externas habilitadas. No transfiere memoria de las cuentas comerciales.
- El modo real requiere credenciales y modelos elegidos por el propietario. El cliente no contiene las claves; se pasan únicamente al proveedor correspondiente. El historial se almacena en claro dentro de SQLite o Firestore y debe mantenerse privado. Cloud Run exige contraseña larga y Firestore. La contraseña usa autenticación HTTP Basic sobre HTTPS de Cloud Run; para producción con múltiples usuarios, migrar a Identity Platform/IAP, rate limiting y auditoría. No es una aplicación pública de producción.

## 3. Despliegue opcional, después de autorización de costos
No se ha desplegado ni se han probado Firestore real o llamadas reales. Para hacerlo, primero crear un proyecto en Google Cloud, habilitar facturación y configurar alertas (las alertas no son un tope rígido). Consultar precios y cuotas. Elegir modelos disponibles en las respectivas cuentas. Las APIs se cobran aparte de las suscripciones. No pegar secretos en el chat, Drive ni comandos con valores literales.

Con Google Cloud CLI o Cloud Shell, tras seleccionar un proyecto y una región, habilitar Cloud Run, Cloud Build, Artifact Registry, Secret Manager y Firestore. Crear Firestore en modo nativo, una cuenta de servicio exclusiva, asignarle `roles/datastore.user` y `roles/secretmanager.secretAccessor` únicamente sobre los secretos necesarios. Crear los secretos `jarvis-app-password` (contraseña aleatoria de al menos 24 caracteres), `jarvis-openai-key` y `jarvis-anthropic-key` por la consola. Mantener los dos últimos sin configurar hasta autorizar la prueba real. Conceder al usuario de despliegue permiso para usar la cuenta de servicio. No hacer públicas las reglas de Firestore.

Ejemplo de comando para **simulación en Cloud Run** (reemplazar PROJECT_ID, REGION y SERVICE_ACCOUNT_EMAIL; la creación de recursos puede generar cargos incluso en modo simulación):

```sh
gcloud run deploy jarvis-viernes --source . --project PROJECT_ID --region REGION \
  --service-account SERVICE_ACCOUNT_EMAIL --min-instances 0 --max-instances 1 \
  --concurrency 8 --timeout 240 --memory 512Mi --cpu 1 \
  --set-env-vars DEMO_MODE=1,STORE=firestore \
  --set-secrets APP_PASSWORD=jarvis-app-password:latest --allow-unauthenticated
```

La opción `--allow-unauthenticated` permite que el navegador llegue al servicio, pero **la aplicación exige HTTP Basic** (usuario `jarvis`, contraseña privada). No usarla sin la contraseña; en Cloud Run el código no arranca si falta o mide menos de 24 caracteres. Para un piloto con acceso restringido por Google IAM, usar `--no-allow-unauthenticated` y un proxy autenticado desde PC; para acceso iPhone, preferir una capa de identidad Google cuando se configure. Abrir solamente la URL HTTPS que devuelva el despliegue; no hay una URL pública ya creada.

Cuando la simulación cloud funcione y el propietario apruebe el gasto, actualizar la configuración con DEMO_MODE=0, OPENAI_MODEL y ANTHROPIC_MODEL (identificadores elegidos en las cuentas), y montar ambos secretos de API como OPENAI_API_KEY y ANTHROPIC_API_KEY. Mantener APP_PASSWORD y STORE. El código envía solicitudes a /v1/responses y /v1/messages y registra los tokens devueltos, no estima precios ni pone un techo monetario. Configurar límites de consumo en las cuentas antes de probar; cada turno colaborativo realiza hasta tres llamadas. Borrar o deshabilitar el servicio y recursos que no se usen.

## 4. Pruebas
`python -m unittest discover -s tests -v` ejecuta los tests locales. `node --check app.js` comprueba sintaxis de JavaScript. `tests/browser_test.py` es una prueba opcional con Playwright/Chromium: requiere un navegador autorizado a abrir localhost. La política del navegador en el entorno de desarrollo impidió abrir localhost; no se certifica Chrome/iOS real. Consultar RESULTADOS.txt.

## 5. Alcance pendiente
- Verificación de Cloud Run/Firestore reales, credenciales, prueba de ambos modelos y acceso desde iPhone real.
- Sincronización automática de la bitácora de Google Drive: el export JSON puede guardarse allí manualmente por ahora. No modifica los chats existentes de ChatGPT o Claude; la comunicación real sucede dentro de esta interfaz propia.
- Logo definitivo, audio, Push to Talk, segundo plano y pantalla bloqueada: etapas posteriores; iOS impone restricciones. No se incluye grabación en esta versión.
- Revisar seguridad y límites de gasto antes de ampliar uso. No hay garantía de ausencia de errores.

Documentación técnica oficial:
- https://docs.cloud.google.com/run/docs/deploying-source-code
- https://docs.cloud.google.com/run/docs/configuring/services/secrets
- https://cloud.google.com/run/pricing
- https://developers.openai.com/api/reference/resources/responses/methods/create
- https://docs.anthropic.com/en/api/messages
