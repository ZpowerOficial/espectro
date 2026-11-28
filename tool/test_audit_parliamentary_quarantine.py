"""EP7b checks, offline only. Does not simulate an actual official API response."""
import copy
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import audit_parliamentary_quarantine as q


class QuarantineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = q.ROOT
        cls.manifest, cls.ledger, cls.by_identity = q.load_ledger(cls.root)
        cls.entries = [e for e in q.json_file(cls.root / q.EXT)['entries'] if q.is_target(e)]
        cls.links = Counter(q.profile_key(u) for e in cls.entries for u in q.profile_links(e))

    def test_full_snapshot(self):
        result = q.audit(self.root)
        self.assertEqual(result['parliamentary_profiles'], 1404)
        self.assertEqual(result['coordinates_active'], 0)
        self.assertEqual(result['dimension_evidence_active'], 0)
        self.assertEqual(result['parliamentary_relations_active'], 0)
        self.assertEqual(result['spectrum_labels_active'], 0)
        self.assertEqual(result['nominal_rows'], 17655)
        self.assertEqual(result['nominal_rows_displayed'], 15808)
        self.assertEqual(result['nominal_rows_not_attached'], 1847)
        self.assertEqual(result['identity_review_pending'], 71)
        self.assertFalse(result['online_report_checked'])

    def test_identity_collision_never_links_votes(self):
        for entry in self.entries:
            clean, pending, ids, n = q.expected_entry(entry, self.links, self.by_identity)
            if len(ids) > 1 or any(self.links[key] != 1 for key in ids):
                self.assertTrue(pending)
                self.assertEqual(n, 0)
                self.assertFalse(any('Registro nominal:' in h for h in clean['highlights']))
                self.assertIsNone(clean['photoUrl'])

    def test_modified_record_or_coordinate_does_not_equal_projection(self):
        entry = next(e for e in self.entries if any('Registro nominal:' in h for h in e['highlights']))
        changed = copy.deepcopy(entry)
        changed['axes']['economia'] = 0.0
        changed['highlights'][-1] += ' Alterado.'
        expected, _, _, _ = q.expected_entry(changed, self.links, self.by_identity)
        self.assertNotEqual(changed, expected)
        self.assertEqual(entry, expected)

    def test_offline_report_not_accepted_as_online(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'build/espectro_audit/ep7a'
            p.mkdir(parents=True)
            reports = [{**r, 'online_check': {'status': 'not_requested'}} for r in self.manifest['records']]
            (p / 'rollcalls.json').write_text(json.dumps(reports), encoding='utf-8')
            with self.assertRaises((KeyError, ValueError)):
                q.verify_online_report(Path(tmp), self.manifest)

    def test_raw_categories_and_unique_identity_keys(self):
        self.assertEqual(len({(r['house'], r['vote_id'], r['parliamentarian_id']) for r in self.ledger}), len(self.ledger))
        self.assertEqual(sum(r['vote_raw'] not in ('Sim', 'Não') for r in self.ledger), 263)
        self.assertTrue(all(r['coordinate_generation_allowed'] is False for r in self.ledger))


if __name__ == '__main__':
    unittest.main()
