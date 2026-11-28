import 'package:flutter_test/flutter_test.dart';
import 'package:politico/data/app_data.dart';
import 'package:politico/domain/models/political_models.dart';
import 'package:politico/domain/models/study_models.dart';

// Independent projection of the previous screen's full ranking. In particular,
// contrast ties must follow the reversed full order, not a new ascending sort.
List<StudyMatch> _expected(StudyCatalog catalog, StudySubject subject) {
  final all = catalog.related(subject, limit: catalog.subjects.length);
  if (all.isEmpty) return const <StudyMatch>[];
  final selected = <StudyMatch>{all.first};
  for (final kind in const <String>[
    'current',
    'personality',
    'country',
    'party',
    'history',
    'book',
  ]) {
    selected.addAll(all.where((m) => m.subject.kind == kind).take(3));
  }
  selected.addAll(all.reversed.where((m) => m.subject.kind == 'current').take(3));
  return all.where(selected.contains).toList(growable: false);
}

void _expectExact(StudyCatalog catalog, StudySubject subject) {
  final expected = _expected(catalog, subject);
  final actual = catalog.relatedForProfile(subject);
  expect(actual.length, lessThanOrEqualTo(22));
  expect(actual.map((m) => m.subject.key), orderedEquals(expected.map((m) => m.subject.key)));
  for (var i = 0; i < actual.length; i++) {
    final a = actual[i], b = expected[i];
    expect(a.similarity, b.similarity, reason: a.subject.key);
    expect(a.coverage, b.coverage);
    expect(a.sharedAxes, b.sharedAxes);
    expect(a.sharedTriads, b.sharedTriads);
    expect(a.similarities, orderedEquals(b.similarities));
    expect(a.differences, orderedEquals(b.differences));
    expect(a.twelveAxesAffinity?.percent, b.twelveAxesAffinity?.percent);
    expect(a.twelveAxesAffinity?.maxDifferenceAxis, b.twelveAxesAffinity?.maxDifferenceAxis);
    expect(a.twelveAxesAffinity?.sharedAxes, b.twelveAxesAffinity?.sharedAxes);
  }
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  late AppData data;
  late StudyCatalog catalog;
  setUpAll(() async {
    data = await AppData.load();
    catalog = StudyCatalog(data);
  });

  test('compact ranking preserves visible results for canonical and other profiles', () {
    final profiles = <StudySubject>[
      catalog.find('personality:karl_marx')!,
      catalog.find('personality:murray_rothbard')!,
      catalog.subjects.firstWhere((s) => s.kind == 'country' && s.isCompleteProfile),
      catalog.subjects.firstWhere((s) => !s.isCanonicalSubject && s.isCompleteProfile),
    ];
    for (final profile in profiles) {
      _expectExact(catalog, profile);
    }
    const sparse = StudySubject(
      key: 'synthetic:sparse',
      name: 'Sparse',
      kind: 'current',
      kindLabel: 'Corrente',
      axes: <String, double>{'economia': 0.4},
    );
    expect(catalog.relatedForProfile(sparse), isEmpty);
  });

  test('personal evaluations remain eligible and are not shared across histories', () {
    final source = catalog.find('personality:karl_marx')!;
    final record = EvaluationRecord(
      id: 'ep4_synthetic',
      createdAt: DateTime.utc(2026, 1, 1),
      suite: TestSuite.espectroIntegrated,
      depth: TestDepth.quick,
      seed: 42,
      engineVersion: 'test',
      bankVersion: 'test',
      rawAnswers: const <String, int?>{},
      axes: <BipolarDimensionScore>[
        for (final axis in data.twelveAxes.axes)
          if (source.axes[axis.id] case final score?)
            BipolarDimensionScore(
              axisId: axis.id,
              label: axis.label,
              leftPole: axis.leftPole,
              rightPole: axis.rightPole,
              score: score,
              standardError: 0.1,
              coverage: 1.0,
              answeredCount: 10,
              presentedCount: 10,
              tensionScore: 0.0,
            ),
      ],
      triads: <TriadDimensionScore>[
        for (final triad in data.sixTriangles.categories)
          if (source.triangles[triad.id] case final shares?)
            TriadDimensionScore(
              categoryId: triad.id,
              label: triad.label,
              vertices: triad.subcategories,
              vertexScores: const <double>[0.0, 0.0, 0.0],
              vertexSupport: const <double>[0.5, 0.5, 0.5],
              composition: shares,
              engagement: 0.5,
              standardError: 0.1,
              coverage: 1.0,
              answeredCount: 9,
              presentedCount: 9,
              classification: 'synthetic',
            ),
      ],
      quality: const ResponseQualityReport(
        totalPresented: 0,
        totalAnswered: 0,
        totalSkipped: 0,
        acquiescenceIndex: 0,
        extremeResponseRate: 0,
        neutralResponseRate: 0,
        axesInTension: <String>[],
      ),
    );
    final personal = StudyCatalog(data, records: <EvaluationRecord>[record]);
    _expectExact(personal, source);
    final evaluation = personal.find('evaluation:${record.id}')!;
    _expectExact(personal, evaluation);
    final full = personal.related(source, limit: personal.subjects.length);
    expect(full.any((m) => m.subject.key == evaluation.key && m.similarity == 100.0), isTrue);
    expect(personal.relatedForProfile(source).first.subject.key, full.first.subject.key);
    expect(catalog.relatedForProfile(source).any((m) => m.subject.record != null), isFalse);
  });

  test('full rankings have an LRU bound and same-key synthetic inputs cannot poison caches', () {
    final profiles = catalog.subjects.where((s) => s.isCanonicalSubject && s.isCompleteProfile).take(3).toList();
    expect(profiles, hasLength(3));
    final limit = catalog.subjects.length;
    final first = catalog.related(profiles[0], limit: limit);
    final compact = catalog.relatedForProfile(profiles[0]);
    final otherCatalog = StudyCatalog(data);
    expect(otherCatalog.related(profiles[0], limit: limit), same(first));
    expect(otherCatalog.relatedForProfile(profiles[0]), same(compact));
    final fake = StudySubject(
      key: profiles[0].key,
      name: 'Same key, no coordinates',
      kind: profiles[0].kind,
      kindLabel: profiles[0].kindLabel,
    );
    expect(catalog.related(fake, limit: limit), isEmpty);
    expect(catalog.relatedForProfile(fake), isEmpty);
    expect(catalog.relatedForProfile(profiles[0]), same(compact));
    catalog.related(profiles[1], limit: limit);
    catalog.related(profiles[2], limit: limit);
    final rebuilt = catalog.related(profiles[0], limit: limit);
    expect(identical(rebuilt, first), isFalse);
    expect(rebuilt.map((m) => m.subject.key), orderedEquals(first.map((m) => m.subject.key)));
  });

  test('compact ranking cache evicts old entries rather than growing unbounded', () {
    final profiles = catalog.subjects.where((s) => s.isCanonicalSubject && s.isCompleteProfile).take(33).toList();
    expect(profiles, hasLength(33));
    final first = catalog.relatedForProfile(profiles.first);
    expect(first, isNotEmpty);
    for (final profile in profiles.skip(1)) {
      catalog.relatedForProfile(profile);
    }
    final rebuilt = catalog.relatedForProfile(profiles.first);
    expect(identical(rebuilt, first), isFalse);
    expect(rebuilt.map((m) => m.subject.key), orderedEquals(first.map((m) => m.subject.key)));
  });
}
