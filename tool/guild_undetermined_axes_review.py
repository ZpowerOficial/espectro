#!/usr/bin/env python3
"""EP7c3e: diagnostic review of the five previously undetermined axes.

Candidate scores are observations of the selected editorial panel only.
A zero weighted mean is different from an empty panel and from a neutral
answer. Neither makes a previously missing catalog coordinate determined.
"""
from __future__ import annotations

import json
from fractions import Fraction

from audit_current_provenance import ROOT, read_bank, sha256
from guild_doctrinal_inference import WEIGHTED_REVIEW
from guild_documentary_bounds import DIRECTION_REVIEW
from guild_weighted_reconstruction import weight_polarity
from guild_robustness_review import read, require
from guild_diplomacy_review import summarize

REVIEW = "tool/curation/ep7c3e_guild_undetermined_axes_review.json"
AXES = ("comercio", "imigracao", "religiao", "moral", "tecnologia")
EXPECTED_CANDIDATES = {
    "comercio": 3, "imigracao": 0, "religiao": 4, "moral": 2, "tecnologia": 0,
}
SCOPES = {"unresolved", "convergence", "author_specific"}


def verify(bank, weighted, directional, ledger):
    require(ledger["schemaVersion"] == 1
            and ledger["phase"] == "EP7c3e-undetermined-axes-review"
            and ledger["currentId"] == weighted["currentId"] == "socialismo_guildista"
            and ledger["bankSha256"] == weighted["bankSha256"]
            == directional["bankSha256"] == sha256(bank)
            and ledger["scope"] == weighted["scope"]
            and ledger["decision"] == "diagnostic_only",
            "undetermined axes review header mismatch")
    sources = ledger["sources"]
    require(set(sources) == {
        "trade", "mutual", "hobsonTrade", "hobsonTariff", "industry", "culture",
        "pupils", "private", "women", "home", "colonies", "churches",
        "religionRecognition", "religionPower", "religionChoice", "hobsonFaith",
        "family", "science", "machinery", "automation", "archiveWomen",
    }, "undetermined axes source inventory")
    for source in sources.values():
        require(all(isinstance(source[k], str) and source[k].strip()
                    for k in ("url", "author", "title", "locator", "access", "fact")),
                "incomplete source")
    questions = {uid: q for uid, q in bank.items() if q.get("axisId") in AXES}
    require(len(questions) == 250 and questions.keys() == ledger["decisions"].keys(),
            "undetermined axes review not exhaustive")
    result = {}
    for axis in AXES:
        denominator = 0
        rows = []
        examined = 0
        for uid, q in questions.items():
            if q["axisId"] != axis:
                continue
            examined += 1
            w, polarity = weight_polarity(q)
            denominator += w
            record = ledger["decisions"][uid]
            require(uid not in weighted["decisions"]
                    and record["priorAnswer"] is None
                    and record["statement"] == q["text"], "changed or previously coded anchor: " + uid)
            prior = directional["decisions"].get(uid)
            require(record["priorDirection"] is None
                    and (not prior or prior["scope"] not in ("core", "convergence")),
                    "previous directional evidence cannot be discarded: " + uid)
            refs = record["refs"]
            scope = record["scope"]
            require(scope in SCOPES and record["rationale"].strip() and refs
                    and len(refs) == len(set(refs)) and all(ref in sources for ref in refs),
                    "incomplete decision: " + uid)
            value = record["candidateAnswer"]
            if record["disposition"] == "remain_uncoded":
                require(value is None and scope == "unresolved" and record["theme"] is None,
                        "unsupported or imputed answer: " + uid)
                continue
            require(record["disposition"] == "new_conditional_candidate"
                    and type(value) is int and value in (-1, 1)
                    and scope != "unresolved"
                    and isinstance(record["theme"], str) and record["theme"].strip(),
                    "invalid candidate: " + uid)
            authors = {sources[ref]["author"] for ref in refs}
            if scope == "convergence":
                require(authors == {"G. D. H. Cole", "S. G. Hobson"},
                        "missing author convergence: " + uid)
            else:
                # Citing a second author as a counterweight is not convergence.
                if axis == "religiao":
                    require("G. D. H. Cole" in authors
                            and bool({"religionRecognition", "religionPower"} & set(refs)),
                            "missing primary church-state evidence: " + uid)
                elif axis == "moral":
                    require("home" in refs and "women" in refs,
                            "missing author-specific family evidence or counterweight: " + uid)
                else:
                    require(False, "unexpected author-specific candidate: " + uid)
            rows.append({"uid": uid, "weight4": w, "polarity": polarity, "answer": value,
                         "theme": record["theme"], "scope": scope})
        require(examined == 50 and len(rows) == EXPECTED_CANDIDATES[axis],
                "candidate inventory: " + axis)
        candidate = summarize(rows, denominator)
        without_author = summarize([r for r in rows if r["scope"] != "author_specific"], denominator)
        contributions = {
            "negativeWeight4": sum(r["weight4"] for r in rows if r["answer"] * r["polarity"] < 0),
            "positiveWeight4": sum(r["weight4"] for r in rows if r["answer"] * r["polarity"] > 0),
            "neutralAnswers": sum(r["answer"] == 0 for r in rows),
        }
        result[axis] = {
            "examined": examined,
            "dispositions": {"remain_uncoded": examined - len(rows),
                             "new_conditional_candidate": len(rows)},
            "candidate": candidate,
            "withoutAuthorSpecific": without_author,
            "candidateUids": sorted(r["uid"] for r in rows),
            "signedContributions": contributions,
            "withoutTheme": {theme: summarize([r for r in rows if r["theme"] != theme], denominator)
                             for theme in sorted({r["theme"] for r in rows})},
            "withoutItem": {r["uid"]: summarize([x for x in rows if x["uid"] != r["uid"]], denominator)
                            for r in rows},
            "recommendation": "keep_indeterminate",
        }
    # The review contains no robust basis to activate one of these axes.
    # A structurally eligible author-only panel still lacks non-author-specific evidence.
    require(all(not r["withoutAuthorSpecific"]["structuralCoveragePass"]
                for r in result.values()), "review recommendation needs reconsideration")
    return {"examined": 250, "axes": result, "activeCatalogChanged": False}


def run(root=ROOT):
    return verify(read_bank(root), read(root, WEIGHTED_REVIEW),
                  read(root, DIRECTION_REVIEW), read(root, REVIEW))


if __name__ == "__main__":
    print("EP7c3e UNDETERMINED AXES "
          + json.dumps(run(), ensure_ascii=False, sort_keys=True, default=float))
