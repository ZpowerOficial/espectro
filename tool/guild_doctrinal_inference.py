#!/usr/bin/env python3
"""EP7c3d: reproducible ordinal documentary inference; not empirical scoring."""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path

from audit_current_provenance import ROOT, CATALOG, INDIVIDUAL_REVIEWS, read_bank, sha256

REVIEW = "tool/curation/ep7c3d_guild_doctrinal_inference.json"
CID = "socialismo_guildista"
STATUS = "doctrinal_inference"
AUDIT_STATUS = "doctrinal_inference_partial_numeric"
CLASSES = {
    "core": {"axisSigma": 0.30, "triadSigma": 0.24, "relevance": 1.0},
    "mixed": {"axisSigma": 0.45, "triadSigma": 0.35, "relevance": 0.75},
    "limited": {"axisSigma": 0.65, "triadSigma": 0.48, "relevance": 0.40},
}
VERTICES = {
    "0": ["Controle", "Regulação", "Mercados"],
    "1": ["Liberdade", "Segurança", "Verdade"],
    "2": ["Tradição", "Progresso", "Liberdade"],
    "3": ["Imperialismo", "Isolacionismo", "Globalismo"],
    "4": ["Democracia", "Autoridade", "Anarquismo"],
    "5": ["Oportunidade", "Resultado", "Responsabilidade Individual"],
}


def require(condition, message):
    if not condition:
        raise ValueError("EP7c3d: " + message)


def load(root, path):
    return json.loads((root / path).read_text(encoding="utf-8"))


def dimension(q):
    return "axis:" + q["axisId"] if "axisId" in q else "triad:" + str(q["category"])


def check_grade(n):
    require(type(n) is int and -4 <= n <= 4, "grau ordinal invalido")
    return n


def build_profile(review, individual, bank):
    require(review.get("schemaVersion") == 1 and review.get("phase") == "EP7c3d"
            and review.get("currentId") == CID and review.get("method") == "doctrinal_ordinal_v1",
            "cabecalho invalido")
    entry = individual["profiles"][CID]
    prior = review["priorProfile"]
    require(prior["id"] == CID and sha256(prior) == review["priorProfileSha256"]
            == entry["activeProfileSha256"], "arquivo qualitativo divergente")
    require(not prior["axes"] and not prior["triangles"], "arquivo nao qualitativo")
    require(len(bank) == 1104 and sha256(bank) == review["bankSha256"], "banco divergente")
    require(review["rubric"]["classes"] == CLASSES, "tolerancias editoriais divergentes")
    require(set(review["dimensions"]) == {dimension(q) for q in bank.values()}
            == set(prior["editorialBasis"]["dimensionEvidence"]), "inventario dimensional")
    sources = review["sources"]
    facts = review["evidence"]
    require(set(sources) == {"cole22", "cole20", "russell18", "hobson19", "hodgson23", "archive"},
            "inventario de fontes")
    for src in sources.values():
        require(src["url"].startswith("https://") and src["access"].strip() and src["role"].strip(),
                "fonte incompleta")
    for fact in facts.values():
        require(fact["source"] in sources and fact["locator"].strip() and fact["fact"].strip(),
                "fato sem fonte")
    p = copy.deepcopy(prior)
    basis = p["editorialBasis"]
    for src in sources.values():
        u = src["url"]
        if u not in basis["sourceUrls"]:
            require(src.get("title", "").strip(), "fonte nova sem titulo")
            basis["sourceUrls"].append(u)
            basis["sourceTitles"][u] = src["title"]
        # Preserve earlier access records instead of replacing them.
        basis["sourceMetadata"][u] = (basis["sourceMetadata"].get(u, "") +
                                      " EP7c3d: " + src["access"]).strip()
    basis["scope"] = review["scope"] + " Revisão individual das 18 dimensões, com 11 estimativas ordinais e sete indeterminadas."
    basis["coordinateMethod"] = (
        "Inferência doutrinária ordinal v1. Os fatos e localizadores sustentam a direção; "
        "a magnitude é uma escolha editorial discreta de -4 a +4, não uma resposta medida. "
        "Eixos: grau/4; tríades: apoios (grau+4)/8 normalizados pela soma. "
        "Sigma é tolerância operacional e relevância é peso de adequação doutrinária. "
        "As perguntas são referências de significado e contrapesos, não respostas atribuídas."
    )
    basis["limitations"] = [
        "Recorte britânico maduro, não posições de todo autor, país ou fase da tradição.",
        "A obra de Cole de 1920 é pessoal; divergências com Hobson e outros permanecem explícitas. "
        "O programa citado no verbete de 1922 e no relato contemporâneo de Russell não substitui as atas originais.",
        "Acesso e extensão de leitura constam em cada fonte. O PDF de Hobson não reabriu nesta rodada, "
        "a nova captura visual de Cole falhou, e os estudos secundários não foram lidos integralmente.",
        "Onze coordenadas são inferências editoriais ordinais, não porcentagens de adeptos nem respostas do questionário. "
        "Sete dimensões sem direção suficiente são omitidas, não preenchidas com zero. "
        "As tolerâncias e os pesos não foram calibrados empiricamente.",
        "O diagnóstico exige a cobertura já adotada pelo motor; comparação parcial não demonstra afinidade geral. "
        "O Atlas explicita a interseção dimensional; nenhuma dimensão desconhecida contribui à distância.",
        "O EP7c3c permanece um diagnóstico de respostas hipotéticas completas, não requisito para inferir doutrina. "
        "Não há validação psicométrica ou auditoria histórica independente; não publicar o catálogo como validado.",
    ]
    basis.update(status="editorial_provisional", reviewedAt="2026-11-28",
                 empiricallyValidated=False, coordinateReviewPending=True,
                 nativeMatchingEligible=True, evidenceTier="tier1_editorial_reconstruction",
                 individualAuditStatus=AUDIT_STATUS,
                 diagnosticEligibilityMethod="11 dimensões inferidas; usar os limites de cobertura preexistentes do motor. "
                 "Sem preenchimento das sete dimensões indeterminadas.")
    active = []
    for key, r in review["dimensions"].items():
        refs = r["refs"]
        require(refs and len(set(refs)) == len(refs) and all(x in facts for x in refs),
                "referencias invalidas " + key)
        require(r["anchors"] and len(set(r["anchors"])) == len(r["anchors"])
                and all(uid in bank and dimension(bank[uid]) == key for uid in r["anchors"]),
                "ancoras invalidas " + key)
        require(r["bridge"].strip() and r["limit"].strip(), "decisao sem justificativa " + key)
        source_ids = list(dict.fromkeys(facts[x]["source"] for x in refs))
        require(any(sources[s]["role"] in ("primary_author", "primary_movement_account")
                    for s in source_ids), "sem fonte primaria " + key)
        urls = list(dict.fromkeys(sources[s]["url"] for s in source_ids))
        locators = "; ".join(sources[facts[x]["source"]]["url"].split("/")[2] + ": " +
                            facts[x]["locator"] for x in refs)
        axis, ident = key.split(":")
        text = r["bridge"] + "\n\nLimite: " + r["limit"]
        if axis == "triad":
            reasons = r["vertexReasons"]
            require(len(reasons) == 3 and all(reason.startswith(v + ":")
                    for v, reason in zip(VERTICES[ident], reasons)),
                    "justificativa de vertice " + key)
            text += "\n\n" + "\n".join(reasons)
        rec = {"status": "insufficient", "locator": locators, "sourceUrls": urls, "rationale": text}
        if r["decision"] == "inferred":
            require(r["quality"] in CLASSES, "classe invalida " + key)
            params = CLASSES[r["quality"]]
            if axis == "axis":
                grade = check_grade(r["grade"])
                # A mixed axis can be zero in the general rubric, but not in this profile.
                require(grade != 0 and "grades" not in r, "eixo sem direcao " + key)
                mu = grade / 4
                sigma = params["axisSigma"]
                detail = f"Grau ordinal {grade:+d}/4; mu={mu:+.2f}."
                dest = p["axes"]
            else:
                grades = [check_grade(x) for x in r["grades"]]
                require(len(grades) == 3 and sum(g + 4 for g in grades) > 0
                        and "grade" not in r, "composicao indefinida " + key)
                supports = [g + 4 for g in grades]
                mu = [x / sum(supports) for x in supports]
                sigma = params["triadSigma"]
                detail = "Graus ordinais " + str(grades) + "; composição relativa dos apoios, não apoio absoluto."
                dest = p["triangles"]
            text += (f"\n\nInferência editorial: {detail} Classe {r['quality']}; "
                     f"tolerância operacional {sigma:.2f}; peso {params['relevance']:.2f}. "
                     "Não são parâmetros empíricos.")
            rec.update(status=STATUS, rationale=text)
            dest[ident] = dict(mu=mu, sigma=sigma, relevance=params["relevance"], note=text)
            active.append(key)
        else:
            require(r["decision"] == "undetermined" and not ({"grade", "grades", "quality"} & r.keys()),
                    "imputacao em lacuna " + key)
        basis["dimensionEvidence"][key] = rec
    require(len(p["axes"]) == 7 and len(p["triangles"]) == 4 and len(active) == 11,
            "inventario inferido divergente")
    return p


def verify_active(catalog, review, individual, bank):
    """Validate current data, then return a copy with archived EP7c3b for replay."""
    expected = build_profile(review, individual, bank)
    matches = [i for i, p in enumerate(catalog["currents"]) if p["id"] == CID]
    require(len(matches) == 1, "ficha ausente ou duplicada")
    idx = matches[0]
    require(sha256(catalog["currents"][idx]) == sha256(expected), "ficha inferida divergente")
    restored = copy.deepcopy(catalog)
    restored["currents"][idx] = copy.deepcopy(review["priorProfile"])
    return restored, dict(
        guild_doctrinal_reviewed_dimensions=18,
        guild_doctrinal_active_dimensions=11,
        guild_doctrinal_axes=7,
        guild_doctrinal_triads=4,
        guild_doctrinal_undetermined_dimensions=7,
        guild_doctrinal_empirically_validated=False,
        guild_doctrinal_decision="editorial_inference_provisional",
        guild_doctrinal_native_matching_eligible=True,
        guild_doctrinal_method="doctrinal_ordinal_v1",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    root = args.root
    catalog, review, individual = (load(root, p) for p in (CATALOG, REVIEW, INDIVIDUAL_REVIEWS))
    bank = read_bank(root)
    if args.apply:
        expected = build_profile(review, individual, bank)
        indices = [i for i, c in enumerate(catalog["currents"]) if c["id"] == CID]
        require(len(indices) == 1, "ficha ausente ou duplicada")
        i = indices[0]
        old = catalog["currents"][i]
        require(sha256(old) in (review["priorProfileSha256"], sha256(expected)),
                "base ativa nao autorizada")
        # Preserve byte-for-byte all other profiles by replacing only the exact
        # old serialized object, not serializing the whole catalog.
        if old != expected:
            path = root / CATALOG
            data = path.read_text(encoding="utf-8")
            def indent_profile(profile):
                return "\n".join("    " + line for line in
                                 json.dumps(profile, ensure_ascii=False, indent=2).splitlines())
            before = indent_profile(old)
            after = indent_profile(expected)
            require(data.count(before) == 1, "serializacao original divergente")
            updated = data.replace(before, after, 1)
            wanted = copy.deepcopy(catalog)
            wanted["currents"][i] = expected
            require(json.loads(updated) == wanted, "outra ficha alterada")
            path.write_text(updated, encoding="utf-8")
            catalog = wanted
    _, result = verify_active(catalog, review, individual, bank)
    print("EP7C3D RESULT " + json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
