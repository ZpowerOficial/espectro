#!/usr/bin/env python3
"""EP7c1 baseline integrity auditor. Read-only; does not verify historical sources."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG = Path('assets/data/ideological_currents.json')
MANIFEST = Path('tool/curation/ep7c1_current_review_manifest.json')
REVIEWS = Path('tool/curation/ep7c2a_doctrinal_reviews.json')
REVIEWS_B = Path('tool/curation/ep7c2b_doctrinal_reviews.json')
INDIVIDUAL_REVIEWS = Path('tool/curation/ep7c3_individual_reviews.json')
MEASUREMENT_REVIEW = Path('tool/curation/ep7c3b_guild_measurement.json')
RELATIONS = Path('assets/data/study_relations_extended.json')
BIBLIOGRAPHY = ('sourceUrls', 'sourceTitles', 'sourceMetadata')
REVIEW_FIELDS = (*BIBLIOGRAPHY, 'scope', 'limitations')
SOURCE_ROLES = {'primary_text': 'Texto primário consultado', 'publisher_description': 'Descrição editorial consultada', 'bibliographic_record': 'Registro bibliográfico consultado', 'secondary_abstract': 'Resumo acadêmico consultado', 'archival_description': 'Descrição arquivística consultada', 'secondary_text': 'Estudo acadêmico consultado', 'contemporary_report': 'Reportagem histórica consultada', 'institutional_history': 'Histórico institucional consultado'}
REVIEW_IDS = {
    'socialismo_guildista', 'ecologia_profunda', 'solidarismo_durkheimiano',
    'integralismo_lusitano', 'castilhismo', 'teologia_da_libertacao',
    'eurocomunismo', 'ordoliberalismo',
}
REVIEW_IDS_B = {
    'liberalismo_social', 'liberalismo_igualitario', 'liberalismo_politico_rawlsiano',
    'liberalismo_perfeccionista', 'liberalismo_modus_vivendi', 'multiculturalismo_liberal',
    'liberalismo_nacional', 'comunitarismo_sandeliano', 'republicanismo_civico',
    'socialismo_republicano_neorromano', 'republicanismo_comercial',
    'patriotismo_constitucional', 'paternalismo_libertario', 'constitucionalismo_economico',
}
EXPECTED = {
    'generic_primary_locator': 1035,
    'automatic_thematic_locator': 3998,
    'previous_specific_primary_record': 131,
    'previous_editorial_reconstruction': 38,
}
QUARANTINED = {'generic_primary_locator', 'automatic_thematic_locator'}


def sha256(value: object) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True,
                         separators=(',', ':')).encode('utf-8')
    return hashlib.sha256(payload).hexdigest()


def audit(catalog: dict, manifest: dict, reviews: dict | None = None,
          reviews_b: dict | None = None) -> dict:
    def require(condition: bool, message: str) -> None:
        if not condition:
            raise ValueError(message)

    require(manifest.get('schemaVersion') == 1 and manifest.get('phase') == 'EP7c1',
            'Manifesto EP7c1 invalido')
    currents = catalog['currents']
    profiles = manifest['profiles']
    ids = [c['id'] for c in currents]
    require(len(ids) == len(set(ids)) == 289 and set(ids) == set(profiles),
            'Inventario de IDs divergente')
    reviewed = {}
    for ledger, phase, expected_ids in (
        (reviews, 'EP7c2a', REVIEW_IDS),
        (reviews_b, 'EP7c2b', REVIEW_IDS_B),
    ):
        if ledger is None:
            continue
        require(ledger.get('schemaVersion') == 1 and ledger.get('phase') == phase
                and ledger.get('coordinateReview') == 'pending', f'Manifesto {phase} invalido')
        require(set(ledger['profiles']) == expected_ids, f'Inventario de revisoes {phase} divergente')
        require(not (set(ledger['profiles']) & set(reviewed)), 'Inventario de revisoes sobreposto')
        reviewed.update({cid: (review, phase) for cid, review in ledger['profiles'].items()})
    counts: Counter[str] = Counter()
    pending = 0
    statuses: Counter[str] = Counter()
    for c in currents:
        cid = c['id']
        b = c['editorialBasis']
        m = profiles[cid]
        require(m['coordinateReview'] == 'pending' and b.get('coordinateReviewPending') is True,
                f'{cid}: aviso de revisao removido')
        pending += 1
        require(b.get('empiricallyValidated') is False, f'{cid}: validacao empirica indevida')
        require(b.get('nativeMatchingEligible') is True, f'{cid}: elegibilidade legada alterada')
        require(sha256({'axes': c['axes'], 'triangles': c['triangles']}) == m['coordinateSha256'],
                f'{cid}: coordenadas, pesos, dispersoes ou notas alteradas')
        if cid in reviewed:
            review, phase = reviewed[cid]
            legacy = review['legacy']['basis']
            require(sha256({k: legacy[k] for k in BIBLIOGRAPHY}) == m['bibliographySha256'],
                    f'{cid}: bibliografia legada arquivada divergente')
            active = {'name': c['name'], 'summary': c['summary'], 'keyIdeas': c['keyIdeas'],
                      'basis': {k: b[k] for k in REVIEW_FIELDS}}
            require(sha256(active) == review['reviewedSha256'],
                    f'{cid}: texto ou bibliografia revisada divergente')
            sources = review['sources']
            urls = [source['url'] for source in sources]
            require(bool(urls) and len(set(urls)) == len(urls) and urls == b['sourceUrls'],
                    f'{cid}: bibliografia revisada invalida')
            require(set(b['sourceTitles']) == set(b['sourceMetadata']) == set(urls),
                    f'{cid}: metadados bibliograficos incompletos')
            for source in sources:
                url = source['url']
                require(url.startswith('https://') and bool(source['locator'].strip())
                        and source['kind'] in SOURCE_ROLES
                        and source['title'] == b['sourceTitles'][url]
                        and b['sourceMetadata'][url] == phase + ' — ' + SOURCE_ROLES[source['kind']] + ' · ' + source['locator'],
                        f'{cid}: fonte de revisao invalida')
            require(bool(review['reason'].strip()) and review['limit'] in b['limitations'],
                    f'{cid}: escopo da revisao invalido')
            require(all(e['status'] == 'unreviewed' and not e['sourceUrls']
                        for e in b['dimensionEvidence'].values()),
                    f'{cid}: revisao textual nao promove evidencia dimensional')
        else:
            require(sha256({k: b.get(k) for k in BIBLIOGRAPHY})
                    == m['bibliographySha256'], f'{cid}: bibliografia legada alterada')
        evidence = b['dimensionEvidence']
        expected_keys = {f'axis:{k}' for k in c['axes']} | {f'triad:{k}' for k in c['triangles']}
        require(len(expected_keys) == 18 and set(evidence) == set(m['dimensions']) == expected_keys,
                f'{cid}: inventario dimensional divergente')
        for k, e in evidence.items():
            rec = m['dimensions'][k]
            reason = rec['reason']
            require(reason in EXPECTED, f'{cid}/{k}: classificacao desconhecida')
            counts[reason] += 1
            statuses[e['status']] += 1
            require(sha256(e) == rec['activeEvidenceSha256'], f'{cid}/{k}: registro divergente')
            if reason in QUARANTINED:
                require(e['status'] == 'unreviewed' and not e['sourceUrls'],
                        f'{cid}/{k}: evidencia automatica reativada')
            else:
                expected_status = ('primary_supported' if reason == 'previous_specific_primary_record'
                                   else 'editorial_reconstruction')
                require(e['status'] == expected_status and sha256(e) == rec['previousEvidenceSha256'],
                        f'{cid}/{k}: evidencia anterior nao preservada')
            require(all(u in b['sourceUrls'] for u in e['sourceUrls']),
                    f'{cid}/{k}: fonte nao declarada')
    require(dict(counts) == manifest['counts'] == EXPECTED, 'Contagens divergentes')
    return {
        'currents': len(currents),
        'dimensions': sum(counts.values()),
        'generic_primary_quarantined': counts['generic_primary_locator'],
        'thematic_synthesis_quarantined': counts['automatic_thematic_locator'],
        'previous_specific_primary_records': counts['previous_specific_primary_record'],
        'previous_reconstruction_records': counts['previous_editorial_reconstruction'],
        'unreviewed_dimensions': statuses['unreviewed'],
        'coordinate_review_pending': pending,
        'legacy_coordinates_unchanged': True,
        'bibliography_unchanged': not reviewed,
        'legacy_bibliography_integrity_verified': True,
        'doctrinal_text_reviewed_profiles': len(reviewed),
        'doctrinal_text_review_pending_profiles': len(currents) - len(reviewed),
        'legacy_matching_retained_for_regression': True,
        'publication_ready': False,
    }


def audit_individual(catalog: dict, manifest: dict, reviews: dict, reviews_b: dict,
                     individual: dict, relations: dict, bank: dict) -> dict:
    """Verify the active reviewed profile and replay the archived EP7c2b baseline.

    Hashes detect accidental changes, not truth of the historical interpretation.
    No numerical position is authorized by a qualitative review.
    """
    def require(condition: bool, message: str) -> None:
        if not condition:
            raise ValueError(message)

    require(individual.get('schemaVersion') == 1 and individual.get('phase') == 'EP7c3a',
            'Manifesto individual invalido')
    profiles = individual['profiles']
    require(set(profiles) == {'socialismo_guildista'}, 'Inventario individual divergente')
    previous = copy.deepcopy(catalog)
    reviewed_dimensions = 0
    qualitative_dimensions = 0
    gaps = 0
    for cid, entry in profiles.items():
        matches = [i for i, c in enumerate(catalog['currents']) if c['id'] == cid]
        require(len(matches) == 1, f'{cid}: ficha ausente ou duplicada')
        index = matches[0]
        active = catalog['currents'][index]
        legacy = entry['legacyProfile']
        require(legacy['id'] == cid and sha256(legacy) == entry['legacyProfileSha256'],
                f'{cid}: arquivo legado divergente')
        previous['currents'][index] = legacy
        require(sha256(active) == entry['activeProfileSha256'], f'{cid}: ficha ativa divergente')
        b = active['editorialBasis']
        require(entry['numericReview'] == 'withheld' and not active['axes'] and not active['triangles']
                and b['nativeMatchingEligible'] is False and b['coordinateReviewPending'] is True
                and b['empiricallyValidated'] is False
                and b['individualAuditStatus'] == 'qualitative_review_complete_numeric_withheld',
                f'{cid}: coordenadas indevidamente ativadas')
        e = b['dimensionEvidence']
        expected = {f'axis:{k}' for k in legacy['axes']} | {f'triad:{k}' for k in legacy['triangles']}
        require(len(e) == 18 and set(e) == expected, f'{cid}: inventario dimensional incompleto')
        findings = entry['findings']
        require(len(findings) == 18 and {f['dimension'] for f in findings} == expected,
                f'{cid}: dossie incompleto')
        urls = [s['url'] for s in entry['sources']]
        require(len(urls) == len(set(urls)) and urls == b['sourceUrls']
                and set(urls) == set(b['sourceTitles']) == set(b['sourceMetadata']),
                f'{cid}: fontes divergentes')
        for source in entry['sources']:
            u = source['url']
            require(u.startswith('https://') and source['title'] == b['sourceTitles'][u]
                    and source['access'] == b['sourceMetadata'][u], f'{cid}: metadados divergentes')
        vertices = {
            'triad:0': ['Controle', 'Regulação', 'Mercados'],
            'triad:1': ['Liberdade', 'Segurança', 'Verdade'],
            'triad:2': ['Tradição', 'Progresso', 'Liberdade'],
            'triad:3': ['Imperialismo', 'Isolacionismo', 'Globalismo'],
            'triad:4': ['Democracia', 'Autoridade', 'Anarquismo'],
            'triad:5': ['Oportunidade', 'Resultado', 'Responsabilidade Individual'],
        }
        for f in findings:
            k = f['dimension']
            record = e[k]
            require(f['finding'] == record and f['numericDecision'] == 'withheld'
                    and record['status'] in {'qualitative_review', 'insufficient'}
                    and record['sourceUrls'] and set(record['sourceUrls']) <= set(urls)
                    and bool(record['locator'].strip()) and bool(record['rationale'].strip())
                    and not record.get('reconstructedAnswers'), f'{cid}/{k}: evidencia indevida')
            if k.startswith('triad:'):
                require(set(f['vertices']) == set(vertices[k])
                        and all(v.strip() and f'{name}: {v}' in record['rationale']
                                for name, v in f['vertices'].items()),
                        f'{cid}/{k}: vertice sem revisao')
            require(bool(f['anchors']), f'{cid}/{k}: sem confronto com o instrumento')
            for anchor in f['anchors']:
                uid, item = anchor['uid'], anchor['item']
                require(uid in bank and bank[uid] == item, f'{cid}/{k}: item alterado {uid}')
                dimension = ('axis:' + item['axisId'] if 'axisId' in item
                             else 'triad:' + str(item['category']))
                require(dimension == k, f'{cid}/{k}: item fora da dimensao {uid}')
            reviewed_dimensions += 1
            qualitative_dimensions += record['status'] == 'qualitative_review'
            gaps += record['status'] == 'insufficient'
        key = 'current:' + cid
        linked = [r for r in relations['relations'] if key in (r['sourceKey'], r['targetKey'])]
        require(linked == entry['activeRelations'] and all(r['sourceUrl'] in urls for r in linked),
                f'{cid}: relacoes ativas divergentes')
    result = audit(previous, manifest, reviews, reviews_b)
    removed_unreviewed = sum(e['status'] == 'unreviewed'
                             for p in profiles.values()
                             for e in p['legacyProfile']['editorialBasis']['dimensionEvidence'].values())
    result.update(
        unreviewed_dimensions=result['unreviewed_dimensions'] - removed_unreviewed,
        legacy_coordinates_unchanged=False,
        archived_legacy_coordinates_verified=True,
        individually_reviewed_profiles=len(profiles),
        individually_reviewed_dimensions=reviewed_dimensions,
        qualitative_dimensions=qualitative_dimensions,
        insufficient_dimensions=gaps,
        numeric_matching_suspended_profiles=len(profiles),
        fully_numeric_reviewed_profiles=0,
        publication_ready=False,
    )
    return result


def read_bank(root: Path) -> dict:
    result = {}
    for name, prefix in (('twelve_axes', 'axis'), ('twelve_axes_extra', 'axis'),
                         ('six_triangles', 'tri'), ('six_triangles_extra', 'tri')):
        questions = json.loads((root / 'assets/data' / (name + '.json')).read_text(encoding='utf-8'))['questions']
        for q in questions:
            uid = f'{prefix}:{q["id"]}'
            if uid in result:
                raise ValueError(f'Item duplicado: {uid}')
            result[uid] = q
    return result


def audit_guild_measurement(individual: dict, bank: dict, ledger: dict) -> dict:
    """Check the scope of the confrontation, not the truth of source interpretations.

    Confronted items are NOT answered items. Use the entire bank as denominator
    for this diagnostic ceiling; it is not a claim of psychometric validity.
    """
    def require(condition: bool, message: str) -> None:
        if not condition:
            raise ValueError(message)

    cid = 'socialismo_guildista'
    require(ledger.get('schemaVersion') == 1 and ledger.get('phase') == 'EP7c3b'
            and ledger.get('currentId') == cid and ledger.get('decision') == 'numeric_withheld',
            'EP7c3b: manifesto de medicao invalido')
    require(len(bank) == 1104 and ledger['bankItems'] == len(bank)
            and ledger['bankSha256'] == sha256(bank), 'EP7c3b: banco completo divergente')
    anchors = {}
    for finding in individual['profiles'][cid]['findings']:
        for anchor in finding['anchors']:
            uid = anchor['uid']
            require(uid not in anchors, f'EP7c3b: ancora duplicada {uid}')
            anchors[uid] = (finding['dimension'], anchor['item'])
    assessments = ledger['assessments']
    require(len(anchors) == len(assessments) == ledger['confrontedItems'] == 58
            and {a['uid'] for a in assessments} == set(anchors)
            and ledger['unexaminedItems'] == len(bank) - len(anchors)
            and ledger['codedAnswers'] == 0, 'EP7c3b: inventario de confronto divergente')
    statuses = {'analogy_only', 'not_established', 'context_mismatch',
                'internal_variation', 'doctrine_not_intensity'}
    for a in assessments:
        uid = a['uid']
        dimension, item = anchors[uid]
        require(a['dimension'] == dimension and a['statementSha256'] == sha256(item)
                and item == bank[uid] and a['status'] in statuses
                and isinstance(a['rationale'], str) and bool(a['rationale'].strip())
                and 'response' in a and a['response'] is None,
                f'EP7c3b: resposta ou justificativa invalida {uid}')
    counts = {}
    for uid, item in bank.items():
        if 'axisId' in item:
            dimension = 'axis:' + item['axisId']
            raw_weight = item['weight'] * 4
            require(raw_weight > 0 and raw_weight == int(raw_weight),
                    f'EP7c3b: peso nao representavel {uid}')
            weight4 = int(raw_weight)
        else:
            dimension = 'triad:' + str(item['category'])
            # UnifiedQuestion.weight = 0.75 + 0.25 * strength.
            weight4 = 3 + item['strength']
        row = counts.setdefault(dimension, dict(bank_items=0, bank_weight_quarters=0,
            confronted_items=0, confronted_weight_quarters=0, coded_answers=0))
        row['bank_items'] += 1
        row['bank_weight_quarters'] += weight4
        if uid in anchors:
            row['confronted_items'] += 1
            row['confronted_weight_quarters'] += weight4
    require(len(counts) == 18 and counts == ledger['dimensionCoverage'],
            'EP7c3b: denominador dimensional divergente')
    ceiling = max(v['confronted_weight_quarters'] / v['bank_weight_quarters']
                  for v in counts.values())
    return dict(guild_bank_items=len(bank), guild_items_confronted=len(anchors),
                guild_items_not_individually_examined=len(bank)-len(anchors),
                guild_coded_answers=0, guild_max_hypothetical_weight_coverage=round(ceiling, 6),
                guild_dimensions_at_half_bank_weight=sum(
                    2*v['confronted_weight_quarters'] >= v['bank_weight_quarters']
                    for v in counts.values()), guild_numeric_measurement='withheld')


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--require-reviewed', action='store_true',
                        help='Falha enquanto a revisao da base legada estiver pendente.')
    args = parser.parse_args()
    try:
        review_path = args.root / REVIEWS
        reviews = json.loads(review_path.read_text(encoding='utf-8'))
        reviews_b = json.loads((args.root / REVIEWS_B).read_text(encoding='utf-8'))
        individual = json.loads((args.root / INDIVIDUAL_REVIEWS).read_text(encoding='utf-8'))
        bank = read_bank(args.root)
        from guild_doctrinal_inference import REVIEW, WEIGHTED_REVIEW, verify_active
        restored, inference_result = verify_active(
            json.loads((args.root / CATALOG).read_text(encoding='utf-8')),
            json.loads((args.root / REVIEW).read_text(encoding='utf-8')), individual, bank,
            json.loads((args.root / WEIGHTED_REVIEW).read_text(encoding='utf-8')))
        result = audit_individual(
            restored,
            json.loads((args.root / MANIFEST).read_text(encoding='utf-8')), reviews, reviews_b,
            individual, json.loads((args.root / RELATIONS).read_text(encoding='utf-8')), bank)
        result.update(audit_guild_measurement(individual, bank,
            json.loads((args.root / MEASUREMENT_REVIEW).read_text(encoding='utf-8'))))
        from guild_documentary_bounds import DIRECTION_REVIEW, verify
        result.update(verify(bank, json.loads((args.root / DIRECTION_REVIEW).read_text(encoding='utf-8'))))
        # Earlier numeric-withheld metrics describe the archived analyses.
        result['guild_prior_numeric_measurement'] = result.pop('guild_numeric_measurement')
        result['guild_directional_prior_active_coordinates'] = result.pop('guild_directional_active_coordinates')
        result.update(inference_result)
        result.update(qualitative_dimensions=0, insufficient_dimensions=7,
                      doctrinal_inference_dimensions=11, numeric_matching_suspended_profiles=0)
    except (ValueError, KeyError, TypeError, OSError) as e:
        print(f'EP7C1 ERROR {e}')
        return 1
    print('EP7C1 RESULT ' + json.dumps(result, sort_keys=True))
    if args.require_reviewed and not result['publication_ready']:
        print('EP7C1 BLOCKED: revisao doutrinaria e numerica pendente; nao publicar como base validada.')
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
