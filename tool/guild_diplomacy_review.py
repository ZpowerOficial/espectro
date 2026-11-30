#!/usr/bin/env python3
"""Read-only EP7c3e diplomacy reassessment and candidate sensitivity.

No candidate is activated in the catalog. All current numerical results are
preserved as a historical baseline for the integrated editorial review.
"""
from __future__ import annotations

import json
from fractions import Fraction

from audit_current_provenance import ROOT, read_bank, sha256
from guild_doctrinal_inference import WEIGHTED_REVIEW
from guild_weighted_reconstruction import weight_polarity
from guild_robustness_review import read, require

DIPLOMACY_REVIEW = "tool/curation/ep7c3e_guild_diplomacy_review.json"


def summarize(rows, denominator):
    weight = sum(r["weight4"] for r in rows)
    keys = sorted({r["polarity"] for r in rows})
    themes = sorted({r["theme"] for r in rows})
    return {
        "items": len(rows),
        "weightFraction": Fraction(weight, denominator),
        "score": Fraction(sum(r["weight4"] * r["polarity"] * r["answer"] for r in rows),
                          2 * weight) if weight else None,
        "polarities": keys,
        "themes": themes,
        "structuralCoveragePass": len(rows) >= 4 and keys == [-1, 1] and len(themes) >= 2,
    }


def verify(bank, weighted, ledger):
    require(ledger["schemaVersion"] == 1
            and ledger["phase"] == "EP7c3e-diplomacy-review"
            and ledger["currentId"] == weighted["currentId"] == "socialismo_guildista"
            and ledger["bankSha256"] == weighted["bankSha256"] == sha256(bank)
            and ledger["scope"] == weighted["scope"]
            and ledger["decision"] == "diagnostic_only", "diplomacy review header mismatch")
    sources = ledger["sources"]
    require(set(sources) == {"peace", "military", "hobsonPeace", "hobsonDefence",
                             "hobsonCompulsion", "movement"}, "diplomacy source inventory")
    for source in sources.values():
        require(all(isinstance(source[k], str) and source[k].strip()
                    for k in ("url", "author", "title", "locator", "access", "fact")),
                "incomplete diplomacy source")
    questions = {uid: q for uid, q in bank.items() if q.get("axisId") == "diplomacia"}
    require(len(questions) == 50 and questions.keys() == ledger["decisions"].keys(),
            "diplomacy review not exhaustive")
    counts = {"remain_uncoded": 0, "conditional_candidate": 0, "recommend_withhold": 0}
    rows, prior_rows = [], []
    denominator = 0
    for uid, q in questions.items():
        record = ledger["decisions"][uid]
        prior = weighted["decisions"].get(uid)
        old = prior["answer"] if prior else None
        w, p = weight_polarity(q)
        denominator += w
        require(record["statement"] == q["text"] and record["priorAnswer"] == old,
                "changed diplomacy anchor: " + uid)
        disposition = record["disposition"]
        require(disposition in counts and record["rationale"].strip()
                and record["refs"] and all(ref in sources for ref in record["refs"]),
                "invalid diplomacy decision: " + uid)
        require((disposition == "remain_uncoded") == (old is None),
                "unreviewed answer introduced: " + uid)
        value = record["candidateAnswer"]
        if old is not None:
            prior_rows.append({"uid": uid, "weight4": w, "polarity": p, "answer": old,
                               "theme": prior["theme"]})
        if disposition == "conditional_candidate":
            require(type(value) is int and value in (-1, 1) and old * value > 0,
                    "invalid candidate intensity or sign: " + uid)
            rows.append({"uid": uid, "weight4": w, "polarity": p, "answer": value,
                         "theme": prior["theme"]})
        else:
            require(value is None, "unsupported candidate: " + uid)
        counts[disposition] += 1
    require(counts == {"remain_uncoded": 39, "conditional_candidate": 6, "recommend_withhold": 5},
            "diplomacy decision inventory")
    require(len(prior_rows) == 11, "diplomacy historical inventory")
    # The military voluntarism item has a direct basis only in Cole's
    # proposal; Hobson's economic-compulsion discussion is a limitation,
    # not corroboration of the specific military policy.
    without_author_specific = [r for r in rows if r["uid"] != "axis:diplomacia_09"]
    return {"examined": len(questions), "dispositions": counts,
            "prior": summarize(prior_rows, denominator),
            "candidate": summarize(rows, denominator),
            "candidateWithoutAuthorSpecificConscription": summarize(without_author_specific, denominator),
            "newlyCodedItems": 0, "activeCatalogChanged": False,
            "candidateUids": sorted(r["uid"] for r in rows),
            "withoutTheme": {theme: summarize([r for r in rows if r["theme"] != theme], denominator)
                             for theme in sorted({r["theme"] for r in rows})}}


def run(root=ROOT):
    return verify(read_bank(root), read(root, WEIGHTED_REVIEW), read(root, DIPLOMACY_REVIEW))


if __name__ == "__main__":
    print("EP7c3e DIPLOMACY " + json.dumps(run(), ensure_ascii=False, sort_keys=True, default=float))
