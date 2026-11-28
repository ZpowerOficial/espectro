"""EP7c3c regression and negative tests (offline, documentary only)."""
import copy
import json
import unittest
from fractions import Fraction

from audit_current_provenance import ROOT, read_bank
from guild_documentary_bounds import DIRECTION_REVIEW, bounds, composition_bounds, full_interval, verify


class GuildDocumentaryBoundsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank = read_bank(ROOT)
        cls.ledger = json.loads((ROOT / DIRECTION_REVIEW).read_text(encoding="utf-8"))

    def test_frozen_complete_screening(self):
        r = verify(self.bank, self.ledger)
        self.assertEqual(r["guild_directional_screened_items"], 1104)
        self.assertEqual(r["guild_directional_individually_assessed"], 70)
        self.assertEqual(r["guild_directional_screened_only"], 1034)
        self.assertEqual(r["guild_directional_core_items"], 29)
        self.assertEqual(r["guild_directional_convergence_items"], 7)
        self.assertEqual(r["guild_directional_active_coordinates"], 0)
        self.assertEqual(r["guild_directional_core_identified_signs"], 0)
        self.assertEqual(r["guild_directional_extended_identified_signs"], 0)

    def test_no_evidence_does_not_impute_center(self):
        rows = bounds(self.bank, {}, "core")
        for row in rows.values():
            self.assertEqual(full_interval(row), (Fraction(-1), Fraction(1)))
            self.assertEqual(row["directionalWeight4"], 0)
        p, eng = composition_bounds([rows[f"triad:0:{k}"] for k in range(3)])
        self.assertEqual(p, [(0, 1)] * 3)
        self.assertEqual(eng, (0, 1))

    def test_polarity_and_strength_use_full_denominator(self):
        bank = {
            "axis:a": {"axisId": "x", "weight": 1, "agreePole": "LEFT"},
            "axis:b": {"axisId": "x", "weight": 1.5, "agreePole": "RIGHT"},
            "tri:1": {"category": 0, "subcategory": 0, "strength": 4, "multiplier": -1},
        }
        ds = {"axis:a": {"scope": "core", "direction": 1},
              "tri:1": {"scope": "core", "direction": 1}}
        rows = bounds(bank, ds, "core")
        self.assertEqual(full_interval(rows["axis:x"]), (Fraction(-1), Fraction(2, 5)))
        self.assertEqual(full_interval(rows["triad:0:0"]), (Fraction(-1), Fraction(-1, 2)))

    def test_convergence_never_changes_core_panel(self):
        a = self.ledger["expectedBounds"]["core"]
        b = self.ledger["expectedBounds"]["convergence"]
        self.assertEqual(a["triad:3:1"]["directionalItems"], 0)
        self.assertEqual(b["triad:3:1"]["directionalItems"], 4)
        self.assertEqual(a["axis:representacao"], b["axis:representacao"])

    def test_invalid_directions_rejected(self):
        for sign in (0, 2, -2, True, None):
            with self.subTest(sign=sign):
                m = copy.deepcopy(self.ledger)
                m["decisions"]["tri:1"]["direction"] = sign
                with self.assertRaises(ValueError):
                    verify(self.bank, m)

    def test_author_scope_cannot_be_promoted_to_core(self):
        m = copy.deepcopy(self.ledger)
        m["decisions"]["tri:125"]["scope"] = "core"
        with self.assertRaisesRegex(ValueError, "author-specific core"):
            verify(self.bank, m)

    def test_missing_and_duplicate_screening_rejected(self):
        for duplicate in (False, True):
            m = copy.deepcopy(self.ledger)
            uids = m["screening"]["axis:moral"]["unresolvedUids"]
            if duplicate:
                uids.append(uids[0])
            else:
                uids.pop()
            with self.assertRaises(ValueError):
                verify(self.bank, m)

    def test_changed_item_and_endpoint_rejected(self):
        bank = copy.deepcopy(self.bank)
        bank["axis:moral_01"]["text"] += " alterado"
        with self.assertRaisesRegex(ValueError, "changed bank"):
            verify(bank, self.ledger)
        m = copy.deepcopy(self.ledger)
        m["expectedBounds"]["core"]["axis:economia"]["maxNumerator"] -= 1
        with self.assertRaisesRegex(ValueError, "changed endpoint"):
            verify(self.bank, m)

    def test_zero_support_fallback(self):
        def row(score):
            return {"weight4": 1, "minNumerator": 2 * score, "maxNumerator": 2 * score}
        p, eng = composition_bounds([row(-1), row(-1), row(-1)])
        self.assertEqual(p, [(Fraction(1, 3), Fraction(1, 3))] * 3)
        self.assertEqual(eng, (0, 0))
        p, eng = composition_bounds([row(1), row(-1), row(-1)])
        self.assertEqual(p, [(1, 1), (0, 0), (0, 0)])
        self.assertEqual(eng, (Fraction(1, 3), Fraction(1, 3)))


if __name__ == "__main__":
    unittest.main()
