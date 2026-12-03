"""Job Hunter 2.0.2 (VIERNES). Sin CV inventado: las pruebas de flujo usan un perfil mínimo armado en código; si el paquete privado
trae PERFIL-GONZA.json (nunca en GitHub), además se prueba con el CV real de Gonza."""
import json, os, sys, tempfile, unittest, zipfile, io
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from secure109 import Vault
import jobhunter202 as jh

REAL = ROOT / 'PERFIL-GONZA.json'
MIN = {'nombre': 'Perfil Mínimo', 'contacto': {'email': 'perfil@ejemplo.invalid', 'telefono': '+54 9 11 0000-0000', 'ubicacion': 'Buenos Aires'},
       'perfil': 'Técnico en energía crítica y UPS.', 'experiencia': [{'empresa': 'Empresa A', 'rol': 'Técnico de campo', 'desde': '2015', 'hasta': '2026',
       'logros': ['Mantenimiento de UPS y tableros eléctricos.', 'Atención de cuentas clave.']}], 'formacion': ['Técnico Electrónico'], 'cursos': [],
       'idiomas': ['Inglés intermedio'], 'competencias': ['Ventas técnicas', 'UPS y energía crítica']}
AVISO = 'Buscamos Supervisor de Servicio Técnico para mantenimiento de UPS en data centers. Experiencia en energía crítica y tableros eléctricos. Salario a convenir.'

class JobHunterFlow(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp()); self.v = Vault(os.urandom(32))
        self.j = jh.JobHunter(self.d / 'jh.enc', self.v); self.j.import_profile(MIN); self.j.confirm_profile(MIN)
    def new(self, **k): return self.j.new_application(k.get('empresa', 'Acme'), k.get('puesto', 'Supervisor'), k.get('url', 'https://acme.myworkdayjobs.com/x'), k.get('texto', AVISO))

    def test_analysis_and_no_invention(self):
        a = self.new(); an = a['analisis']
        self.assertEqual(an['ats'], 'Workday'); self.assertEqual(an['idioma'], 'es'); self.assertIn('ups', an['coincidencias']); self.assertTrue(an['brechas'])
        self.assertFalse(any(d.startswith('ALERTA') for d in a['diferencias']))
        self.assertEqual(jh.detect_language('We are looking for a field service engineer with experience in UPS.'), 'en')

    def test_gate_approval_edit_invalidates_and_single_send(self):
        a = self.new(); v = self.j.view(a['id'])
        with self.assertRaises(ValueError): self.j.send(a['id'])  # sin aprobación no se envía
        with self.assertRaises(ValueError): self.j.approve(a['id'], 'huella-vieja')
        self.j.approve(a['id'], v['huella']); self.assertEqual(self.j.get(a['id'])['estado'], 'aprobada')
        self.j.edit(a['id'], campos={'disponibilidad': 'inmediata'})  # cambiar algo invalida la aprobación
        self.assertIsNone(self.j.get(a['id'])['aprobacion'])
        with self.assertRaises(ValueError): self.j.send(a['id'])
        v = self.j.view(a['id']); self.j.approve(a['id'], v['huella'])
        self.j.send(a['id']); self.j.send(a['id'])  # doble clic: una sola simulación
        j2 = jh.JobHunter(self.d / 'jh.enc', self.v); j2.send(a['id'])  # y tras reiniciar tampoco duplica
        self.assertEqual(len(j2.get(a['id'])['envios']), 1); self.assertIn('simulación', j2.get(a['id'])['estado'])

    def test_simulated_application_stays_closed_after_restart(self):
        ident = self.new()['id']
        huella = self.j.view(ident)['huella']
        self.j.approve(ident, huella)
        self.j.send(ident)
        reopened = jh.JobHunter(self.d / 'jh.enc', self.v)
        for operation in (
            lambda: reopened.approve(ident, huella),
            lambda: reopened.reject(ident, 'prueba'),
            lambda: reopened.translate(ident, lambda _: self.fail('No debe consultar al proveedor')),
        ):
            with self.assertRaisesRegex(ValueError, 'quedó cerrada'):
                operation()
        self.assertEqual(len(reopened.send(ident)['envios']), 1)

    def test_learns_only_approved_answers_and_dedup(self):
        a = self.new(); self.j.edit(a['id'], campos={'pretension': 'a convenir'})
        b = self.new(empresa='Otra', url='https://otra.com/job')
        self.assertNotEqual([f for f in b['campos'] if f['key'] == 'pretension'][0]['value'], 'a convenir')  # editado pero no aprobado: no se aprende
        self.j.approve(a['id'], self.j.view(a['id'])['huella'])
        c = self.new(empresa='Tercera', url='https://tercera.com/job')
        f = [f for f in c['campos'] if f['key'] == 'pretension'][0]; self.assertEqual(f['value'], 'a convenir'); self.assertIn('Memoria de J.A.R.V.I.S. – V.I.E.R.N.E.S.', f['origen'])
        self.assertEqual(self.new()['id'], a['id'])  # misma URL: no duplica
        self.assertTrue(self.j.data['aprendido'])

    def test_exports_are_valid_and_bound_to_approval(self):
        a = self.new(); cv = a['cv']
        pdf = jh.export_pdf(cv); self.assertTrue(pdf.startswith(b'%PDF')); self.assertIn('Perfil Mínimo'.upper(), jh.pdf_text(pdf))
        docx = jh.export_docx(cv); self.assertEqual(docx, jh.export_docx(cv))
        self.assertIn('word/document.xml', zipfile.ZipFile(io.BytesIO(docx)).namelist())
        self.assertTrue(jh.export_check(cv, MIN)['ok'])
        h1 = jh.fingerprint(a); a2 = json.loads(json.dumps(a)); a2['cv']['competencias'].append('X'); self.assertNotEqual(h1, jh.fingerprint(a2))

    def test_translation_is_validated(self):
        a = self.new()
        def bad(prompt): return '{"perfil": "x", "experiencia": []}'
        with self.assertRaises(ValueError): self.j.translate(a['id'], bad)
        def good(prompt):
            src = json.loads(prompt[prompt.index('{'):]); src['perfil'] = 'Critical power and UPS technician.'
            return json.dumps(src)
        r = self.j.translate(a['id'], good); self.assertEqual(r['cv']['idioma'], 'en'); self.assertEqual(r['cv_es']['perfil'], MIN['perfil'])

    def test_private_and_encrypted(self):
        self.new(); self.assertNotIn('perfil@ejemplo', (self.d / 'jh.enc').read_text())

@unittest.skipUnless(REAL.is_file(), 'El CV real solo está en el paquete privado (no en GitHub).')
class RealProfile(unittest.TestCase):
    def test_gonzas_cv_loads_and_exports(self):
        d = Path(tempfile.mkdtemp()); j = jh.JobHunter(d / 'jh.enc', Vault(os.urandom(32)), REAL)
        p = j.profile(); self.assertFalse(p['confirmado']); self.assertEqual(len(p['perfil']['experiencia']), 3)
        j.confirm_profile(p['perfil']); a = j.new_application('Prueba', 'Supervisor de servicio técnico', '', AVISO)
        self.assertTrue(j.view(a['id'])['verificacion']['ok']); self.assertGreaterEqual(a['analisis']['score'], 40)

if __name__ == '__main__': unittest.main()
