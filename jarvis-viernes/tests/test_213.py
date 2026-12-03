"""2.1.3 (VIERNES): la «nube neuronal» reemplaza al círculo de los núcleos (J.A.R.V.I.S. celeste, V.I.E.R.N.E.S. dorado)."""
import re, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

class Nube213(unittest.TestCase):
    def setUp(self):
        self.js = (ROOT / 'nube213.js').read_text(encoding='utf-8'); self.html = (ROOT / 'index.html').read_text(encoding='utf-8')
    def test_reemplaza_el_circulo(self):
        self.assertNotIn('<img src="/core.png"', self.html)
        self.assertIn('id="particles-j"', self.html); self.assertIn('id="particles-v"', self.html)
        self.assertIn('<script defer src="/nube213.js"></script>', self.html)
        self.assertNotIn("particles('particles-j'", (ROOT / 'app.js').read_text(encoding='utf-8'))
    def test_formas_y_colores(self):
        formas = re.findall(r"^\s{2}(\w+): \(i,", self.js, re.M)
        self.assertEqual(len(formas), 13); self.assertIn('esfera', formas)
        self.assertIn("j: { halo: '30,110,255'", self.js); self.assertIn("v: { halo: '255,120,20'", self.js)
    def test_azar_sin_repetir(self):
        self.assertIn('!st.hist.slice(-2).includes(f)', self.js)  # 2.5.1: filtro en vez de bucle; self.assertIn('Math.random()', self.js)
    def test_liviana_y_sin_red(self):
        self.assertIn('N = 90', self.js)
        for bad in ('fetch(', 'XMLHttpRequest', 'eval(', 'innerHTML', 'localStorage'): self.assertNotIn(bad, self.js)
    def test_servidor_la_sirve(self):
        s = (ROOT / 'server.py').read_text(encoding='utf-8')
        self.assertIn("'/nube213.js'", s); self.assertIn("'nube213.js':'application/javascript'", s)

if __name__ == '__main__': unittest.main()
