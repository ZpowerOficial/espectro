"""Snapshot regression and negative tests for EP7a (standard library)."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import audit_legislative_rollcalls as audit


class Ep7aTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = audit.ROOT
        cls.manifest = audit.json_file(cls.root / audit.MANIFEST)
        cls.records = {(r['house'], r['vote_id']): r for r in cls.manifest['records']}

    def test_full_snapshot(self):
        expected = audit.legacy_keys(self.root)
        self.assertEqual(set(self.records), set(expected))
        self.assertEqual(len(self.records), 52)
        votes = [audit.validate_cache(self.root, r) for r in self.records.values()]
        self.assertEqual(sum(map(len, votes)), 17655)
        self.assertEqual(sum(v['vote_raw'] in ('Sim', 'Não') for rows in votes for v in rows), 17392)
        self.assertEqual(sum(not rows for rows in votes), 3)
        self.assertTrue(all(not r['coordinate_generation_allowed'] for r in self.records.values()))

    def test_corrupted_cache_fails_closed(self):
        r = self.records['camara', '491963-8']
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            path = root / audit.CACHE / r['cache_file']
            path.parent.mkdir(parents=True)
            path.write_bytes((self.root / audit.CACHE / r['cache_file']).read_bytes() + b' ')
            with self.assertRaisesRegex(ValueError, 'cache file changed'):
                audit.validate_cache(root, r)

    def test_duplicate_and_pagination_fail_closed(self):
        r = self.records['camara', '2324721-94']
        payload = audit.json_file(self.root / audit.CACHE / r['cache_file'])['payload']
        duplicated = copy.deepcopy(payload)
        duplicated['dados'].append(duplicated['dados'][0])
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            audit.extract_votes(r, duplicated)
        incomplete = copy.deepcopy(payload)
        incomplete['links'].append({'rel': 'next', 'href': 'https://dadosabertos.camara.leg.br/'})
        with self.assertRaisesRegex(ValueError, 'paginated'):
            audit.extract_votes(r, incomplete)

    def test_online_comparison_detects_swapped_votes_with_same_totals(self):
        r = self.records['camara', '491963-8']
        payload = audit.json_file(self.root / audit.CACHE / r['cache_file'])['payload']
        votes = audit.validate_cache(self.root, r)
        detail = {'dados': {'id': r['vote_id']}}
        changed = copy.deepcopy(payload)
        yes = next(v for v in changed['dados'] if v['tipoVoto'] == 'Sim')
        no = next(v for v in changed['dados'] if v['tipoVoto'] == 'Não')
        yes['tipoVoto'], no['tipoVoto'] = no['tipoVoto'], yes['tipoVoto']
        with patch.object(audit, 'official_json', side_effect=[(payload, 'test'), (detail, 'test')]):
            result = audit.online_check(r, votes)
            self.assertEqual(result['status'], 'matches_cached_nominal_records')
            self.assertTrue(result['individual_vote_categories_match'])
        with patch.object(audit, 'official_json', side_effect=[(changed, 'test'), (detail, 'test')]):
            result = audit.online_check(r, votes)
            self.assertEqual(result['status'], 'differences')
            self.assertEqual(len(result['nominal_differences']), 2)
            self.assertFalse(result['individual_vote_categories_match'])

    def test_empty_cache_not_certified(self):
        r = self.records['camara', '1594910-114']
        payload = audit.json_file(self.root / audit.CACHE / r['cache_file'])['payload']
        with patch.object(audit, 'official_json', side_effect=[(payload, 'test'), ({'dados': {'id': r['vote_id']}}, 'test')]):
            result = audit.online_check(r, [])
        self.assertEqual(result['status'], 'empty_unverified')
        self.assertFalse(result['individual_vote_categories_match'])

    def test_senate_identity_mismatch(self):
        r = self.records['senado', '6773']
        payload = audit.json_file(self.root / audit.CACHE / r['cache_file'])['payload']
        p = next(x for x in payload if str(x['codigoSessaoVotacao']) == r['vote_id'])
        p['codigoMateria'] += 1
        with self.assertRaisesRegex(ValueError, 'matter mismatch'):
            audit.extract_votes(r, payload)

    def test_legacy_generator_is_blocked(self):
        import build_legislative_profiles
        with self.assertRaisesRegex(RuntimeError, 'blocked pending EP7b'):
            build_legislative_profiles.build_legislative_profiles(set(), set())


if __name__ == '__main__':
    unittest.main()
