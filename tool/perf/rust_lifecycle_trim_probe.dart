// EP6c1 allocator-trim diagnostic probe.
// Linux-only. Uses the existing ABI v2 without changing the Rust library.
import 'dart:convert';
import 'dart:ffi' as ffi;
import 'dart:io';

typedef _MallocNative = ffi.Pointer<ffi.Void> Function(ffi.IntPtr);
typedef _MallocDart = ffi.Pointer<ffi.Void> Function(int);
typedef _FreeNative = ffi.Void Function(ffi.Pointer<ffi.Void>);
typedef _FreeDart = void Function(ffi.Pointer<ffi.Void>);
typedef _MallocTrimNative = ffi.Int32 Function(ffi.UintPtr);
typedef _MallocTrimDart = int Function(int);
typedef _OpenNative = ffi.Pointer<ffi.Void> Function(
  ffi.Pointer<ffi.Int8>,
  ffi.Pointer<ffi.Int8>,
);
typedef _OpenDart = ffi.Pointer<ffi.Void> Function(
  ffi.Pointer<ffi.Int8>,
  ffi.Pointer<ffi.Int8>,
);
typedef _CounterNative = ffi.Uint64 Function();
typedef _CounterDart = int Function();
typedef _AbiNative = ffi.Uint32 Function();
typedef _AbiDart = int Function();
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
typedef _RankNative = ffi.IntPtr Function(
  ffi.Pointer<ffi.Void>,
  ffi.Pointer<ffi.Int8>,
  ffi.UintPtr,
  ffi.Pointer<ffi.Double>,
  ffi.UintPtr,
);
typedef _RankDart = int Function(
  ffi.Pointer<ffi.Void>,
  ffi.Pointer<ffi.Int8>,
  int,
  ffi.Pointer<ffi.Double>,
  int,
);
typedef _EngineFreeNative = ffi.Void Function(ffi.Pointer<ffi.Void>);
typedef _EngineFreeDart = void Function(ffi.Pointer<ffi.Void>);
typedef _LastErrorNative = ffi.Pointer<ffi.Int8> Function();
typedef _LastErrorDart = ffi.Pointer<ffi.Int8> Function();

class _NativeApi {
  _NativeApi(String libraryPath)
    : library = ffi.DynamicLibrary.open(libraryPath),
      libc = ffi.DynamicLibrary.open('libc.so.6') {
    malloc = libc.lookupFunction<_MallocNative, _MallocDart>('malloc');
    free = libc.lookupFunction<_FreeNative, _FreeDart>('free');
    mallocTrim = libc.lookupFunction<_MallocTrimNative, _MallocTrimDart>(
      'malloc_trim',
    );
    abiVersion = library.lookupFunction<_AbiNative, _AbiDart>(
      'espectro_engine_abi_version',
    );
    liveHandles = library.lookupFunction<_CounterNative, _CounterDart>(
      'espectro_engine_live_handles',
    );
    totalHandlesOpened = library.lookupFunction<_CounterNative, _CounterDart>(
      'espectro_engine_total_handles_opened',
    );
    totalHandlesFreed = library.lookupFunction<_CounterNative, _CounterDart>(
      'espectro_engine_total_handles_freed',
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
      'espectro_engine_rank_f64',
    );
    engineFree = library.lookupFunction<_EngineFreeNative, _EngineFreeDart>(
      'espectro_engine_free',
    );
  }

  final ffi.DynamicLibrary library;
  final ffi.DynamicLibrary libc;
  late final _MallocDart malloc;
  late final _FreeDart free;
  late final _MallocTrimDart mallocTrim;
  late final _AbiDart abiVersion;
  late final _CounterDart liveHandles;
  late final _CounterDart totalHandlesOpened;
  late final _CounterDart totalHandlesFreed;
  late final _LastErrorDart lastError;
  late final _OpenDart open;
  late final _SubjectCountDart subjectCount;
  late final _SubjectKeyAtDart subjectKeyAt;
  late final _RankDart rank;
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

Never _fail(String message) => throw StateError(message);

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

ffi.Pointer<ffi.Void> _openEngine(
  _NativeApi api,
  String packPath,
  String dataDir,
) {
  final packCString = api.cString(packPath);
  ffi.Pointer<ffi.Int8> dataCString = ffi.nullptr;
  try {
    dataCString = api.cString(dataDir);
    final handle = api.open(packCString, dataCString);
    if (handle.address == 0) {
      _fail('open failed: ${api.takeError()}');
    }
    return handle;
  } finally {
    api.free(packCString.cast<ffi.Void>());
    if (dataCString.address != 0) {
      api.free(dataCString.cast<ffi.Void>());
    }
  }
}

void _checkSubjects(_NativeApi api, ffi.Pointer<ffi.Void> handle) {
  final subjects = api.subjectCount(handle);
  if (subjects != 2906) {
    _fail('expected 2906 subjects, got $subjects');
  }
}

void _checkRanking(ffi.Pointer<ffi.Double> output, int count, int subjects) {
  if (count != 10) {
    _fail('expected 10 ranking rows, got $count');
  }
  for (var row = 0; row < count; row++) {
    final base = row * 5;
    final candidateIndex = output[base];
    final similarity = output[base + 1];
    final sharedAxes = output[base + 2];
    final sharedTriads = output[base + 3];
    final coverage = output[base + 4];
    if (!candidateIndex.isFinite ||
        candidateIndex != candidateIndex.roundToDouble() ||
        candidateIndex < 0 ||
        candidateIndex >= subjects ||
        !similarity.isFinite ||
        similarity < 0 ||
        similarity > 100 ||
        !sharedAxes.isFinite ||
        sharedAxes != sharedAxes.roundToDouble() ||
        sharedAxes < 0 ||
        sharedAxes > 12 ||
        !sharedTriads.isFinite ||
        sharedTriads != sharedTriads.roundToDouble() ||
        sharedTriads < 0 ||
        sharedTriads > 6 ||
        !coverage.isFinite ||
        coverage < 0 ||
        coverage > 1) {
      _fail('invalid binary ranking row $row');
    }
  }
}

void _sampleRss(List<int> samples, int cycle, int cycles) {
  if ((cycle + 1) % 10 == 0 || cycle + 1 == cycles) {
    final rss = _currentRssBytes();
    if (rss != null) samples.add(rss);
  }
}

void main(List<String> args) {
  if (args.length != 4 && args.length != 5) {
    _fail(
      'usage: rust_lifecycle_trim_probe <library.so> <catalog.epack> <assets/data> <open-free|open-free-trim|rank-only|full> [cycles]',
    );
  }
  if (!Platform.isLinux) _fail('probe currently targets Linux only');

  final libraryPath = args[0];
  final packPath = args[1];
  final dataDir = args[2];
  final mode = args[3];
  final cycles = args.length == 5 ? int.tryParse(args[4]) : 100;
  if (!{'open-free', 'open-free-trim', 'rank-only', 'full'}.contains(mode)) {
    _fail('mode must be open-free, open-free-trim, rank-only, or full');
  }
  if (cycles == null || cycles < 1 || cycles > 10000) {
    _fail('cycles must be between 1 and 10000');
  }

  final api = _NativeApi(libraryPath);
  if (api.abiVersion() != 2) _fail('unsupported Rust FFI ABI version');
  final liveBefore = api.liveHandles();
  final openedBefore = api.totalHandlesOpened();
  final freedBefore = api.totalHandlesFreed();
  if (liveBefore != 0) _fail('expected a fresh process with zero live handles');

  final rssSamples = <int>[];
  var successfulRankCalls = 0;
  var mallocTrimNonzeroReturns = 0;
  final watch = Stopwatch();
  int? rssBefore;
  int? rssAfter;

  if (mode == 'open-free' || mode == 'open-free-trim') {
    rssBefore = _currentRssBytes();
    watch.start();
    for (var cycle = 0; cycle < cycles; cycle++) {
      final handle = _openEngine(api, packPath, dataDir);
      try {
        _checkSubjects(api, handle);
      } finally {
        api.engineFree(handle);
        if (mode == 'open-free-trim' && api.mallocTrim(0) != 0) {
          mallocTrimNonzeroReturns++;
        }
      }
      final live = api.liveHandles();
      if (live != liveBefore) {
        _fail('handle leak after open-free cycle $cycle: $live live handles');
      }
      _sampleRss(rssSamples, cycle, cycles);
    }
    watch.stop();
    rssAfter = _currentRssBytes();
  } else if (mode == 'rank-only') {
    final handle = _openEngine(api, packPath, dataDir);
    ffi.Pointer<ffi.Double> output = ffi.nullptr;
    try {
      _checkSubjects(api, handle);
      final queryKey = api.subjectKeyAt(handle, 0);
      if (queryKey.address == 0 || api.readCString(queryKey).isEmpty) {
        _fail('borrowed query key invalid');
      }
      output = api.malloc(10 * 5 * ffi.sizeOf<ffi.Double>()).cast<ffi.Double>();
      if (output.address == 0) _fail('ranking buffer allocation failed');

      // Baseline includes one fully initialized engine and one reusable output buffer.
      rssBefore = _currentRssBytes();
      watch.start();
      for (var cycle = 0; cycle < cycles; cycle++) {
        final count = api.rank(handle, queryKey, 10, output, 10);
        _checkRanking(output, count, 2906);
        successfulRankCalls++;
        _sampleRss(rssSamples, cycle, cycles);
      }
      watch.stop();
      // Capture RSS before freeing the single engine and reusable output buffer.
      rssAfter = _currentRssBytes();
    } finally {
      if (output.address != 0) api.free(output.cast<ffi.Void>());
      api.engineFree(handle);
    }
  } else {
    rssBefore = _currentRssBytes();
    watch.start();
    for (var cycle = 0; cycle < cycles; cycle++) {
      final handle = _openEngine(api, packPath, dataDir);
      try {
        _checkSubjects(api, handle);
        final queryKey = api.subjectKeyAt(handle, 0);
        if (queryKey.address == 0 || api.readCString(queryKey).isEmpty) {
          _fail('borrowed query key invalid on cycle $cycle');
        }
        final output = api
            .malloc(10 * 5 * ffi.sizeOf<ffi.Double>())
            .cast<ffi.Double>();
        if (output.address == 0) {
          _fail('ranking buffer allocation failed on cycle $cycle');
        }
        try {
          final count = api.rank(handle, queryKey, 10, output, 10);
          _checkRanking(output, count, 2906);
          successfulRankCalls++;
        } finally {
          api.free(output.cast<ffi.Void>());
        }
      } finally {
        api.engineFree(handle);
      }
      final live = api.liveHandles();
      if (live != liveBefore) {
        _fail('handle leak after full cycle $cycle: $live live handles');
      }
      _sampleRss(rssSamples, cycle, cycles);
    }
    watch.stop();
    rssAfter = _currentRssBytes();
  }

  final openedDelta = api.totalHandlesOpened() - openedBefore;
  final freedDelta = api.totalHandlesFreed() - freedBefore;
  final liveAfter = api.liveHandles();
  final expectedHandles = mode == 'rank-only' ? 1 : cycles;
  final expectedRankCalls = mode.startsWith('open-free') ? 0 : cycles;
  if (openedDelta != expectedHandles ||
      freedDelta != expectedHandles ||
      liveAfter != liveBefore) {
    _fail(
      'handle counters mismatch: opened=$openedDelta freed=$freedDelta live=$liveAfter expected=$expectedHandles/$expectedHandles/$liveBefore',
    );
  }
  if (successfulRankCalls != expectedRankCalls) {
    _fail(
      'expected $expectedRankCalls ranking calls, got $successfulRankCalls',
    );
  }

  print(
    'EP6C1 MODES RESULT ${jsonEncode({'mode': mode, 'abi_version': api.abiVersion(), 'cycles': cycles, 'subjects': 2906, 'rank_calls': successfulRankCalls, 'malloc_trim_nonzero_returns': mallocTrimNonzeroReturns, 'live_handles_before': liveBefore, 'live_handles_after': liveAfter, 'handles_opened_delta': openedDelta, 'handles_freed_delta': freedDelta, 'rss_before_bytes': rssBefore, 'rss_after_cycles_bytes': rssAfter, 'rss_samples_bytes': rssSamples, 'elapsed_ms': watch.elapsedMicroseconds / 1000})}',
  );
}
