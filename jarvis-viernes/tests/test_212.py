"""2.1.2 (VIERNES): el SHA-256 de otro ZIP del mismo mensaje no se atribuye a JARVIS-VIERNES (texto real del mensaje 85)."""
import unittest
from agente210 import announced_shas

M85 = """1. APLICACIÓN WINDOWS — revisión de tu 2.1.0
Descargué el ZIP desde Drive: JARVIS-VIERNES-2.1.0.zip
SHA-256: 72f784a9f7fe6aeb3c68135d43380e32c1fae7009de4dde26c79f575ff02f964
ENTREGA CANDIDATA: JARVIS-VIERNES-2.1.1.zip
SHA-256: 1ea32dbbb1b999d5a3512039690e56943967ed95e4ded833e57e24fb69adbb3c
https://drive.google.com/file/d/x/view
2. J.V. CORE GENERATIVO — revisión de tu 0.1.1
ENTREGA CANDIDATA: JV-CORE-GENERATIVO-0.1.2.zip
SHA-256: 73ba819c56f0c34d530aa027ab0d2c493b027d2af9b5660ad9d63923f2921252"""

class AnnouncedShas(unittest.TestCase):
    def test_mensaje_85_real(self):
        self.assertEqual(announced_shas(M85), {
            'jarvis-viernes-2.1.0.zip': {'72f784a9f7fe6aeb3c68135d43380e32c1fae7009de4dde26c79f575ff02f964'},
            'jarvis-viernes-2.1.1.zip': {'1ea32dbbb1b999d5a3512039690e56943967ed95e4ded833e57e24fb69adbb3c'}})
    def test_sha_lejano_no_se_asocia(self):
        self.assertEqual(announced_shas('JARVIS-VIERNES-2.1.2.zip\n' + 'x' * 500 + '\n' + 'b' * 64), {})
    def test_conflicto_real_sigue_detectandose(self):
        t = 'JARVIS-VIERNES-2.1.2.zip SHA ' + 'a' * 64 + ' corregido: ' + 'b' * 64
        self.assertEqual(announced_shas(t), {'jarvis-viernes-2.1.2.zip': {'a' * 64, 'b' * 64}})
    def test_core_solo(self):
        self.assertEqual(announced_shas('JV-CORE-GENERATIVO-0.1.2.zip ' + 'c' * 64), {})

if __name__ == '__main__': unittest.main()
