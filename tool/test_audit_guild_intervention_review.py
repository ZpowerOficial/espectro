"""Regression checks for exact intervention scoring and provenance."""
import copy
import unittest
from fractions import Fraction

from audit_current_provenance import ROOT, read_bank
from guild_doctrinal_inference import WEIGHTED_REVIEW
from guild_robustness_review import read
from guild_intervention_review import INTERVENTION_REVIEW, run, verify


class GuildInterventionReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = run()
        cls.bank = read_bank(ROOT)
        cls.weighted = read(ROOT, WEIGHTED_REVIEW)
        cls.ledger = read(ROOT, INTERVENTION_REVIEW)

    def test_exact_recalculation(self):
        r = self.report
        self.assertEqual(r["examined"], 50)
        self.assertEqual(r["prior"]["score"], Fraction(-1, 2))
        self.assertEqual(r["candidate"]["score"], Fraction(-11, 42))
        self.assertEqual(r["candidate"]["weightFraction"], Fraction(21, 212))
        self.assertFalse(r["activeCatalogChanged"])

    def test_positive_counterweight_is_not_erased(self):
        r = self.report
        self.assertTrue(r["candidate"]["structuralCoveragePass"])
        self.assertIn("axis:intervencao_49", r["candidateUids"])
        self.assertEqual(r["withoutNewCandidate"]["score"], Fraction(-1, 2))
        self.assertEqual(r["withoutNewCandidate"]["polarities"], [1])
        self.assertFalse(r["withoutNewCandidate"]["structuralCoveragePass"])
        self.assertEqual(r["withoutAuthorSpecific"]["items"], 3)
        self.assertFalse(r["withoutAuthorSpecific"]["structuralCoveragePass"])

    def test_missing_or_changed_anchor_rejected(self):
        l = copy.deepcopy(self.ledger)
        del l["decisions"]["axis:intervencao_03"]
        with self.assertRaisesRegex(ValueError, "not exhaustive"):
            verify(self.bank, self.weighted, l)
        l = copy.deepcopy(self.ledger)
        l["decisions"]["axis:intervencao_03"]["statement"] = "alterado"
        with self.assertRaisesRegex(ValueError, "changed intervention anchor"):
            verify(self.bank, self.weighted, l)

    def test_no_neutral_imputation_or_unsourced_counterweight(self):
        l = copy.deepcopy(self.ledger)
        l["decisions"]["axis:intervencao_03"]["candidateAnswer"] = 0
        with self.assertRaisesRegex(ValueError, "unsupported candidate"):
            verify(self.bank, self.weighted, l)
        l = copy.deepcopy(self.ledger)
        l["decisions"]["axis:intervencao_49"]["refs"] = ["movement"]
        with self.assertRaisesRegex(ValueError, "unsupported new intervention candidate"):
            verify(self.bank, self.weighted, l)


if __name__ == "__main__":
    unittest.main()
