#!/usr/bin/env python3
"""Regression checks for the EP7c1 freeze and the structural validator."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from audit_current_provenance import (ROOT, CATALOG, MANIFEST, REVIEWS, REVIEWS_B,
    INDIVIDUAL_REVIEWS, RELATIONS, MEASUREMENT_REVIEW, audit, audit_individual,
    audit_guild_measurement, read_bank, sha256)
from validate_atlas import check_currents
from guild_doctrinal_inference import REVIEW, WEIGHTED_REVIEW, verify_active


class CurrentProvenanceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.active = json.loads((ROOT / CATALOG).read_text(encoding='utf-8'))
        cls.individual = json.loads((ROOT / INDIVIDUAL_REVIEWS).read_text(encoding='utf-8'))
        cls.relations = json.loads((ROOT / RELATIONS).read_text(encoding='utf-8'))
        cls.bank = read_bank(ROOT)
        cls.measurement = json.loads((ROOT / MEASUREMENT_REVIEW).read_text(encoding="utf-8"))
        # Replay the archived qualitative profile for EP7c3a/b regressions.
        cls.active, _ = verify_active(cls.active,
            json.loads((ROOT / REVIEW).read_text(encoding='utf-8')), cls.individual, cls.bank,
            json.loads((ROOT / WEIGHTED_REVIEW).read_text(encoding='utf-8')))
        cls.catalog = copy.deepcopy(cls.active)
        for i, c in enumerate(cls.catalog['currents']):
            if c['id'] in cls.individual['profiles']:
                cls.catalog['currents'][i] = cls.individual['profiles'][c['id']]['legacyProfile']
        cls.manifest = json.loads((ROOT / MANIFEST).read_text(encoding='utf-8'))
        cls.reviews = json.loads((ROOT / REVIEWS).read_text(encoding='utf-8'))
        cls.reviews_b = json.loads((ROOT / REVIEWS_B).read_text(encoding='utf-8'))

    def check_individual(self, active=None, ledger=None, relations=None, bank=None):
        return audit_individual(active if active is not None else self.active,
                                self.manifest, self.reviews, self.reviews_b,
                                ledger if ledger is not None else self.individual,
                                relations if relations is not None else self.relations,
                                bank if bank is not None else self.bank)

    def test_guild_full_bank_coverage(self):
        r = audit_guild_measurement(self.individual, self.bank, self.measurement)
        self.assertEqual(r['guild_bank_items'], 1104)
        self.assertEqual(r['guild_items_confronted'], 58)
        self.assertEqual(r['guild_items_not_individually_examined'], 1046)
        self.assertEqual(r['guild_coded_answers'], 0)
        self.assertEqual(r['guild_dimensions_at_half_bank_weight'], 0)
        self.assertAlmostEqual(r['guild_max_hypothetical_weight_coverage'], 29/454, places=6)

    def test_guild_rejects_numeric_imputation(self):
        ledger = copy.deepcopy(self.measurement)
        ledger['assessments'][0]['response'] = 0
        with self.assertRaisesRegex(ValueError, 'resposta ou justificativa invalida'):
            audit_guild_measurement(self.individual, self.bank, ledger)

    def test_guild_rejects_shrunk_denominator(self):
        ledger = copy.deepcopy(self.measurement)
        ledger['dimensionCoverage']['axis:economia']['bank_weight_quarters'] = 12
        with self.assertRaisesRegex(ValueError, 'denominador dimensional divergente'):
            audit_guild_measurement(self.individual, self.bank, ledger)

    def test_guild_rejects_unexamined_item_drift(self):
        bank = copy.deepcopy(self.bank)
        anchors = {a['uid'] for a in self.measurement['assessments']}
        item = next(v for uid, v in bank.items() if uid not in anchors)
        item['text'] += ' Alteracao.'
        with self.assertRaisesRegex(ValueError, 'banco completo divergente'):
            audit_guild_measurement(self.individual, bank, self.measurement)

    def test_legacy_integrators_cannot_overwrite_review(self):
        before = sha256(json.loads((ROOT / CATALOG).read_text(encoding='utf-8')))
        for script in ('integrate_primary_readings.py', 'review_primary_profiles.py'):
            with self.subTest(script=script):
                p = subprocess.run([sys.executable, str(ROOT/'tool'/script)],
                                   capture_output=True, text=True)
                self.assertNotEqual(p.returncode, 0)
                self.assertIn('EP7c3b: integracao legada bloqueada', p.stdout + p.stderr)
        self.assertEqual(sha256(json.loads((ROOT / CATALOG).read_text(encoding='utf-8'))), before)

    def test_individual_review(self):
        r = self.check_individual()
        self.assertEqual(r['individually_reviewed_profiles'], 1)
        self.assertEqual(r['qualitative_dimensions'], 16)
        self.assertEqual(r['insufficient_dimensions'], 2)
        self.assertEqual(r['unreviewed_dimensions'], 5015)
        self.assertEqual(r['fully_numeric_reviewed_profiles'], 0)
        self.assertFalse(r['publication_ready'])

    def test_individual_rejects_active_tampering(self):
        d = copy.deepcopy(self.active)
        c = next(c for c in d['currents'] if c['id'] == 'socialismo_guildista')
        c['summary'] += ' Alteracao.'
        with self.assertRaisesRegex(ValueError, 'ficha ativa divergente'):
            self.check_individual(active=d)

    def test_individual_rejects_vector_even_with_new_hash(self):
        d = copy.deepcopy(self.active)
        l = copy.deepcopy(self.individual)
        c = next(c for c in d['currents'] if c['id'] == 'socialismo_guildista')
        e = l['profiles'][c['id']]
        c['axes'] = e['legacyProfile']['axes']
        e['activeProfileSha256'] = sha256(c)
        with self.assertRaisesRegex(ValueError, 'coordenadas indevidamente'):
            self.check_individual(active=d, ledger=l)

    def test_individual_rejects_missing_vertex(self):
        l = copy.deepcopy(self.individual)
        f = next(f for f in l['profiles']['socialismo_guildista']['findings'] if f['dimension'] == 'triad:0')
        f['vertices'].pop('Controle')
        with self.assertRaisesRegex(ValueError, 'vertice sem revisao'):
            self.check_individual(ledger=l)

    def test_individual_rejects_changed_question(self):
        bank = copy.deepcopy(self.bank)
        q = self.individual['profiles']['socialismo_guildista']['findings'][0]['anchors'][0]['uid']
        bank[q]['text'] += ' Alteracao.'
        with self.assertRaisesRegex(ValueError, 'item alterado'):
            self.check_individual(bank=bank)

    def test_individual_rejects_restored_relation(self):
        r = copy.deepcopy(self.relations)
        r['relations'].append(self.individual['profiles']['socialismo_guildista']['legacyRelations'][0])
        with self.assertRaisesRegex(ValueError, 'relacoes ativas divergentes'):
            self.check_individual(relations=r)

    def test_individual_rejects_legacy_tampering(self):
        l = copy.deepcopy(self.individual)
        l['profiles']['socialismo_guildista']['legacyProfile']['axes'].clear()
        with self.assertRaisesRegex(ValueError, 'arquivo legado divergente'):
            self.check_individual(ledger=l)

    def test_baseline(self):
        r = audit(self.catalog, self.manifest, self.reviews, self.reviews_b)
        self.assertEqual(r['unreviewed_dimensions'], 5033)
        self.assertEqual(r['coordinate_review_pending'], 289)
        self.assertFalse(r['publication_ready'])
        self.assertEqual(r['doctrinal_text_reviewed_profiles'], 22)
        self.assertEqual(r['doctrinal_text_review_pending_profiles'], 267)

    def test_reject_coordinate_changes(self):
        d = copy.deepcopy(self.catalog)
        d['currents'][0]['axes']['economia']['sigma'] += .01
        with self.assertRaisesRegex(ValueError, 'coordenadas'):
            audit(d, self.manifest, self.reviews, self.reviews_b)

    def test_reject_reactivation(self):
        d = copy.deepcopy(self.catalog)
        b = d['currents'][0]['editorialBasis']
        e = next(e for e in b['dimensionEvidence'].values() if e['status'] == 'unreviewed')
        e.update(status='primary_supported', sourceUrls=b['sourceUrls'][:1])
        with self.assertRaises(ValueError):
            audit(d, self.manifest, self.reviews, self.reviews_b)

    def test_reject_removed_warning(self):
        d = copy.deepcopy(self.catalog)
        d['currents'][0]['editorialBasis']['coordinateReviewPending'] = False
        with self.assertRaisesRegex(ValueError, 'aviso'):
            audit(d, self.manifest, self.reviews, self.reviews_b)

    def test_reject_bibliography_change(self):
        d = copy.deepcopy(self.catalog)
        d['currents'][0]['editorialBasis']['sourceUrls'].clear()
        with self.assertRaisesRegex(ValueError, 'bibliografia'):
            audit(d, self.manifest, self.reviews, self.reviews_b)

    def test_reject_reviewed_text_tampering(self):
        d = copy.deepcopy(self.catalog)
        c = next(c for c in d['currents'] if c['id'] == 'castilhismo')
        c['summary'] += ' Alteracao nao revisada.'
        with self.assertRaisesRegex(ValueError, 'texto ou bibliografia'):
            audit(d, self.manifest, self.reviews, self.reviews_b)

    def test_reject_legacy_source_tampering(self):
        r = copy.deepcopy(self.reviews)
        r['profiles']['castilhismo']['legacy']['basis']['sourceUrls'].clear()
        with self.assertRaisesRegex(ValueError, 'bibliografia legada arquivada'):
            audit(self.catalog, self.manifest, r, self.reviews_b)

    def test_reject_missing_review_ledger(self):
        with self.assertRaisesRegex(ValueError, 'bibliografia'):
            audit(self.catalog, self.manifest)
        r = copy.deepcopy(self.reviews)
        del r['profiles']['castilhismo']
        with self.assertRaisesRegex(ValueError, 'Inventario de revisoes'):
            audit(self.catalog, self.manifest, r, self.reviews_b)

    def test_reject_missing_batch_b(self):
        with self.assertRaisesRegex(ValueError, 'bibliografia'):
            audit(self.catalog, self.manifest, self.reviews)

    def test_reject_removed_batch_b_entry(self):
        r = copy.deepcopy(self.reviews_b)
        del r['profiles']['liberalismo_social']
        with self.assertRaisesRegex(ValueError, 'Inventario de revisoes EP7c2b'):
            audit(self.catalog, self.manifest, self.reviews, r)

    def test_reject_batch_b_text_tampering(self):
        d = copy.deepcopy(self.catalog)
        c = next(c for c in d['currents'] if c['id'] == 'liberalismo_social')
        c['keyIdeas'].append('Texto nao revisado.')
        with self.assertRaisesRegex(ValueError, 'texto ou bibliografia'):
            audit(d, self.manifest, self.reviews, self.reviews_b)

    def test_reject_batch_b_legacy_source_tampering(self):
        r = copy.deepcopy(self.reviews_b)
        r['profiles']['liberalismo_social']['legacy']['basis']['sourceUrls'].clear()
        with self.assertRaisesRegex(ValueError, 'bibliografia legada arquivada'):
            audit(self.catalog, self.manifest, self.reviews, r)

    def test_reject_batch_b_phase_tampering(self):
        r = copy.deepcopy(self.reviews_b)
        r['phase'] = 'EP7c2a'
        with self.assertRaisesRegex(ValueError, 'Manifesto EP7c2b'):
            audit(self.catalog, self.manifest, self.reviews, r)

    def test_allow_equal_vectors_and_zero_relevance(self):
        a, b = copy.deepcopy(self.catalog['currents'][:2])
        b['axes'] = copy.deepcopy(a['axes'])
        b['triangles'] = copy.deepcopy(a['triangles'])
        for c in (a, b):
            c['axes']['economia']['relevance'] = 0
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / 'currents.json'
            path.write_text(json.dumps({'currents': [a, b]}), encoding='utf-8')
            self.assertEqual(check_currents(path, 2), [])

    def test_release_gate(self):
        p = subprocess.run([sys.executable, str(ROOT / 'tool/audit_current_provenance.py'),
                            '--require-reviewed'], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
        self.assertIn('EP7C1 BLOCKED', p.stdout)

    def test_blocked_generators(self):
        for script in ('calibrate_catalog.py', 'complete_all_currents.py',
                       'complete_currents_evidence.py', 'enrich_currents_documentation.py',
                       'repair_invariants.py', 'fix_anarchist_triads.py'):
            with self.subTest(script=script):
                p = subprocess.run([sys.executable, str(ROOT / 'tool/curation' / script)],
                                   capture_output=True, text=True)
                self.assertNotEqual(p.returncode, 0)
                self.assertIn('EP7c1: gerador legado bloqueado', p.stdout + p.stderr)


if __name__ == '__main__':
    unittest.main()
