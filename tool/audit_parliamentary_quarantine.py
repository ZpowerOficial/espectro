#!/usr/bin/env python3
"""EP7b: verify factual roll-call records and the quarantined Atlas projection.

No scores, ideological labels, inferred motives or cross-house identity joins.
Uses only the already audited EP7a manifest and hash-checked caches.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys
import unicodedata

from audit_legislative_rollcalls import (
    MANIFEST, ROOT, json_file, legacy_keys, require, validate_cache, write_json,
)

DATA = Path('assets/data')
EXT = DATA / 'personalities_extended.json'
RELATIONS = DATA / 'study_relations_extended.json'
TIER = 'tier2_institutional_record'
HOUSE = {'camara': 'Câmara dos Deputados', 'senado': 'Senado Federal'}
PROFILE_PATTERNS = {
    'camara': r'https://www\.camara\.leg\.br/deputados/([0-9]+)',
    'senado': r'https://www25\.senado\.leg\.br/web/senadores/senador/-/perfil/([0-9]+)',
}


def profile_key(url):
    for house, pattern in PROFILE_PATTERNS.items():
        if match := re.fullmatch(pattern, url):
            return house, match.group(1)
    return None


def normalize(text):
    return ' '.join(''.join(c for c in unicodedata.normalize('NFKD', text.casefold())
                            if not unicodedata.combining(c)).split())


def profile_links(entry):
    return [u for u in entry['editorialBasis']['sourceUrls'] if profile_key(u)]


def is_target(entry):
    return entry.get('editorialBasis', {}).get('evidenceTier') == TIER


def load_ledger(root):
    manifest = json_file(root / MANIFEST)
    require(manifest['schema_version'] == 1 and manifest['coordinate_generation_allowed'] is False,
            'EP7a manifest/generation gate missing')
    expected = legacy_keys(root)
    by_identity = defaultdict(list)
    ledger = []
    seen = set()
    for m in manifest['records']:
        key = (m['house'], m['vote_id'])
        require(key in expected and key not in seen, f'Invalid panel key: {key}')
        seen.add(key)
        label, date, proposition, cache_name = expected[key]
        require((m['legacy_label'], m['legacy_date'], m.get('endpoint_proposition_id'), m['cache_file']) ==
                (label, date, proposition, cache_name), f'Legacy identity mismatch: {key}')
        require(m['coordinate_generation_allowed'] is False, f'Generation allowed: {key}')
        for vote in validate_cache(root, m):
            row = {**vote, 'house': m['house'], 'vote_id': m['vote_id'],
                   'matter': m['matter'], 'voted_object': m['voted_object'],
                   'object_type': m['object_type'], 'session_date': m['session_date'],
                   'source_url': m['request_url'], 'official_source': m['official_source'],
                   'cache_sha256': m['cache_file_sha256'],
                   'coordinate_generation_allowed': False}
            ledger.append(row)
            by_identity[(row['house'], row['parliamentarian_id'])].append(row)
    require(seen == set(expected) and len(ledger) == 17655, 'Panel/row coverage changed')
    require(sum(v['vote_raw'] in ('Sim', 'Não') for v in ledger) == 17392, 'Yes/no coverage changed')
    for rows in by_identity.values():
        rows.sort(key=lambda v: (v['session_date'], v['house'], v['vote_id']))
    return manifest, ledger, by_identity


def verify_online_report(root, manifest):
    """Check the saved EP7a report, not a new network request or a signature."""
    reports = json_file(root / 'build/espectro_audit/ep7a/rollcalls.json')
    by_key = {(r['house'], r['vote_id']): r for r in reports}
    require(len(by_key) == len(reports) == len(manifest['records']), 'Incomplete EP7a online report')
    for record in manifest['records']:
        key = (record['house'], record['vote_id'])
        report = by_key[key]
        require(all(report.get(k) == v for k, v in record.items()), f'EP7a report/manifest mismatch: {key}')
        check = report['online_check']
        count = record['cached_row_count']
        expected = 'matches_cached_nominal_records' if count else 'empty_unverified'
        require(check['status'] == expected and check['online_row_count'] == count and
                not check['nominal_differences'] and not check['vote_date_difference'] and
                check['individual_vote_categories_match'] == bool(count), f'EP7a online status mismatch: {key}')


def vote_text(v):
    place = HOUSE[v['house']]
    party = v.get('party_at_record') or 'não informado'
    uf = v.get('uf_at_record') or 'não informada'
    stamp = f"; registro em {v['recorded_at']}" if v.get('recorded_at') else ''
    description = v.get('vote_description')
    raw = v['vote_raw'] + (f' ({description})' if description and description != v['vote_raw'] else '')
    return (f"{place} · votação {v['vote_id']} · sessão {v['session_date']} · "
            f"{v['matter']} — {v['voted_object']}. Registro nominal: {raw}. "
            f"ID {v['parliamentarian_id']}, nome no registro: {v['name']}; "
            f"partido no registro: {party}; UF no registro: {uf}{stamp}.")


def expected_entry(entry, link_counts, by_identity):
    links = profile_links(entry)
    keys = [profile_key(u) for u in links]
    require(len(keys) in (1, 2) and len(set(keys)) == len(keys), f"Bad institutional links: {entry['id']}")
    require(all(k in by_identity for k in keys), f"Unknown institutional ID: {entry['id']}")
    match = re.fullmatch(r'(.+) \(([A-Z]{2})\)', entry['name'])
    require(match is not None, f"Unexpected legacy name: {entry['id']}")
    name, uf = match.groups()
    for key in keys:
        require(any(normalize(v['name']) == normalize(name) and v['uf_at_record'] == uf
                    for v in by_identity[key]), f"Legacy name/UF not found for ID: {entry['id']} {key}")
    ambiguous = len(keys) != 1 or any(link_counts[k] != 1 for k in keys)
    rows = [] if ambiguous else by_identity[keys[0]]
    titles = {url: f'{HOUSE[key[0]]} — cadastro institucional ID {key[1]}'
              for url, key in zip(links, keys)}
    meta = {url: 'Vínculo legado com ID institucional; o nome e a UF constam de ao menos um registro do painel.'
            for url in links}
    sources = list(links)
    highlights = []
    if ambiguous:
        highlights.extend([
            'Identidade em revisão: a ficha reúne IDs de casas diferentes ou compartilha um ID com outra ficha legada.',
            'Consulte cada cadastro oficial separadamente. Nenhum registro foi atribuído automaticamente a esta ficha.',
            'As coordenadas, a classificação e as relações editoriais anteriores estão suspensas.',
        ])
        subtitle = 'Registro institucional · identidade em revisão'
        era = 'Período em revisão de identidade'
        summary = ('Ficha legada preservada para localização dos cadastros institucionais. A associação de identidades '
                   'ainda requer revisão; nenhum voto ou posicionamento foi atribuído automaticamente a esta ficha.')
        photo = None
    else:
        key = keys[0]
        years = sorted({v['session_date'][:4] for v in rows})
        span = years[0] if len(years) == 1 else f'{years[0]}–{years[-1]}'
        era = f'Registros no painel: {span}'
        subtitle = f'Registro nominal · {HOUSE[key[0]]} · ID {key[1]}'
        summary = (f'Ficha documental vinculada ao ID institucional {key[1]} ({HOUSE[key[0]]}). '
                   f'O painel histórico revisado contém {len(rows)} registros nominais para esse ID, '
                   'incluindo categorias diferentes de Sim e Não. Não representa todos os votos ou mandatos '
                   'da pessoa. As coordenadas ideológicas estão suspensas; os registros não demonstram motivação.')
        highlights.extend([
            f'{len(rows)} registros no painel histórico (não é o histórico legislativo completo).',
            'O objeto exato da votação e a categoria nominal original são preservados abaixo.',
            'Não se inferem posição geral, motivação, ausência ou espectro a partir desses registros.',
        ])
        for v in rows:
            highlights.append(vote_text(v))
            url = v['source_url']
            if url not in titles:
                sources.append(url)
                titles[url] = f"{HOUSE[v['house']]} — API de registros nominais ({v['vote_id']})"
                meta[url] = 'Fonte institucional do painel EP7a; confira a categoria original pelo ID e pela votação.'
        photo = entry.get('photoUrl')
    basis = {
        'reviewedAt': '2026-11-27', 'evidenceTier': TIER,
        'scope': 'Painel histórico EP7a de registros nominais e objetos legislativos revisados; não é uma avaliação ideológica.',
        'coordinateMethod': 'Coordenadas suspensas. Não há conversão de registros nominais em eixos, tríades ou espectros.',
        'classificationNote': 'Sem classificação ideológica neste recorte; não significa neutralidade política.',
        'limitations': [
            'Votações são registros de atos específicos, não respostas ao questionário nem prova de motivação.',
            'Categorias diferentes de Sim e Não permanecem textuais; não se inferem ausências.',
            'A cobertura do painel não equivale ao histórico completo de mandatos ou votações.',
            'Identidades de casas distintas e IDs compartilhados por fichas legadas não são unidos automaticamente.',
        ],
        'sourceUrls': sources, 'sourceTitles': titles, 'sourceMetadata': meta,
        'empiricallyValidated': False, 'nativeMatchingEligible': False,
        'dossierShard': entry['editorialBasis']['dossierShard'],
    }
    clean = {
        'id': entry['id'], 'name': entry['name'], 'subtitle': subtitle,
        'category': entry['category'], 'era': era, 'origin': entry['origin'],
        'photoUrl': photo, 'summary': summary, 'highlights': highlights,
        'quote': None, 'spectrumId': None, 'axes': {}, 'triangles': {},
        'editorialBasis': basis,
    }
    return clean, ambiguous, keys, len(rows)


def audit(root, *, online_report=False, output=None):
    manifest, ledger, by_identity = load_ledger(root)
    if online_report:
        verify_online_report(root, manifest)
    entries = json_file(root / EXT)['entries']
    targets = [e for e in entries if is_target(e)]
    require(len(entries) == 2038 and len(targets) == 1404, 'Unexpected extended catalog size')
    require(len({e['id'] for e in entries}) == len(entries), 'Duplicate entry ID')
    links = Counter(profile_key(u) for e in targets for u in profile_links(e))
    keys = {'personality:' + e['id'] for e in targets}
    shards = {p.stem: json_file(p)['profiles'] for p in sorted((root / DATA / 'dossiers').glob('shard_*.json'))}
    require(len(shards) == 16, 'Unexpected dossier shard count')
    mapping = []
    displayed = 0
    for e in targets:
        clean, ambiguous, ids, n = expected_entry(e, links, by_identity)
        require(e == clean, f"Unsafe or inconsistent active profile: {e['id']}")
        key = 'personality:' + e['id']
        shard = e['editorialBasis']['dossierShard']
        require(shard in shards and shards[shard].get(key) == {}, f'Nonempty/missing quarantined dossier: {key}')
        require(sum(key in p for p in shards.values()) == 1, f'Duplicate dossier: {key}')
        displayed += n
        mapping.append({'profile_id': e['id'], 'identity_review_pending': ambiguous,
                        'institutional_ids': [{'house': h, 'id': i} for h, i in ids],
                        'displayed_nominal_rows': n})
    relations = json_file(root / RELATIONS)['relations']
    require(not any(r['sourceKey'] in keys or r['targetKey'] in keys for r in relations), 'Unreviewed parliamentary relation is active')
    # Also catch a future hard-coded relation involving the target set.
    base = (root / 'lib/domain/models/study_relations.dart').read_text(encoding='utf-8')
    require(not any(k in keys for k in re.findall(r'(?:sourceKey|targetKey):\s*["\']([^"\']+)["\']', base)), 'Unreviewed static parliamentary relation is active')
    summary = {
        'parliamentary_profiles': len(targets), 'coordinates_active': 0,
        'dimension_evidence_active': 0, 'spectrum_labels_active': 0,
        'parliamentary_relations_active': 0, 'remaining_extended_relations': len(relations),
        'identity_review_pending': sum(m['identity_review_pending'] for m in mapping),
        'cross_house_profiles': sum(len(m['institutional_ids']) == 2 for m in mapping),
        'shared_institutional_ids': sum(n > 1 for n in links.values()),
        'nominal_rows': len(ledger), 'identity_keys': len(by_identity),
        'nominal_rows_displayed': displayed, 'nominal_rows_not_attached': len(ledger) - displayed,
        'online_report_checked': online_report, 'coordinate_generation_allowed': False,
    }
    if output is not None:
        output.mkdir(parents=True, exist_ok=True)
        write_json(output / 'summary.json', summary)
        write_json(output / 'profile_identity_map.json', mapping)
        with (output / 'nominal_votes.jsonl').open('w', encoding='utf-8') as f:
            for row in ledger:
                f.write(json.dumps(row, ensure_ascii=False) + '\n')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--online-report', action='store_true', help='Require saved EP7a online comparison report')
    args = parser.parse_args()
    root = args.root.resolve()
    try:
        result = audit(root, online_report=args.online_report, output=root / 'build/espectro_audit/ep7b')
        print('EP7B RESULT ' + json.dumps(result, ensure_ascii=False, sort_keys=True))
        return 0
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f'EP7B FAILED: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
