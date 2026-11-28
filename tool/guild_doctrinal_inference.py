#!/usr/bin/env python3
"""EP7c3d: weighted documentary reconstruction; not empirical scoring."""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path

from audit_current_provenance import ROOT, CATALOG, INDIVIDUAL_REVIEWS, read_bank, sha256
from guild_weighted_reconstruction import WEIGHTED_REVIEW, METHOD, calculate, build_detail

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


def build_profile(review, individual, bank, weighted):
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
    scores, tolerances = calculate(bank, review, weighted)
    facts = {**review["evidence"], **weighted["additionalEvidence"]}
    decisions = weighted["decisions"]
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
    basis["scope"] = review["scope"] + " Decisões para 18 dimensões; 11 reconstruções ponderadas com 239 enunciados e sete dimensões indeterminadas."
    basis["coordinateMethod"] = (
        "Reconstrução documental ponderada v1. As respostas Likert atribuídas aos enunciados "
        "semanticamente pertinentes são agregadas pelo mesmo cálculo do Espectro: média assinada "
        "ponderada nos eixos e vértices, normalização dos apoios nas tríades. "
        "As perguntas sem suporte não recebem resposta nem entram no denominador selecionado. "
        "A cobertura do banco integral é informada separadamente. Não há observação de respondentes. "
        "A tolerância usa o maior afastamento no envelope de intensidades plausíveis, limitada à faixa "
        "do esquema; relevância permanece uma convenção editorial de adequação."
    )
    basis["limitations"] = [
        "Recorte britânico maduro, não posições de todo autor, país ou fase da tradição.",
        "A obra de Cole de 1920 é pessoal; divergências com Hobson e outros permanecem explícitas. "
        "O programa citado no verbete de 1922 e no relato contemporâneo de Russell não substitui as atas originais.",
        "Acesso e extensão de leitura constam em cada fonte. O PDF de Hobson não reabriu nesta rodada, "
        "a nova captura visual de Cole falhou, e os estudos secundários não foram lidos integralmente.",
        "239 respostas foram reconstruídas para 11 dimensões; as 865 restantes não são respostas neutras. "
        "As sete dimensões indeterminadas permanecem ausentes. A seleção é documental, não amostra representativa. "
        "A cobertura varia entre dimensões; os limites condicionais não são intervalos de confiança. "
        "Tolerância e relevância não foram calibradas empiricamente.",
        "O diagnóstico exige a cobertura já adotada pelo motor; comparação parcial não demonstra afinidade geral. "
        "O Atlas explicita a interseção dimensional; nenhuma dimensão desconhecida contribui à distância.",
        "O EP7c3c permanece um diagnóstico de respostas hipotéticas completas, não requisito para inferir doutrina. "
        "Não há validação psicométrica ou auditoria histórica independente; não publicar o catálogo como validado.",
    ]
    basis.update(status="editorial_provisional", reviewedAt="2026-11-28",
                 empiricallyValidated=False, coordinateReviewPending=True,
                 nativeMatchingEligible=True, evidenceTier="tier1_editorial_reconstruction",
                 individualAuditStatus=AUDIT_STATUS,
                 diagnosticEligibilityMethod="11 dimensões reconstruídas em subconjuntos documentados; aplicar a cobertura mínima do motor. "
                 "Não imputar as sete dimensões indeterminadas nem interpretar a proximidade como validação histórica.")
    active = []
    for key, r in review["dimensions"].items():
        refs = r["refs"]
        require(refs and len(set(refs)) == len(refs) and all(x in facts for x in refs),
                "referencias invalidas " + key)
        require(r["anchors"] and len(set(r["anchors"])) == len(r["anchors"])
                and all(uid in bank and dimension(bank[uid]) == key for uid in r["anchors"]),
                "ancoras invalidas " + key)
        require(r["bridge"].strip() and r["limit"].strip(), "decisao sem justificativa " + key)
        answers = [(uid, a) for uid, a in decisions.items() if a["dimension"] == key]
        refs = list(dict.fromkeys([*refs, *(x for _, a in answers for x in a["refs"])]))
        source_ids = list(dict.fromkeys(facts[x]["source"] for x in refs))
        require(any(sources[s]["role"] in ("primary_author", "primary_movement_account")
                    for s in source_ids), "sem fonte primaria " + key)
        urls = list(dict.fromkeys(sources[s]["url"] for s in source_ids))
        locators = "; ".join(sources[facts[x]["source"]]["url"].split("/")[2] + ": " +
                            facts[x]["locator"] for x in refs)
        axis, ident = key.split(":")
        bridges = {
            "axis:poder": "A liberdade de expressão e de relações privadas e a preferência autoral por defesa voluntária sustentam orientação à liberdade no subconjunto. A maioria do banco penal e de vigilância continua sem resposta.",
            "triad:0": "O banco mistura propriedade social e gestão estatal: rejeitar capitalismo não implica administração ministerial. Os três escores assinados podem ser baixos; a maior participação relativa não equivale a apoio absoluto ao controle.",
            "triad:3": "Cooperação e pluralidade nacional coexistem com defesa condicional. A composição favorece relativamente Globalismo, mas o apoio à centralização mundial não é deduzido.",
            "triad:5": "O banco chama de Oportunidade um conjunto que inclui recompensa meritocrática e renda por produtividade. A oposição a esses princípios reduz esse vértice sem negar igualdade de acesso ou participação. Resultado é favorecido pela segurança material e socialização.",
        }
        limits = {
            "triad:0": "O banco não possui vértice próprio de autogoverno com propriedade comunal. Composição relativa não significa aceitação de gestão estatal.",
        }
        text = bridges.get(key, r["bridge"]) + "\n\nLimite: " + limits.get(key, r["limit"])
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
            require(bool(answers), "inferencia sem respostas " + key)
            mu = scores["axes" if axis == "axis" else "triangles"][ident]
            sigma = tolerances[key]["operational"]
            dest = p["axes" if axis == "axis" else "triangles"]
            detail = build_detail(key, scores, tolerances, decisions)
            text += (f"\n\nInferência editorial: {detail} "
                     f"Classe de adequação {r['quality']}; relevância {params['relevance']:.2f}. "
                     "Não são parâmetros empíricos.")
            reconstructed = []
            for uid, a in answers:
                locations = []
                for ref in a["refs"]:
                    fact = facts[ref]
                    url = sources[fact["source"]]["url"]
                    locations.append(basis["sourceTitles"][url] + " — " + fact["locator"])
                reconstructed.append(dict(questionUid=uid, statement=a["statement"],
                    answer=a["answer"], rationale=a["rationale"] + "\nFontes: "
                    + "; ".join(locations) + ". Alternativas de intensidade: "
                    + str(a["plausible"]) + ". Escopo: "
                    + ("princípios relatados do movimento, com contexto" if a["scope"] == "movement_account_plus_context"
                       else "posição autoral ou convergência interpretativa") + "."))
            rec.update(status=STATUS, rationale=text, reconstructedAnswers=reconstructed)
            dest[ident] = dict(mu=mu, sigma=sigma, relevance=params["relevance"], note=text)
            active.append(key)
        else:
            require(r["decision"] == "undetermined" and not answers and not ({"grade", "grades", "quality"} & r.keys()),
                    "imputacao em lacuna " + key)
        basis["dimensionEvidence"][key] = rec
    require(len(p["axes"]) == 7 and len(p["triangles"]) == 4 and len(active) == 11,
            "inventario inferido divergente")
    return p


def verify_active(catalog, review, individual, bank, weighted):
    """Validate current data, then return a copy with archived EP7c3b for replay."""
    expected = build_profile(review, individual, bank, weighted)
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
        guild_doctrinal_method=METHOD,
        guild_doctrinal_reconstructed_answers=len(weighted["decisions"]),
        guild_doctrinal_unanswered_bank_items=len(bank)-len(weighted["decisions"]),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    root = args.root
    catalog, review, individual = (load(root, p) for p in (CATALOG, REVIEW, INDIVIDUAL_REVIEWS))
    bank = read_bank(root)
    weighted = load(root, WEIGHTED_REVIEW)
    if args.apply:
        expected = build_profile(review, individual, bank, weighted)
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
    _, result = verify_active(catalog, review, individual, bank, weighted)
    print("EP7C3D RESULT " + json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
