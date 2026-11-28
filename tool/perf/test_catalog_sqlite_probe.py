"""EP5 tests; run with python3 -m unittest discover -s tool/perf -p test_catalog_sqlite_probe.py."""
from contextlib import closing, redirect_stdout
import io
from pathlib import Path
import sqlite3
import tempfile
import unittest

from catalog_sqlite_probe import SOURCES, build, canonical, probe, verify


class CatalogProbeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data = self.root / 'data'
        self.data.mkdir()
        self.out = self.root / 'out'
        for name, slots in SOURCES.items():
            document = {'schemaVersion': 1, 'unknown': {'text': 'João — č'}}
            for slot, kind in slots:
                parent = document
                parts = slot.split('.')
                for part in parts[:-1]:
                    parent = parent.setdefault(part, {})
                parent[parts[-1]] = [
                    {'id': 'same-id', 'name': 'Perfil',
                     ('family' if kind == 'current' else 'category'): 'Grupo',
                     'axes': {'economia': {'mu': 0.3, 'sigma': 0.2, 'relevance': 0}
                              if kind == 'current' else 0.3},
                     'triangles': {}, 'editorialBasis': {'note': 'Evidência', 'missing': None},
                     'unknownList': [1, 2.0, 'x']},
                    {'id': 'second', 'name': 'Outro',
                     ('family' if kind == 'current' else 'category'): 'Grupo',
                     'axes': {}, 'triangles': {'1': {'mu': [0.2, 0.3, 0.5]}
                                              if kind == 'current' else [0.2, 0.3, 0.5]}},
                ]
            (self.data / name).write_bytes(canonical(document))

    def test_full_probe_and_projection_equivalence(self):
        originals = {p.name: p.read_bytes() for p in self.data.iterdir()}
        with redirect_stdout(io.StringIO()) as output:
            report = probe(self.data, self.out, 2)
        self.assertIn('EP5 MATCH', output.getvalue())
        self.assertEqual(report['verified']['profiles'], 26)
        self.assertEqual(report['verified']['unique_keys'], 12)
        self.assertEqual(set(report['samples']), {'json', 'plain', 'zlib'})
        self.assertTrue(any('profiles_by_key' in str(row) for row in report['query_plan']))
        self.assertTrue((self.out / 'report.json').is_file())
        self.assertEqual(originals, {p.name: p.read_bytes() for p in self.data.iterdir()})

    def test_detects_corrupt_projection(self):
        path = self.out / 'catalog.sqlite'
        build(self.data, path, 'plain')
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("UPDATE profiles SET axes_json='{}' WHERE kind='current'")
        with self.assertRaisesRegex(ValueError, 'projection differs'):
            verify(self.data, path)

    def test_detects_missing_payload(self):
        path = self.out / 'catalog.sqlite'
        build(self.data, path, 'zlib')
        with closing(sqlite3.connect(path)) as db, db:
            db.execute('DELETE FROM profile_payloads')
        with self.assertRaisesRegex(ValueError, 'profile count differs'):
            verify(self.data, path)

    def test_failed_build_keeps_previous_database(self):
        path = self.out / 'catalog.sqlite'
        build(self.data, path, 'plain')
        before = path.read_bytes()
        (self.data / 'countries.json').write_text('{"entries": [], "entries": []}')
        with self.assertRaisesRegex(ValueError, 'duplicate JSON key'):
            build(self.data, path, 'plain')
        self.assertEqual(before, path.read_bytes())


if __name__ == '__main__':
    unittest.main()
