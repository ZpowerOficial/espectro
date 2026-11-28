#!/usr/bin/env python3
"""EP5: isolated, read-only-source SQLite experiment. Python 3.10+ stdlib only."""
import argparse
from collections import defaultdict
from contextlib import closing
import gzip
import hashlib
import json
import os
from pathlib import Path
import statistics
import sqlite3
import subprocess
import sys
import tempfile
import time
import zlib

# The eight profile sources used by AppData.load; no questions, relations,
# media, dossiers, or personal history in this experiment.
SOURCES = {
    'ideological_currents.json': [('currents', 'current')],
    'personalities.json': [('entries', 'personality')],
    'personalities_extended.json': [('entries', 'personality')],
    'parties_movements.json': [('entries', 'party')],
    'historical_eras.json': [('entries', 'history')],
    'books_catalog.json': [('entries', 'book')],
    'countries.json': [('entries', 'country')],
    'external_catalog.json': [
        ('currents', 'current'), ('entries.personalities', 'personality'),
        ('entries.parties', 'party'), ('entries.history', 'history'),
        ('entries.books', 'book'), ('entries.countries', 'country'),
    ],
}

SCHEMA = '''
CREATE TABLE documents (path TEXT PRIMARY KEY, skeleton TEXT NOT NULL);
CREATE TABLE profiles (
    path TEXT NOT NULL, slot TEXT NOT NULL, ordinal INTEGER NOT NULL,
    kind TEXT NOT NULL, id TEXT NOT NULL, name TEXT NOT NULL,
    family TEXT NOT NULL, axes_json TEXT NOT NULL, triangles_json TEXT NOT NULL,
    PRIMARY KEY (path, slot, ordinal),
    FOREIGN KEY (path) REFERENCES documents(path)
) WITHOUT ROWID;
CREATE TABLE profile_payloads (
    path TEXT NOT NULL, slot TEXT NOT NULL, ordinal INTEGER NOT NULL,
    payload BLOB NOT NULL,
    PRIMARY KEY (path, slot, ordinal),
    FOREIGN KEY (path, slot, ordinal) REFERENCES profiles(path, slot, ordinal)
) WITHOUT ROWID;
CREATE INDEX profiles_by_key ON profiles(kind, id, path, slot, ordinal);
CREATE TABLE metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL);
'''
SELECT_VECTORS = '''SELECT path, slot, ordinal, kind, id, name, family,
    axes_json, triangles_json FROM profiles ORDER BY path, slot, ordinal'''
SELECT_DETAILS = '''SELECT p.path, p.slot, p.ordinal, b.payload FROM profiles p
    JOIN profile_payloads b USING(path, slot, ordinal)
    WHERE p.kind=? AND p.id=? ORDER BY p.path, p.slot, p.ordinal'''


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(',', ':'), allow_nan=False).encode('utf-8')


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def get_slot(document, slot):
    parent = document
    names = slot.split('.')
    for name in names[:-1]:
        parent = parent[name]
    rows = parent[names[-1]]
    if not isinstance(rows, list):
        raise ValueError(f'Expected array at {slot}')
    return parent, names[-1], rows


def load_document(data_dir, name):
    # Do not silently discard duplicated JSON object keys during compilation.
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f'{name}: duplicate JSON key {key!r}')
            result[key] = value
        return result

    with (data_dir / name).open(encoding='utf-8') as stream:
        return json.load(stream, object_pairs_hook=unique)


def profile_rows(name, document):
    for slot, kind in sorted(SOURCES[name]):
        _, _, rows = get_slot(document, slot)
        for ordinal, row in enumerate(rows):
            if not isinstance(row, dict):
                raise ValueError(f'{name}:{slot}[{ordinal}] is not an object')
            family = row['family' if kind == 'current' else 'category']
            if not all(isinstance(v, str) for v in (row['id'], row['name'], family)):
                raise ValueError(f'{name}:{slot}[{ordinal}] invalid profile metadata')
            if not isinstance(row['axes'], dict) or not isinstance(row['triangles'], dict):
                raise ValueError(f'{name}:{slot}[{ordinal}] invalid vectors')
            yield (name, slot, ordinal, kind, row['id'], row['name'], family,
                   row['axes'], row['triangles'], row)


def unpack(payload, codec):
    return json.loads(zlib.decompress(payload) if codec == 'zlib' else payload)


def read_only(path):
    return sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)


def build(data_dir, destination, codec):
    # Build in a temporary file. Never modify the original catalog or publish
    # a partially compiled database.
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix='.catalog-', suffix='.sqlite',
                                     dir=destination.parent)
    os.close(fd)
    try:
        with closing(sqlite3.connect(temporary)) as db, db:
            db.execute('PRAGMA foreign_keys=ON')
            db.executescript(SCHEMA)
            db.execute('INSERT INTO metadata VALUES (?, ?)', ('codec', codec))
            db.execute('PRAGMA user_version=1')
            for name in sorted(SOURCES):
                document = load_document(data_dir, name)
                rows = list(profile_rows(name, document))
                for slot, _ in SOURCES[name]:
                    parent, key, _ = get_slot(document, slot)
                    parent[key] = []
                db.execute('INSERT INTO documents VALUES (?, ?)',
                           (name, canonical(document).decode('utf-8')))
                for *fields, axes, triangles, row in rows:
                    payload = canonical(row)
                    if codec == 'zlib':
                        payload = zlib.compress(payload, level=6)
                    db.execute('INSERT INTO profiles VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)',
                               (*fields, canonical(axes).decode('utf-8'),
                                canonical(triangles).decode('utf-8')))
                    db.execute('INSERT INTO profile_payloads VALUES (?, ?, ?, ?)',
                               (*fields[:3], payload))
        # Verify the generated file against the source before replacing output.
        result = verify(data_dir, Path(temporary))
        os.replace(temporary, destination)
        return result
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def verify(data_dir, path):
    with closing(read_only(path)) as db:
        if db.execute('PRAGMA integrity_check').fetchone() != ('ok',):
            raise ValueError('SQLite integrity check failed')
        if db.execute('PRAGMA foreign_key_check').fetchone() is not None:
            raise ValueError('SQLite foreign key check failed')
        codec = db.execute("SELECT value FROM metadata WHERE key='codec'").fetchone()[0]
        if codec not in ('plain', 'zlib'):
            raise ValueError(f'Unsupported codec: {codec}')
        if [r[0] for r in db.execute('SELECT path FROM documents ORDER BY path')] != sorted(SOURCES):
            raise ValueError('Source document set differs')
        source_hashes = {}
        counts = defaultdict(int)
        for name in sorted(SOURCES):
            source = load_document(data_dir, name)
            restored = json.loads(db.execute('SELECT skeleton FROM documents WHERE path=?',
                                             (name,)).fetchone()[0])
            expected = list(profile_rows(name, source))
            actual = list(db.execute('''SELECT p.path, p.slot, p.ordinal, p.kind, p.id, p.name,
                p.family, p.axes_json, p.triangles_json, b.payload FROM profiles p
                JOIN profile_payloads b USING(path, slot, ordinal)
                WHERE p.path=? ORDER BY p.slot, p.ordinal''', (name,)))
            if len(expected) != len(actual):
                raise ValueError(f'{name}: profile count differs')
            for row, stored in zip(expected, actual):
                payload = unpack(stored[-1], codec)
                projected = (*stored[:7], json.loads(stored[7]), json.loads(stored[8]))
                if canonical(projected) != canonical(row[:-1]):
                    raise ValueError(f'{name}: vector or index projection differs')
                if canonical(payload) != canonical(row[-1]):
                    raise ValueError(f'{name}: profile payload differs')
                _, _, values = get_slot(restored, stored[1])
                values.append(payload)
                counts[stored[3]] += 1
            if canonical(source) != canonical(restored):
                raise ValueError(f'{name}: reconstructed document differs')
            source_hashes[name] = digest(restored)
        keys = list(db.execute('SELECT DISTINCT kind, id FROM profiles ORDER BY kind, id'))
        if not keys:
            raise ValueError('No profile keys found')
        return {'profiles': sum(counts.values()), 'by_kind': dict(counts),
                'unique_keys': len(keys), 'documents_sha256': digest(source_hashes),
                'sample_keys': [keys[i * len(keys) // min(12, len(keys))]
                                for i in range(min(12, len(keys)))]}


def peak_rss_bytes():
    try:
        import resource
    except ImportError:
        return None  # Windows: timings and size still work.
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return value if sys.platform == 'darwin' else value * 1024


def worker(data_dir, mode, database, keys):
    # Each invocation is an independent process. The OS page cache is not
    # cleared; these are not physical cold-disk measurements.
    baseline_peak = peak_rss_bytes()
    start = time.perf_counter_ns()
    if mode == 'json':
        by_key = defaultdict(list)
        vectors = []
        for name in sorted(SOURCES):
            # Standard decoder, without compiler-only duplicate-key validation.
            with (data_dir / name).open(encoding='utf-8') as stream:
                document = json.load(stream)
            for row in profile_rows(name, document):
                vectors.append(row[:-1])
                by_key[(row[3], row[4])].append((*row[:3], row[-1]))
        scan_ms = (time.perf_counter_ns() - start) / 1e6
        scan_peak = peak_rss_bytes()
        start = time.perf_counter_ns()
        details = [by_key[tuple(key)] for key in keys]
        lookup_ms = (time.perf_counter_ns() - start) / 1e6
    else:
        with closing(read_only(database)) as db:
            codec = db.execute("SELECT value FROM metadata WHERE key='codec'").fetchone()[0]
            vectors = [(*r[:7], json.loads(r[7]), json.loads(r[8]))
                       for r in db.execute(SELECT_VECTORS)]
            scan_ms = (time.perf_counter_ns() - start) / 1e6
            scan_peak = peak_rss_bytes()
            start = time.perf_counter_ns()
            details = [[(*r[:3], unpack(r[3], codec))
                        for r in db.execute(SELECT_DETAILS, key)] for key in keys]
            lookup_ms = (time.perf_counter_ns() - start) / 1e6
    return {'mode': mode, 'rows': len(vectors), 'lookups': len(keys),
            'scan_ms': scan_ms, 'lookup_ms': lookup_ms,
            'baseline_peak_rss_bytes': baseline_peak, 'scan_peak_rss_bytes': scan_peak,
            'lookup_peak_rss_bytes': peak_rss_bytes(),
            'vectors_sha256': digest(vectors), 'details_sha256': digest(details)}


def probe(data_dir, output, runs):
    databases = {codec: output / f'catalog_{codec}.sqlite' for codec in ('plain', 'zlib')}
    verified = {codec: build(data_dir, path, codec) for codec, path in databases.items()}
    if verified['plain'] != verified['zlib']:
        raise ValueError('Database variants differ')
    info = verified['plain']
    keys = info['sample_keys']
    sizes = {'json_bytes': 0, 'gzip_json_bytes': 0}
    for name in SOURCES:
        raw = (data_dir / name).read_bytes()
        sizes['json_bytes'] += len(raw)
        sizes['gzip_json_bytes'] += len(gzip.compress(raw, compresslevel=6, mtime=0))
    for codec, path in databases.items():
        raw = path.read_bytes()
        sizes[f'{codec}_sqlite_bytes'] = len(raw)
        sizes[f'gzip_{codec}_sqlite_bytes'] = len(
            gzip.compress(raw, compresslevel=6, mtime=0))
    environment = {'python': sys.version.split()[0], 'sqlite': sqlite3.sqlite_version,
                   'platform': sys.platform, 'runs': runs}
    print('EP5 ENV ' + json.dumps(environment, sort_keys=True), flush=True)
    print('EP5 VERIFIED ' + json.dumps({k: v for k, v in info.items() if k != 'sample_keys'},
                                       sort_keys=True), flush=True)
    print('EP5 SIZE ' + json.dumps(sizes, sort_keys=True), flush=True)
    with closing(read_only(databases['plain'])) as db:
        plan = list(db.execute('EXPLAIN QUERY PLAN ' + SELECT_DETAILS, keys[0]))
    print('EP5 QUERY_PLAN ' + json.dumps(plan), flush=True)
    samples = defaultdict(list)
    expected = None
    modes = ('json', 'plain', 'zlib')
    for run in range(runs):
        # Rotate the order to reduce systematic warm-cache/order bias.
        for mode in modes[run % len(modes):] + modes[:run % len(modes)]:
            command = [sys.executable, str(Path(__file__).resolve()), '--data', str(data_dir),
                       '--worker', mode, '--keys', json.dumps(keys)]
            if mode != 'json':
                command += ['--database', str(databases[mode])]
            result = json.loads(subprocess.check_output(command, text=True))
            identity = (result['rows'], result['vectors_sha256'], result['details_sha256'])
            if expected is None:
                expected = identity
            if identity != expected or result['rows'] != info['profiles']:
                raise ValueError(f'Benchmark output differs: {mode} run {run + 1}')
            samples[mode].append(result)
            print('EP5 RUN ' + json.dumps({'run': run + 1, **result}, sort_keys=True), flush=True)
    summary = {}
    for mode in modes:
        summary[mode] = {key: (statistics.median([r[key] for r in samples[mode]])
                               if samples[mode][0][key] is not None else None)
                         for key in ('scan_ms', 'lookup_ms', 'baseline_peak_rss_bytes',
                                     'scan_peak_rss_bytes', 'lookup_peak_rss_bytes')}
    print('EP5 MEDIANS ' + json.dumps(summary, sort_keys=True), flush=True)
    print('EP5 MATCH ' + json.dumps({'rows': expected[0], 'vectors_sha256': expected[1],
                                    'details_sha256': expected[2]}), flush=True)
    report = {'environment': environment, 'verified': info, 'sizes': sizes, 'query_plan': plan,
              'samples': dict(samples), 'medians': summary}
    (output / 'report.json').write_bytes(canonical(report) + b'\n')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=Path('assets/data'))
    parser.add_argument('--out', type=Path, default=Path('build/espectro_perf/ep5'))
    parser.add_argument('--runs', type=int, default=5)
    parser.add_argument('--worker', choices=('json', 'plain', 'zlib'), help=argparse.SUPPRESS)
    parser.add_argument('--database', type=Path, help=argparse.SUPPRESS)
    parser.add_argument('--keys', default='[]', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        print(json.dumps(worker(args.data, args.worker, args.database, json.loads(args.keys))))
    else:
        if args.runs < 1:
            parser.error('--runs must be positive')
        probe(args.data, args.out, args.runs)


if __name__ == '__main__':
    main()
