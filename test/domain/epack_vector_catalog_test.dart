import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:flutter/services.dart' show rootBundle;
import 'package:flutter_test/flutter_test.dart';

import '../../lib/data/app_data.dart';
import '../../lib/data/epack_reader.dart';
import '../../lib/data/models.dart';
import '../../lib/data/strict_json.dart';
import '../../lib/domain/models/epack_vector_catalog.dart';
import '../../lib/domain/models/political_models.dart';
import '../../lib/domain/models/study_models.dart';

const _packPath = 'build/espectro_perf/ep5/catalog.epack';
const _kinds = <String>[
  'current',
  'personality',
  'party',
  'history',
  'book',
  'country',
];

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('EP5E: vector-only catalog matches StudyCatalog exactly', () async {
    final mode = Platform.environment['EP5E_MODE'] ?? 'json';
    if (mode != 'json' && mode != 'pack') {
      throw ArgumentError.value(mode, 'EP5E_MODE', 'expected json or pack');
    }

    final rssBefore = ProcessInfo.currentRss;
    final loadWatch = Stopwatch()..start();
    AppData sharedData;
    StudyCatalog? studyCatalog;
    if (mode == 'json') {
      sharedData = await AppData.load();
    } else {
      sharedData = await _loadQuestionOnlyAppData();
    }
    loadWatch.stop();
    final loadMs = loadWatch.elapsedMicroseconds / 1000;
    final rssAfterLoad = ProcessInfo.currentRss;

    var catalogMs = 0.0;
    if (mode == 'json') {
      final catalogWatch = Stopwatch()..start();
      studyCatalog = StudyCatalog(sharedData);
      catalogWatch.stop();
      catalogMs = catalogWatch.elapsedMicroseconds / 1000;
    }

    EpackVectorCatalog? vectorCatalog;
    var indexMs = 0.0;
    var vectorBuildMs = 0.0;
    var rssAfterIndex = rssAfterLoad;
    if (mode == 'pack') {
      final loaded = _loadVectorCatalog(sharedData);
      vectorCatalog = loaded.catalog;
      indexMs = loaded.indexMs;
      vectorBuildMs = loaded.vectorBuildMs;
      rssAfterIndex = loaded.rssAfterIndex;
    }
    final rssAfterCatalog = ProcessInfo.currentRss;

    final subjectCount = mode == 'json'
        ? studyCatalog!.subjects.length
        : vectorCatalog!.subjects.length;
    final questionCount = sharedData.totalQuestionCount;
    expect(questionCount, 1104);
    expect(subjectCount, 2906);

    final vectorSnapshot = StringBuffer();
    if (mode == 'json') {
      final subjects = studyCatalog!.subjects.toList()
        ..sort((a, b) => a.key.compareTo(b.key));
      for (final subject in subjects) {
        vectorSnapshot.writeln(
          jsonEncode(<Object?>[
            subject.key,
            subject.kind,
            subject.name,
            subject.family,
            subject.isCanonicalSubject,
            for (final axis in sharedData.twelveAxes.axes)
              subject.axes[axis.id],
            for (final triad in sharedData.sixTriangles.categories)
              subject.triangles[triad.id],
          ]),
        );
      }
    } else {
      final subjects = vectorCatalog!.subjects.toList()
        ..sort((a, b) => a.key.compareTo(b.key));
      for (final subject in subjects) {
        vectorSnapshot.writeln(
          jsonEncode(<Object?>[
            subject.key,
            subject.kind,
            subject.name,
            subject.category,
            subject.isCanonicalSubject,
            for (var i = 0; i < vectorCatalog.axes.length; i++)
              subject.axisAt(i),
            for (var i = 0; i < vectorCatalog.triads.length; i++)
              subject.triadAt(i),
          ]),
        );
      }
    }

    final selectedKeys = _selectProfileKeys(
      mode == 'json'
          ? studyCatalog!.subjects.map((subject) => subject.key)
          : vectorCatalog!.subjects.map((subject) => subject.key),
    );
    expect(selectedKeys, hasLength(12));

    final rankingWatch = Stopwatch()..start();
    final rankingSnapshot = StringBuffer();
    for (final queryKey in selectedKeys) {
      if (mode == 'json') {
        final subject = studyCatalog!.find(queryKey);
        expect(subject, isNotNull, reason: queryKey);
        final matches = studyCatalog.related(
          subject!,
          limit: studyCatalog.subjects.length,
        );
        for (var i = 0; i < matches.length; i++) {
          final match = matches[i];
          rankingSnapshot.writeln(
            jsonEncode(<Object?>[
              queryKey,
              i,
              match.subject.key,
              match.similarity,
              match.sharedAxes,
              match.sharedTriads,
              match.coverage,
            ]),
          );
        }
      } else {
        final subject = vectorCatalog!.find(queryKey);
        expect(subject, isNotNull, reason: queryKey);
        final matches = vectorCatalog.related(
          subject!,
          limit: vectorCatalog.subjects.length,
        );
        for (var i = 0; i < matches.length; i++) {
          final match = matches[i];
          rankingSnapshot.writeln(
            jsonEncode(<Object?>[
              queryKey,
              i,
              match.subject.key,
              match.similarity,
              match.sharedAxes,
              match.sharedTriads,
              match.coverage,
            ]),
          );
        }
      }
    }
    rankingWatch.stop();
    final rankingMs = rankingWatch.elapsedMicroseconds / 1000;
    final rssAfterRanking = ProcessInfo.currentRss;

    final output = Directory('build/espectro_perf/ep5e')
      ..createSync(recursive: true);
    File('${output.path}/${mode}_vectors.jsonl')
        .writeAsStringSync(vectorSnapshot.toString());
    File('${output.path}/${mode}_rankings.jsonl')
        .writeAsStringSync(rankingSnapshot.toString());

    final currentCount = mode == 'json'
        ? studyCatalog!.subjects.where((s) => s.kind == 'current').length
        : vectorCatalog!.subjects.where((s) => s.kind == 'current').length;
    final atlasCount = subjectCount - currentCount;
    expect(currentCount, 289);
    expect(atlasCount, 2617);
    // ignore: avoid_print
    print(
      'EP5E RESULT ${jsonEncode(<String, Object?>{'mode': mode, 'questions': questionCount, 'currents': currentCount, 'atlas_entries': atlasCount, 'subjects': subjectCount, 'selected_profiles': selectedKeys.length, 'load_ms': loadMs, 'index_ms': indexMs, 'catalog_ms': catalogMs, 'vector_build_ms': vectorBuildMs, 'ranking_ms': rankingMs, 'rss_before_bytes': rssBefore, 'rss_after_load_bytes': rssAfterLoad, 'rss_after_index_bytes': rssAfterIndex, 'rss_after_catalog_bytes': rssAfterCatalog, 'rss_after_ranking_bytes': rssAfterRanking})}',
    );
  });
}

({
  EpackVectorCatalog catalog,
  double indexMs,
  double vectorBuildMs,
  int rssAfterIndex,
})
_loadVectorCatalog(AppData sharedData) {
  final source = _FileEpackSource(File(_packPath).openSync());
  try {
    final indexWatch = Stopwatch()..start();
    final reader = EpackReader.open(
      source,
      retainDocuments: false,
      retainByKey: false,
    );
    indexWatch.stop();
    final indexMs = indexWatch.elapsedMicroseconds / 1000;
    final rssAfterIndex = ProcessInfo.currentRss;
    if (reader.documents.isNotEmpty || reader.byKey.isNotEmpty) {
      throw StateError('Vector-only EPACK reader retained optional indexes');
    }
    for (final path in const <String>[
      'books_catalog.json',
      'countries.json',
      'external_catalog.json',
      'historical_eras.json',
      'ideological_currents.json',
      'parties_movements.json',
      'personalities.json',
      'personalities_extended.json',
    ]) {
      if (!reader.hasDocument(path)) {
        throw FormatException('Missing EPACK document: $path');
      }
    }
    final vectorWatch = Stopwatch()..start();
    final catalog = EpackVectorCatalog.fromReader(
      reader,
      axes: <EpackDimensionDefinition>[
        for (final axis in sharedData.twelveAxes.axes)
          EpackDimensionDefinition(id: axis.id, label: axis.label),
      ],
      triads: <EpackDimensionDefinition>[
        for (final triad in sharedData.sixTriangles.categories)
          EpackDimensionDefinition(id: triad.id.toString(), label: triad.label),
      ],
    );
    vectorWatch.stop();
    return (
      catalog: catalog,
      indexMs: indexMs,
      vectorBuildMs: vectorWatch.elapsedMicroseconds / 1000,
      rssAfterIndex: rssAfterIndex,
    );
  } finally {
    source.close();
  }
}

List<String> _selectProfileKeys(Iterable<String> keys) {
  final all = keys.toList(growable: false);
  final selected = <String>[];
  for (final kind in _kinds) {
    final candidates = all.where((key) => key.startsWith('$kind:')).toList()
      ..sort();
    selected.addAll(candidates.take(2));
  }
  return selected;
}

Future<AppData> _loadQuestionOnlyAppData() async {
  final twelveRoot = readObject(
    jsonDecode(
      await rootBundle.loadString('assets/data/twelve_axes.json', cache: false),
    ),
    'twelve_axes',
  );
  final baseTwelve = TwelveAxesData.fromJson(twelveRoot);
  final allAxisQuestions = <AxisQuestion>[...baseTwelve.questions];
  final twelveExtra = await _tryLoadAsset('assets/data/twelve_axes_extra.json');
  if (twelveExtra != null) {
    final extra = readObject(jsonDecode(twelveExtra), 'twelve_axes_extra');
    final rawQuestions = readArray(
      extra['questions'],
      'twelve_axes_extra.questions',
    );
    final axisIds = baseTwelve.axes.map((axis) => axis.id).toSet();
    final seenIds = allAxisQuestions.map((question) => question.id).toSet();
    for (var i = 0; i < rawQuestions.length; i++) {
      final question = AxisQuestion.fromJson(
        readObject(rawQuestions[i], 'twelve_axes_extra.questions[$i]'),
        'twelve_axes_extra.questions[$i]',
      );
      if (!axisIds.contains(question.axisId)) {
        throw FormatException('Unknown extra axis: ${question.axisId}');
      }
      if (!seenIds.add(question.id)) {
        throw FormatException('Duplicate extra axis question: ${question.id}');
      }
      allAxisQuestions.add(question);
    }
  }
  final mergedTwelve = TwelveAxesData(
    axes: baseTwelve.axes,
    answerOptions: baseTwelve.answerOptions,
    questions: allAxisQuestions,
    archetypeQuestions: baseTwelve.archetypeQuestions,
  );

  final sixRoot = readObject(
    jsonDecode(
      await rootBundle.loadString(
        'assets/data/six_triangles.json',
        cache: false,
      ),
    ),
    'six_triangles',
  );
  final baseSix = SixTrianglesData.fromJson(sixRoot);
  final allSixQuestions = <SixQuestion>[...baseSix.questions];
  final sixExtra = await _tryLoadAsset('assets/data/six_triangles_extra.json');
  if (sixExtra != null) {
    final extra = readObject(jsonDecode(sixExtra), 'six_triangles_extra');
    final rawQuestions = readArray(
      extra['questions'],
      'six_triangles_extra.questions',
    );
    final seenIds = allSixQuestions.map((question) => question.id).toSet();
    for (var i = 0; i < rawQuestions.length; i++) {
      final question = SixQuestion.fromJson(
        readObject(rawQuestions[i], 'six_triangles_extra.questions[$i]'),
        'six_triangles_extra.questions[$i]',
      );
      if (!seenIds.add(question.id)) {
        throw FormatException('Duplicate extra triad question: ${question.id}');
      }
      allSixQuestions.add(question);
    }
  }
  final mergedSix = SixTrianglesData(
    categories: baseSix.categories,
    questions: allSixQuestions,
  );
  return AppData(
    twelveAxes: mergedTwelve,
    sixTriangles: mergedSix,
    catalog: const IdeologicalCatalog(
      schemaVersion: 1,
      catalogVersion: 'ep5e-vector-only',
      currents: <IdeologicalCurrent>[],
    ),
  );
}

Future<String?> _tryLoadAsset(String path) async {
  try {
    return await rootBundle.loadString(path, cache: false);
  } on Object {
    return null;
  }
}

final class _FileEpackSource implements EpackSource {
  _FileEpackSource(this._file) : length = _file.lengthSync();

  final RandomAccessFile _file;
  @override
  final int length;

  @override
  Uint8List read(int offset, int count) {
    _file.setPositionSync(offset);
    return _file.readSync(count);
  }

  void close() => _file.closeSync();
}
