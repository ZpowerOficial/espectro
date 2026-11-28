import 'dart:math' as math;
import 'dart:typed_data';

import '../../data/epack_reader.dart';

/// One comparison dimension in the same order used by StudyCatalog.compare.
final class EpackDimensionDefinition {
  const EpackDimensionDefinition({required this.id, required this.label});

  final String id;
  final String label;
}

/// Compact catalog subject. Coordinates are stored in one flat Float64List:
/// axes first, then three values for each triad. NaN means not supplied.
final class EpackVectorSubject {
  EpackVectorSubject._({
    required this.key,
    required this.kind,
    required this.id,
    required this.name,
    required this.category,
    required this.isCanonicalSubject,
    required Float64List coordinates,
    required this.axisCount,
    required this.triadCount,
  }) : _coordinates = coordinates;

  final String key;
  final String kind;
  final String id;
  final String name;
  final String category;
  final bool isCanonicalSubject;
  final int axisCount;
  final int triadCount;
  final Float64List _coordinates;

  double? axisAt(int index) {
    RangeError.checkValueInInterval(index, 0, axisCount - 1);
    final value = _coordinates[index];
    return value.isNaN ? null : value;
  }

  List<double>? triadAt(int index) {
    RangeError.checkValueInInterval(index, 0, triadCount - 1);
    final offset = axisCount + index * 3;
    final a = _coordinates[offset];
    final b = _coordinates[offset + 1];
    final c = _coordinates[offset + 2];
    if (a.isNaN || b.isNaN || c.isNaN) return null;
    return <double>[a, b, c];
  }
}

final class EpackVectorMatch {
  const EpackVectorMatch({
    required this.subject,
    required this.similarity,
    required this.sharedAxes,
    required this.sharedTriads,
    required this.coverage,
  });

  final EpackVectorSubject subject;
  final double similarity;
  final int sharedAxes;
  final int sharedTriads;
  final double coverage;

  bool get supportsRanking => sharedAxes + sharedTriads >= 8 && coverage >= 0.6;
}

/// Vector-only projection of ESPEPK01. It deliberately does not construct
/// AtlasEntry, IdeologicalCurrent, StudySubject, or editorial text models.
final class EpackVectorCatalog {
  EpackVectorCatalog._({
    required this.axes,
    required this.triads,
    required this.subjects,
    required this.byKey,
  });

  final List<EpackDimensionDefinition> axes;
  final List<EpackDimensionDefinition> triads;
  final List<EpackVectorSubject> subjects;
  final Map<String, EpackVectorSubject> byKey;

  factory EpackVectorCatalog.fromReader(
    EpackReader reader, {
    required List<EpackDimensionDefinition> axes,
    required List<EpackDimensionDefinition> triads,
  }) {
    if (axes.length != 12 || triads.length != 6) {
      throw ArgumentError('EPACK vector catalog requires 12 axes and 6 triads');
    }
    _ensureUniqueDefinitions(axes, 'axis');
    _ensureUniqueDefinitions(triads, 'triad');

    final subjects = <EpackVectorSubject>[];
    final byKey = <String, EpackVectorSubject>{};
    for (final row in reader.rows) {
      if (!const <String>{
        'current',
        'personality',
        'party',
        'history',
        'book',
        'country',
      }.contains(row.kind)) {
        throw FormatException('Unsupported EPACK vector kind: ${row.kind}');
      }
      if (byKey.containsKey(row.key)) {
        throw FormatException('Duplicate EPACK vector key: ${row.key}');
      }
      final category = row.fields[6] as String;
      final canonical =
          row.kind != 'personality' ||
          _isCanonicalPersonality(reader, row, category);
      final coordinates = _readCoordinates(row, axes, triads);
      final subject = EpackVectorSubject._(
        key: row.key,
        kind: row.kind,
        id: row.id,
        name: row.fields[5] as String,
        category: category,
        isCanonicalSubject: canonical,
        coordinates: coordinates,
        axisCount: axes.length,
        triadCount: triads.length,
      );
      subjects.add(subject);
      byKey[subject.key] = subject;
    }
    return EpackVectorCatalog._(
      axes: List<EpackDimensionDefinition>.unmodifiable(axes),
      triads: List<EpackDimensionDefinition>.unmodifiable(triads),
      subjects: List<EpackVectorSubject>.unmodifiable(subjects),
      byKey: Map<String, EpackVectorSubject>.unmodifiable(byKey),
    );
  }

  static void _ensureUniqueDefinitions(
    List<EpackDimensionDefinition> definitions,
    String kind,
  ) {
    final ids = <String>{};
    for (final definition in definitions) {
      if (definition.id.isEmpty || !ids.add(definition.id)) {
        throw FormatException(
          'Invalid or duplicate $kind id: ${definition.id}',
        );
      }
    }
  }

  static Float64List _readCoordinates(
    EpackRow row,
    List<EpackDimensionDefinition> axes,
    List<EpackDimensionDefinition> triads,
  ) {
    final values = Float64List(axes.length + triads.length * 3);
    values.fillRange(0, values.length, double.nan);
    final rawAxes = packObject(row.fields[7], '${row.key}.axes');
    final rawTriads = packObject(row.fields[8], '${row.key}.triangles');

    for (var i = 0; i < axes.length; i++) {
      final raw = rawAxes[axes[i].id];
      if (raw == null) continue;
      if (row.kind == 'current') {
        final profile = packObject(raw, '${row.key}.axes.${axes[i].id}');
        final relevance = _readNumber(
          profile['relevance'],
          '${row.key}.axes.${axes[i].id}.relevance',
        );
        final mu = _readNumber(
          profile['mu'],
          '${row.key}.axes.${axes[i].id}.mu',
        );
        if (relevance < 0 || relevance > 1 || mu < -1 || mu > 1) {
          throw FormatException('Invalid current axis profile: ${row.key}');
        }
        if (relevance > 0) values[i] = mu;
      } else {
        final value = _readNumber(raw, '${row.key}.axes.${axes[i].id}');
        if (value < -1 || value > 1) {
          throw FormatException('Invalid atlas axis value: ${row.key}');
        }
        values[i] = value;
      }
    }

    for (var i = 0; i < triads.length; i++) {
      final raw = rawTriads[triads[i].id];
      if (raw == null) continue;
      Object? rawMu = raw;
      var relevance = 1.0;
      if (row.kind == 'current') {
        final profile = packObject(raw, '${row.key}.triangles.${triads[i].id}');
        relevance = _readNumber(
          profile['relevance'],
          '${row.key}.triangles.${triads[i].id}.relevance',
        );
        if (relevance < 0 || relevance > 1) {
          throw FormatException('Invalid current triad relevance: ${row.key}');
        }
        rawMu = profile['mu'];
      }
      final components = packArray(
        rawMu,
        '${row.key}.triangles.${triads[i].id}',
      );
      if (components.length != 3) {
        throw FormatException(
          '${row.key}.triangles.${triads[i].id}: expected 3 coordinates',
        );
      }
      final a = _readNumber(
        components[0],
        '${row.key}.triangles.${triads[i].id}[0]',
      );
      final b = _readNumber(
        components[1],
        '${row.key}.triangles.${triads[i].id}[1]',
      );
      final c = _readNumber(
        components[2],
        '${row.key}.triangles.${triads[i].id}[2]',
      );
      final sum = a + b + c;
      final tolerance = row.kind == 'current' ? 0.01 : 0.015;
      if (a < 0 || b < 0 || c < 0 || (sum - 1.0).abs() > tolerance) {
        throw FormatException(
          '${row.key}.triangles.${triads[i].id}: invalid composition sum $sum',
        );
      }
      // Both CurrentTriadProfile.fromJson and AtlasEntry.fromJson normalize
      // accepted source compositions before StudySubject receives them.
      if (row.kind != 'current' || relevance > 0) {
        final offset = axes.length + i * 3;
        values[offset] = a / sum;
        values[offset + 1] = b / sum;
        values[offset + 2] = c / sum;
      }
    }
    return values;
  }

  static double _readNumber(Object? value, String path) {
    if (value is! num || !value.toDouble().isFinite) {
      throw FormatException('$path: expected finite number');
    }
    return value.toDouble();
  }

  /// Mirrors AtlasEntry.vocation's two non-canonical branches. All remaining
  /// personality vocations (philosopher, economist, scholar, statesman) are
  /// canonical, exactly as PersonalityVocation.isCanonical defines them.
  static bool _isCanonicalPersonality(
    EpackReader reader,
    EpackRow row,
    String category,
  ) {
    final payload = reader.payload(row);
    final subtitle = (payload['subtitle'] as String? ?? '').toLowerCase();
    final editorialRaw = payload['editorialBasis'];
    final editorial = editorialRaw is Map<String, Object?>
        ? editorialRaw
        : const <String, Object?>{};
    final evidenceTier = editorial['evidenceTier'];
    final cat = category.toLowerCase();
    final tier = evidenceTier is String ? evidenceTier : '';

    if (tier == 'tier2_institutional_record' ||
        cat.contains('parlamentar') ||
        row.id == 'gilson_marques') {
      return false;
    }
    const communicatorIds = <String>{
      'raphael_lima',
      'peter_turguniev',
      'jones_manoel',
      'olavo_de_carvalho',
    };
    if (communicatorIds.contains(row.id) ||
        cat.contains('debate público contemporâneo') ||
        subtitle.contains('comunicador') ||
        subtitle.contains('youtuber') ||
        subtitle.contains('influenciador')) {
      return false;
    }
    return true;
  }

  EpackVectorSubject? find(String key) => byKey[key];

  /// Returns the complete eligible ranking, with StudyCatalog's score and
  /// tie-break ordering. No editorial detail objects are allocated.
  List<EpackVectorMatch> related(EpackVectorSubject subject, {int limit = 6}) {
    if (limit <= 0) return const <EpackVectorMatch>[];
    final matches = <EpackVectorMatch>[];
    for (final candidate in subjects) {
      if (candidate.key == subject.key) continue;
      if (subject.isCanonicalSubject && !candidate.isCanonicalSubject) continue;
      final match = _compare(subject, candidate);
      if (match != null && match.supportsRanking) matches.add(match);
    }
    matches.sort((a, b) {
      final byScore = b.similarity.compareTo(a.similarity);
      return byScore == 0 ? a.subject.key.compareTo(b.subject.key) : byScore;
    });
    if (limit >= matches.length) return List.unmodifiable(matches);
    return List.unmodifiable(matches.take(limit));
  }

  EpackVectorMatch? _compare(EpackVectorSubject a, EpackVectorSubject b) {
    var sharedAxes = 0;
    var sharedTriads = 0;
    var unionAxes = 0;
    var unionTriads = 0;
    var sumSquared = 0.0;

    for (var i = 0; i < axes.length; i++) {
      final av = a._coordinates[i];
      final bv = b._coordinates[i];
      final validA = av.isFinite && av >= -1.0 && av <= 1.0;
      final validB = bv.isFinite && bv >= -1.0 && bv <= 1.0;
      if (validA || validB) unionAxes++;
      if (!validA || !validB) continue;
      sharedAxes++;
      final distance = ((av - bv).abs() / 2).clamp(0.0, 1.0).toDouble();
      sumSquared += distance * distance;
    }

    for (var i = 0; i < triads.length; i++) {
      final offset = axes.length + i * 3;
      final a0 = a._coordinates[offset];
      final a1 = a._coordinates[offset + 1];
      final a2 = a._coordinates[offset + 2];
      final b0 = b._coordinates[offset];
      final b1 = b._coordinates[offset + 1];
      final b2 = b._coordinates[offset + 2];
      final validA = _validComposition(a0, a1, a2);
      final validB = _validComposition(b0, b1, b2);
      if (validA || validB) unionTriads++;
      if (!validA || !validB) continue;
      sharedTriads++;
      final d0 = a0 - b0;
      final d1 = a1 - b1;
      final d2 = a2 - b2;
      final squared = d0 * d0 + d1 * d1 + d2 * d2;
      final distance = math.sqrt(squared / 2).clamp(0.0, 1.0).toDouble();
      sumSquared += distance * distance;
    }

    final sharedCount = sharedAxes + sharedTriads;
    if (sharedCount == 0) return null;
    final meanSquared = sumSquared / sharedCount;
    final similarity = ((1 - math.sqrt(meanSquared)) * 100)
        .clamp(0.0, 100.0)
        .toDouble();
    final coverage = sharedCount / (unionAxes + unionTriads);
    return EpackVectorMatch(
      subject: b,
      similarity: similarity,
      sharedAxes: sharedAxes,
      sharedTriads: sharedTriads,
      coverage: coverage,
    );
  }

  static bool _validComposition(double a, double b, double c) =>
      a.isFinite &&
      b.isFinite &&
      c.isFinite &&
      a >= 0 &&
      a <= 1 &&
      b >= 0 &&
      b <= 1 &&
      c >= 0 &&
      c <= 1 &&
      ((a + b + c) - 1).abs() < 1e-6;
}
