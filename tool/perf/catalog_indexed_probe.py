#!/usr/bin/env python3
"""EP5b: indexed pack vs JSON/SQLite, with independent Linux RSS readings.

A laboratory only. Does not change Flutter assets or personal storage.
Run from the repo root after EP5a has generated both SQLite databases.
"""
import argparse
from collections import defaultdict
from contextlib import closing
import gzip
import json
import os
from pathlib import Path
import shutil
import statistics
import struct
import subprocess
import sys
import tempfile
import time

from catalog_sqlite_probe import (
    SOURCES, SELECT_DETAILS, SELECT_VECTORS, canonical, digest, get_slot,
    load_document, profile_rows, read_only, unpack, verify,
)

MAGIC = b'ESPEPK01'
PREFIX = struct.Struct('<8sQ')
MODES = ('json', 'plain', 'zlib', 'pack')
METRICS = ('scan_ms', 'warm_lookup_ms', 'cold_lookup_ms', 'rss_before_bytes',
           'rss_after_scan_bytes', 'rss_after_warm_bytes', 'rss_after_cold_bytes',
           'rss_scan_delta_bytes', 'rss_cold_delta_bytes', 'hwm_after_scan_bytes',
           'hwm_after_cold_bytes')


def memory():
    # VmRSS is current resident memory, not resource.ru_maxrss (which can
    # inherit the launcher's high-water mark). VmHWM is the Linux mm's peak.
    if not sys.platform.startswith('linux'):
        return {'rss': None, 'hwm': None}
    fields = {}
    with open('/proc/self/status', encoding='ascii') as stream:
        for line in stream:
            key, _, value = line.partition(':')
            if key in ('VmRSS', 'VmHWM'):
                fields[key] = int(value.split()[0]) * 1024
    return {'rss': fields.get('VmRSS'), 'hwm': fields.get('VmHWM')}


def elapsed(start):
    return (time.perf_counter_ns() - start) / 1e6


def delta(after, before):
    return None if after is None or before is None else after - before


def read_index(stream):
    raw = stream.read(PREFIX.size)
    if len(raw) != PREFIX.size:
        raise ValueError('Truncated pack prefix')
    magic, length = PREFIX.unpack(raw)
    if magic != MAGIC or not 0 < length <= 128 * 1024 * 1024:
        raise ValueError('Invalid pack header')
    header = stream.read(length)
    if len(header) != length:
        raise ValueError('Truncated pack index')
    index = json.loads(header)
    rows = index['rows']
    offset = 0
    for row in rows:
        if (len(row) != 11 or type(row[9]) is not int or
                type(row[10]) is not int or row[9] != offset or row[10] <= 0):
            raise ValueError('Invalid pack offset')
        offset += row[10]
    base = PREFIX.size + length
    if base + offset != os.fstat(stream.fileno()).st_size:
        raise ValueError('Pack length differs')
    return index, base


def read_payload(stream, base, row):
    stream.seek(base + row[9])
    raw = stream.read(row[10])
    if len(raw) != row[10]:
        raise ValueError('Truncated pack payload')
    return json.loads(raw)


def verify_pack(data_dir, path):
    with path.open('rb') as stream:
        index, base = read_index(stream)
        if sorted(index['documents']) != sorted(SOURCES):
            raise ValueError('Pack document set differs')
        by_path = defaultdict(list)
        for row in index['rows']:
            by_path[row[0]].append(row)
        if not set(by_path) <= set(SOURCES):
            raise ValueError('Unknown pack document')
        hashes = {}
        count = 0
        for name in sorted(SOURCES):
            source = load_document(data_dir, name)
            expected = list(profile_rows(name, source))
            actual = by_path[name]
            restored = index['documents'][name]
            if len(expected) != len(actual):
                raise ValueError('Pack profile count differs')
            for row, stored in zip(expected, actual):
                payload = read_payload(stream, base, stored)
                if canonical(stored[:9]) != canonical(row[:-1]):
                    raise ValueError('Pack vector differs')
                if canonical(payload) != canonical(row[-1]):
                    raise ValueError('Pack payload differs')
                _, _, values = get_slot(restored, stored[1])
                if len(values) != stored[2]:
                    raise ValueError('Pack ordinal differs')
                values.append(payload)
                count += 1
            if canonical(restored) != canonical(source):
                raise ValueError('Pack reconstructed document differs')
            hashes[name] = digest(restored)
        return {'profiles': count, 'documents_sha256': digest(hashes)}


def build_pack(data_dir, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.epack-', dir=path.parent) as temp:
        payload_path = Path(temp) / 'payload'
        temporary = Path(temp) / 'pack'
        rows = []
        documents = {}
        with payload_path.open('wb') as payload_file:
            for name in sorted(SOURCES):
                document = load_document(data_dir, name)
                for row in profile_rows(name, document):
                    payload = canonical(row[-1])
                    rows.append([*row[:-1], payload_file.tell(), len(payload)])
                    payload_file.write(payload)
                for slot, _ in SOURCES[name]:
                    parent, key, _ = get_slot(document, slot)
                    parent[key] = []
                documents[name] = document
        header = canonical({'rows': rows, 'documents': documents})
        with temporary.open('wb') as stream, payload_path.open('rb') as payload_file:
            stream.write(PREFIX.pack(MAGIC, len(header)))
            stream.write(header)
            shutil.copyfileobj(payload_file, stream)
        result = verify_pack(data_dir, temporary)
        os.replace(temporary, path)
        return result


def gzip_size(path):
    # Measure individual file gzip sizes with no filename or timestamp in the
    # header, matching EP5a. Use a temporary stream rather than keeping output.
    with tempfile.TemporaryFile() as target:
        with path.open('rb') as source, gzip.GzipFile(
                fileobj=target, mode='wb', filename='', mtime=0, compresslevel=6) as compressed:
            shutil.copyfileobj(source, compressed)
        return target.tell()


def prepare(data_dir, output):
    results = {mode: verify(data_dir, output / f'catalog_{mode}.sqlite')
               for mode in ('plain', 'zlib')}
    if results['plain'] != results['zlib']:
        raise ValueError('SQLite variants differ')
    info = results['plain']
    packed = build_pack(data_dir, output / 'catalog.epack')
    if any(packed[key] != info[key] for key in packed):
        raise ValueError('Pack and SQLite documents differ')
    paths = {'json': [data_dir / name for name in SOURCES],
             'plain': [output / 'catalog_plain.sqlite'],
             'zlib': [output / 'catalog_zlib.sqlite'], 'pack': [output / 'catalog.epack']}
    sizes = {mode: {'bytes': sum(p.stat().st_size for p in files),
                    'gzip_bytes': sum(gzip_size(p) for p in files)}
             for mode, files in paths.items()}
    return {'verified': info, 'sizes': sizes}


def json_rows(data_dir, keys=None):
    # For cold lookups only parse files which can contain the requested kinds,
    # retaining only selected rows. Preserve duplicate keys and source order.
    kinds = None if keys is None else {k[0] for k in keys}
    for name in sorted(SOURCES):
        if kinds is not None and not any(kind in kinds for _, kind in SOURCES[name]):
            continue
        with (data_dir / name).open(encoding='utf-8') as stream:
            document = json.load(stream)
        for row in profile_rows(name, document):
            if keys is None or (row[3], row[4]) in keys:
                yield row


def worker(data_dir, output, mode, workload, keys):
    keys = [tuple(key) for key in keys]
    cold = workload == 'cold'
    baseline = memory()
    start = time.perf_counter_ns()
    with closing_session(mode, output) as session:
        if mode == 'json':
            by_key = defaultdict(list)
            vectors = []
            for row in json_rows(data_dir, set(keys) if cold else None):
                if not cold:
                    vectors.append(row[:-1])
                by_key[(row[3], row[4])].append((*row[:3], row[-1]))
            lookup = lambda key: by_key[key]
        elif mode == 'pack':
            index, base = read_index(session)
            by_key = defaultdict(list)
            vectors = []
            for row in index['rows']:
                if not cold:
                    vectors.append(row[:9])
                if not cold or (row[3], row[4]) in keys:
                    by_key[(row[3], row[4])].append(row)
            lookup = lambda key: [(*row[:3], read_payload(session, base, row))
                                  for row in by_key[key]]
        else:
            codec = session.execute("SELECT value FROM metadata WHERE key='codec'").fetchone()[0]
            vectors = [] if cold else [(*row[:7], json.loads(row[7]), json.loads(row[8]))
                                       for row in session.execute(SELECT_VECTORS)]
            lookup = lambda key: [(*row[:3], unpack(row[3], codec))
                                  for row in session.execute(SELECT_DETAILS, key)]
        if not cold:
            scan_ms = elapsed(start)
            after_scan = memory()
            start = time.perf_counter_ns()
        details = [lookup(key) for key in keys]
        lookup_ms = elapsed(start)
        after_lookup = memory()
        # Hashing is outside timed regions and memory samples.
        result = {'mode': mode, 'workload': workload, 'lookups': len(keys),
                  'details_sha256': digest(details), 'rss_before_bytes': baseline['rss']}
        if cold:
            result.update(cold_lookup_ms=lookup_ms, rss_after_cold_bytes=after_lookup['rss'],
                          rss_cold_delta_bytes=delta(after_lookup['rss'], baseline['rss']),
                          hwm_after_cold_bytes=after_lookup['hwm'])
        else:
            result.update(rows=len(vectors), vectors_sha256=digest(vectors), scan_ms=scan_ms,
                          warm_lookup_ms=lookup_ms, rss_after_scan_bytes=after_scan['rss'],
                          rss_after_warm_bytes=after_lookup['rss'],
                          rss_scan_delta_bytes=delta(after_scan['rss'], baseline['rss']),
                          hwm_after_scan_bytes=after_scan['hwm'])
        return result


def closing_session(mode, output):
    from contextlib import nullcontext
    if mode == 'json':
        return nullcontext()
    if mode == 'pack':
        return (output / 'catalog.epack').open('rb')
    return closing(read_only(output / f'catalog_{mode}.sqlite'))


def run_probe(data_dir, output, runs):
    # Heavy preparation happens in a separate child. This orchestrator stays
    # small; each timed workload starts its own new Python interpreter.
    command = [sys.executable, str(Path(__file__).resolve()), '--data', str(data_dir),
               '--out', str(output)]
    prepared = json.loads(subprocess.check_output(command + ['--prepare'], text=True))
    info = prepared['verified']
    print('EP5B VERIFIED ' + json.dumps(info, sort_keys=True), flush=True)
    print('EP5B SIZE ' + json.dumps(prepared['sizes'], sort_keys=True), flush=True)
    samples = defaultdict(list)
    expected_vectors = expected_details = None
    for run in range(runs):
        for mode in MODES[run % len(MODES):] + MODES[:run % len(MODES)]:
            for workload in ('scan', 'cold') if run % 2 == 0 else ('cold', 'scan'):
                result = json.loads(subprocess.check_output(command + [
                    '--worker', mode, '--workload', workload,
                    '--keys', json.dumps(info['sample_keys'])], text=True))
                details = result['details_sha256']
                if expected_details is None:
                    expected_details = details
                if details != expected_details:
                    raise ValueError(f'{mode}: detail hash differs')
                if workload == 'scan':
                    vectors = result['vectors_sha256']
                    if expected_vectors is None:
                        expected_vectors = vectors
                    if vectors != expected_vectors or result['rows'] != info['profiles']:
                        raise ValueError(f'{mode}: vector hash or count differs')
                samples[mode].append(result)
                print('EP5B RUN ' + json.dumps({'run': run + 1, **result}, sort_keys=True), flush=True)
    medians = {}
    for mode in MODES:
        medians[mode] = {}
        for key in METRICS:
            values = [r[key] for r in samples[mode] if r.get(key) is not None]
            medians[mode][key] = statistics.median(values) if values else None
    match = {'rows': info['profiles'], 'vectors_sha256': expected_vectors,
             'details_sha256': expected_details}
    print('EP5B MEDIANS ' + json.dumps(medians, sort_keys=True), flush=True)
    print('EP5B MATCH ' + json.dumps(match, sort_keys=True), flush=True)
    report = {**prepared, 'samples': dict(samples), 'medians': medians, 'match': match,
              'environment': {'platform': sys.platform, 'python': sys.version.split()[0],
                              'runs': runs, 'rss_source': '/proc/self/status' if sys.platform.startswith('linux') else None,
                              'cold_definition': 'fresh process, OS page cache not cleared'}}
    (output / 'report_indexed.json').write_bytes(canonical(report) + b'\n')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=Path('assets/data'))
    parser.add_argument('--out', type=Path, default=Path('build/espectro_perf/ep5'))
    parser.add_argument('--runs', type=int, default=5)
    parser.add_argument('--prepare', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--worker', choices=MODES, help=argparse.SUPPRESS)
    parser.add_argument('--workload', choices=('scan', 'cold'), help=argparse.SUPPRESS)
    parser.add_argument('--keys', default='[]', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.prepare:
        print(json.dumps(prepare(args.data, args.out)))
    elif args.worker:
        print(json.dumps(worker(args.data, args.out, args.worker, args.workload, json.loads(args.keys))))
    else:
        if args.runs < 1:
            parser.error('--runs must be positive')
        run_probe(args.data, args.out, args.runs)


if __name__ == '__main__':
    main()
