"""Test exact candidate recalculation and review completeness."""
import copy
import unittest
from fractions import Fraction

from audit_current_provenance import ROOT, read_bank
from guild_doctrinal_inference import WEIGHTED_REVIEW
from guild_robustness_review import read
from guild_diplomacy_review import DIPLOMACY_REVIEW, run, verify


class GuildDiplomacyReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = run()
        cls.bank = read_bank(ROOT)
        cls.weighted = read(ROOT, WEIGHTED_REVIEW)
        cls.ledger = read(ROOT, DIPLOMACY_REVIEW)

    def test_exact_recalculation(self):
        r = self.report
        self.assertEqual(r["examined"], 50)
        self.assertEqual(r["prior"]["score"], Fraction(41, 90))
        self.assertEqual(r["candidate"]["score"], Fraction(17, 50))
        self.assertEqual(r["candidate"]["weightFraction"], Fraction(25, 212))
        self.assertEqual(r["newlyCodedItems"], 0)
        self.assertFalse(r["activeCatalogChanged"])

    def test_author_specific_dependence(self):
        r = self.report
        self.assertTrue(r["candidate"]["structuralCoveragePass"])
        limited = r["candidateWithoutAuthorSpecificConscription"]
        self.assertEqual(limited["score"], Fraction(13, 42))
        self.assertEqual(limited["polarities"], [1])
        self.assertFalse(limited["structuralCoveragePass"])

    def test_missing_and_tampered_statements_rejected(self):
        l = copy.deepcopy(self.ledger)
        del l["decisions"]["axis:diplomacia_03"]
        with self.assertRaisesRegex(ValueError, "not exhaustive"):
            verify(self.bank, self.weighted, l)
        l = copy.deepcopy(self.ledger)
        l["decisions"]["axis:diplomacia_03"]["statement"] = "alterado"
        with self.assertRaisesRegex(ValueError, "changed diplomacy anchor"):
            verify(self.bank, self.weighted, l)

    def test_reject_fabrication_and_unwarranted_intensity(self):
        l = copy.deepcopy(self.ledger)
        l["decisions"]["axis:diplomacia_03"]["candidateAnswer"] = 0
        with self.assertRaisesRegex(ValueError, "unsupported candidate"):
            verify(self.bank, self.weighted, l)
        l = copy.deepcopy(self.ledger)
        l["decisions"]["axis:diplomacia_09"]["candidateAnswer"] = -2
        with self.assertRaisesRegex(ValueError, "invalid candidate intensity"):
            verify(self.bank, self.weighted, l)


if __name__ == "__main__":
    unittest.main()
