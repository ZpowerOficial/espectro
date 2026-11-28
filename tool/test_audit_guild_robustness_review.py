"""Regression proofs for EP7c3e diagnostic-only selection analysis."""
import copy
import unittest
from fractions import Fraction

from audit_current_provenance import ROOT, read_bank
from guild_doctrinal_inference import WEIGHTED_REVIEW
from guild_robustness_review import POWER_REVIEW, bounds, compositions, read, run, verify_power


class GuildRobustnessReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = run()
        cls.bank = read_bank(ROOT)
        cls.weighted = read(ROOT, WEIGHTED_REVIEW)
        cls.power = read(ROOT, POWER_REVIEW)

    def test_exact_endpoints_and_missing_weight(self):
        row = {"weight": 4, "signed": 2, "lo": 1, "hi": 2}
        self.assertEqual(bounds([row], 8, False), [Fraction(0), Fraction(1)])
        self.assertEqual(bounds([row], 8, True), [Fraction(-1, 4), Fraction(1)])
        self.assertEqual(bounds([], 8, True), [Fraction(-1), Fraction(1)])

    def test_compositional_corners(self):
        a = Fraction
        p = compositions([[a(-1), a(1)]] * 3)
        self.assertEqual(p["composition"], [[a(0), a(1)]] * 3)
        self.assertEqual(p["engagement"], [a(0), a(1)])
        z = compositions([[a(-1), a(-1)]] * 3)
        self.assertEqual(z["composition"], [[a(1, 3), a(1, 3)]] * 3)

    def test_full_bank_and_prior_reconciliation(self):
        r = self.report
        self.assertTrue(r["diagnosticOnly"])
        self.assertEqual((r["bankItems"], r["selectedItems"], r["uncodedItems"]), (1104, 239, 865))
        self.assertEqual(len(r["groups"]), 30)
        self.assertEqual(sum(x["bankItems"] for x in r["groups"].values()), 1104)
        self.assertEqual(sum(x["selected"]["items"] for x in r["groups"].values()), 239)
        self.assertEqual(r["priorConstrained"], 36)
        self.assertEqual(r["priorMissing"], [])
        self.assertEqual(r["priorFlipped"], [])
        self.assertEqual(r["identifiedSigns"]["fullBankFixedSelected"], ["triad:4:1"])
        self.assertEqual(r["identifiedSigns"]["fullBankVariedSelected"], [])

    def test_power_source_dependence(self):
        p = self.report["groups"]["axis:poder"]
        self.assertEqual(p["selected"]["score"], Fraction(29, 50))
        self.assertEqual(p["selected"]["bankWeightFraction"], Fraction(5, 42))
        self.assertEqual(p["fullBankFixedSelected"], [Fraction(-341, 420), Fraction(19, 20)])
        self.assertEqual(p["fullBankVariedSelected"], [Fraction(-61, 70), Fraction(1)])
        self.assertIsNone(p["movementTaggedOnly"]["score"])
        self.assertIsNone(p["withoutSource"]["cole20"]["score"])
        self.assertEqual(p["withoutTheme"]["conscrição"]["score"], Fraction(1, 2))
        self.assertFalse(self.report["powerReview"]["structuralCoveragePass"])
        self.assertEqual(self.report["powerReview"]["newAnswers"], 0)

    def test_reject_omitted_review_and_imputation(self):
        changed = copy.deepcopy(self.power)
        del changed["decisions"]["axis:poder_01"]
        with self.assertRaisesRegex(ValueError, "not exhaustive"):
            verify_power(self.bank, self.weighted, changed)
        changed = copy.deepcopy(self.power)
        changed["decisions"]["axis:poder_01"]["newAnswer"] = 0
        with self.assertRaisesRegex(ValueError, "imputed response"):
            verify_power(self.bank, self.weighted, changed)


if __name__ == "__main__":
    unittest.main()
