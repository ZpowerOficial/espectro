#!/usr/bin/env python3
"""EP7c3e: selection sensitivity and an explicit item-level Power re-review.

Read-only diagnostics. Hypothetical missing-answer endpoints are NOT imputations
or replacements for the catalog; absence of a source is not neutrality.
"""
from __future__ import annotations

import itertools
import json
from fractions import Fraction
from pathlib import Path

from guild_weighted_reconstruction import group, weight_polarity
from guild_doctrinal_inference import REVIEW, WEIGHTED_REVIEW
from guild_documentary_bounds import DIRECTION_REVIEW
from audit_current_provenance import ROOT, read_bank, sha256

POWER_REVIEW = "tool/curation/ep7c3e_guild_power_review.json"


def require(condition, message):
    if not condition:
        raise ValueError("EP7c3e: " + message)


def read(root, path):
    return json.loads((root / path).read_text(encoding="utf-8"))


def panel(items, bank_weight):
    weight = sum(i["weight"] for i in items)
    numerator = sum(i["weight"] * i["signed"] for i in items)
    return {
        "items": len(items),
        "bankWeightFraction": Fraction(weight, bank_weight),
        "score": Fraction(numerator, 2 * weight) if weight else None,
    }


def bounds(items, bank_weight, vary_intensity):
    """Exact full-bank extrema if all uncoded items range over [-2,+2]."""
    weight = sum(i["weight"] for i in items)
    free = 2 * (bank_weight - weight)
    low = sum(i["weight"] * (i["lo"] if vary_intensity else i["signed"])
              for i in items)
    high = sum(i["weight"] * (i["hi"] if vary_intensity else i["signed"])
               for i in items)
    return [Fraction(low - free, 2 * bank_weight),
            Fraction(high + free, 2 * bank_weight)]


def compositions(intervals):
    """Exact extrema under independent vertex bounds (not a confidence region)."""
    supports = [[(a + 1) / 2, (b + 1) / 2] for a, b in intervals]
    result, engagement = [], []
    for corner in itertools.product(*supports):
        total = sum(corner)
        result.append([x / total for x in corner] if total else [Fraction(1, 3)] * 3)
        engagement.append(total / 3)
    return {"composition": [[min(p[v] for p in result), max(p[v] for p in result)]
                            for v in range(3)],
            "engagement": [min(engagement), max(engagement)]}


def verify_power(bank, weighted, ledger):
    require(ledger["schemaVersion"] == 1 and ledger["phase"] == "EP7c3e-power-review"
            and ledger["currentId"] == weighted["currentId"] == "socialismo_guildista"
            and ledger["bankSha256"] == weighted["bankSha256"] == sha256(bank)
            and ledger["scope"] == weighted["scope"]
            and ledger["decision"] == "diagnostic_only_recommend_withhold_power_coordinate",
            "power review header mismatch")
    sources = ledger["sources"]
    require(set(sources) == {"judicial", "private", "arms", "speech", "compulsion", "movement"},
            "source inventory")
    for source in sources.values():
        require(all(isinstance(source[k], str) and source[k].strip()
                    for k in ("source", "url", "locator", "access", "fact")),
                "incomplete source")
    power = {uid: q for uid, q in bank.items() if q.get("axisId") == "poder"}
    require(len(power) == 50 and power.keys() == ledger["decisions"].keys(),
            "power review not exhaustive")
    counts = {"remain_uncoded": 0, "conditional_retain_for_review": 0, "recommend_withhold": 0}
    retained = []
    for uid, q in power.items():
        record = ledger["decisions"][uid]
        prior = weighted["decisions"].get(uid)
        old = prior["answer"] if prior else None
        require(record["statement"] == q["text"] and record["priorAnswer"] == old
                and record["newAnswer"] is None, "altered anchor or imputed response: " + uid)
        disposition = record["disposition"]
        require(disposition in counts and (disposition == "remain_uncoded") == (old is None)
                and record["rationale"].strip() and record["refs"]
                and all(x in sources for x in record["refs"]), "invalid disposition: " + uid)
        counts[disposition] += 1
        if disposition == "conditional_retain_for_review":
            retained.append(uid)
    require(counts == {"remain_uncoded": 44, "conditional_retain_for_review": 2,
                       "recommend_withhold": 4}, "power decision inventory")
    require(set(retained) == {"axis:poder_04", "axis:poder_16"}, "changed retained anchors")
    keys = {weight_polarity(power[uid])[1] for uid in retained}
    require(keys == {1}, "changed retained polarity")
    return {"examined": len(power), "dispositions": counts,
            "retainedUids": sorted(retained), "retainedPolarities": sorted(keys),
            "structuralCoveragePass": len(retained) >= 4 and keys == {-1, 1},
            "newAnswers": 0, "coordinateRecommendation": "withhold"}


def diagnose(bank, review, weighted, direction, power):
    require(len(bank) == 1104 and sha256(bank) == weighted["bankSha256"] == review["bankSha256"]
            == direction["bankSha256"], "bank mismatch")
    decisions = weighted["decisions"]
    facts = {**review["evidence"], **weighted["additionalEvidence"]}
    require(len(decisions) == 239 and decisions.keys() <= bank.keys(),
            "weighted decision inventory")
    constrained = {uid: d for uid, d in direction["decisions"].items()
                   if d["scope"] in ("core", "convergence")}
    missing = sorted(constrained.keys() - decisions.keys())
    flips = sorted(uid for uid, d in constrained.items()
                   if uid in decisions and d["direction"] * decisions[uid]["answer"] <= 0)
    require(len(constrained) == 36 and not missing and not flips,
            "prior directional decisions missing or reversed")
    groups = {}
    for uid, q in bank.items():
        w, polarity = weight_polarity(q)
        r = groups.setdefault(group(q), {"bankItems": 0, "bankWeight": 0, "items": []})
        r["bankItems"] += 1
        r["bankWeight"] += w
        if uid not in decisions:
            continue
        d = decisions[uid]
        require(d["statement"] == q["text"], "statement mismatch: " + uid)
        signed = [a * polarity for a in d["plausible"]]
        r["items"].append({"weight": w, "signed": polarity * d["answer"],
                           "lo": min(signed), "hi": max(signed), "theme": d["theme"],
                           "sources": {facts[x]["source"] for x in d["refs"]},
                           "movementTagged": d["scope"] == "movement_account_plus_context"})
    require(len(groups) == 30, "group inventory")
    result = {}
    for key, r in sorted(groups.items()):
        items, weight = r["items"], r["bankWeight"]
        sources = sorted({s for item in items for s in item["sources"]})
        themes = sorted({i["theme"] for i in items})
        result[key] = {
            "bankItems": r["bankItems"], "bankWeight4": weight,
            "selected": panel(items, weight),
            "fullBankFixedSelected": bounds(items, weight, False),
            "fullBankVariedSelected": bounds(items, weight, True),
            # This label means citation-tagged, NOT independently established
            # movement consensus. Removing a source removes every linked item,
            # even if other sources are also cited.
            "movementTaggedOnly": panel([i for i in items if i["movementTagged"]], weight),
            "withoutSource": {s: panel([i for i in items if s not in i["sources"]], weight)
                              for s in sources},
            "withoutTheme": {t: panel([i for i in items if t != i["theme"]], weight)
                             for t in themes},
        }
    identified = {}
    triangles = {}
    for mode in ("fullBankFixedSelected", "fullBankVariedSelected"):
        identified[mode] = [k for k, r in result.items() if r[mode][0] > 0 or r[mode][1] < 0]
        triangles[mode] = {str(c): compositions([result[f"triad:{c}:{v}"][mode]
                                                 for v in range(3)]) for c in range(6)}
    return {
        "phase": "EP7c3e", "diagnosticOnly": True, "bankItems": len(bank),
        "selectedItems": len(decisions), "uncodedItems": len(bank) - len(decisions),
        "priorConstrained": len(constrained), "priorMissing": missing, "priorFlipped": flips,
        "groups": result, "identifiedSigns": identified, "triadBounds": triangles,
        "powerReview": verify_power(bank, weighted, power),
    }


def run(root=ROOT):
    return diagnose(read_bank(root), read(root, REVIEW), read(root, WEIGHTED_REVIEW),
                    read(root, DIRECTION_REVIEW), read(root, POWER_REVIEW))


if __name__ == "__main__":
    print("EP7c3e RESULT " + json.dumps(run(), ensure_ascii=False, sort_keys=True, default=float))
