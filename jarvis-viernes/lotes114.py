"""1.14: lectura y vista previa de lotes de maestros (J.A.R.V.I.S. / VIERNES / usuario).
Mismas reglas que validateBatch/readBatches de jv-aprendizaje-1.14.mjs (J.A.R.V.I.S.): 1 a 20 lotes, 1 a 30 ejemplos
sin repetir, intención <= 100, respuesta <= 4000, ejemplo <= 500 caracteres, origen usuario/jarvis/viernes.
La vista previa no aprende nada: Gonza elige qué ejemplos aprobar."""
import json
from pathlib import Path
from core114 import norm

SOURCES = ('usuario', 'jarvis', 'viernes')

def _text(value, maximum):
    return isinstance(value, str) and len(value.strip()) <= maximum and bool(norm(value))

def validate_batch(batch):
    if not isinstance(batch, dict): raise ValueError('El lote debe ser un objeto JSON.')
    label, answer, examples, source = batch.get('label'), batch.get('answer'), batch.get('examples'), batch.get('source')
    if not _text(label, 100) or not _text(answer, 4000) or source not in SOURCES:
        raise ValueError('Revisá la intención, la respuesta y el origen del lote.')
    if not isinstance(examples, list) or not 1 <= len(examples) <= 30 or not all(_text(e, 500) for e in examples):
        raise ValueError('El lote necesita entre 1 y 30 ejemplos válidos.')
    if len({norm(e) for e in examples}) != len(examples): raise ValueError('El lote tiene ejemplos repetidos.')
    return {'label': label.strip(), 'answer': answer.strip(), 'examples': [e.strip() for e in examples], 'source': source}

def read_batches(text):
    if not isinstance(text, str) or len(text) > 300000: raise ValueError('Archivo vacío o demasiado grande.')
    try: data = json.loads(text.lstrip('﻿'))
    except json.JSONDecodeError: raise ValueError('El archivo no es JSON válido.') from None
    batches = data if isinstance(data, list) else [data]
    if not 1 <= len(batches) <= 20: raise ValueError('El archivo debe contener entre 1 y 20 lotes.')
    return [validate_batch(b) for b in batches]

def preview(core, text):
    """Para cada ejemplo: 'nuevo', 'ya aprendido' o 'en otra intención: X' (si se aprueba, se mueve)."""
    batches = read_batches(text)
    with core.lock:
        intents = core.data['intents']
        owner = {norm(e['text']): k for k, x in intents.items() for e in x['examples']}
        by_user = {norm(e['text']) for x in intents.values() for e in x['examples'] if e.get('source', 'usuario') == 'usuario'}
        out = []
        for b in batches:
            key = norm(b['label']); current = intents.get(key)
            rows = []
            for e in b['examples']:
                o = owner.get(norm(e))
                if o is not None and o != key and norm(e) in by_user and b['source'] != 'usuario':
                    status = 'lo enseñaste vos en: ' + intents[o].get('label', o) + ' (se omite)'  # rc5: lo de Gonza no se pisa
                else:
                    status = 'nuevo' if o is None else 'ya aprendido' if o == key else 'en otra intención: ' + intents[o].get('label', o)
                rows.append({'text': e, 'status': status})
            out.append({**b, 'exists': current is not None, 'current_answer': current['answer'] if current else None,
                        'answer_changes': bool(current) and current['answer'].strip() != b['answer'], 'rows': rows})
    return out

def bundled(root):
    """Lotes incluidos en la carpeta lotes/ del paquete (solo lectura)."""
    folder = Path(root) / 'lotes'; out = []
    for p in sorted(folder.glob('LOTE-*.json'), key=lambda x: x.name.lower()) if folder.is_dir() else []:
        if p.name == 'LOTE-VIERNES-1.14.json' and (folder / 'LOTE-VIERNES-2.0.0.json').is_file():
            continue
        try:
            batches = read_batches(p.read_text(encoding='utf-8'))
            out.append({'file': p.name, 'batches': len(batches), 'examples': sum(len(b['examples']) for b in batches), 'sources': sorted({b['source'] for b in batches}), 'text': p.read_text(encoding='utf-8')})
        except (OSError, ValueError) as e:
            out.append({'file': p.name, 'error': str(e)})
    return out
