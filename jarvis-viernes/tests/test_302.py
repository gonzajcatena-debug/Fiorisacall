import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

class Version302(unittest.TestCase):
    """3.0.2: dictado largo (no se corta a los 2 s) y nubes que cambian de forma más seguido."""
    def setUp(self):
        self.app = (ROOT / 'app.js').read_text(encoding='utf-8'); self.js = (ROOT / 'nube213.js').read_text(encoding='utf-8')

    def test_dictado_continuo(self):
        self.assertIn('r.continuous=true', self.app); self.assertNotIn('r.continuous=false', self.app)
        self.assertIn('SILENCIO_MS=10000', self.app)  # 3.0.3: 10 s y sin tope de 2 min (ver test_303)
        self.assertIn("recognizer.jvParar=true;recognizer.stop()", self.app)  # el botón termina el dictado
        self.assertIn("try{r.start();return}catch{}", self.app)  # si el navegador lo corta antes, se reanuda

    def test_formas_mas_seguido(self):
        self.assertIn('cada: [.7, 1.4]', self.js); self.assertIn('cada: [.9, 1.7]', self.js)

if __name__ == '__main__': unittest.main()
