#!/usr/bin/env python3
"""EP5c: orchestrate fresh Dart AOT processes against the verified EP5b pack."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import statistics
import subprocess
import sys

MODES = ('json', 'file', 'bytes')
METRICS = ('scan_ms', 'warm_lookup_ms', 'cold_lookup_ms', 'rss_before_bytes',
           'rss_after_scan_bytes', 'rss_after_warm_bytes', 'rss_after_cold_bytes',
           'rss_scan_delta_bytes', 'rss_cold_delta_bytes')


def emit(label, value):
    print('EP5C ' + label + ' ' + json.dumps(value, sort_keys=True), flush=True)


def run(args):
    exe = str(args.exe.resolve())
    data = str(args.data.resolve())
    pack = str((args.out / 'catalog.epack').resolve())
    previous = json.loads((args.out / 'report_indexed.json').read_text(encoding='utf-8'))
    expected_rows = previous['verified']['profiles']
    keys = previous['verified']['sample_keys']

    def call(*command):
        return json.loads(subprocess.check_output([exe, *command], text=True))

    emit('SELF_TEST', call('self-test'))
    verified = call('verify', data, pack)
    if verified['rows'] != expected_rows:
        raise ValueError('Verified count differs from EP5b')
    emit('VERIFIED', verified)
    samples = defaultdict(list)
    expected_details = expected_vectors = None
    for i in range(args.runs):
        modes = MODES[i % len(MODES):] + MODES[:i % len(MODES)]
        for mode in modes:
            for workload in ('scan', 'cold') if i % 2 == 0 else ('cold', 'scan'):
                result = call('worker', mode, workload, data, pack, json.dumps(keys))
                if result['lookups'] != len(keys):
                    raise ValueError('Lookup count differs')
                if expected_details is None:
                    expected_details = result['details_signature']
                if result['details_signature'] != expected_details:
                    raise ValueError(f'{mode}: detail signature differs')
                if workload == 'scan':
                    if expected_vectors is None:
                        expected_vectors = result['vectors_signature']
                    if result['rows'] != expected_rows or result['vectors_signature'] != expected_vectors:
                        raise ValueError(f'{mode}: vector signature or count differs')
                samples[mode].append(result)
                emit('RUN', {'run': i + 1, **result})
    medians = {mode: {key: statistics.median(values) for key in METRICS
                      if (values := [s[key] for s in samples[mode] if key in s])}
               for mode in MODES}
    match = {'rows': expected_rows, 'vectors_signature': expected_vectors,
             'details_signature': expected_details}
    environment = {'platform': sys.platform, 'runs': args.runs,
                   'runtime': 'Dart AOT executable',
                   'cold_definition': 'fresh process, OS page cache not cleared',
                   'rss_source': 'ProcessInfo.currentRss',
                   'bytes_definition': 'whole file read into RAM; not actual browser'}
    emit('MEDIANS', medians)
    emit('MATCH', match)
    report = {'verified': verified, 'samples': dict(samples), 'medians': medians,
              'match': match, 'environment': environment}
    (args.out / 'report_dart.json').write_text(json.dumps(report, sort_keys=True) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, default=Path('build/espectro_perf/ep5/catalog_dart_probe'))
    parser.add_argument('--data', type=Path, default=Path('assets/data'))
    parser.add_argument('--out', type=Path, default=Path('build/espectro_perf/ep5'))
    parser.add_argument('--runs', type=int, default=5)
    args = parser.parse_args()
    if args.runs < 1:
        parser.error('--runs must be positive')
    run(args)
