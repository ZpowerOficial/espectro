#!/usr/bin/env python3
"""Weighted documentary reconstruction on the Espectro instrument.

No response is manufactured for an undocumented item. Intervals are
conditional on the selected items, not confidence intervals or full-bank
identification; see EP7c3c for the latter.
"""
from __future__ import annotations

import itertools
import math

WEIGHTED_REVIEW = "tool/curation/ep7c3d_guild_weighted_reconstruction.json"
METHOD = "weighted_documentary_reconstruction_v1"


def require(ok, msg):
    if not ok:
        raise ValueError("EP7c3d weighted: " + msg)


def dim(q):
    return "axis:" + q["axisId"] if "axisId" in q else "triad:" + str(q["category"])


def group(q):
    return dim(q) if "axisId" in q else dim(q) + ":" + str(q["subcategory"])


def weight_polarity(q):
    if "axisId" in q:
        w = q["weight"] * 4
        require(w > 0 and int(w) == w and q["agreePole"] in ("LEFT", "RIGHT"), "invalid axis weight/key")
        return int(w), -1 if q["agreePole"] == "LEFT" else 1
    require(type(q["strength"]) is int and 1 <= q["strength"] <= 4
            and q["multiplier"] in (-1, 1), "invalid vertex weight/key")
    return 3 + q["strength"], q["multiplier"]


def alternatives(answer):
    require(type(answer) is int and answer in (-2, -1, 1, 2), "invalid attributed answer")
    return {-2: [-2, -1], -1: [-2, -1, 0], 1: [0, 1, 2], 2: [1, 2]}[answer]


def same(a, b):
    if isinstance(a, dict):
        return isinstance(b, dict) and a.keys() == b.keys() and all(same(v, b[k]) for k, v in a.items())
    if isinstance(a, list):
        return isinstance(b, list) and len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if isinstance(a, (float, int)):
        return type(b) in (int, float) and math.isclose(a, b, abs_tol=1e-12, rel_tol=1e-12)
    return a == b


def calculate(bank, review, weighted):
    from audit_current_provenance import sha256

    require(weighted.get("schemaVersion") == 1 and weighted.get("phase") == "EP7c3d-weighted"
            and weighted.get("currentId") == review["currentId"] == "socialismo_guildista"
            and weighted.get("method") == METHOD
            and weighted.get("scope") == review["scope"], "invalid review header")
    require(len(bank) == 1104 and weighted["bankSha256"] == review["bankSha256"] == sha256(bank),
            "changed bank")
    facts = {**review["evidence"], **weighted["additionalEvidence"]}
    require(set(weighted["additionalEvidence"]) == {"civicServices"}, "additional evidence inventory")
    for fact in facts.values():
        require(fact["source"] in review["sources"] and fact["locator"].strip()
                and fact["fact"].strip(), "invalid fact")
    decisions = weighted["decisions"]
    require(len(decisions) == 239 and set(decisions) <= set(bank), "unexpected item inventory")
    active = {k for k, r in review["dimensions"].items() if r["decision"] == "inferred"}
    groups = {}
    for uid, q in bank.items():
        k = group(q)
        w, polarity = weight_polarity(q)
        r = groups.setdefault(k, dict(bankItems=0, bankWeight4=0, selected=0, selectedWeight4=0,
            numerator=0, minNumerator=0, maxNumerator=0, polarityCounts={"-1":0,"1":0}, themes=set()))
        r["bankItems"] += 1
        r["bankWeight4"] += w
        if uid not in decisions:
            continue
        d = decisions[uid]
        require(d["dimension"] == dim(q) and dim(q) in active and d["statement"] == q["text"],
                "wrong or changed anchor: " + uid)
        require(d["theme"].strip() and d["rationale"].strip() and d["refs"]
                and len(set(d["refs"])) == len(d["refs"]) and all(ref in facts for ref in d["refs"]),
                "missing justification: " + uid)
        source_ids = {facts[x]["source"] for x in d["refs"]}
        require(source_ids & {"cole20", "cole22", "hobson19"}, "no primary basis: " + uid)
        scope = "movement_account_plus_context" if "cole22" in source_ids else "author_specific_or_convergent"
        require(d["scope"] == scope and d["plausible"] == alternatives(d["answer"]),
                "incorrect source scope or sensitivity: " + uid)
        r["selected"] += 1
        r["selectedWeight4"] += w
        r["numerator"] += w * polarity * d["answer"]
        ends = [v * polarity * w for v in d["plausible"]]
        r["minNumerator"] += min(ends)
        r["maxNumerator"] += max(ends)
        r["polarityCounts"][str(polarity)] += 1
        r["themes"].add(d["theme"])
    out = {k: {} for k in ("axes", "triangles", "vertexScores", "triadEngagement", "sensitivity", "coverage")}
    tolerances = {}

    def score(r, key="numerator"):
        return r[key] / (2 * r["selectedWeight4"])

    for k, r in groups.items():
        if not r["selected"]:
            continue
        require(r["selected"] >= (4 if k.startswith("axis:") else 2)
                and all(r["polarityCounts"].values()) and len(r["themes"]) >= 2,
                "insufficient structural coverage: " + k)
        out["coverage"][k] = dict(selected=r["selected"], bankItems=r["bankItems"],
            weightFraction=r["selectedWeight4"]/r["bankWeight4"],
            polarityCounts=r["polarityCounts"], themes=len(r["themes"]))
        if k.startswith("axis:"):
            mu = score(r)
            interval = [score(r, "minNumerator"), score(r, "maxNumerator")]
            out["axes"][k[5:]] = mu
            out["sensitivity"][k] = interval
            raw = max(abs(x-mu) for x in interval)
            tolerances[k] = dict(raw=raw, operational=max(.14, min(.70, raw)))

    for k in sorted(active):
        if not k.startswith("triad:"):
            continue
        c = k.split(":")[1]
        rs = [groups[f"{k}:{v}"] for v in range(3)]
        require(all(r["selected"] >= 2 for r in rs), "missing vertex: " + k)
        vs = [score(r) for r in rs]
        us = [(v+1)/2 for v in vs]
        def composition(s):
            total = sum(s)
            return [v/total for v in s] if total else [1/3]*3
        p = composition(us)
        out["vertexScores"][c] = vs
        out["triangles"][c] = p
        out["triadEngagement"][c] = sum(us)/3
        intervals = [[(score(r, end)+1)/2 for end in ("minNumerator", "maxNumerator")] for r in rs]
        corners = [composition(s) for s in itertools.product(*intervals)]
        out["sensitivity"][k] = [[min(c[v] for c in corners), max(c[v] for c in corners)] for v in range(3)]
        raw = max(math.sqrt(sum((a-b)**2 for a,b in zip(p,c))/2) for c in corners)
        tolerances[k] = dict(raw=raw, operational=max(.12, min(.50, raw)))

    require(active == {"axis:"+k for k in out["axes"]} | {"triad:"+k for k in out["triangles"]},
            "active dimension inventory")
    require(same(out, weighted["expected"]), "weighted scores, coverage or sensitivity diverged")
    return out, tolerances


def format_interval(x):
    return "[" + ", ".join(f"{v:+.4f}" for v in x) + "]"


def build_detail(dim_key, scores, tolerances, decisions):
    rows = [d for d in decisions.values() if d["dimension"] == dim_key]
    if dim_key.startswith("axis:"):
        coverage = scores["coverage"][dim_key]
        interval = format_interval(scores["sensitivity"][dim_key])
        desc = (f"{coverage['selected']}/{coverage['bankItems']} enunciados; "
                f"{coverage['weightFraction']:.1%} do peso do banco dimensional. "
                f"mu={scores['axes'][dim_key[5:]]:+.6f}; "
                f"envelope condicional de intensidade {interval}.")
    else:
        coverage = [scores["coverage"][dim_key+":"+str(v)] for v in range(3)]
        interval = "; ".join(format_interval(x) for x in scores["sensitivity"][dim_key])
        desc = ("Cobertura ponderada por vértice: " + ", ".join(f"{x['weightFraction']:.1%}" for x in coverage)
                + ". Composição relativa dos apoios; envelopes condicionais por vértice: " + interval
                + f". Engajamento editorial (não medido): {scores['triadEngagement'][dim_key[6:]]:.4f}.")
    t = tolerances[dim_key]
    return (f"{len(rows)} respostas reconstruídas. {desc} "
            f"Tolerância operacional {t['operational']:.4f} "
            f"(distância máxima no envelope {t['raw']:.4f}, limitada à faixa do esquema). "
            "O envelope varia a intensidade dos itens selecionados; não cobre viés de seleção ou todo o banco.")
