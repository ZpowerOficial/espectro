import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:politico/data/app_data.dart';
import 'package:politico/domain/engine/atlas_and_nolan_engine.dart';
import 'package:politico/domain/models/atlas_models.dart';
import 'package:politico/domain/models/political_models.dart';

// Run explicitly with flutter test tool/perf/atlas_benchmark_test.dart.
// This is a native VM benchmark, not a release-build or browser benchmark.
// All evaluation inputs are synthetic; no personal storage is opened.
const int _warmups = 3;
const int _samples = 7;

class _Profile {
  const _Profile(this.name, this.axes, this.triads);

  final String name;
  final List<BipolarDimensionScore> axes;
  final List<TriadDimensionScore> triads;
}

List<_Profile> _profiles(AppData data) {
  const scores = <double>[
    -0.8,
    0.0,
    0.65,
    -0.25,
    0.4,
    -0.95,
    0.1,
    0.8,
    -0.5,
    0.25,
    -0.1,
    0.95,
  ];
  final axes = <BipolarDimensionScore>[
    for (final item in data.twelveAxes.axes.asMap().entries)
      BipolarDimensionScore(
        axisId: item.value.id,
        label: item.value.label,
        leftPole: item.value.leftPole,
        rightPole: item.value.rightPole,
        score: scores[item.key % scores.length],
        standardError: 0.08 + (item.key % 4) * 0.07,
        coverage: 1.0,
        answeredCount: 10,
        presentedCount: 10,
        tensionScore: 0.0,
      ),
  ];
  const compositions = <List<double>>[
    <double>[0.5, 0.3, 0.2],
    <double>[0.25, 0.375, 0.375],
    <double>[0.2, 0.3, 0.5],
  ];
  const supports = <List<double>>[
    <double>[0.45, 0.27, 0.18],
    <double>[0.6, 0.9, 0.9],
    <double>[0.18, 0.27, 0.45],
  ];
  final triads = <TriadDimensionScore>[
    for (final item in data.sixTriangles.categories.asMap().entries)
      TriadDimensionScore(
        categoryId: item.value.id,
        label: item.value.label,
        vertices: item.value.subcategories,
        vertexScores: <double>[
          for (final support in supports[item.key % supports.length])
            2.0 * support - 1.0,
        ],
        vertexSupport: supports[item.key % supports.length],
        composition: compositions[item.key % compositions.length],
        engagement: item.key % supports.length == 1 ? 0.8 : 0.3,
        standardError: 0.1 + (item.key % 3) * 0.08,
        coverage: 1.0,
        answeredCount: 12,
        presentedCount: 12,
        classification: 'synthetic',
      ),
  ];
  return <_Profile>[
    _Profile('full', axes, triads),
    _Profile('partial', axes.take(6).toList(), triads.take(2).toList()),
    _Profile('triads_only', const <BipolarDimensionScore>[], triads),
  ];
}

List<AtlasMatchResult> _rank(List<AtlasEntry> entries, _Profile profile) =>
    EspectroAtlasEngine.rankEntries(
      entries: entries,
      axes: profile.axes,
      triads: profile.triads,
    );

Map<String, Object?> _serializeMatch(AtlasMatchResult match) {
  final affinity = match.twelveAxesAffinity;
  return <String, Object?>{
    'kind': match.entry.kind.name,
    'id': match.entry.id,
    'compatibilityPercent': match.compatibilityPercent,
    'rmsZ': match.rmsZ,
    'convergences': match.convergences,
    'divergences': match.divergences,
    'details': <Map<String, Object?>>[
      for (final d in match.details)
        <String, Object?>{
          'dimensionId': d.dimensionId,
          'dimensionLabel': d.dimensionLabel,
          'isTriad': d.isTriad,
          'normalizedZ': d.normalizedZ,
          'relevance': d.relevance,
          'userSummary': d.userSummary,
          'currentSummary': d.currentSummary,
          'note': d.note,
          'rawDistance': d.rawDistance,
          'compositionDistance': d.compositionDistance,
          'engagement': d.engagement,
          'engagementPenalty': d.engagementPenalty,
          'combinedDistance': d.combinedDistance,
          'effectiveZ2': d.effectiveZ2,
          'weightedImpact': d.weightedImpact,
          'locator': d.locator,
          'sourceUrl': d.sourceUrl,
        },
    ],
    'twelveAxesAffinity': affinity == null
        ? null
        : <String, Object?>{
            'percent': affinity.percent,
            'rawPercent': affinity.rawPercent,
            'axisSimilarity': affinity.axisSimilarity,
            'directionSimilarity': affinity.directionSimilarity,
            'magnitudeSimilarity': affinity.magnitudeSimilarity,
            'outlierSimilarity': affinity.outlierSimilarity,
            'sharedAxes': affinity.sharedAxes,
            'coverage': affinity.coverage,
            'maxDifferenceAxis': affinity.maxDifferenceAxis,
            'maxDifference': affinity.maxDifference,
          },
  };
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('EP: catalog load, Atlas ranking and exact output snapshot', () async {
    final beforeRss = ProcessInfo.currentRss;
    final load = Stopwatch()..start();
    final data = await AppData.load();
    load.stop();
    final afterRss = ProcessInfo.currentRss;
    final entries = <AtlasEntry>[
      ...data.atlas.personalities,
      ...data.atlas.partiesAndMovements,
      ...data.atlas.historicalEras,
      ...data.atlas.books,
      ...data.atlas.countries,
    ];
    expect(entries.length, data.atlas.totalEntries);
    expect(entries, isNotEmpty);
    final profiles = _profiles(data);
    expect(profiles.first.axes.length, 12);
    expect(profiles.first.triads.length, 6);
    stdout.writeln(
      'EP catalog_ms=${load.elapsedMicroseconds / 1000} '
      'entries=${entries.length} questions=${data.totalQuestionCount} '
      'rss_before_bytes=$beforeRss rss_after_bytes=$afterRss',
    );

    final full = profiles.first;
    for (var i = 0; i < _warmups; i++) {
      expect(_rank(entries, full), isNotEmpty);
    }
    final samples = <int>[];
    for (var i = 0; i < _samples; i++) {
      final timer = Stopwatch()..start();
      final ranked = _rank(entries, full);
      timer.stop();
      expect(ranked, isNotEmpty);
      samples.add(timer.elapsedMicroseconds);
    }
    final sorted = <int>[...samples]..sort();
    stdout.writeln(
      'EP rank_samples_us=${samples.join(',')} '
      'median_us=${sorted[sorted.length ~/ 2]} '
      'min_us=${sorted.first} max_us=${sorted.last}',
    );

    // Keep snapshot generation outside the timed section. Each result includes
    // its rank order, all distances, explanations and complementary affinity.
    final output = File('build/espectro_perf/atlas_snapshot.jsonl');
    await output.parent.create(recursive: true);
    final sink = output.openWrite();
    try {
      for (final profile in profiles) {
        final ranked = _rank(entries, profile);
        expect(ranked, isNotEmpty, reason: profile.name);
        stdout.writeln('EP snapshot ${profile.name}: ${ranked.length} rows');
        for (var i = 0; i < ranked.length; i++) {
          sink.writeln(jsonEncode(<String, Object?>{
            'scenario': profile.name,
            'rank': i,
            ..._serializeMatch(ranked[i]),
          }));
          if ((i + 1) % 128 == 0) await sink.flush();
        }
      }
      await sink.flush();
    } finally {
      await sink.close();
    }
    stdout.writeln('EP snapshot=${output.path}');
  }, timeout: const Timeout(Duration(minutes: 10)));
}
