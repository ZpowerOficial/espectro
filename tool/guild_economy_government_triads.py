#!/usr/bin/env python3
"""Read-only EP7c3e triad review with exact rational vertex and composition panels."""
from __future__ import annotations

import json
from fractions import Fraction

from audit_current_provenance import ROOT, read_bank, sha256
from guild_doctrinal_inference import WEIGHTED_REVIEW
from guild_documentary_bounds import DIRECTION_REVIEW
from guild_weighted_reconstruction import weight_polarity, alternatives
from guild_robustness_review import read, require, bounds, compositions

REVIEW = "tool/curation/ep7c3e_guild_economy_government_triads.json"
CATEGORIES = (0, 4)
COUNTS = {
    0: {"remain_uncoded": 47, "conditional_candidate": 30,
        "recommend_withhold": 6, "new_conditional_candidate": 1},
    4: {"remain_uncoded": 30, "conditional_candidate": 38,
        "recommend_withhold": 12, "new_conditional_candidate": 4},
}
CORE_REFS = {"ownership", "transition", "maintenance", "program", "diffusion", "plural"}


def summarize(rows, bank_weight):
    weight = sum(r["weight"] for r in rows)
    numerator = sum(r["weight"] * r["signed"] for r in rows)
    polarities = sorted({r["polarity"] for r in rows})
    themes = sorted({r["theme"] for r in rows})
    return {
        "items": len(rows), "bankWeight4": bank_weight, "selectedWeight4": weight,
        "numerator": numerator, "weightFraction": Fraction(weight, bank_weight),
        "score": Fraction(numerator, 2 * weight) if weight else None,
        "polarities": polarities, "themes": themes,
        # The EP7c3d triad threshold is two items per vertex, not four.
        "structuralCoveragePass": len(rows) >= 2 and polarities == [-1, 1]
                                  and len(themes) >= 2,
    }


def compose(vertices):
    scores = [v["score"] for v in vertices]
    if any(x is None for x in scores):
        return None
    support = [(1 + x) / 2 for x in scores]
    total = sum(support)
    return {"composition": [x / total for x in support] if total
                           else [Fraction(1, 3)] * 3,
            "engagement": total / 3,
            "structuralCoveragePass": all(v["structuralCoveragePass"] for v in vertices)}


def verify(bank, weighted, directional, ledger):
    require(ledger["schemaVersion"] == 1
            and ledger["phase"] == "EP7c3e-economy-government-triads"
            and ledger["currentId"] == weighted["currentId"] == "socialismo_guildista"
            and ledger["bankSha256"] == weighted["bankSha256"]
            == directional["bankSha256"] == sha256(bank)
            and ledger["scope"] == weighted["scope"]
            and ledger["decision"] == "diagnostic_only", "triad review header mismatch")
    sources = ledger["sources"]
    for source in sources.values():
        require(all(isinstance(source[k], str) and source[k].strip()
                    for k in ("url", "author", "title", "locator", "access", "fact")),
                "incomplete source")
    questions = {uid: q for uid, q in bank.items() if q.get("category") in CATEGORIES
                 and "axisId" not in q}
    require(len(questions) == 168 and questions.keys() == ledger["decisions"].keys(),
            "triad review not exhaustive")
    result = {}
    for cat in CATEGORIES:
        counts = dict.fromkeys(COUNTS[cat], 0)
        groups = {v: {"bankWeight": 0, "bankItems": 0, "prior": [], "candidate": []}
                  for v in range(3)}
        directions = []
        for uid, q in questions.items():
            if q["category"] != cat:
                continue
            vertex = q["subcategory"]
            weight, polarity = weight_polarity(q)
            g = groups[vertex]
            g["bankWeight"] += weight
            g["bankItems"] += 1
            r = ledger["decisions"][uid]
            prev = weighted["decisions"].get(uid)
            old = prev["answer"] if prev else None
            direction = directional["decisions"].get(uid)
            sign = direction["direction"] if direction and direction["scope"] in (
                "core", "convergence") else None
            require(r["statement"] == q["text"] and r["category"] == cat
                    and r["subcategory"] == vertex and r["priorAnswer"] == old
                    and r["priorDirection"] == sign, "changed triad anchor: " + uid)
            refs, scope, status, value = (r[k] for k in
                                        ("refs", "scope", "disposition", "candidateAnswer"))
            require(status in counts and r["rationale"].strip() and refs
                    and len(refs) == len(set(refs)) and all(ref in sources for ref in refs),
                    "incomplete triad decision: " + uid)
            require((status in ("remain_uncoded", "new_conditional_candidate")) == (old is None),
                    "incorrect previous answer status: " + uid)
            if old is not None:
                g["prior"].append({"uid": uid, "weight": weight, "polarity": polarity,
                                   "signed": polarity * old, "theme": prev["theme"]})
            if status in ("conditional_candidate", "new_conditional_candidate"):
                require(type(value) is int and value in (-2, -1, 1, 2)
                        and scope in ("movement_core", "convergence", "author_specific")
                        and isinstance(r["theme"], str) and r["theme"].strip(),
                        "invalid triad candidate: " + uid)
                require(abs(value) == 1 or scope == "movement_core",
                        "unsupported strong triad answer: " + uid)
                if old is not None:
                    require(old * value > 0, "unexpected raw answer reversal: " + uid)
                if scope == "movement_core":
                    require(bool(CORE_REFS & set(refs)), "missing movement account: " + uid)
                if scope == "convergence":
                    require({sources[x]["author"] for x in refs}
                            == {"G. D. H. Cole", "S. G. Hobson"},
                            "missing author convergence: " + uid)
                signed_alternatives = [polarity * a for a in alternatives(value)]
                g["candidate"].append({
                    "uid": uid, "weight": weight, "polarity": polarity,
                    "signed": polarity * value, "scope": scope, "theme": r["theme"],
                    "lo": min(signed_alternatives), "hi": max(signed_alternatives),
                })
            else:
                require(value is None and scope == "unresolved" and r["theme"] is None,
                        "unsupported or imputed answer: " + uid)
            if sign is not None:
                require(value is not None and sign * value > 0,
                        "earlier directional evidence lost or reversed: " + uid)
                directions.append(uid)
            counts[status] += 1
        require(counts == COUNTS[cat] and sum(g["bankItems"] for g in groups.values()) == 84,
                "triad decision inventory")
        panels = {}
        for v, g in groups.items():
            rows, weight = g["candidate"], g["bankWeight"]
            panels[str(v)] = {
                "bankItems": g["bankItems"],
                "prior": summarize(g["prior"], weight),
                "candidate": summarize(rows, weight),
                "withoutAuthorSpecific": summarize(
                    [r for r in rows if r["scope"] != "author_specific"], weight),
                "movementCoreOnly": summarize([r for r in rows if r["scope"] == "movement_core"], weight),
                "withoutTheme": {t: summarize([r for r in rows if r["theme"] != t], weight)
                                 for t in sorted({r["theme"] for r in rows})},
                "fullBankFixedSelected": bounds(rows, weight, False),
                "fullBankVariedSelected": bounds(rows, weight, True),
            }
        summary = {k: compose([panels[str(v)][k] for v in range(3)])
                   for k in ("prior", "candidate", "withoutAuthorSpecific", "movementCoreOnly")}
        # Full-bank extremes are mathematical possibilities, not inferred
        # responses, and not confidence intervals. No empty vertex gets a score.
        full_bank = {k: compositions([panels[str(v)][k] for v in range(3)])
                     for k in ("fullBankFixedSelected", "fullBankVariedSelected")}
        result[str(cat)] = {"examined": 84, "dispositions": counts,
                            "vertices": panels, "panels": summary,
                            "fullBankBounds": full_bank,
                            "earlierDirectionalUids": sorted(directions)}
    return {"examined": 168, "triads": result, "activeCatalogChanged": False}


def run(root=ROOT):
    return verify(read_bank(root), read(root, WEIGHTED_REVIEW),
                  read(root, DIRECTION_REVIEW), read(root, REVIEW))


if __name__ == "__main__":
    print("EP7c3e TRIADS " + json.dumps(run(), ensure_ascii=False, sort_keys=True, default=float))
