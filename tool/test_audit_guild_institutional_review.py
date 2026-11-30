"""Exact scoring and provenance guards for the institutional reassessment."""
import copy
import unittest
from fractions import Fraction

from audit_current_provenance import ROOT, read_bank
from guild_doctrinal_inference import WEIGHTED_REVIEW
from guild_documentary_bounds import DIRECTION_REVIEW
from guild_robustness_review import read
from guild_institutional_review import INSTITUTIONAL_REVIEW, run, verify


class GuildInstitutionalReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = run()
        cls.bank = read_bank(ROOT)
        cls.weighted = read(ROOT, WEIGHTED_REVIEW)
        cls.directional = read(ROOT, DIRECTION_REVIEW)
        cls.ledger = read(ROOT, INSTITUTIONAL_REVIEW)

    def check(self, ledger):
        return verify(self.bank, self.weighted, self.directional, ledger)

    def test_exact_structure(self):
        s = self.report["axes"]["estrutura"]
        self.assertEqual(s["examined"], 50)
        self.assertEqual(s["prior"]["score"], Fraction(-9, 23))
        self.assertEqual(s["candidate"]["score"], Fraction(-1, 2))
        self.assertEqual(s["candidate"]["weightFraction"], Fraction(11, 70))
        self.assertEqual(s["candidate"]["items"], 8)
        self.assertTrue(s["candidate"]["structuralCoveragePass"])
        self.assertEqual(s["withoutAuthorSpecific"]["score"], Fraction(-1, 2))
        self.assertEqual(s["withoutAuthorSpecific"]["weightFraction"], Fraction(5, 42))
        self.assertIsNone(s["movementCoreOnly"]["score"])

    def test_exact_representation(self):
        r = self.report["axes"]["representacao"]
        self.assertEqual(r["examined"], 50)
        self.assertEqual(r["prior"]["score"], Fraction(-81, 122))
        self.assertEqual(r["candidate"]["score"], Fraction(-47, 78))
        self.assertEqual(r["candidate"]["weightFraction"], Fraction(13, 35))
        self.assertEqual(r["candidate"]["items"], 19)
        self.assertTrue(r["candidate"]["structuralCoveragePass"])
        self.assertEqual(r["withoutAuthorSpecific"]["score"], Fraction(-41, 66))
        self.assertEqual(r["movementCoreOnly"]["score"], Fraction(-5, 6))
        self.assertEqual(r["movementCoreOnly"]["items"], 6)
        self.assertEqual(r["earlierDirectionalUids"],
                         ["axis:representacao_04", "axis:representacao_15"])
        self.assertFalse(self.report["activeCatalogChanged"])

    def test_inventory_and_anchor_tampering(self):
        ledger = copy.deepcopy(self.ledger)
        del ledger["decisions"]["axis:estrutura_05"]
        with self.assertRaisesRegex(ValueError, "not exhaustive"):
            self.check(ledger)
        ledger = copy.deepcopy(self.ledger)
        ledger["decisions"]["axis:estrutura_05"]["statement"] = "alterado"
        with self.assertRaisesRegex(ValueError, "changed institutional anchor"):
            self.check(ledger)

    def test_no_neutral_imputation_or_unsupported_intensity(self):
        ledger = copy.deepcopy(self.ledger)
        ledger["decisions"]["axis:estrutura_05"]["candidateAnswer"] = 0
        with self.assertRaisesRegex(ValueError, "unsupported institutional answer"):
            self.check(ledger)
        ledger = copy.deepcopy(self.ledger)
        ledger["decisions"]["axis:estrutura_06"]["candidateAnswer"] = -2
        with self.assertRaisesRegex(ValueError, "unsupported strong"):
            self.check(ledger)

    def test_convergence_cannot_cite_only_one_author(self):
        ledger = copy.deepcopy(self.ledger)
        ledger["decisions"]["axis:estrutura_15"]["refs"] = ["federal"]
        with self.assertRaisesRegex(ValueError, "missing author convergence"):
            self.check(ledger)


if __name__ == "__main__":
    unittest.main()
