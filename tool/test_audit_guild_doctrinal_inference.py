"""Reproduce the active ordinal inference and preserve its predecessor."""
import copy
import unittest

from audit_current_provenance import ROOT, CATALOG, INDIVIDUAL_REVIEWS, read_bank, sha256
from guild_doctrinal_inference import CID, REVIEW, STATUS, build_profile, load, verify_active


class GuildDoctrinalInferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load(ROOT, CATALOG)
        cls.review = load(ROOT, REVIEW)
        cls.individual = load(ROOT, INDIVIDUAL_REVIEWS)
        cls.bank = read_bank(ROOT)

    def test_actual_catalog_and_archive(self):
        restored, result = verify_active(self.catalog, self.review, self.individual, self.bank)
        self.assertEqual(result["guild_doctrinal_active_dimensions"], 11)
        self.assertEqual(result["guild_doctrinal_undetermined_dimensions"], 7)
        a = next(c for c in restored["currents"] if c["id"] == CID)
        self.assertEqual(sha256(a), self.individual["profiles"][CID]["activeProfileSha256"])
        self.assertEqual([a["id"] for a, b in zip(restored["currents"], self.catalog["currents"])
                          if a != b], [CID])

    def test_reproduced_coordinates_and_explicit_gaps(self):
        p = build_profile(self.review, self.individual, self.bank)
        self.assertEqual(p["axes"]["representacao"]["mu"], -0.75)
        self.assertEqual(p["axes"]["economia"]["mu"], -0.75)
        self.assertEqual(p["axes"]["controle"]["mu"], -0.5)
        self.assertEqual(p["axes"]["poder"]["mu"], 0.25)
        self.assertEqual(p["axes"]["poder"]["sigma"], 0.65)
        self.assertEqual(p["axes"]["poder"]["relevance"], 0.4)
        self.assertEqual(set(p["axes"]), {"estrutura", "representacao", "poder",
                         "diplomacia", "intervencao", "economia", "controle"})
        self.assertEqual(set(p["triangles"]), {"0", "3", "4", "5"})
        self.assertEqual(p["triangles"]["0"]["mu"], [4/9, 4/9, 1/9])
        basis = p["editorialBasis"]
        self.assertFalse(basis["empiricallyValidated"])
        self.assertTrue(basis["coordinateReviewPending"])
        self.assertEqual(sum(e["status"] == STATUS for e in basis["dimensionEvidence"].values()), 11)
        self.assertEqual(sum(e["status"] == "insufficient" for e in basis["dimensionEvidence"].values()), 7)

    def test_no_imputation(self):
        r = copy.deepcopy(self.review)
        r["dimensions"]["axis:imigracao"]["grade"] = 0
        with self.assertRaisesRegex(ValueError, "imputacao"):
            build_profile(r, self.individual, self.bank)

    def test_no_unjustified_axis_center(self):
        r = copy.deepcopy(self.review)
        r["dimensions"]["axis:economia"]["grade"] = 0
        with self.assertRaisesRegex(ValueError, "eixo sem direcao"):
            build_profile(r, self.individual, self.bank)

    def test_bank_mismatch_and_scope(self):
        r = copy.deepcopy(self.review)
        r["dimensions"]["axis:economia"]["anchors"].append("axis:moral_01")
        with self.assertRaisesRegex(ValueError, "ancoras invalidas"):
            build_profile(r, self.individual, self.bank)
        r = copy.deepcopy(self.review)
        r["dimensions"]["axis:economia"]["refs"] = ["critique"]
        with self.assertRaisesRegex(ValueError, "sem fonte primaria"):
            build_profile(r, self.individual, self.bank)

    def test_reject_active_tampering(self):
        c = copy.deepcopy(self.catalog)
        p = next(p for p in c["currents"] if p["id"] == CID)
        p["axes"]["economia"]["mu"] = 0.0
        with self.assertRaisesRegex(ValueError, "ficha inferida divergente"):
            verify_active(c, self.review, self.individual, self.bank)
