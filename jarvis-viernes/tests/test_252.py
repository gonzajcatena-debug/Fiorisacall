import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

class Dictado252(unittest.TestCase):
    def setUp(self):
        self.js = (ROOT / 'app.js').read_text(encoding='utf-8'); self.html = (ROOT / 'index.html').read_text(encoding='utf-8')

    def test_silencio_10_s_y_escucha_continua(self):
        self.assertIn('const SILENCIO=10000,MAXDICT=60000;', self.js); self.assertIn('r.continuous=true;', self.js)
        self.assertNotIn('},45000)', self.js)  # ya no corta a los 45 s
        self.assertIn("if(primera)silencio()", self.js)  # reanudar no reinicia la cuenta de silencio

    def test_reanuda_si_el_navegador_corta(self):
        self.assertIn('if(seguir&&reinicios.length<6){reinicios.push(ahora);try{r.start();return}catch{}}fin()', self.js)
        self.assertIn("e.error==='no-speech'", self.js)

    def test_boton_termina_y_envia(self):
        self.assertIn("■ Terminar y enviar", self.js); self.assertIn('recognizer.jvTerminar()', self.js)

    def test_limite_de_texto(self):
        from server import MAX_TEXT, MAX_BODY
        self.assertEqual(MAX_TEXT, 60000); self.assertGreaterEqual(MAX_BODY, MAX_TEXT * 4)
        self.assertIn('maxlength="60000"', self.html)

if __name__ == '__main__': unittest.main()
