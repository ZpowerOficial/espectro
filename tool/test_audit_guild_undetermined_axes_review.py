"""Tests for the five formerly undetermined axes, including zero versus missing."""
import copy
import unittest
from fractions import Fraction

from audit_current_provenance import ROOT, read_bank
from guild_doctrinal_inference import WEIGHTED_REVIEW
from guild_documentary_bounds import DIRECTION_REVIEW
from guild_robustness_review import read
from guild_undetermined_axes_review import AXES, REVIEW, run, verify


class GuildUndeterminedAxesReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = run()
        cls.bank = read_bank(ROOT)
        cls.weighted = read(ROOT, WEIGHTED_REVIEW)
        cls.directional = read(ROOT, DIRECTION_REVIEW)
        cls.ledger = read(ROOT, REVIEW)

    def check(self, ledger):
        return verify(self.bank, self.weighted, self.directional, ledger)

    def test_inventory_and_recommendations(self):
        r = self.report
        self.assertEqual(r["examined"], 250)
        self.assertEqual(set(r["axes"]), set(AXES))
        self.assertEqual(sum(a["examined"] for a in r["axes"].values()), 250)
        self.assertEqual(sum(a["candidate"]["items"] for a in r["axes"].values()), 9)
        self.assertEqual(sum(a["dispositions"]["remain_uncoded"] for a in r["axes"].values()), 241)
        self.assertTrue(all(a["recommendation"] == "keep_indeterminate" for a in r["axes"].values()))
        self.assertFalse(r["activeCatalogChanged"])

    def test_all_twelve_bipolar_axes_are_now_individually_reviewed(self):
        manifests = (
            "tool/curation/ep7c3e_guild_power_review.json",
            "tool/curation/ep7c3e_guild_diplomacy_review.json",
            "tool/curation/ep7c3e_guild_intervention_review.json",
            "tool/curation/ep7c3e_guild_institutional_review.json",
            "tool/curation/ep7c3e_guild_economic_review.json",
            REVIEW,
        )
        reviewed = set()
        for path in manifests:
            items = set(read(ROOT, path)["decisions"])
            self.assertTrue(reviewed.isdisjoint(items))
            reviewed.update(items)
        axes = {uid for uid, item in self.bank.items() if "axisId" in item}
        self.assertEqual(reviewed, axes)
        self.assertEqual(len(reviewed), 600)
        old = set(self.weighted["decisions"])
        self.assertEqual(len(reviewed & old), 82)
        self.assertEqual(len(reviewed - old), 518)
        self.assertEqual(len(set(self.bank) - reviewed), 504)
        self.assertEqual(len(set(self.bank) - reviewed - old), 347)

    def test_commerce_semantic_overlap(self):
        a = self.report["axes"]["comercio"]
        self.assertEqual(a["candidate"]["score"], Fraction(1, 2))
        self.assertEqual(a["candidate"]["weightFraction"], Fraction(6, 107))
        self.assertEqual(a["candidate"]["items"], 3)
        self.assertFalse(a["candidate"]["structuralCoveragePass"])
        for uid in ("axis:comercio_10", "axis:comercio_20"):
            self.assertEqual(a["withoutItem"][uid]["score"], Fraction(1, 2))
            self.assertEqual(a["withoutItem"][uid]["items"], 2)
        self.assertEqual(a["withoutAuthorSpecific"]["items"], 3)

    def test_religion_cancellation_not_missing_or_neutral(self):
        a = self.report["axes"]["religiao"]
        self.assertEqual(a["candidate"]["items"], 4)
        self.assertEqual(a["candidate"]["weightFraction"], Fraction(4, 53))
        self.assertEqual(a["candidate"]["score"], Fraction(0))
        self.assertTrue(a["candidate"]["structuralCoveragePass"])
        self.assertEqual(a["signedContributions"],
                         {"negativeWeight4": 8, "positiveWeight4": 8, "neutralAnswers": 0})
        self.assertIsNone(a["withoutAuthorSpecific"]["score"])
        self.assertFalse(a["withoutAuthorSpecific"]["structuralCoveragePass"])
        self.assertNotEqual(a["withoutItem"]["axis:religiao_38"]["score"], Fraction(0))

    def test_morality_author_specific_not_movement_consensus(self):
        a = self.report["axes"]["moral"]
        self.assertEqual(a["candidate"]["items"], 2)
        self.assertEqual(a["candidate"]["score"], Fraction(1, 2))
        self.assertEqual(a["candidate"]["weightFraction"], Fraction(9, 212))
        self.assertEqual(a["candidate"]["polarities"], [1])
        self.assertFalse(a["candidate"]["structuralCoveragePass"])
        self.assertIsNone(a["withoutAuthorSpecific"]["score"])

    def test_migration_and_technology_missing_not_zero(self):
        for axis in ("imigracao", "tecnologia"):
            a = self.report["axes"][axis]
            self.assertEqual(a["candidate"]["items"], 0)
            self.assertIsNone(a["candidate"]["score"])
            self.assertEqual(a["candidate"]["weightFraction"], 0)
            self.assertFalse(a["candidate"]["structuralCoveragePass"])

    def test_missing_or_altered_anchor_rejected(self):
        ledger = copy.deepcopy(self.ledger)
        del ledger["decisions"]["axis:tecnologia_03"]
        with self.assertRaisesRegex(ValueError, "not exhaustive"):
            self.check(ledger)
        ledger = copy.deepcopy(self.ledger)
        ledger["decisions"]["axis:religiao_01"]["statement"] = "alterado"
        with self.assertRaisesRegex(ValueError, "changed or previously coded anchor"):
            self.check(ledger)

    def test_neutral_imputation_and_false_consensus_rejected(self):
        ledger = copy.deepcopy(self.ledger)
        ledger["decisions"]["axis:imigracao_01"]["candidateAnswer"] = 0
        with self.assertRaisesRegex(ValueError, "unsupported or imputed"):
            self.check(ledger)
        ledger = copy.deepcopy(self.ledger)
        ledger["decisions"]["axis:religiao_01"]["scope"] = "convergence"
        with self.assertRaisesRegex(ValueError, "missing author convergence"):
            self.check(ledger)
        ledger = copy.deepcopy(self.ledger)
        ledger["decisions"]["axis:moral_18"]["refs"] = ["home"]
        with self.assertRaisesRegex(ValueError, "missing author-specific family evidence"):
            self.check(ledger)

    def test_strong_intensity_without_basis_rejected(self):
        ledger = copy.deepcopy(self.ledger)
        ledger["decisions"]["axis:comercio_05"]["candidateAnswer"] = -2
        with self.assertRaisesRegex(ValueError, "invalid candidate"):
            self.check(ledger)


if __name__ == "__main__":
    unittest.main()
