#!/usr/bin/env python3
"""EP7c3e: diagnostic intervention reassessment, not catalog activation."""
from __future__ import annotations

import json

from audit_current_provenance import ROOT, read_bank, sha256
from guild_doctrinal_inference import WEIGHTED_REVIEW
from guild_weighted_reconstruction import weight_polarity
from guild_robustness_review import read, require
from guild_diplomacy_review import summarize

INTERVENTION_REVIEW = "tool/curation/ep7c3e_guild_intervention_review.json"


def verify(bank, weighted, ledger):
    require(ledger["schemaVersion"] == 1
            and ledger["phase"] == "EP7c3e-intervention-review"
            and ledger["currentId"] == weighted["currentId"] == "socialismo_guildista"
            and ledger["bankSha256"] == weighted["bankSha256"] == sha256(bank)
            and ledger["scope"] == weighted["scope"]
            and ledger["decision"] == "diagnostic_only", "intervention review header mismatch")
    sources = ledger["sources"]
    require(set(sources) == {"diversity", "russia", "federation", "firstDuty",
                             "democracyAid", "ideas", "publicPolicy", "colonies",
                             "movement", "historicalSplit"}, "intervention source inventory")
    for s in sources.values():
        require(all(isinstance(s[k], str) and s[k].strip()
                    for k in ("url", "author", "title", "locator", "access", "fact")),
                "incomplete intervention source")
    questions = {uid: q for uid, q in bank.items() if q.get("axisId") == "intervencao"}
    require(len(questions) == 50 and questions.keys() == ledger["decisions"].keys(),
            "intervention review not exhaustive")
    counts = {"remain_uncoded": 0, "conditional_candidate": 0,
              "new_conditional_candidate": 0, "recommend_withhold": 0}
    rows, prior_rows = [], []
    denominator = 0
    for uid, q in questions.items():
        record = ledger["decisions"][uid]
        prior = weighted["decisions"].get(uid)
        old = prior["answer"] if prior else None
        w, p = weight_polarity(q)
        denominator += w
        require(record["statement"] == q["text"] and record["priorAnswer"] == old,
                "changed intervention anchor: " + uid)
        disposition = record["disposition"]
        require(disposition in counts and record["rationale"].strip()
                and record["refs"] and all(ref in sources for ref in record["refs"])
                and record["scope"] in ("author_specific", "author_convergence_or_unresolved"),
                "invalid intervention decision: " + uid)
        require((disposition in ("remain_uncoded", "new_conditional_candidate")) == (old is None),
                "incorrect previous answer status: " + uid)
        value = record["candidateAnswer"]
        if old is not None:
            prior_rows.append({"uid": uid, "weight4": w, "polarity": p, "answer": old,
                               "theme": prior["theme"]})
        if disposition in ("conditional_candidate", "new_conditional_candidate"):
            require(type(value) is int and value in (-1, 1), "invalid candidate intensity: " + uid)
            if old is not None:
                require(old * value > 0, "unexpected candidate reversal: " + uid)
            else:
                require(uid == "axis:intervencao_49" and value == -1
                        and record["scope"] == "author_specific"
                        and {"ideas", "democracyAid"} <= set(record["refs"]),
                        "unsupported new intervention candidate: " + uid)
            rows.append({"uid": uid, "weight4": w, "polarity": p, "answer": value,
                         "theme": prior["theme"] if prior else "difusao de ideias",
                         "scope": record["scope"]})
        else:
            require(value is None, "unsupported candidate: " + uid)
        counts[disposition] += 1
    require(counts == {"remain_uncoded": 40, "conditional_candidate": 4,
                       "new_conditional_candidate": 1, "recommend_withhold": 5},
            "intervention decision inventory")
    require(len(prior_rows) == 9, "intervention historical inventory")
    return {"examined": len(questions), "dispositions": counts,
            "prior": summarize(prior_rows, denominator),
            "candidate": summarize(rows, denominator),
            "withoutNewCandidate": summarize([r for r in rows if r["uid"] != "axis:intervencao_49"],
                                             denominator),
            "withoutAuthorSpecific": summarize([r for r in rows if r["scope"] != "author_specific"],
                                               denominator),
            "candidateUids": sorted(r["uid"] for r in rows),
            "activeCatalogChanged": False}


def run(root=ROOT):
    return verify(read_bank(root), read(root, WEIGHTED_REVIEW), read(root, INTERVENTION_REVIEW))


if __name__ == "__main__":
    print("EP7c3e INTERVENTION " + json.dumps(run(), ensure_ascii=False, sort_keys=True, default=float))
