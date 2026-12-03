import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

class Dictado303(unittest.TestCase):
    """3.0.3 (pedido de Gonza): 10 s de silencio, sin tope de 2 min, hasta 60.000 caracteres."""
    def setUp(self):
        self.app = (ROOT / 'app.js').read_text(encoding='utf-8'); self.html = (ROOT / 'index.html').read_text(encoding='utf-8')
    def test_silencio_y_sin_tope(self):
        self.assertIn('SILENCIO_MS=10000,MAX_TEXTO=60000', self.app)
        self.assertNotIn('MAX_DICTADO_MS', self.app); self.assertNotIn("'El dictado no terminó.", self.app)
    def test_reanudar_no_reinicia_el_silencio(self):
        self.assertIn('if(!silencio)armarSilencio()', self.app)
        self.assertIn("if(recognizer===r&&!r.jvParar&&e.error==='no-speech')return;", self.app)
        self.assertIn('reinicios.length<6', self.app)
    def test_limite_60000(self):
        from server import MAX_TEXT, MAX_BODY, VERSION
        self.assertEqual(MAX_TEXT, 60000); self.assertGreaterEqual(MAX_BODY, MAX_TEXT * 4); self.assertEqual(VERSION, '3.0.3')
        self.assertIn('id="question" rows="3" maxlength="60000"', self.html)

if __name__ == '__main__': unittest.main()
