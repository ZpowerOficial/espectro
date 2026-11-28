#!/usr/bin/env python3
"""EP7c3c: partial identification over the complete, frozen question bank.

Documentary sensitivity analysis, not a questionnaire response, confidence
interval or catalog coordinate. Do not activate matching.
"""
from __future__ import annotations

import hashlib
import itertools
import json
from fractions import Fraction

DIRECTION_REVIEW = "tool/curation/ep7c3c_guild_directional_review.json"


def require(condition, message):
    if not condition:
        raise ValueError("EP7c3c: " + message)


def bank_hash(bank):
    return hashlib.sha256(json.dumps(bank, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


def dimension(item):
    return ("axis:" + item["axisId"] if "axisId" in item
            else "triad:" + str(item["category"]))


def group(item):
    d = dimension(item)
    return d if "axisId" in item else d + ":" + str(item["subcategory"])


def parameters(item):
    if "axisId" in item:
        weight4 = item["weight"] * 4
        require(weight4 > 0 and int(weight4) == weight4, "invalid axis weight")
        require(item["agreePole"] in ("LEFT", "RIGHT"), "invalid axis polarity")
        return int(weight4), -1 if item["agreePole"] == "LEFT" else 1
    require(type(item["strength"]) is int and 1 <= item["strength"] <= 4,
            "invalid triad strength")
    require(type(item["multiplier"]) is int and item["multiplier"] in (-1, 1),
            "invalid triad polarity")
    require(type(item["subcategory"]) is int and 0 <= item["subcategory"] <= 2,
            "invalid vertex")
    return 3 + item["strength"], item["multiplier"]


def directional_value(record, panel):
    if record is None:
        return None
    if record["scope"] == "core" or (
            panel == "convergence" and record["scope"] == "convergence"):
        return record["direction"]
    return None


def bounds(bank, decisions, panel):
    """Integer endpoint sums, scaled by 2*weight4 to get the score."""
    require(panel in ("core", "convergence"), "unknown panel")
    groups = {}
    for uid, item in bank.items():
        w4, polarity = parameters(item)
        d = directional_value(decisions.get(uid), panel)
        values = (1, 2) if d == 1 else (-2, -1) if d == -1 else (-2, 2)
        low, high = sorted(x * polarity * w4 for x in values)
        r = groups.setdefault(group(item), dict(
            items=0, weight4=0, directionalItems=0, directionalWeight4=0,
            minNumerator=0, maxNumerator=0, conditionalMinNumerator=0,
            conditionalMaxNumerator=0))
        r["items"] += 1
        r["weight4"] += w4
        r["minNumerator"] += low
        r["maxNumerator"] += high
        if d is not None:
            r["directionalItems"] += 1
            r["directionalWeight4"] += w4
            r["conditionalMinNumerator"] += low
            r["conditionalMaxNumerator"] += high
    return groups


def full_interval(row):
    den = 2 * row["weight4"]
    return Fraction(row["minNumerator"], den), Fraction(row["maxNumerator"], den)


def composition_bounds(vertices):
    """Eight independent vertex-support corners and the all-zero fallback."""
    supports = [tuple((v + 1) / 2 for v in full_interval(r)) for r in vertices]
    comps, engagements = [], []
    for corner in itertools.product(*supports):
        total = sum(corner)
        comps.append(tuple(x / total for x in corner) if total else
                     (Fraction(1, 3),) * 3)
        engagements.append(total / 3)
    return ([tuple((min(c[k] for c in comps), max(c[k] for c in comps)))
             for k in range(3)], (min(engagements), max(engagements)))


def verify(bank, ledger):
    require(ledger.get("schemaVersion") == 1 and ledger.get("phase") == "EP7c3c"
            and ledger.get("currentId") == "socialismo_guildista"
            and ledger.get("decision") == "exploratory_intervals_only",
            "invalid review header")
    require(len(bank) == ledger["bankItems"] == 1104
            and bank_hash(bank) == ledger["bankSha256"], "changed bank")
    require(isinstance(ledger.get("scope"), str) and ledger["scope"].strip(),
            "scope missing")
    sources, passages = ledger["sources"], ledger["passages"]
    require(set(sources) == {"cole22", "cole20", "hobson19", "penty06"},
            "changed documentary source scope")
    for source in sources.values():
        require(source["url"].startswith("https://") and all(
            isinstance(source[k], str) and source[k].strip()
            for k in ("author", "title", "edition", "access", "role")),
            "incomplete source")
    for p in passages.values():
        require(p["source"] in sources and p["locator"].strip() and p["summary"].strip(),
                "invalid passage")
    decisions, screening = ledger["decisions"], ledger["screening"]
    require(set(screening) == {dimension(q) for q in bank.values()}, "dimension inventory")
    seen = set()
    for dim, r in screening.items():
        require(r["note"].strip(), "missing screening note: " + dim)
        for uid in r["unresolvedUids"]:
            require(uid in bank and dimension(bank[uid]) == dim and uid not in seen
                    and uid not in decisions, "unresolved item duplicated or misplaced: " + uid)
            seen.add(uid)
    counts = {"core": 0, "convergence": 0, "unresolved": 0}
    for uid, r in decisions.items():
        require(uid in bank and uid not in seen and r["uid"] == uid
                and r["dimension"] == dimension(bank[uid])
                and r["statement"] == bank[uid]["text"],
                "invalid individually assessed item: " + uid)
        seen.add(uid)
        scope, sign = r["scope"], r["direction"]
        require(scope in counts and r["rationale"].strip() and r["evidence"]
                and all(ref in passages for ref in r["evidence"]),
                "incomplete decision: " + uid)
        source_ids = {passages[p]["source"] for p in r["evidence"]}
        if scope == "unresolved":
            require(sign is None, "unresolved item has a direction: " + uid)
        else:
            require(type(sign) is int and sign in (-1, 1),
                    "direction must not be a neutral or an intensity: " + uid)
            if scope == "core":
                require(source_ids == {"cole22"}, "author-specific core inference: " + uid)
            else:
                require(source_ids == {"cole20", "hobson19"},
                        "convergence requires both authors: " + uid)
        counts[scope] += 1
    require(seen == set(bank), "screening is not exhaustive")
    require(counts == {"core": 29, "convergence": 7, "unresolved": 34},
            "changed EP7c3c review counts")
    require(set(ledger["expectedBounds"]) == {"core", "convergence"}, "panel inventory")
    results = {}
    for panel in ("core", "convergence"):
        rows = bounds(bank, decisions, panel)
        require(len(rows) == 30 and rows == ledger["expectedBounds"][panel],
                "changed endpoint calculations: " + panel)
        require(sum(r["items"] for r in rows.values()) == 1104, "group item count")
        axes = {k: full_interval(r) for k, r in rows.items() if k.startswith("axis:")}
        vertices = {k: full_interval(r) for k, r in rows.items() if k.startswith("triad:")}
        require(len(axes) == 12 and len(vertices) == 18, "group coverage")
        identified = sum(lo > 0 or hi < 0 for lo, hi in (*axes.values(), *vertices.values()))
        require(identified == 0, "unexpected sign identification; revise the editorial decision")
        composition = {}
        for c in range(6):
            p, engagement = composition_bounds([rows[f"triad:{c}:{v}"] for v in range(3)])
            composition[str(c)] = dict(composition=[[float(lo), float(hi)] for lo, hi in p],
                                       engagement=[float(x) for x in engagement])
        results[panel] = dict(directional_items=sum(r["directionalItems"] for r in rows.values()),
                              identified_axis_or_vertex_signs=identified,
                              axes={k: [float(x) for x in v] for k, v in axes.items()},
                              vertex_scores={k: [float(x) for x in v] for k, v in vertices.items()},
                              triad_intervals=composition)
    return dict(guild_directional_screened_items=len(seen),
                guild_directional_individually_assessed=len(decisions),
                guild_directional_screened_only=len(bank)-len(decisions),
                guild_directional_core_items=counts["core"],
                guild_directional_convergence_items=counts["convergence"],
                guild_directional_unresolved_detailed=counts["unresolved"],
                guild_directional_core_identified_signs=0,
                guild_directional_extended_identified_signs=0,
                guild_directional_active_coordinates=0,
                guild_directional_decision="exploratory_intervals_only",
                guild_directional_panels=results)
