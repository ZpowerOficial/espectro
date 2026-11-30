#!/usr/bin/env python3
"""Read-only review of territorial structure and democratic representation."""
from __future__ import annotations

import json

from audit_current_provenance import ROOT, read_bank, sha256
from guild_doctrinal_inference import WEIGHTED_REVIEW
from guild_documentary_bounds import DIRECTION_REVIEW
from guild_weighted_reconstruction import weight_polarity
from guild_robustness_review import read, require
from guild_diplomacy_review import summarize

INSTITUTIONAL_REVIEW = "tool/curation/ep7c3e_guild_institutional_review.json"
AXES = ("estrutura", "representacao")
SCOPES = {"unresolved", "movement_core", "convergence", "author_specific"}
COUNTS = {
    "estrutura": {"conditional_candidate": 7, "new_conditional_candidate": 1,
                  "recommend_withhold": 4, "remain_uncoded": 38},
    "representacao": {"conditional_candidate": 11, "new_conditional_candidate": 8,
                      "recommend_withhold": 4, "remain_uncoded": 27},
}


def verify(bank, weighted, directional, ledger):
    require(ledger["schemaVersion"] == 1
            and ledger["phase"] == "EP7c3e-institutional-review"
            and ledger["currentId"] == weighted["currentId"] == "socialismo_guildista"
            and ledger["bankSha256"] == weighted["bankSha256"]
            == directional["bankSha256"] == sha256(bank)
            and ledger["scope"] == weighted["scope"]
            and ledger["decision"] == "diagnostic_only",
            "institutional review header mismatch")
    sources = ledger["sources"]
    require(set(sources) == {"program", "diffusion", "local", "national", "justice",
                             "schools", "recall", "leaders", "finance", "defence",
                             "federal", "sovereignty", "budget", "speech"},
            "institutional source inventory")
    for source in sources.values():
        require(all(isinstance(source[k], str) and source[k].strip()
                    for k in ("url", "author", "title", "locator", "access", "fact")),
                "incomplete institutional source")
    questions = {uid: q for uid, q in bank.items() if q.get("axisId") in AXES}
    require(len(questions) == 100 and questions.keys() == ledger["decisions"].keys(),
            "institutional review not exhaustive")
    result = {}
    for axis in AXES:
        counts = dict.fromkeys(COUNTS[axis], 0)
        denominator = 0
        candidates, baseline, earlier_directions = [], [], []
        for uid, q in questions.items():
            if q["axisId"] != axis:
                continue
            w, polarity = weight_polarity(q)
            denominator += w
            record = ledger["decisions"][uid]
            prior = weighted["decisions"].get(uid)
            old = prior["answer"] if prior else None
            prev = directional["decisions"].get(uid)
            sign = prev["direction"] if prev and prev["scope"] in ("core", "convergence") else None
            require(record["statement"] == q["text"] and record["priorAnswer"] == old
                    and record["priorDirection"] == sign, "changed institutional anchor: " + uid)
            disposition = record["disposition"]
            scope = record["scope"]
            refs = record["refs"]
            require(disposition in counts and scope in SCOPES and record["theme"].strip()
                    and record["rationale"].strip() and refs
                    and len(refs) == len(set(refs)) and all(ref in sources for ref in refs),
                    "incomplete institutional decision: " + uid)
            require((disposition in ("remain_uncoded", "new_conditional_candidate")) == (old is None),
                    "incorrect previous answer status: " + uid)
            value = record["candidateAnswer"]
            if old is not None:
                baseline.append({"uid": uid, "weight4": w, "polarity": polarity,
                                 "answer": old, "theme": prior["theme"]})
            if disposition in ("conditional_candidate", "new_conditional_candidate"):
                require(type(value) is int and value in (-2, -1, 1, 2)
                        and scope != "unresolved",
                        "invalid institutional candidate: " + uid)
                require(abs(value) == 1 or scope == "movement_core",
                        "unsupported strong institutional answer: " + uid)
                if old is not None:
                    require(old * value > 0, "unexpected institutional reversal: " + uid)
                if scope == "movement_core":
                    require("program" in refs and "diffusion" in refs,
                            "missing movement account: " + uid)
                if scope == "convergence":
                    require({sources[ref]["author"] for ref in refs}
                            == {"G. D. H. Cole", "S. G. Hobson"},
                            "missing author convergence: " + uid)
                candidates.append({"uid": uid, "weight4": w, "polarity": polarity,
                                   "answer": value, "theme": record["theme"], "scope": scope})
            else:
                require(value is None and scope == "unresolved",
                        "unsupported institutional answer: " + uid)
            if sign is not None:
                require(value is not None and sign * value > 0,
                        "earlier directional evidence lost or reversed: " + uid)
                earlier_directions.append(uid)
            counts[disposition] += 1
        require(counts == COUNTS[axis], "institutional decision inventory: " + axis)
        result[axis] = {
            "examined": sum(counts.values()),
            "dispositions": counts,
            "prior": summarize(baseline, denominator),
            "candidate": summarize(candidates, denominator),
            "withoutAuthorSpecific": summarize(
                [r for r in candidates if r["scope"] != "author_specific"], denominator),
            "movementCoreOnly": summarize(
                [r for r in candidates if r["scope"] == "movement_core"], denominator),
            "withoutTheme": {t: summarize(
                [r for r in candidates if r["theme"] != t], denominator)
                for t in sorted({r["theme"] for r in candidates})},
            "candidateUids": sorted(r["uid"] for r in candidates),
            "earlierDirectionalUids": sorted(earlier_directions),
        }
    return {"examined": 100, "axes": result, "activeCatalogChanged": False}


def run(root=ROOT):
    return verify(read_bank(root), read(root, WEIGHTED_REVIEW),
                  read(root, DIRECTION_REVIEW), read(root, INSTITUTIONAL_REVIEW))


if __name__ == "__main__":
    print("EP7c3e INSTITUTIONS " + json.dumps(run(), ensure_ascii=False, sort_keys=True, default=float))
