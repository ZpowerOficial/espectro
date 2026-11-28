"""Weighted reconstruction regressions; historical ordinal prototype is not active."""
import copy
import unittest

from audit_current_provenance import ROOT, CATALOG, INDIVIDUAL_REVIEWS, read_bank, sha256
from guild_doctrinal_inference import CID, REVIEW, WEIGHTED_REVIEW, STATUS, build_profile, load, verify_active
from guild_weighted_reconstruction import calculate


class GuildDoctrinalInferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load(ROOT, CATALOG)
        cls.review = load(ROOT, REVIEW)
        cls.weighted = load(ROOT, WEIGHTED_REVIEW)
        cls.individual = load(ROOT, INDIVIDUAL_REVIEWS)
        cls.bank = read_bank(ROOT)

    def profile(self, review=None, weighted=None):
        return build_profile(review if review is not None else self.review, self.individual,
                             self.bank, weighted if weighted is not None else self.weighted)

    def test_actual_catalog_and_archive(self):
        restored, result = verify_active(self.catalog, self.review, self.individual, self.bank, self.weighted)
        self.assertEqual(result["guild_doctrinal_active_dimensions"], 11)
        self.assertEqual(result["guild_doctrinal_undetermined_dimensions"], 7)
        self.assertEqual(result["guild_doctrinal_reconstructed_answers"], 239)
        self.assertEqual(result["guild_doctrinal_unanswered_bank_items"], 865)
        a = next(c for c in restored["currents"] if c["id"] == CID)
        self.assertEqual(sha256(a), self.individual["profiles"][CID]["activeProfileSha256"])
        self.assertEqual([a["id"] for a, b in zip(restored["currents"], self.catalog["currents"])
                          if a != b], [CID])

    def test_reproduced_weighted_coordinates_and_gaps(self):
        p = self.profile()
        self.assertAlmostEqual(p["axes"]["representacao"]["mu"], -81/122, places=12)
        self.assertAlmostEqual(p["axes"]["economia"]["mu"], -62/89, places=12)
        self.assertAlmostEqual(p["axes"]["poder"]["mu"], .58, places=12)
        self.assertEqual(set(p["axes"]), {"estrutura", "representacao", "poder",
                         "diplomacia", "intervencao", "economia", "controle"})
        self.assertEqual(set(p["triangles"]), {"0", "3", "4", "5"})
        for k, a in p["axes"].items():
            self.assertAlmostEqual(a["mu"], self.weighted["expected"]["axes"][k], places=12)
        for k, a in p["triangles"].items():
            for x, y in zip(a["mu"], self.weighted["expected"]["triangles"][k]):
                self.assertAlmostEqual(x, y, places=12)
        basis = p["editorialBasis"]
        self.assertFalse(basis["empiricallyValidated"])
        self.assertTrue(basis["coordinateReviewPending"])
        evidence = basis["dimensionEvidence"]
        self.assertEqual(sum(e["status"] == STATUS for e in evidence.values()), 11)
        self.assertEqual(sum(e["status"] == "insufficient" for e in evidence.values()), 7)
        answers = [a for e in evidence.values() for a in e.get("reconstructedAnswers", [])]
        self.assertEqual(len(answers), 239)
        self.assertEqual({a["questionUid"] for a in answers}, set(self.weighted["decisions"]))
        self.assertTrue(all(a["answer"] != 0 for a in answers))

    def test_ordinal_grades_are_not_the_source_of_the_new_coordinates(self):
        p = self.profile()
        r = copy.deepcopy(self.review)
        r["dimensions"]["axis:economia"]["grade"] = 4
        r["dimensions"]["triad:0"]["grades"] = [-4, -4, 4]
        self.assertEqual(self.profile(review=r), p)

    def test_no_imputation_and_no_neutral_for_unknown(self):
        r = copy.deepcopy(self.review)
        r["dimensions"]["axis:imigracao"]["grade"] = 0
        with self.assertRaisesRegex(ValueError, "imputacao"):
            self.profile(review=r)
        w = copy.deepcopy(self.weighted)
        w["decisions"]["axis:economia_09"]["answer"] = 0
        with self.assertRaisesRegex(ValueError, "invalid attributed answer"):
            self.profile(weighted=w)

    def test_bank_mismatch_and_scope(self):
        r = copy.deepcopy(self.review)
        r["dimensions"]["axis:economia"]["anchors"].append("axis:moral_01")
        with self.assertRaisesRegex(ValueError, "ancoras invalidas"):
            self.profile(review=r)
        w = copy.deepcopy(self.weighted)
        w["decisions"]["axis:economia_09"]["refs"] = ["critique"]
        with self.assertRaisesRegex(ValueError, "no primary basis"):
            self.profile(weighted=w)

    def test_score_or_coverage_cannot_be_changed(self):
        for name, key in (("axes", "economia"), ("coverage", "axis:economia")):
            w = copy.deepcopy(self.weighted)
            if name == "axes":
                w["expected"][name][key] += .01
            else:
                w["expected"][name][key]["weightFraction"] = 1
            with self.assertRaisesRegex(ValueError, "scores, coverage or sensitivity diverged"):
                self.profile(weighted=w)

    def test_conditional_sensitivity_and_tolerances(self):
        scores, tolerances = calculate(self.bank, self.review, self.weighted)
        p = self.profile()
        for key, t in tolerances.items():
            axis, ident = key.split(":")
            self.assertEqual(p["axes" if axis == "axis" else "triangles"][ident]["sigma"],
                             t["operational"])
        self.assertGreater(scores["sensitivity"]["axis:estrutura"][1], 0)
        self.assertLess(scores["sensitivity"]["axis:economia"][1], 0)
        self.assertAlmostEqual(scores["coverage"]["axis:economia"]["weightFraction"], 89/214)
        self.assertLess(scores["coverage"]["axis:poder"]["weightFraction"], .12)

    def test_reject_active_tampering(self):
        c = copy.deepcopy(self.catalog)
        p = next(p for p in c["currents"] if p["id"] == CID)
        p["axes"]["economia"]["mu"] = 0.0
        with self.assertRaisesRegex(ValueError, "ficha inferida divergente"):
            verify_active(c, self.review, self.individual, self.bank, self.weighted)
