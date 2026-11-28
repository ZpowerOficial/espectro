#!/usr/bin/env python3
"""Validador estrito para ideological_currents.json e catálogos do Atlas Político."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AXES_IDS = [
    "estrutura",
    "representacao",
    "poder",
    "imigracao",
    "diplomacia",
    "intervencao",
    "economia",
    "controle",
    "comercio",
    "religiao",
    "moral",
    "tecnologia",
]
TRIAD_IDS = ["0", "1", "2", "3", "4", "5"]


def check_currents(path: Path, min_count: int = 80) -> list[str]:
    errors: list[str] = []
    data = json.loads(path.read_text(encoding="utf-8"))
    currents = data.get("currents", [])
    if len(currents) < min_count:
        errors.append(f"Esperadas >= {min_count} correntes, encontradas {len(currents)}")

    seen_ids: set[str] = set()
    seen_names: set[str] = set()

    for idx, c in enumerate(currents):
        cid = c.get("id", f"idx_{idx}")
        name = c.get("name", "")
        if cid in seen_ids:
            errors.append(f"ID duplicado: {cid}")
        seen_ids.add(cid)
        if name.lower() in seen_names:
            errors.append(f"Nome duplicado: {name}")
        seen_names.add(name.lower())

        if len(c.get("summary", "").strip()) < 45:
            errors.append(f"{cid}: summary muito curto")
        if len(c.get("keyIdeas", [])) < 3:
            errors.append(f"{cid}: keyIdeas deve ter >= 3 itens")

        axes = c.get("axes", {})
        basis = c.get("editorialBasis", {})
        if basis.get("individualAuditStatus") == "qualitative_review_complete_numeric_withheld":
            expected = {f"axis:{k}" for k in AXES_IDS} | {f"triad:{k}" for k in TRIAD_IDS}
            if (axes != {} or c.get("triangles") != {} or basis.get("nativeMatchingEligible") is not False
                    or basis.get("coordinateReviewPending") is not True
                    or basis.get("empiricallyValidated") is not False
                    or set(basis.get("dimensionEvidence", {})) != expected
                    or any(v.get("status") not in {"qualitative_review", "insufficient"}
                           for v in basis.get("dimensionEvidence", {}).values())):
                errors.append(f"{cid}: ficha qualitativa deve permanecer sem vetor numerico")
            continue
        inferred = basis.get("individualAuditStatus") == "doctrinal_inference_partial_numeric"
        if inferred:
            expected = {f"axis:{k}" for k in AXES_IDS} | {f"triad:{k}" for k in TRIAD_IDS}
            active = {f"axis:{k}" for k in axes} | {f"triad:{k}" for k in c.get("triangles", {})}
            ev = basis.get("dimensionEvidence", {})
            if (not active or not active <= expected or set(ev) != expected
                    or basis.get("empiricallyValidated") is not False
                    or basis.get("coordinateReviewPending") is not True
                    or basis.get("nativeMatchingEligible") is not True
                    or any(v.get("status") != ("doctrinal_inference" if k in active else "insufficient")
                           or not v.get("sourceUrls") for k, v in ev.items())):
                errors.append(f"{cid}: inferência doutrinária inválida")
                continue
        elif set(axes.keys()) != set(AXES_IDS):
            errors.append(f"{cid}: eixos inválidos {set(axes.keys()) ^ set(AXES_IDS)}")
            continue

        for aid in axes:
            ap = axes[aid]
            mu = float(ap["mu"])
            sigma = float(ap["sigma"])
            rel = float(ap["relevance"])
            note = str(ap.get("note", "")).strip()
            if not (-1.0 <= mu <= 1.0):
                errors.append(f"{cid}.{aid}: mu fora de [-1,1]: {mu}")
            if not (0.14 <= sigma <= 0.70):
                errors.append(f"{cid}.{aid}: sigma fora de [0.14,0.70]: {sigma}")
            if not (0.0 <= rel <= 1.0):
                errors.append(f"{cid}.{aid}: relevance fora de [0.0,1.0]: {rel}")
            if len(note) < 10:
                errors.append(f"{cid}.{aid}: note muito curto")

        tris = c.get("triangles", {})
        if not inferred and set(tris.keys()) != set(TRIAD_IDS):
            errors.append(f"{cid}: triades inválidas {set(tris.keys()) ^ set(TRIAD_IDS)}")
            continue

        for tid in tris:
            tp = tris[tid]
            mu_list = [float(x) for x in tp["mu"]]
            sigma = float(tp["sigma"])
            rel = float(tp["relevance"])
            note = str(tp.get("note", "")).strip()
            if (len(mu_list) != 3 or any(not math.isfinite(x) or x < 0 for x in mu_list)
                    or abs(sum(mu_list) - 1.0) > 0.002):
                errors.append(f"{cid}.tri[{tid}]: mu inválido {mu_list}")
            if not (0.12 <= sigma <= 0.50):
                errors.append(f"{cid}.tri[{tid}]: sigma fora de [0.12,0.50]: {sigma}")
            if not (0.0 <= rel <= 1.0):
                errors.append(f"{cid}.tri[{tid}]: relevance fora de [0.0,1.0]: {rel}")
            if len(note) < 10:
                errors.append(f"{cid}.tri[{tid}]: note muito curto")

    # EP7c1: sem distância mínima, vencedor exclusivo ou distribuição-alvo.
    # Semelhança doutrinária e empates são legítimos; revisar as fontes.
    return errors


def check_atlas(path: Path, min_count: int) -> list[str]:
    errors: list[str] = []
    data = json.loads(path.read_text(encoding="utf-8"))
    entries = data.get("entries", [])
    if len(entries) < min_count:
        errors.append(f"{path.name}: esperados >= {min_count} itens, encontrados {len(entries)}")

    seen_ids: set[str] = set()
    seen_names: set[str] = set()
    vectors: list[tuple[str, list[float]]] = []

    for idx, e in enumerate(entries):
        eid = e.get("id", f"idx_{idx}")
        name = str(e.get("name", "")).strip()
        if not eid or eid in seen_ids:
            errors.append(f"{path.name}: ID inválido/duplicado {eid}")
        seen_ids.add(eid)
        if not name or name.lower() in seen_names:
            errors.append(f"{path.name}: nome inválido/duplicado {name}")
        seen_names.add(name.lower())

        for req in ("subtitle", "category", "era", "origin", "summary"):
            val = str(e.get(req, "")).strip()
            if not val:
                errors.append(f"{eid}: campo obrigatório vazio '{req}'")
        if len(str(e.get("summary", "")).strip()) < 45:
            errors.append(f"{eid}: summary muito curto")
        highlights = e.get("highlights", [])
        if not isinstance(highlights, list) or len(highlights) < 3:
            errors.append(f"{eid}: highlights deve ter >= 3 itens")

        axes = e.get("axes", {})
        if e.get("editorialBasis", {}).get("evidenceTier") == "tier2_institutional_record":
            basis = e["editorialBasis"]
            if (axes != {} or e.get("triangles") != {} or e.get("spectrumId") is not None
                    or e.get("quote") is not None or basis.get("dimensionEvidence", {})
                    or basis.get("nativeMatchingEligible") is not False):
                errors.append(f"{eid}: registro parlamentar EP7b deve permanecer sem coordenadas")
            continue
        if set(axes.keys()) != set(AXES_IDS):
            errors.append(f"{eid}: chaves de axes incorretas {set(axes.keys()) ^ set(AXES_IDS)}")
            continue
        vec: list[float] = []
        for aid in AXES_IDS:
            v = float(axes[aid])
            if not (-1.0 <= v <= 1.0):
                errors.append(f"{eid}.{aid}: valor fora de [-1,1]: {v}")
            vec.append(v)

        tris = e.get("triangles", {})
        if set(tris.keys()) != set(TRIAD_IDS):
            errors.append(f"{eid}: chaves de triangles incorretas {set(tris.keys()) ^ set(TRIAD_IDS)}")
            continue
        for tid in TRIAD_IDS:
            arr = [float(x) for x in tris[tid]]
            if len(arr) != 3 or any(x < 0 for x in arr) or abs(sum(arr) - 1.0) > 0.003:
                errors.append(f"{eid}.tri[{tid}]: composição inválida {arr}")
            vec.extend(arr)

        vectors.append((eid, vec))

    for i in range(len(vectors)):
        for j in range(i + 1, len(vectors)):
            id_a, va = vectors[i]
            id_b, vb = vectors[j]
            rmsd = math.sqrt(sum((a - b) ** 2 for a, b in zip(va, vb)) / len(va))
            if rmsd < 0.06:
                errors.append(f"{path.name}: vetores quase idênticos ({rmsd:.3f}) {id_a} vs {id_b}")

    return errors


def main() -> int:
    if len(sys.argv) < 3:
        print("Uso: validate_atlas.py <currents|atlas> <arquivo.json> [min_count]")
        return 2
    mode = sys.argv[1]
    target = Path(sys.argv[2])
    min_c = int(sys.argv[3]) if len(sys.argv) > 3 else 50
    errs = check_currents(target, min_c) if mode == "currents" else check_atlas(target, min_c)
    if errs:
        print(f"FALHOU ({len(errs)} erros):")
        for err in errs[:40]:
            print(" -", err)
        return 1
    print(f"OK! {target.name} validado com 0 erros.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
