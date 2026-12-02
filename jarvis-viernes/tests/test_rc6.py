import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import actualizador114 as updates
from publicar114 import build
from respuestas115 import SavedAnswers
from secure109 import Vault


class RC6Regression(unittest.TestCase):
    def test_cache_keeps_word_order_and_operators(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'cache.enc'
            vault = Vault(bytes(32))
            store = SavedAnswers(path, vault)
            store.save('¿Quién reemplazó a Ana como jefa de Luis?', 'respuesta')
            store.save('resultado de 7-3', '4')
            reopened = SavedAnswers(path, vault)
            self.assertEqual(reopened.find('quien reemplazo a ana como jefa de luis')['a'], 'respuesta')
            self.assertIsNone(reopened.find('¿Quién reemplazó a Luis como jefa de Ana?'))
            self.assertIsNone(reopened.find('resultado de 7+3'))

    def test_saving_at_capacity_retains_new_entry(self):
        with tempfile.TemporaryDirectory() as tmp, patch('respuestas115.MAX_ITEMS', 1):
            store = SavedAnswers(Path(tmp) / 'cache.enc', Vault(bytes(32)))
            store.save('Quién es Ana', 'respuesta anterior')
            store.find('Quién es Ana')
            self.assertTrue(store.save('Quién es Luis', 'respuesta nueva')['saved'])
            self.assertEqual(store.find('Quién es Luis')['a'], 'respuesta nueva')

    def test_changed_zip_is_not_staged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / 'src'
            src.mkdir()
            app = src / 'app.js'
            app.write_text('before', encoding='utf-8')
            path, _, _ = build(src, '2.0.0-rc7')
            info = updates.inspect(path, '2.0.0-rc6')
            app.write_text('after', encoding='utf-8')
            build(src, '2.0.0-rc7')
            with self.assertRaisesRegex(ValueError, 'cambió'):
                updates.stage(info, root / 'data')
            self.assertFalse((root / 'data').exists())
