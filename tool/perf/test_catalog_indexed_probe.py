"""Tests of the EP5b indexed-pack experiment, without Flutter dependencies."""
from contextlib import redirect_stdout
import io
from pathlib import Path
import tempfile
import unittest

from catalog_sqlite_probe import SOURCES, build, canonical
from catalog_indexed_probe import (
    MODES, build_pack, read_index, run_probe, verify_pack,
)


class IndexedProbeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.data = self.root / 'data'
        self.data.mkdir()
        self.out = self.root / 'out'
        self.pack = self.out / 'catalog.epack'
        for name, slots in SOURCES.items():
            doc = {'schemaVersion': 1, 'unknown': {'text': 'João — č'}}
            for slot, kind in slots:
                parent = doc
                parts = slot.split('.')
                for part in parts[:-1]:
                    parent = parent.setdefault(part, {})
                parent[parts[-1]] = [
                    {'id': 'same', 'name': 'Perfil',
                     'family' if kind == 'current' else 'category': 'Grupo',
                     'axes': {'economia': {'mu': 0.3, 'sigma': 0.2, 'relevance': 0}
                              if kind == 'current' else 0.3},
                     'triangles': {}, 'editorialBasis': {'note': 'Evidência', 'missing': None},
                     'unknown': [1, 2.0, 'x']},
                    {'id': 'other', 'name': 'Outro',
                     'family' if kind == 'current' else 'category': 'Grupo',
                     'axes': {}, 'triangles': {}},
                ]
            (self.data / name).write_bytes(canonical(doc))

    def test_full_probe_matches_and_preserves_sources(self):
        originals = {p.name: p.read_bytes() for p in self.data.iterdir()}
        for mode in ('plain', 'zlib'):
            build(self.data, self.out / f'catalog_{mode}.sqlite', mode)
        with redirect_stdout(io.StringIO()) as output:
            report = run_probe(self.data, self.out, 1)
        self.assertIn('EP5B MATCH', output.getvalue())
        self.assertEqual(report['match']['rows'], 26)
        self.assertEqual(set(report['samples']), set(MODES))
        for mode in MODES:
            self.assertEqual({r['workload'] for r in report['samples'][mode]}, {'scan', 'cold'})
            self.assertIsNotNone(report['medians'][mode]['cold_lookup_ms'])
        self.assertEqual(originals, {p.name: p.read_bytes() for p in self.data.iterdir()})

    def test_truncated_pack_rejected(self):
        build_pack(self.data, self.pack)
        with self.pack.open('r+b') as stream:
            stream.truncate(self.pack.stat().st_size - 1)
        with self.assertRaisesRegex(ValueError, 'length differs'):
            verify_pack(self.data, self.pack)

    def test_modified_payload_rejected(self):
        build_pack(self.data, self.pack)
        with self.pack.open('r+b') as stream:
            index, base = read_index(stream)
            row = index['rows'][0]
            stream.seek(base + row[9])
            payload = stream.read(row[10])
            altered = payload.replace(b'"name":"Perfil"', b'"name":"PERFIL"')
            self.assertNotEqual(payload, altered)
            stream.seek(base + row[9])
            stream.write(altered)
        with self.assertRaisesRegex(ValueError, 'payload differs'):
            verify_pack(self.data, self.pack)

    def test_failed_build_keeps_previous_pack(self):
        build_pack(self.data, self.pack)
        before = self.pack.read_bytes()
        (self.data / 'countries.json').write_text('{"entries": [], "entries": []}')
        with self.assertRaisesRegex(ValueError, 'duplicate JSON key'):
            build_pack(self.data, self.pack)
        self.assertEqual(self.pack.read_bytes(), before)


if __name__ == '__main__':
    unittest.main()
