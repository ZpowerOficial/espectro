// EP5c laboratory: compile with dart compile exe; never imported by the app.
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'epack_reader.dart';

const sources = <String, Map<String, String>>{
  'books_catalog.json': {'entries': 'book'},
  'countries.json': {'entries': 'country'},
  'external_catalog.json': {
    'currents': 'current',
    'entries.personalities': 'personality',
    'entries.parties': 'party',
    'entries.history': 'history',
    'entries.books': 'book',
    'entries.countries': 'country',
  },
  'historical_eras.json': {'entries': 'history'},
  'ideological_currents.json': {'currents': 'current'},
  'parties_movements.json': {'entries': 'party'},
  'personalities.json': {'entries': 'personality'},
  'personalities_extended.json': {'entries': 'personality'},
};

final class FilePackSource implements EpackSource {
  FilePackSource(String path) : file = File(path).openSync() {
    length = file.lengthSync();
  }
  final RandomAccessFile file;
  @override
  late final int length;
  @override
  Uint8List read(int offset, int count) {
    file.setPositionSync(offset);
    return file.readSync(count);
  }

  void close() => file.closeSync();
}

Map<String, Object?> loadDocument(String dir, String name) =>
    packObject(jsonDecode(File('$dir/$name').readAsStringSync()), name);

List<Object?> slotList(Map<String, Object?> document, String slot) {
  Object? cursor = document;
  for (final part in slot.split('.')) {
    cursor = packObject(cursor, slot)[part];
  }
  return packArray(cursor, slot);
}

List<Object?> project(
  String path,
  String slot,
  int ordinal,
  String kind,
  Map<String, Object?> item,
) => <Object?>[
  path,
  slot,
  ordinal,
  kind,
  item['id'],
  item['name'],
  item[kind == 'current' ? 'family' : 'category'],
  item['axes'],
  item['triangles'],
];

void require(bool condition, String message) {
  if (!condition) throw StateError(message);
}

int verifyReader(String dataDir, EpackReader reader) {
  require(reader.documents.length == sources.length, 'Document count differs');
  var cursor = 0;
  for (final source in sources.entries) {
    final doc = loadDocument(dataDir, source.key);
    for (final slot in source.value.entries) {
      final values = slotList(doc, slot.key);
      for (var i = 0; i < values.length; i++) {
        require(cursor < reader.rows.length, 'Missing pack row');
        final item = packObject(values[i], source.key);
        final row = reader.rows[cursor++];
        require(
          packEquals(
            row.fields,
            project(source.key, slot.key, i, slot.value, item),
          ),
          'Vector mismatch at ${row.key}',
        );
        require(
          packEquals(reader.payload(row), item),
          'Document mismatch at ${row.key}',
        );
      }
      values.clear();
    }
    require(
      packEquals(doc, reader.documents[source.key]),
      'Metadata mismatch: ${source.key}',
    );
  }
  require(cursor == reader.rows.length, 'Extra pack rows');
  return cursor;
}

Map<String, Object?> verify(String dataDir, String packPath) {
  final source = FilePackSource(packPath);
  final int count;
  try {
    count = verifyReader(dataDir, EpackReader.open(source));
  } finally {
    source.close();
  }
  final memoryCount = verifyReader(
    dataDir,
    EpackReader.open(EpackBytes(File(packPath).readAsBytesSync())),
  );
  require(count == memoryCount, 'Memory and file readers differ');
  return {
    'rows': count,
    'verified_modes': ['file', 'bytes'],
  };
}

// Sort keys independently of how the editorial JSON was formatted. The
// lightweight FNV-1a signature catches workload divergence; complete recursive
// equality of every document and vector is checked by verify(), not this hash.
Object? ordered(Object? value) {
  if (value is Map<String, Object?>) {
    final keys = value.keys.toList()..sort();
    return <String, Object?>{for (final key in keys) key: ordered(value[key])};
  }
  if (value is List<Object?>) return value.map(ordered).toList();
  return value;
}

String signature(Object? value) {
  var hash = 0x811c9dc5;
  for (final byte in utf8.encode(jsonEncode(ordered(value)))) {
    hash = ((hash ^ byte) * 0x01000193) & 0xffffffff;
  }
  return hash.toRadixString(16).padLeft(8, '0');
}

int rss() => ProcessInfo.currentRss;

double elapsed(Stopwatch watch) => watch.elapsedMicroseconds / 1000;

Map<String, Object?> worker(
  String mode,
  String workload,
  String dataDir,
  String packPath,
  List<String> keys,
) {
  require(const ['json', 'file', 'bytes'].contains(mode), 'Unknown mode');
  require(const ['scan', 'cold'].contains(workload), 'Unknown workload');
  final cold = workload == 'cold';
  final wanted = keys.toSet();
  final wantedKinds = keys.map((key) => key.split(':').first).toSet();
  final vectors = <List<Object?>>[];
  final jsonByKey = <String, List<List<Object?>>>{};
  FilePackSource? file;
  final before = rss();
  final watch = Stopwatch()..start();
  try {
    EpackReader? reader;
    if (mode == 'json') {
      for (final source in sources.entries) {
        if (cold && !source.value.values.any(wantedKinds.contains)) continue;
        final doc = loadDocument(dataDir, source.key);
        for (final slot in source.value.entries) {
          final items = slotList(doc, slot.key);
          for (var i = 0; i < items.length; i++) {
            final item = packObject(items[i], source.key);
            final key = '${slot.value}:${item['id']}';
            if (!cold)
              vectors.add(project(source.key, slot.key, i, slot.value, item));
            if (!cold || wanted.contains(key)) {
              jsonByKey.putIfAbsent(key, () => <List<Object?>>[]).add(<Object?>[
                source.key,
                slot.key,
                i,
                item,
              ]);
            }
          }
        }
      }
    } else {
      if (mode == 'file') {
        file = FilePackSource(packPath);
        reader = EpackReader.open(file);
      } else {
        reader = EpackReader.open(EpackBytes(File(packPath).readAsBytesSync()));
      }
      if (!cold) vectors.addAll(reader.rows.map((row) => row.fields));
    }
    final scanMs = elapsed(watch);
    final afterScan = rss();
    if (!cold) watch.reset();
    final details = <List<List<Object?>>>[];
    for (final key in keys) {
      if (reader == null) {
        final matches = jsonByKey[key];
        require(matches != null && matches.isNotEmpty, 'Missing lookup: $key');
        details.add(matches!);
      } else {
        final matches = reader.byKey[key];
        require(matches != null && matches.isNotEmpty, 'Missing lookup: $key');
        details.add(<List<Object?>>[
          for (final row in matches!)
            <Object?>[row.path, row.slot, row.ordinal, reader.payload(row)],
        ]);
      }
    }
    final lookupMs = elapsed(watch);
    watch.stop();
    final afterLookup = rss();
    // Signatures intentionally computed after timing and RSS sampling.
    return <String, Object?>{
      'mode': mode,
      'workload': workload,
      'lookups': keys.length,
      'rss_before_bytes': before,
      'details_signature': signature(details),
      if (cold) ...{
        'cold_lookup_ms': lookupMs,
        'rss_after_cold_bytes': afterLookup,
        'rss_cold_delta_bytes': afterLookup - before,
      } else ...{
        'rows': vectors.length,
        'vectors_signature': signature(vectors),
        'scan_ms': scanMs,
        'warm_lookup_ms': lookupMs,
        'rss_after_scan_bytes': afterScan,
        'rss_after_warm_bytes': afterLookup,
        'rss_scan_delta_bytes': afterScan - before,
      },
    };
  } finally {
    file?.close();
  }
}

Uint8List fixture({int offset = 0, bool mismatch = false}) {
  final payload = <String, Object?>{
    'id': mismatch ? 'wrong' : 'x',
    'name': 'Example',
    'category': 'sample',
    'axes': <String, Object?>{'economia': 0.5},
    'triangles': <String, Object?>{},
  };
  final body = utf8.encode(jsonEncode(payload));
  final header = utf8.encode(
    jsonEncode(<String, Object?>{
      'documents': <String, Object?>{
        'a.json': <String, Object?>{'entries': <Object?>[]},
      },
      'rows': <Object?>[
        <Object?>[
          'a.json',
          'entries',
          0,
          'personality',
          'x',
          'Example',
          'sample',
          payload['axes'],
          payload['triangles'],
          offset,
          body.length,
        ],
      ],
    }),
  );
  final prefix = ByteData(16)..setUint32(8, header.length, Endian.little);
  prefix.buffer.asUint8List().setRange(0, 8, ascii.encode('ESPEPK01'));
  return Uint8List.fromList(<int>[
    ...prefix.buffer.asUint8List(),
    ...header,
    ...body,
  ]);
}

void expectFormat(void Function() action) {
  try {
    action();
  } on FormatException {
    return;
  }
  throw StateError('Expected FormatException');
}

void selfTest() {
  final bytes = fixture();
  final reader = EpackReader.open(EpackBytes(bytes));
  require(
    reader.rows.length == 1 && reader.byKey.containsKey('personality:x'),
    'Lookup failed',
  );
  require(reader.payload(reader.rows.single)['id'] == 'x', 'Payload failed');
  expectFormat(() => EpackReader.open(EpackBytes(Uint8List(15))));
  final badMagic = Uint8List.fromList(bytes)..[0] = 0;
  expectFormat(() => EpackReader.open(EpackBytes(badMagic)));
  final badSize = Uint8List.fromList(bytes)..[12] = 1;
  expectFormat(() => EpackReader.open(EpackBytes(badSize)));
  expectFormat(
    () => EpackReader.open(
      EpackBytes(Uint8List.sublistView(bytes, 0, bytes.length - 1)),
    ),
  );
  expectFormat(() => EpackReader.open(EpackBytes(fixture(offset: 1))));
  final mismatch = EpackReader.open(EpackBytes(fixture(mismatch: true)));
  expectFormat(() => mismatch.payload(mismatch.rows.single));
  stdout.writeln(jsonEncode({'self_test': 'passed', 'checks': 8}));
}

void main(List<String> args) {
  if (args.length == 1 && args[0] == 'self-test') {
    selfTest();
  } else if (args.length == 3 && args[0] == 'verify') {
    stdout.writeln(jsonEncode(verify(args[1], args[2])));
  } else if (args.length == 6 && args[0] == 'worker') {
    final keys = packArray(jsonDecode(args[5]), 'keys').map((value) {
      final pair = packArray(value, 'key');
      require(pair.length == 2, 'Invalid key');
      return '${packString(pair[0], 'kind')}:${packString(pair[1], 'id')}';
    }).toList();
    stdout.writeln(
      jsonEncode(worker(args[1], args[2], args[3], args[4], keys)),
    );
  } else {
    stderr.writeln(
      'Usage: self-test | verify DATA PACK | worker MODE WORKLOAD DATA PACK KEYS_JSON',
    );
    exitCode = 2;
  }
}
