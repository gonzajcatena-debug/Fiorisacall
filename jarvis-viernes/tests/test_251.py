import unittest, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

class Nube250(unittest.TestCase):
    def setUp(self):
        self.js = (ROOT / 'nube213.js').read_text(encoding='utf-8')

    def test_se_transforma_la_que_habla(self):
        # 2.5.1: ya no hay nube fija; cada una sigue el estado de su propio núcleo.
        self.assertNotIn('const fijo', self.js)
        self.assertIn("const modoDe = () => { const m = modo(core); return ACTIVOS.includes(m) ? m : 'idle'; };", self.js)
        self.assertIn("const activo = modoDe() !== 'idle';", self.js)

    def test_formas_al_azar_mientras_esta_activa(self):
        self.assertIn("const AZAR = Object.keys(F).filter(k => k !== 'esfera');", self.js)
        self.assertIn("(m !== 'idle' && reloj >= st.hasta)", self.js)
        self.assertNotIn("forma = 'cerebro'", self.js); self.assertNotIn("forma = 'ola'", self.js)
        self.assertIn("f !== ACTUAL[otro]", self.js)  # las dos activas: nunca la misma forma

    def test_reposo_tranquilo(self):
        self.assertIn(": .15;", self.js); self.assertIn("st.tVib = activo ? .05 : .015;", self.js)

    def test_no_sincronizadas(self):
        m = re.search(r"const ritmo = quien === 'j' \? (\{[^}]+\}) : (\{[^}]+\})", self.js)
        self.assertTrue(m); self.assertNotEqual(m.group(1), m.group(2))
        for uso in ('t / ritmo.resp', 'st.spd * ritmo.giro', 't * ritmo.vib', 't * ritmo.chispa'): self.assertIn(uso, self.js)
        self.assertIn('rot: Math.random() * TAU', self.js); self.assertIn('t: Math.random() * 10', self.js)

    def test_mas_fluida(self):
        self.assertIn('activo ? INTERVALO_ACTIVO : INTERVALO_REPOSO);', self.js)
        self.assertIn('Math.exp(-dt * 2.2)', self.js)

if __name__ == '__main__': unittest.main()
