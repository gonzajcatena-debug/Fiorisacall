import json
import tempfile
import unittest
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from lotes114 import bundled
from secure109 import b64, canon, raw_public
from update109 import digest, plan


class ReleaseCandidateRegressions(unittest.TestCase):
    def test_signed_folder_update_accepts_candidates(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / 'install'
            source = Path(temp) / 'channel'
            root.mkdir()
            (source / 'files').mkdir(parents=True)
            content = b'new version'
            (source / 'files' / 'app.js').write_bytes(content)
            manifest = {'version': '2.0.0-rc4', 'files': {'app.js': digest(content)}}
            key = Ed25519PrivateKey.generate()
            signed = {'manifest': manifest, 'signature': b64(key.sign(canon(manifest)))}
            (source / 'manifest.json').write_text(json.dumps(signed), encoding='utf-8')

            self.assertEqual(plan(root, source, raw_public(key), '2.0.0-rc3'),
                             ('2.0.0-rc4', {'app.js': content}))
            self.assertEqual(plan(root, source, raw_public(key), '2.0.0'),
                             ('2.0.0-rc4', {}))

    def test_catalog_hides_superseded_bundle_after_in_place_update(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / 'lotes'
            folder.mkdir()
            old = folder / 'LOTE-VIERNES-1.14.json'
            new = folder / 'LOTE-VIERNES-2.0.0.json'
            batch = json.dumps({'label': 'saludo', 'answer': 'Hola', 'examples': ['hola'], 'source': 'viernes'})
            old.write_text(batch, encoding='utf-8')
            self.assertEqual([row['file'] for row in bundled(temp)], [old.name])
            new.write_text(batch, encoding='utf-8')
            self.assertEqual([row['file'] for row in bundled(temp)], [new.name])
            self.assertTrue(old.exists())
