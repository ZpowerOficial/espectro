#!/usr/bin/env python3
"""EP7a: validate cached roll calls; export factual records, never coordinates.

Offline checks pin the reviewed snapshot. Online checks compare nominal IDs and
vote categories with the official endpoints, without altering the snapshot.
Neither mode certifies an ideological interpretation of a vote.
"""
from __future__ import annotations

import argparse
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
CACHE = Path('tool/curation/legislative_votes')
MANIFEST = Path('tool/curation/ep7a_rollcall_manifest.json')
HOSTS = {'dadosabertos.camara.leg.br', 'legis.senado.leg.br'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def json_file(path):
    return json.loads(path.read_text(encoding='utf-8'))


def legacy_keys(root):
    tree = ast.parse((root / 'tool/build_legislative_profiles.py').read_text(encoding='utf-8'))
    result = {}
    for node in tree.body:
        if not isinstance(node, ast.Assign) or len(node.targets) != 1 or not isinstance(node.targets[0], ast.Name):
            continue
        name = node.targets[0].id
        if name == 'CAMARA_ROLL_CALLS':
            for vote_id, prop_id, label, date, _ in ast.literal_eval(node.value):
                key = ('camara', str(vote_id))
                require(key not in result, f'duplicate legacy vote {key}')
                result[key] = (label, date, prop_id, f'camara_{vote_id}.json')
        elif name == 'SENADO_ROLL_CALLS':
            for start, _end, vote_id, label, date, _ in ast.literal_eval(node.value):
                key = ('senado', str(vote_id))
                require(key not in result, f'duplicate legacy vote {key}')
                result[key] = (label, date, None, f'senado_{start}_{vote_id}.json')
    return result


def extract_votes(record, payload):
    """Return records using house-scoped IDs, never joined by name or party."""
    house = record['house']
    vid = record['vote_id']
    if house == 'camara':
        rows = payload['dados']
        require(not any(link.get('rel') == 'next' for link in payload.get('links', [])), f'{vid}: incomplete paginated vote list')
        result = [{'parliamentarian_id': str(v['deputado_']['id']),
                   'name': v['deputado_']['nome'], 'vote_raw': v['tipoVoto'],
                   'party_at_record': v['deputado_'].get('siglaPartido'),
                   'uf_at_record': v['deputado_'].get('siglaUf'),
                   'legislature_id': v['deputado_'].get('idLegislatura'),
                   'recorded_at': v.get('dataRegistroVoto')}
                  for v in rows]
    elif house == 'senado':
        matches = [v for v in payload if str(v['codigoSessaoVotacao']) == vid]
        require(len(matches) == 1, f'{vid}: expected exactly one Senate vote')
        p = matches[0]
        require(p['codigoMateria'] == record['matter_id'] and p['identificacao'] == record['matter'], f'{vid}: Senate matter mismatch')
        require(p['codigoSessao'] == record['session_id'] and p['dataSessao'] == record['session_date'], f'{vid}: Senate session mismatch')
        require(p['informeLegislativo']['data'] == record['legislative_record_date'], f'{vid}: Senate legislative record date mismatch')
        require(p.get('votacaoSecreta') == 'N', f'{vid}: vote is not identified as nominal/public')
        result = [{'parliamentarian_id': str(v['codigoParlamentar']),
                   'name': v['nomeParlamentar'], 'vote_raw': v['siglaVotoParlamentar'],
                   'vote_description': v.get('descricaoVotoParlamentar'),
                   'party_at_record': v.get('siglaPartidoParlamentar'),
                   'uf_at_record': v.get('siglaUFParlamentar'), 'recorded_at': None}
                  for v in p['votos']]
    else:
        raise ValueError(f'Unknown house: {house}')
    ids = [v['parliamentarian_id'] for v in result]
    require(len(ids) == len(set(ids)), f'{house}:{vid}: duplicate parliamentary ID')
    require(all(x.isdigit() and int(x) > 0 for x in ids), f'{house}:{vid}: invalid parliamentary ID')
    require(all(isinstance(v['vote_raw'], str) and v['vote_raw'].strip() for v in result), f'{house}:{vid}: invalid vote category')
    return result


def validate_cache(root, record):
    key = f"{record['house']}:{record['vote_id']}"
    data = (root / CACHE / record['cache_file']).read_bytes()
    require(sha(data) == record['cache_file_sha256'], f'{key}: reviewed cache file changed; review before updating the manifest')
    cache = json.loads(data)
    require(cache['requestUrl'] == record['request_url'], f'{key}: provenance URL mismatch')
    require(cache['sha256'] == record['recorded_http_sha256'], f'{key}: archived HTTP digest mismatch')
    votes = extract_votes(record, cache['payload'])
    counts = Counter(v['vote_raw'] for v in votes)
    require(len(votes) == record['cached_row_count'] and dict(counts) == record['cached_vote_counts'], f'{key}: cached count mismatch')
    if record['house'] == 'camara':
        dates = sorted({v['recorded_at'][:10] for v in votes if v['recorded_at']})
        require(dates == record['recorded_vote_dates'], f'{key}: recorded vote date mismatch')
    if record['review_status'] == 'empty_cache_quarantined':
        require(not votes and record['official_yes_no'] is None and record['matter'] is None, f'{key}: invalid quarantine')
    elif record['review_status'] == 'aggregate_corroborated':
        require(bool(votes) and bool(record['official_source']) and bool(record['voted_object']), f'{key}: missing review evidence')
        require(set(record['official_yes_no']) == {'Sim', 'Não'}, f'{key}: invalid official tally')
        require(all(counts[k] == n for k, n in record['official_yes_no'].items()), f'{key}: official yes/no mismatch')
    else:
        raise ValueError(f'{key}: unknown review status')
    return votes


def official_json(url):
    parsed = urlsplit(url)
    require(parsed.scheme == 'https' and parsed.hostname in HOSTS and not parsed.username and not parsed.password and parsed.port in (None, 443), f'Unexpected API URL: {url}')
    req = Request(url, headers={'Accept': 'application/json', 'User-Agent': 'Espectro-EP7a-audit/1.0'})
    with urlopen(req, timeout=25) as response:
        final_url = urlsplit(response.geturl())
        require(final_url.scheme == 'https' and final_url.hostname in HOSTS, 'Unexpected API redirect')
        data = response.read(64 * 1024 * 1024 + 1)
    require(len(data) <= 64 * 1024 * 1024, 'Response too large')
    return json.loads(data), sha(data)


def nominal_map(votes):
    return {v['parliamentarian_id']: v['vote_raw'] for v in votes}


def online_check(record, cached):
    payload, digest = official_json(record['request_url'])
    # A changed cache, even a previously empty one, is reported, not adopted.
    current = extract_votes(record, payload)
    old, new = nominal_map(cached), nominal_map(current)
    differences = [{'parliamentarian_id': key, 'cached_vote': old.get(key), 'online_vote': new.get(key)}
                   for key in sorted(old.keys() | new.keys()) if old.get(key) != new.get(key)]
    date_changes = []
    if record['house'] == 'camara':
        dates = sorted({v['recorded_at'][:10] for v in current if v['recorded_at']})
        if dates != record['recorded_vote_dates']:
            date_changes = [record['recorded_vote_dates'], dates]
    detail = None
    if record['house'] == 'camara':
        raw, detail_digest = official_json(f"https://dadosabertos.camara.leg.br/api/v2/votacoes/{record['vote_id']}")
        detail = raw['dados']
        require(str(detail['id']) == record['vote_id'], 'Returned Chamber roll-call ID mismatch')
        detail = {'response_sha256': detail_digest, 'metadata': detail}
    status = ('differences' if differences or date_changes else
              'matches_cached_nominal_records' if current else 'empty_unverified')
    return {'status': status,
            'online_row_count': len(current), 'response_sha256': digest,
            'nominal_differences': differences, 'vote_date_difference': date_changes,
            'chamber_vote_detail': detail,
            'individual_vote_categories_match': bool(current) and not differences,
            'object_review_automatically_certified': False}


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def run(root, output, online=False):
    require(output.resolve().is_relative_to((root / 'build/espectro_audit').resolve()), 'Output must stay inside build/espectro_audit')
    manifest = json_file(root / MANIFEST)
    require(manifest['schema_version'] == 1 and manifest['coordinate_generation_allowed'] is False, 'Invalid manifest version or generation gate')
    expected = legacy_keys(root)
    seen = set()
    ledger, reports = [], []
    counters = Counter()
    for record in manifest['records']:
        key = (record['house'], record['vote_id'])
        require(key not in seen and key in expected, f'Unexpected or duplicate roll call: {key}')
        seen.add(key)
        label, date, prop, cache_name = expected[key]
        require((record['legacy_label'], record['legacy_date'], record['cache_file']) == (label, date, cache_name), f'{key}: legacy manifest mismatch')
        require(record.get('endpoint_proposition_id') == prop, f'{key}: legacy proposition mismatch')
        require(record['coordinate_generation_allowed'] is False and record['individual_votes_verified_online'] is False, f'{key}: invalid snapshot status')
        votes = validate_cache(root, record)
        counters['rollcalls'] += 1
        counters[record['review_status']] += 1
        counters['nominal_rows'] += len(votes)
        counters['yes_no_rows'] += sum(v['vote_raw'] in ('Sim', 'Não') for v in votes)
        report = dict(record)
        if online:
            try:
                report['online_check'] = online_check(record, votes)
            except Exception as exc:
                report['online_check'] = {'status': 'error', 'error': str(exc)}
            counters['online_' + report['online_check']['status']] += 1
            print(f"EP7A ONLINE {key[0]}:{key[1]} {report['online_check']['status']}", flush=True)
        else:
            report['online_check'] = {'status': 'not_requested'}
        reports.append(report)
        for vote in votes:
            ledger.append({'house': key[0], 'vote_id': key[1],
                           'source_url': record['request_url'],
                           'snapshot_sha256': record['cache_file_sha256'],
                           'individual_vote_verified_online': False,
                           'coordinate_generation_allowed': False, **vote})
    require(seen == set(expected), 'Manifest does not cover the legacy panel')
    counters['other_rows'] = counters['nominal_rows'] - counters['yes_no_rows']
    counters['coordinate_generation_allowed'] = False
    counters['online_requested'] = online
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / 'rollcalls.json', reports)
    with (output / 'nominal_votes.jsonl').open('w', encoding='utf-8') as f:
        for vote in ledger:
            f.write(json.dumps(vote, ensure_ascii=False) + '\n')
    summary = dict(counters)
    write_json(output / 'summary.json', summary)
    print('EP7A RESULT ' + json.dumps(summary, ensure_ascii=False, sort_keys=True))
    return 1 if counters['online_error'] or counters['online_differences'] else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--online', action='store_true', help='Compare all individual vote IDs/categories via official APIs; report differences without rewriting the caches')
    args = parser.parse_args()
    root = args.root.resolve()
    try:
        return run(root, root / 'build/espectro_audit/ep7a', args.online)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f'EP7A FAILED: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
