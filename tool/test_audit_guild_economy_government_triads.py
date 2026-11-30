"""Regression coverage for the Economy and Government triad reassessment."""
import copy
import unittest
from fractions import Fraction as F

from audit_current_provenance import ROOT, read_bank
from guild_doctrinal_inference import WEIGHTED_REVIEW
from guild_documentary_bounds import DIRECTION_REVIEW
from guild_robustness_review import read
from guild_economy_government_triads import REVIEW, compose, run, verify


class GuildEconomyGovernmentTriadsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = run()
        cls.bank = read_bank(ROOT)
        cls.weighted = read(ROOT, WEIGHTED_REVIEW)
        cls.directional = read(ROOT, DIRECTION_REVIEW)
        cls.ledger = read(ROOT, REVIEW)

    def check(self, ledger):
        return verify(self.bank, self.weighted, self.directional, ledger)

    def test_exact_economy_vertices_and_composition(self):
        r = self.report["triads"]["0"]
        expected = [(10, 50, 150, -3), (8, 41, 152, -48), (13, 77, 152, -94)]
        supports = []
        for vertex, (n, w, total, numerator) in enumerate(expected):
            p = r["vertices"][str(vertex)]["candidate"]
            self.assertEqual((p["items"], p["selectedWeight4"], p["bankWeight4"],
                              p["numerator"]), (n, w, total, numerator))
            self.assertEqual(p["score"], F(numerator, 2 * w))
            self.assertEqual(p["weightFraction"], F(w, total))
            supports.append(F(2 * w + numerator, 4 * w))
        panel = r["panels"]["candidate"]
        self.assertEqual(panel["composition"], [x / sum(supports) for x in supports])
        self.assertEqual(panel["engagement"], sum(supports) / 3)
        self.assertTrue(panel["structuralCoveragePass"])
        self.assertTrue(r["panels"]["withoutAuthorSpecific"]["structuralCoveragePass"])

    def test_exact_government_vertices_and_composition(self):
        r = self.report["triads"]["4"]
        expected = [(13, 73, 154, 36), (19, 109, 152, -85), (10, 53, 152, -39)]
        supports = []
        for vertex, (n, w, total, numerator) in enumerate(expected):
            p = r["vertices"][str(vertex)]["candidate"]
            self.assertEqual((p["items"], p["selectedWeight4"], p["bankWeight4"],
                              p["numerator"]), (n, w, total, numerator))
            self.assertEqual(p["score"], F(numerator, 2 * w))
            supports.append(F(2 * w + numerator, 4 * w))
        panel = r["panels"]["candidate"]
        self.assertEqual(panel["composition"], [x / sum(supports) for x in supports])
        self.assertEqual(panel["engagement"], sum(supports) / 3)
        self.assertTrue(panel["structuralCoveragePass"])
        self.assertTrue(r["panels"]["withoutAuthorSpecific"]["structuralCoveragePass"])

    def test_source_scope_sensitivity(self):
        expected = {
            "0": [F(-1, 16), F(-26, 37), F(-75, 116)],
            "4": [F(61, 80), F(-93, 158), F(-3, 20)],
        }
        for category, scores in expected.items():
            r = self.report["triads"][category]
            self.assertEqual([r["vertices"][str(v)]["withoutAuthorSpecific"]["score"]
                              for v in range(3)], scores)
            self.assertEqual(sum(r["panels"]["withoutAuthorSpecific"]["composition"]), 1)

    def test_inventory_previous_directions_and_missing_answers(self):
        r = self.report
        self.assertEqual(r["examined"], 168)
        self.assertFalse(r["activeCatalogChanged"])
        self.assertEqual(sum(t["examined"] for t in r["triads"].values()), 168)
        self.assertEqual(sum(v["candidate"]["items"] for t in r["triads"].values()
                             for v in t["vertices"].values()), 73)
        self.assertEqual(sum(v["prior"]["items"] for t in r["triads"].values()
                             for v in t["vertices"].values()), 86)
        self.assertEqual(sum(len(t["earlierDirectionalUids"]) for t in r["triads"].values()), 18)
        self.assertEqual(self.ledger["decisions"]["tri:159"]["candidateAnswer"], 1)
        self.assertIsNone(self.ledger["decisions"]["tri:0"]["candidateAnswer"])
        self.assertIsNone(self.ledger["decisions"]["tri:208"]["candidateAnswer"])

    def test_full_bank_bounds_contain_candidate(self):
        for triad in self.report["triads"].values():
            for v in triad["vertices"].values():
                lo, hi = v["fullBankFixedSelected"]
                a, b = v["fullBankVariedSelected"]
                score = v["candidate"]["score"]
                self.assertLessEqual(a, lo)
                self.assertLessEqual(lo, score)
                self.assertLessEqual(score, hi)
                self.assertLessEqual(hi, b)
                self.assertGreaterEqual(a, -1)
                self.assertLessEqual(b, 1)

    def test_missing_vertex_is_not_one_third_by_default(self):
        empty = {"score": None, "structuralCoveragePass": False}
        known = {"score": F(1, 2), "structuralCoveragePass": True}
        self.assertIsNone(compose([known, empty, known]))
        zero_support = {"score": F(-1), "structuralCoveragePass": True}
        self.assertEqual(compose([zero_support] * 3)["composition"], [F(1, 3)] * 3)

    def test_anchors_and_imputation_are_guarded(self):
        ledger = copy.deepcopy(self.ledger)
        del ledger["decisions"]["tri:0"]
        with self.assertRaisesRegex(ValueError, "not exhaustive"):
            self.check(ledger)
        ledger = copy.deepcopy(self.ledger)
        ledger["decisions"]["tri:0"]["statement"] = "alterado"
        with self.assertRaisesRegex(ValueError, "changed triad anchor"):
            self.check(ledger)
        ledger = copy.deepcopy(self.ledger)
        ledger["decisions"]["tri:0"]["candidateAnswer"] = 0
        with self.assertRaisesRegex(ValueError, "unsupported or imputed"):
            self.check(ledger)

    def test_scope_intensity_and_raw_polarity(self):
        ledger = copy.deepcopy(self.ledger)
        ledger["decisions"]["tri:159"]["candidateAnswer"] = -1
        with self.assertRaisesRegex(ValueError, "unexpected raw answer reversal"):
            self.check(ledger)
        ledger = copy.deepcopy(self.ledger)
        ledger["decisions"]["tri:159"]["candidateAnswer"] = 2
        with self.assertRaisesRegex(ValueError, "unsupported strong"):
            self.check(ledger)
        ledger = copy.deepcopy(self.ledger)
        ledger["decisions"]["tri:134"]["refs"] = ["coleDemocracy"]
        with self.assertRaisesRegex(ValueError, "missing author convergence"):
            self.check(ledger)


if __name__ == "__main__":
    unittest.main()
