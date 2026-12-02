// J.V. Core 2.0.0 RC1. Importable en el navegador y ejecutable con Node.js.
// node jv-aprendizaje-2.0.0.mjs > lotes-jv.json
const normalize = text => text.normalize('NFKD').replace(/\p{M}/gu, '').toLowerCase()
  .replace(/[^\p{L}\p{N}_]+/gu, ' ').trim()

export function validateBatch(batch) {
  if (!batch || typeof batch !== 'object' || Array.isArray(batch)) throw new Error('El lote debe ser un objeto JSON.')
  const { label, answer, examples, source } = batch
  const validText = (value, max) => typeof value === 'string' && Array.from(value.trim()).length <= max && normalize(value)
  if (!validText(label, 100) || !validText(answer, 4000) || !['usuario', 'jarvis', 'viernes'].includes(source)) {
    throw new Error('Revisá la intención, la respuesta y el origen del lote.')
  }
  if (!Array.isArray(examples) || examples.length < 1 || examples.length > 30 ||
      !examples.every(example => validText(example, 500))) {
    throw new Error('El lote necesita entre 1 y 30 ejemplos válidos.')
  }
  if (new Set(examples.map(normalize)).size !== examples.length) throw new Error('El lote tiene ejemplos repetidos.')
  return { label: label.trim(), answer: answer.trim(), examples: examples.map(example => example.trim()), source }
}

export function readBatches(text) {
  const data = JSON.parse(text.replace(/^\uFEFF/, ''))
  const batches = Array.isArray(data) ? data : [data]
  if (batches.length < 1 || batches.length > 20) throw new Error('El archivo debe contener entre 1 y 20 lotes.')
  return batches.map(validateBatch)
}

export function isTeachingRequest(text) {
  return /^(?:(?:jarvis|viernes) )?(?:aprende esto|quiero ensenarte algo|ensenar a core)$/.test(normalize(text))
}

export const curriculum = [
  ['saludo', 'Hola, Gonza. ¿En qué te ayudo?',
    'hola|buenas|buen día|buenos días|buenas tardes|buenas noches|qué tal|cómo andás|cómo estás|qué hacés|hola cómo va|buenas cómo estás|qué onda|cómo va todo|hola equipo|saludos|muy buenas|cómo te va|qué tal el día|buen día cómo andás'],
  ['identidad', 'Soy J.A.R.V.I.S.-VIERNES, tu asistente personal. La etiqueta de cada respuesta indica su origen.',
    'quién sos|cómo te llamás|cuál es tu nombre|decime tu nombre|presentate|qué asistente sos|cuál es tu identidad|cómo se llama este asistente|con quién estoy hablando|qué nombre tenés|quiero saber quién sos|identificate|dame tu nombre|cómo te digo|contame quién sos|podés presentarte|quién me responde|qué nombre usás|cómo te identificás|quién está del otro lado'],
  ['ayuda modo local', 'Activá “Solo J.V. Core” en Configuración. Core puede responder a frases aprendidas y hacer cálculos básicos. Si no encuentra una respuesta, se abstiene.',
    'cómo uso el modo local|activar solo core|qué hace el modo local|explicame solo core|cómo hablo sin proveedor|dónde está el modo local|quiero usar solo core|cómo uso core sin internet|qué responde core local|para qué sirve solo core|puedo trabajar sin consultas externas|cómo activo las respuestas locales|modo local ayuda|qué hace core sin proveedor|cómo uso el asistente offline|cómo habilito solo core|cómo evito las consultas externas|explicame las respuestas locales|cómo usar solo core|dónde activo solo core'],
  ['ayuda para enseñar', 'Tocá Enseñar. Completá intención, ejemplos y respuesta. Revisá el lote antes de elegir Aprobar y aprender. Podés deshacer el último lote desde el mismo panel.',
    'cómo te enseño|cómo se enseña a core|ayuda para enseñar|cómo cargo ejemplos|dónde puedo enseñar|cómo agrego una intención|cómo entreno el core|qué campos pide enseñar|cómo guardo un ejemplo en core|explicame cómo enseñarte|cómo agrego ejemplos de aprendizaje|dónde encuentro el botón enseñar|ayuda con el aprendizaje|cómo apruebo un lote enseñado|cómo se enseña una frase|quiero aprender a enseñarte|cómo entreno una respuesta|qué necesito para enseñarte|cómo cargo una respuesta aprendida|cómo usar la opción enseñar'],
  ['organizar el día', 'Anotá tus compromisos fijos, elegí tres prioridades y reservá un bloque para la primera. Si me pasás tus horarios y pendientes, podemos armar un plan concreto.',
    'cómo organizo mi día|ayudame a planear el día|cómo priorizo mis pendientes|quiero ordenar mi jornada|cómo elijo mis prioridades de hoy|dame una guía para organizar hoy|quiero planificar la mañana|cómo empiezo a planear mi jornada|cómo armo un plan para hoy|quiero ordenar mis tareas de hoy|ayuda para planificar el día|cómo reparto mi tiempo hoy|quiero armar mi agenda del día|cómo decido qué hacer primero hoy|ayudame con las prioridades del día|cómo ordenar la jornada|guía para planificar hoy|cómo hago un plan diario|quiero organizar el trabajo de hoy|cómo organizo mis compromisos de hoy']
].map(([label, answer, examples]) => validateBatch({ label, answer, examples: examples.split('|'), source: 'jarvis' }))

if (typeof process !== 'undefined' && process.argv[1]) {
  const { pathToFileURL } = await import('node:url')
  if (import.meta.url === pathToFileURL(process.argv[1]).href) {
    process.stdout.write(JSON.stringify(curriculum, null, 2) + '\n')
  }
}
