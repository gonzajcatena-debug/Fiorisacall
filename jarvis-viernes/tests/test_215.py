import unittest, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

class Nube215(unittest.TestCase):
    def setUp(self):
        self.js = (ROOT / 'nube213.js').read_text(encoding='utf-8')

    def test_viernes_siempre_en_reposo(self):
        self.assertIn("const fijo = quien === 'v', modoDe = () => fijo ? 'idle' : modo(core);", self.js)
        self.assertNotRegex(self.js, r'const m = modo\(core\)')
        self.assertIn("const activo = modoDe() !== 'idle';", self.js)

    def test_no_sincronizadas(self):
        m = re.search(r"const ritmo = quien === 'j' \? (\{[^}]+\}) : (\{[^}]+\})", self.js)
        self.assertTrue(m); self.assertNotEqual(m.group(1), m.group(2))
        for uso in ('t / ritmo.resp', 'st.spd * ritmo.giro', 't * ritmo.vib', 't * ritmo.chispa'): self.assertIn(uso, self.js)
        self.assertIn('rot: Math.random() * TAU', self.js); self.assertIn('t: Math.random() * 10', self.js)

    def test_mas_fluida(self):
        self.assertIn('activo ? 33 : 50);', self.js)
        self.assertIn('Math.exp(-dt * 2.2)', self.js)

if __name__ == '__main__': unittest.main()
