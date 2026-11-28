// ESPEPK01 reader shared by the production loader and performance probes.
// Pure Dart: no Flutter, dart:io, or external dependencies.
import 'dart:convert';
import 'dart:typed_data';

abstract interface class EpackSource {
  int get length;
  Uint8List read(int offset, int count);
}

final class EpackBytes implements EpackSource {
  EpackBytes(this.bytes);
  final Uint8List bytes;

  @override
  int get length => bytes.length;

  @override
  Uint8List read(int offset, int count) =>
      Uint8List.sublistView(bytes, offset, offset + count);
}

Map<String, Object?> packObject(Object? value, String path) {
  if (value is Map<String, Object?>) {
    return value;
  }
  throw FormatException('$path: expected object');
}

List<Object?> packArray(Object? value, String path) {
  if (value is List<Object?>) {
    return value;
  }
  throw FormatException('$path: expected array');
}

String packString(Object? value, String path) {
  if (value is String) {
    return value;
  }
  throw FormatException('$path: expected string');
}

int packInt(Object? value, String path) {
  if (value is int && value >= 0) {
    return value;
  }
  throw FormatException('$path: expected nonnegative integer');
}

bool packEquals(Object? a, Object? b) {
  if (a is Map<String, Object?> && b is Map<String, Object?>) {
    return a.length == b.length &&
        a.entries.every(
          (entry) =>
              b.containsKey(entry.key) && packEquals(entry.value, b[entry.key]),
        );
  }
  if (a is List<Object?> && b is List<Object?>) {
    if (a.length != b.length) {
      return false;
    }
    for (var i = 0; i < a.length; i++) {
      if (!packEquals(a[i], b[i])) {
        return false;
      }
    }
    return true;
  }
  return a == b;
}

Object? _clonePackValue(Object? value) {
  if (value is Map<String, Object?>) {
    return <String, Object?>{
      for (final entry in value.entries)
        entry.key: _clonePackValue(entry.value),
    };
  }
  if (value is List<Object?>) {
    return <Object?>[for (final item in value) _clonePackValue(item)];
  }
  return value;
}

final class EpackRow {
  EpackRow._(this.fields, this.offset, this.length);

  /// First nine fields of the EP5b index, in source order.
  final List<Object?> fields;
  final int offset;
  final int length;

  String get path => fields[0]! as String;
  String get slot => fields[1]! as String;
  int get ordinal => fields[2]! as int;
  String get kind => fields[3]! as String;
  String get id => fields[4]! as String;
  String get key => '$kind:$id';
}

final class EpackReader {
  EpackReader._(
    this._source,
    this._base,
    this._documentPaths,
    this.documents,
    this.rows,
    this.byKey,
  );

  final EpackSource _source;
  final int _base;
  final Set<String> _documentPaths;
  final Map<String, Object?> documents;
  final List<EpackRow> rows;
  final Map<String, List<EpackRow>> byKey;

  static const int prefixLength = 16;
  static const int maxIndexLength = 128 * 1024 * 1024;

  bool hasDocument(String path) => _documentPaths.contains(path);

  /// [retainDocuments] keeps the small document templates needed to rebuild
  /// full JSON documents. Vector-only consumers can discard those templates
  /// after the index is validated, while retaining row metadata and payload
  /// access for selected records. [retainByKey] controls the optional secondary
  /// lookup map; vector-only consumers already build their own compact map.
  factory EpackReader.open(
    EpackSource source, {
    bool retainDocuments = true,
    bool retainByKey = true,
  }) {
    if (source.length < prefixLength) {
      throw const FormatException('Truncated pack prefix');
    }
    final prefix = _read(source, 0, prefixLength);
    if (ascii.decode(prefix.sublist(0, 8), allowInvalid: true) != 'ESPEPK01') {
      throw const FormatException('Invalid pack magic');
    }
    final header = ByteData.sublistView(prefix);
    final size = header.getUint32(8, Endian.little);
    // Current format caps the index at 128 MiB. Avoid getUint64 for web
    // backends that do not provide consistent 64-bit integer support.
    if (header.getUint32(12, Endian.little) != 0 ||
        size == 0 ||
        size > maxIndexLength ||
        size > source.length - prefixLength) {
      throw const FormatException('Invalid pack index length');
    }
    final base = prefixLength + size;
    final index = packObject(
      jsonDecode(utf8.decode(_read(source, prefixLength, size))),
      'index',
    );
    final documents = packObject(index['documents'], 'documents');
    final rawRows = packArray(index['rows'], 'rows');
    final rows = <EpackRow>[];
    final byKey = <String, List<EpackRow>>{};
    final nextOrdinals = <(String, String), int>{};
    var nextOffset = 0;
    for (final value in rawRows) {
      final raw = packArray(value, 'row');
      if (raw.length != 11) {
        throw const FormatException('Invalid row length');
      }
      final path = packString(raw[0], 'path');
      final slot = packString(raw[1], 'slot');
      final ordinal = packInt(raw[2], 'ordinal');
      for (var i = 3; i <= 6; i++) {
        packString(raw[i], 'metadata');
      }
      packObject(raw[7], 'axes');
      packObject(raw[8], 'triangles');
      if (!documents.containsKey(path)) {
        throw const FormatException('Unknown document');
      }
      final location = (path, slot);
      if (ordinal != (nextOrdinals[location] ?? 0)) {
        throw const FormatException('Invalid ordinal');
      }
      nextOrdinals[location] = ordinal + 1;
      final offset = packInt(raw[9], 'offset');
      final length = packInt(raw[10], 'length');
      if (offset != nextOffset ||
          length == 0 ||
          length > source.length - base - offset) {
        throw const FormatException('Invalid payload range');
      }
      nextOffset += length;
      final row = EpackRow._(
        List<Object?>.unmodifiable(raw.take(9)),
        offset,
        length,
      );
      rows.add(row);
      if (retainByKey) {
        byKey.putIfAbsent(row.key, () => <EpackRow>[]).add(row);
      }
    }
    if (base + nextOffset != source.length) {
      throw const FormatException('Unexpected pack length');
    }
    return EpackReader._(
      source,
      base,
      Set<String>.unmodifiable(documents.keys),
      retainDocuments ? documents : const <String, Object?>{},
      rows,
      retainByKey ? byKey : const <String, List<EpackRow>>{},
    );
  }

  /// Rebuilds one original JSON document from its metadata and row payloads.
  /// Only this document is materialized; other documents remain indexed/lazy.
  Map<String, Object?> materializeDocument(String path) {
    final template = documents[path];
    if (template == null) {
      final reason = _documentPaths.contains(path)
          ? 'Document template was not retained'
          : 'Document not found in pack';
      throw FormatException('$reason: $path');
    }
    final document = packObject(_clonePackValue(template), path);
    final grouped = <String, List<EpackRow>>{};
    for (final row in rows) {
      if (row.path == path) {
        grouped.putIfAbsent(row.slot, () => <EpackRow>[]).add(row);
      }
    }
    for (final group in grouped.entries) {
      final parts = group.key.split('.');
      if (parts.isEmpty || parts.any((part) => part.isEmpty)) {
        throw FormatException('Invalid document slot: ${group.key}');
      }
      var parent = document;
      for (final part in parts.take(parts.length - 1)) {
        parent = packObject(parent[part], '$path.${parts.join('.')}');
      }
      final leaf = parts.last;
      final existing = parent[leaf];
      if (existing is! List<Object?> || existing.isNotEmpty) {
        throw FormatException('Invalid metadata slot: $path.${group.key}');
      }
      final values = List<Object?>.filled(group.value.length, null);
      for (final row in group.value) {
        if (row.ordinal < 0 ||
            row.ordinal >= values.length ||
            values[row.ordinal] != null) {
          throw FormatException('Invalid row ordinal: ${row.key}');
        }
        values[row.ordinal] = payload(row);
      }
      if (values.any((value) => value == null)) {
        throw FormatException('Incomplete document slot: $path.${group.key}');
      }
      parent[leaf] = values;
    }
    return document;
  }

  Map<String, Object?> payload(EpackRow row) {
    final result = packObject(
      jsonDecode(utf8.decode(_read(_source, _base + row.offset, row.length))),
      row.key,
    );
    final familyKey = row.kind == 'current' ? 'family' : 'category';
    if (result['id'] != row.id ||
        result['name'] != row.fields[5] ||
        result[familyKey] != row.fields[6] ||
        !packEquals(result['axes'], row.fields[7]) ||
        !packEquals(result['triangles'], row.fields[8])) {
      throw FormatException('Index/payload mismatch: ${row.key}');
    }
    return result;
  }

  static Uint8List _read(EpackSource source, int offset, int count) {
    if (offset < 0 ||
        count < 0 ||
        offset > source.length ||
        count > source.length - offset) {
      throw const FormatException('Read outside pack');
    }
    final data = source.read(offset, count);
    if (data.length != count) {
      throw const FormatException('Truncated pack read');
    }
    return data;
  }
}
