// EP6c1 Linux-only FFI lifecycle stress probe.
import 'dart:ffi' as ffi;
import 'dart:io';
import 'dart:convert';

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
  if (args.length != 3 && args.length != 4) {
    _fail(
      'usage: rust_lifecycle_probe <library.so> <catalog.epack> <assets/data> [cycles]',
    );
  }
  if (!Platform.isLinux) _fail('EP6c1 currently targets Linux only');
  final libraryPath = args[0];
  final packPath = args[1];
  final dataDir = args[2];
  final cycles = args.length == 4 ? int.tryParse(args[3]) : 100;
  if (cycles == null || cycles < 1 || cycles > 10000) {
    _fail('cycles must be between 1 and 10000');
  }

  final api = _NativeApi(libraryPath);
  if (api.abiVersion() != 2) _fail('unsupported Rust FFI ABI version');
  final liveBefore = api.liveHandles();
  final openedBefore = api.totalHandlesOpened();
  final freedBefore = api.totalHandlesFreed();
  if (liveBefore != 0) _fail('expected a fresh process with zero live handles');

  // Exercise the null-handle error path before allocating anything.
  final nullResult = api.rank(ffi.nullptr, ffi.nullptr, 0, ffi.nullptr, 0);
  if (nullResult != -1 || !api.takeError().contains('engine handle is null')) {
    _fail('null-handle error contract failed');
  }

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

  final rssBefore = _currentRssBytes();
  final rssSamples = <int>[];
  var successfulRankCalls = 0;
  final watch = Stopwatch()..start();

  for (var cycle = 0; cycle < cycles; cycle++) {
    final handle = openEngine();
    if (handle.address == 0) {
      _fail('open failed on cycle $cycle: ${api.takeError()}');
    }
    try {
      if (api.liveHandles() != liveBefore + 1) {
        _fail('live handle count did not increment on cycle $cycle');
      }
      final subjects = api.subjectCount(handle);
      if (subjects != 2906) {
        _fail('expected 2906 subjects on cycle $cycle, got $subjects');
      }
      final queryKey = api.subjectKeyAt(handle, 0);
      if (queryKey.address == 0 || api.readCString(queryKey).isEmpty) {
        _fail('borrowed query key invalid on cycle $cycle');
      }
      final output = api
          .malloc((10 * 5 * ffi.sizeOf<ffi.Double>()).toInt())
          .cast<ffi.Double>();
      if (output.address == 0) {
        _fail('ranking buffer allocation failed on cycle $cycle');
      }
      try {
        final count = api.rank(handle, queryKey, 10, output, 10);
        if (count != 10) {
          _fail(
            'expected 10 ranking rows on cycle $cycle, got $count: ${api.takeError()}',
          );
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
            _fail('invalid binary ranking row $row on cycle $cycle');
          }
        }
        successfulRankCalls++;
      } finally {
        api.free(output.cast<ffi.Void>());
      }
    } finally {
      api.engineFree(handle);
    }

    final liveAfterFree = api.liveHandles();
    if (liveAfterFree != liveBefore) {
      _fail('handle leak after cycle $cycle: $liveAfterFree live handles');
    }
    if ((cycle + 1) % 10 == 0 || cycle + 1 == cycles) {
      final rss = _currentRssBytes();
      if (rss != null) rssSamples.add(rss);
    }
  }

  watch.stop();
  final rssAfter = _currentRssBytes();
  final openedDelta = api.totalHandlesOpened() - openedBefore;
  final freedDelta = api.totalHandlesFreed() - freedBefore;
  final liveAfter = api.liveHandles();
  if (openedDelta != cycles ||
      freedDelta != cycles ||
      liveAfter != liveBefore) {
    _fail(
      'handle counters mismatch: opened=$openedDelta freed=$freedDelta live=$liveAfter expected=$cycles/$cycles/$liveBefore',
    );
  }
  if (successfulRankCalls != cycles) {
    _fail('expected $cycles ranking calls, got $successfulRankCalls');
  }

  print(
    'EP6C1 RESULT ${jsonEncode({'abi_version': api.abiVersion(), 'cycles': cycles, 'subjects': 2906, 'rank_calls': successfulRankCalls, 'live_handles_before': liveBefore, 'live_handles_after': liveAfter, 'handles_opened_delta': openedDelta, 'handles_freed_delta': freedDelta, 'rss_before_bytes': rssBefore, 'rss_after_cycles_bytes': rssAfter, 'rss_samples_bytes': rssSamples, 'elapsed_ms': watch.elapsedMicroseconds / 1000})}',
  );
}
