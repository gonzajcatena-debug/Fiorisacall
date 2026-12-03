import unittest, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

class Orbes301(unittest.TestCase):
    """3.0.1 REV. VIERNES-ORBES: late en reposo, variantes infinitas, dorado y enlace entre las dos."""
    def setUp(self):
        self.js = (ROOT / 'nube213.js').read_text(encoding='utf-8')

    def test_reposo_late_sin_sincronia(self):
        self.assertIn("swell: .22, tSwell: .22,", self.js); self.assertIn(": .22;  // reposo: late", self.js)
        r = re.findall(r"resp: ([\d.]+)", self.js); self.assertEqual(len(r), 2); self.assertNotEqual(r[0], r[1])

    def test_variantes_infinitas(self):
        self.assertIn('function variante(forma)', self.js)
        self.assertIn("st.D = activo ? variante(forma) : destino('esfera');", self.js)
        self.assertIn('const D = st.D;', self.js)
        for k in ('w = Math.random() * .45', 'sx = .75 + Math.random() * .5', 'tw = (Math.random() * 2 - 1) * 1.4'): self.assertIn(k, self.js)

    def test_viernes_dorado(self):
        self.assertIn("v: { halo: '255,175,35', linea: '255,205,85'", self.js)

    def test_enlace_dura_mientras_trabajan_juntas(self):
        self.assertIn('const juntas = () => J.activa() && V.activa();', self.js)
        self.assertIn("m += ((juntas() ? 1 : 0) - m)", self.js)
        self.assertIn("if (m < .004 && !juntas()) { m = 0; limpiar();", self.js)
        self.assertIn("pointer-events:none", self.js)
        self.assertIn('window.jvNube.enlace = { fuerza:', self.js)

if __name__ == '__main__': unittest.main()
