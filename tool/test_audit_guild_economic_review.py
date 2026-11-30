"""Exact scoring and provenance guards for the economic reassessment."""
import copy
import unittest
from fractions import Fraction

from audit_current_provenance import ROOT, read_bank
from guild_doctrinal_inference import WEIGHTED_REVIEW
from guild_documentary_bounds import DIRECTION_REVIEW
from guild_robustness_review import read
from guild_economic_review import ECONOMIC_REVIEW, run, verify


class GuildEconomicReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = run()
        cls.bank = read_bank(ROOT)
        cls.weighted = read(ROOT, WEIGHTED_REVIEW)
        cls.directional = read(ROOT, DIRECTION_REVIEW)
        cls.ledger = read(ROOT, ECONOMIC_REVIEW)

    def check(self, ledger):
        return verify(self.bank, self.weighted, self.directional, ledger)

    def test_exact_economy(self):
        r = self.report["axes"]["economia"]
        self.assertEqual(r["examined"], 50)
        self.assertEqual(r["prior"]["score"], Fraction(-62, 89))
        self.assertEqual(r["candidate"]["score"], Fraction(-17, 27))
        self.assertEqual(r["candidate"]["weightFraction"], Fraction(81, 214))
        self.assertEqual(r["candidate"]["items"], 19)
        self.assertTrue(r["candidate"]["structuralCoveragePass"])
        self.assertEqual(r["withoutAuthorSpecific"]["score"], Fraction(-43, 65))
        self.assertEqual(r["withoutAuthorSpecific"]["items"], 15)
        self.assertEqual(r["movementCoreOnly"]["score"], Fraction(-11, 16))
        self.assertEqual(r["movementCoreOnly"]["items"], 13)
        self.assertEqual(r["earlierDirectionalUids"],
                         ["axis:economia_09", "axis:economia_16",
                          "axis:economia_24", "axis:economia_34"])
        self.assertFalse(self.report["activeCatalogChanged"])

    def test_exact_control_and_author_dependence(self):
        r = self.report["axes"]["controle"]
        self.assertEqual(r["examined"], 50)
        self.assertEqual(r["prior"]["score"], Fraction(-43, 78))
        self.assertEqual(r["candidate"]["score"], Fraction(-1, 2))
        self.assertEqual(r["candidate"]["weightFraction"], Fraction(21, 214))
        self.assertEqual(r["candidate"]["items"], 5)
        self.assertTrue(r["candidate"]["structuralCoveragePass"])
        self.assertEqual(r["withoutAuthorSpecific"]["items"], 1)
        self.assertFalse(r["withoutAuthorSpecific"]["structuralCoveragePass"])
        self.assertEqual(r["withoutAuthorSpecific"]["weightFraction"], Fraction(2, 107))
        self.assertIsNone(r["movementCoreOnly"]["score"])

    def test_ownership_and_state_administration_not_equated(self):
        d = self.ledger["decisions"]
        for uid in ("axis:economia_05", "axis:economia_07", "axis:economia_23",
                    "axis:economia_41", "axis:controle_04", "axis:controle_13"):
            self.assertIsNone(d[uid]["candidateAnswer"])
        self.assertEqual(d["axis:economia_05"]["priorAnswer"], -1)
        self.assertEqual(d["axis:economia_05"]["disposition"], "recommend_withhold")
        self.assertEqual(d["axis:economia_24"]["candidateAnswer"], -2)

    def test_fiscal_instruments_not_imputed_from_redistribution(self):
        d = self.ledger["decisions"]
        for uid in ("axis:economia_27", "axis:economia_30", "axis:economia_47",
                    "axis:controle_05", "axis:controle_15", "axis:controle_47"):
            self.assertIsNone(d[uid]["candidateAnswer"])
        ledger = copy.deepcopy(self.ledger)
        ledger["decisions"]["axis:economia_47"]["candidateAnswer"] = 0
        with self.assertRaisesRegex(ValueError, "unsupported economic answer"):
            self.check(ledger)

    def test_inventory_and_anchor_tampering(self):
        ledger = copy.deepcopy(self.ledger)
        del ledger["decisions"]["axis:controle_03"]
        with self.assertRaisesRegex(ValueError, "not exhaustive"):
            self.check(ledger)
        ledger = copy.deepcopy(self.ledger)
        ledger["decisions"]["axis:economia_05"]["statement"] = "alterado"
        with self.assertRaisesRegex(ValueError, "changed economic anchor"):
            self.check(ledger)

    def test_scope_and_intensity_guards(self):
        ledger = copy.deepcopy(self.ledger)
        ledger["decisions"]["axis:controle_02"]["refs"] = ["prices", "pay"]
        with self.assertRaisesRegex(ValueError, "missing author convergence"):
            self.check(ledger)
        ledger = copy.deepcopy(self.ledger)
        ledger["decisions"]["axis:controle_23"]["candidateAnswer"] = 2
        with self.assertRaisesRegex(ValueError, "unsupported strong"):
            self.check(ledger)


if __name__ == "__main__":
    unittest.main()
