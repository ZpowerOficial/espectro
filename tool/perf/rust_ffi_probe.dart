import 'dart:convert';
import 'dart:ffi' as ffi;
import 'dart:io';

typedef _MallocNative = ffi.Pointer<ffi.Void> Function(ffi.IntPtr);
typedef _MallocDart = ffi.Pointer<ffi.Void> Function(int);
typedef _FreeNative = ffi.Void Function(ffi.Pointer<ffi.Void>);
typedef _FreeDart = void Function(ffi.Pointer<ffi.Void>);
typedef _OpenNative = ffi.Pointer<ffi.Void> Function(
  ffi.Pointer<ffi.Int8>,
  ffi.Pointer<ffi.Int8>,
);
typedef _OpenDart = ffi.Pointer<ffi.Void> Function(
  ffi.Pointer<ffi.Int8>,
  ffi.Pointer<ffi.Int8>,
);
typedef _LastErrorNative = ffi.Pointer<ffi.Int8> Function();
typedef _LastErrorDart = ffi.Pointer<ffi.Int8> Function();
typedef _AbiVersionNative = ffi.Uint32 Function();
typedef _AbiVersionDart = int Function();
typedef _SubjectCountNative = ffi.UintPtr Function(ffi.Pointer<ffi.Void>);
typedef _SubjectCountDart = int Function(ffi.Pointer<ffi.Void>);
typedef _SubjectKeyAtNative = ffi.Pointer<ffi.Int8> Function(
  ffi.Pointer<ffi.Void>,
  ffi.UintPtr,
);
typedef _SubjectKeyAtDart = ffi.Pointer<ffi.Int8> Function(
  ffi.Pointer<ffi.Void>,
  int,
);
typedef _RankF64Native = ffi.IntPtr Function(
  ffi.Pointer<ffi.Void>,
  ffi.Pointer<ffi.Int8>,
  ffi.UintPtr,
  ffi.Pointer<ffi.Double>,
  ffi.UintPtr,
);
typedef _RankF64Dart = int Function(
  ffi.Pointer<ffi.Void>,
  ffi.Pointer<ffi.Int8>,
  int,
  ffi.Pointer<ffi.Double>,
  int,
);
typedef _RankNative = ffi.Pointer<ffi.Int8> Function(
  ffi.Pointer<ffi.Void>,
  ffi.Pointer<ffi.Int8>,
  ffi.UintPtr,
);
typedef _RankDart = ffi.Pointer<ffi.Int8> Function(
  ffi.Pointer<ffi.Void>,
  ffi.Pointer<ffi.Int8>,
  int,
);
typedef _StringFreeNative = ffi.Void Function(ffi.Pointer<ffi.Int8>);
typedef _StringFreeDart = void Function(ffi.Pointer<ffi.Int8>);
typedef _EngineFreeNative = ffi.Void Function(ffi.Pointer<ffi.Void>);
typedef _EngineFreeDart = void Function(ffi.Pointer<ffi.Void>);

class _NativeApi {
  _NativeApi(String libraryPath)
    : library = ffi.DynamicLibrary.open(libraryPath),
      libc = ffi.DynamicLibrary.open('libc.so.6') {
    malloc = libc.lookupFunction<_MallocNative, _MallocDart>('malloc');
    free = libc.lookupFunction<_FreeNative, _FreeDart>('free');
    abiVersion = library.lookupFunction<_AbiVersionNative, _AbiVersionDart>(
      'espectro_engine_abi_version',
    );
    lastError = library.lookupFunction<_LastErrorNative, _LastErrorDart>(
      'espectro_engine_last_error',
    );
    open = library.lookupFunction<_OpenNative, _OpenDart>(
      'espectro_engine_open',
    );
    subjectCount = library
        .lookupFunction<_SubjectCountNative, _SubjectCountDart>(
          'espectro_engine_subject_count',
        );
    subjectKeyAt = library
        .lookupFunction<_SubjectKeyAtNative, _SubjectKeyAtDart>(
          'espectro_engine_subject_key_at',
        );
    rank = library.lookupFunction<_RankNative, _RankDart>(
      'espectro_engine_rank_json',
    );
    rankF64 = library.lookupFunction<_RankF64Native, _RankF64Dart>(
      'espectro_engine_rank_f64',
    );
    stringFree = library.lookupFunction<_StringFreeNative, _StringFreeDart>(
      'espectro_string_free',
    );
    engineFree = library.lookupFunction<_EngineFreeNative, _EngineFreeDart>(
      'espectro_engine_free',
    );
  }

  final ffi.DynamicLibrary library;
  final ffi.DynamicLibrary libc;
  late final _MallocDart malloc;
  late final _FreeDart free;
  late final _AbiVersionDart abiVersion;
  late final _LastErrorDart lastError;
  late final _OpenDart open;
  late final _SubjectCountDart subjectCount;
  late final _SubjectKeyAtDart subjectKeyAt;
  late final _RankDart rank;
  late final _RankF64Dart rankF64;
  late final _StringFreeDart stringFree;
  late final _EngineFreeDart engineFree;

  ffi.Pointer<ffi.Int8> cString(String value) {
    final bytes = utf8.encode(value);
    final pointer = malloc(bytes.length + 1).cast<ffi.Int8>();
    if (pointer.address == 0) throw StateError('malloc failed');
    final view = pointer.cast<ffi.Uint8>().asTypedList(bytes.length + 1);
    view.setRange(0, bytes.length, bytes);
    view[bytes.length] = 0;
    return pointer;
  }

  String readCString(ffi.Pointer<ffi.Int8> pointer) {
    if (pointer.address == 0) return '';
    final bytes = pointer.cast<ffi.Uint8>();
    var length = 0;
    while ((bytes + length).value != 0) {
      length++;
    }
    return utf8.decode(bytes.asTypedList(length));
  }

  String takeError() => readCString(lastError());
}

int? _currentRssBytes() {
  try {
    for (final line in File('/proc/self/status').readAsLinesSync()) {
      if (!line.startsWith('VmRSS:')) continue;
      final value = line
          .substring('VmRSS:'.length)
          .trim()
          .split(RegExp(r'\s+'))
          .first;
      return int.parse(value) * 1024;
    }
  } on Object {
    return null;
  }
  return null;
}

Never _fail(String message) => throw StateError(message);

void main(List<String> args) {
  if (args.length != 5) {
    _fail(
      'usage: rust_ffi_probe <library.so> <catalog.epack> <assets/data> <dart-rankings.jsonl> <json|binary>',
    );
  }
  final libraryPath = args[0];
  final packPath = args[1];
  final dataDir = args[2];
  final expectedPath = args[3];
  final mode = args[4];
  if (mode != 'json' && mode != 'binary') _fail('mode must be json or binary');
  final expectedByQuery = <String, List<List<Object?>>>{};
  for (final line in File(expectedPath).readAsLinesSync()) {
    if (line.trim().isEmpty) continue;
    final row = (jsonDecode(line) as List).cast<Object?>();
    final query = row[0] as String;
    expectedByQuery.putIfAbsent(query, () => <List<Object?>>[]).add(row);
  }
  if (expectedByQuery.length != 12) {
    _fail('expected 12 reference queries, received ${expectedByQuery.length}');
  }
  final rssBefore = _currentRssBytes();

  final libraryWatch = Stopwatch()..start();
  final api = _NativeApi(libraryPath);
  libraryWatch.stop();
  if (api.abiVersion() != 2) _fail('unsupported Rust FFI ABI version');

  ffi.Pointer<ffi.Void> openEngine() {
    final packCString = api.cString(packPath);
    ffi.Pointer<ffi.Int8> dataCString = ffi.nullptr;
    try {
      dataCString = api.cString(dataDir);
      return api.open(packCString, dataCString);
    } finally {
      api.free(packCString.cast<ffi.Void>());
      if (dataCString.address != 0) {
        api.free(dataCString.cast<ffi.Void>());
      }
    }
  }

  final openWatch = Stopwatch()..start();
  final handle = openEngine();
  openWatch.stop();
  if (handle.address == 0) _fail('Rust engine open failed: ${api.takeError()}');

  var subjects = 0;
  var rankingLines = 0;
  var maximumError = 0.0;
  var keyTableMs = 0.0;
  var rankingMs = 0.0;
  int? rssAfterOpen;
  int? rssAfterKeys;
  int? rssAfterRanking;
  int? rssAfterHandleFree;
  var lifecycleCycles = 0;
  double lifecycleMs = 0;
  int? rssAfterLifecycle;
  final lifecycleRssBytes = <int>[];
  try {
    subjects = api.subjectCount(handle);
    if (subjects != 2906) _fail('expected 2906 subjects, received $subjects');
    rssAfterOpen = _currentRssBytes();

    final subjectKeys = <String>[];
    if (mode == 'binary') {
      final keyWatch = Stopwatch()..start();
      for (var index = 0; index < subjects; index++) {
        final pointer = api.subjectKeyAt(handle, index);
        if (pointer.address == 0) {
          _fail('subject key lookup failed at $index: ${api.takeError()}');
        }
        subjectKeys.add(api.readCString(pointer));
      }
      keyWatch.stop();
      keyTableMs = keyWatch.elapsedMicroseconds / 1000;
      if (subjectKeys.toSet().length != subjects) {
        _fail('Rust subject key table contains duplicates');
      }
      rssAfterKeys = _currentRssBytes();
    }

    final rankingWatch = Stopwatch()..start();
    if (mode == 'json') {
      for (final entry in expectedByQuery.entries) {
        final queryCString = api.cString(entry.key);
        ffi.Pointer<ffi.Int8> output = ffi.nullptr;
        try {
          output = api.rank(handle, queryCString, 0);
          if (output.address == 0) {
            _fail('Rust ranking failed for ${entry.key}: ${api.takeError()}');
          }
          final actual = (jsonDecode(api.readCString(output)) as List)
              .map((row) => (row as List).cast<Object?>())
              .toList(growable: false);
          final expected = entry.value;
          if (actual.length != expected.length) {
            _fail(
              '${entry.key}: expected ${expected.length} matches, got ${actual.length}',
            );
          }
          for (var index = 0; index < expected.length; index++) {
            final left = expected[index];
            final right = actual[index];
            if (right.length != 6 ||
                left[1] != right[0] ||
                left[2] != right[1]) {
              _fail('${entry.key}: ranking order mismatch at $index');
            }
            for (final pair in <(int, int)>[(3, 2), (6, 5)]) {
              final delta =
                  ((left[pair.$1] as num).toDouble() -
                          (right[pair.$2] as num).toDouble())
                      .abs();
              if (delta > 1e-12)
                _fail('${entry.key}: numeric mismatch at $index: $delta');
              if (delta > maximumError) maximumError = delta;
            }
            if (left[4] != right[3] || left[5] != right[4]) {
              _fail('${entry.key}: overlap mismatch at $index');
            }
          }
          rankingLines += actual.length;
        } finally {
          if (output.address != 0) api.stringFree(output);
          api.free(queryCString.cast<ffi.Void>());
        }
      }
    } else {
      const fieldsPerRow = 5;
      final capacity = subjects - 1;
      final outputBytes = capacity * fieldsPerRow * ffi.sizeOf<ffi.Double>();
      final output = api.malloc(outputBytes).cast<ffi.Double>();
      if (output.address == 0) _fail('malloc failed for binary ranking buffer');
      try {
        final values = output.asTypedList(capacity * fieldsPerRow);
        for (final entry in expectedByQuery.entries) {
          final queryCString = api.cString(entry.key);
          try {
            final count = api.rankF64(
              handle,
              queryCString,
              0,
              output,
              capacity,
            );
            if (count < 0) {
              _fail(
                'Rust binary ranking failed for ${entry.key}: ${api.takeError()}',
              );
            }
            if (count > capacity)
              _fail('Rust returned more rows than output capacity');
            final expected = entry.value;
            if (count != expected.length) {
              _fail(
                '${entry.key}: expected ${expected.length} matches, got $count',
              );
            }
            for (var index = 0; index < count; index++) {
              final base = index * fieldsPerRow;
              final candidateIndexValue = values[base];
              if (!candidateIndexValue.isFinite) {
                _fail('${entry.key}: non-finite candidate index at $index');
              }
              final candidateIndex = candidateIndexValue.toInt();
              if (candidateIndexValue != candidateIndex ||
                  candidateIndex < 0 ||
                  candidateIndex >= subjectKeys.length) {
                _fail('${entry.key}: invalid candidate index at $index');
              }
              final left = expected[index];
              final candidateKey = subjectKeys[candidateIndex];
              final similarity = values[base + 1];
              final sharedAxes = values[base + 2];
              final sharedTriads = values[base + 3];
              final coverage = values[base + 4];
              if (!similarity.isFinite || !coverage.isFinite) {
                _fail('${entry.key}: non-finite score at $index');
              }
              if (left[1] != index || left[2] != candidateKey) {
                _fail('${entry.key}: binary ranking order mismatch at $index');
              }
              for (final pair in <(int, double)>[
                (3, similarity),
                (6, coverage),
              ]) {
                final delta = ((left[pair.$1] as num).toDouble() - pair.$2)
                    .abs();
                if (delta > 1e-12)
                  _fail(
                    '${entry.key}: binary numeric mismatch at $index: $delta',
                  );
                if (delta > maximumError) maximumError = delta;
              }
              if (!sharedAxes.isFinite ||
                  !sharedTriads.isFinite ||
                  sharedAxes != sharedAxes.toInt() ||
                  sharedTriads != sharedTriads.toInt() ||
                  left[4] != sharedAxes.toInt() ||
                  left[5] != sharedTriads.toInt()) {
                _fail('${entry.key}: binary overlap mismatch at $index');
              }
            }
            rankingLines += count;
          } finally {
            api.free(queryCString.cast<ffi.Void>());
          }
        }
      } finally {
        api.free(output.cast<ffi.Void>());
      }
    }
    rankingWatch.stop();
    rankingMs = rankingWatch.elapsedMicroseconds / 1000;
    rssAfterRanking = _currentRssBytes();
    if (rankingLines != 19350) {
      _fail('expected 19350 ranking rows, got $rankingLines');
    }
  } finally {
    api.engineFree(handle);
    rssAfterHandleFree = _currentRssBytes();
  }

  // Exercise repeated native allocation/free cycles after the timed section.
  final lifecycleWatch = Stopwatch()..start();
  for (var cycle = 0; cycle < 3; cycle++) {
    final temporary = openEngine();
    if (temporary.address == 0) {
      _fail('lifecycle open failed on cycle $cycle: ${api.takeError()}');
    }
    try {
      if (api.subjectCount(temporary) != 2906) {
        _fail('lifecycle subject count mismatch on cycle $cycle');
      }
      final firstKey = api.subjectKeyAt(temporary, 0);
      if (firstKey.address == 0 || api.readCString(firstKey).isEmpty) {
        _fail('lifecycle key lookup failed on cycle $cycle');
      }
      lifecycleCycles++;
    } finally {
      api.engineFree(temporary);
      final rss = _currentRssBytes();
      if (rss != null) lifecycleRssBytes.add(rss);
    }
  }
  lifecycleWatch.stop();
  lifecycleMs = lifecycleWatch.elapsedMicroseconds / 1000;
  rssAfterLifecycle = _currentRssBytes();

  print(
    'EP6B2 RESULT ${jsonEncode({'abi_version': api.abiVersion(), 'mode': mode, 'subjects': subjects, 'queries': expectedByQuery.length, 'ranking_lines': rankingLines, 'ranking_order_exact': true, 'ranking_max_abs_error': maximumError, 'library_load_ms': libraryWatch.elapsedMicroseconds / 1000, 'engine_open_ms': openWatch.elapsedMicroseconds / 1000, 'key_table_ms': keyTableMs, 'ranking_ms': rankingMs, 'rss_before_bytes': rssBefore, 'rss_after_open_bytes': rssAfterOpen, 'rss_after_keys_bytes': rssAfterKeys, 'rss_after_ranking_bytes': rssAfterRanking, 'rss_after_handle_free_bytes': rssAfterHandleFree, 'lifecycle_cycles': lifecycleCycles, 'lifecycle_ms': lifecycleMs, 'lifecycle_rss_bytes': lifecycleRssBytes, 'rss_after_lifecycle_bytes': rssAfterLifecycle})}',
  );
}
