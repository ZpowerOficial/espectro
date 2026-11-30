import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:politico/data/models.dart';
import 'package:politico/domain/engine/scoring_engine.dart';
import 'package:politico/domain/models/political_models.dart';

Map<String, Object?> readJson(String path) =>
    (jsonDecode(File(path).readAsStringSync()) as Map).cast<String, Object?>();

void main() {
  test('EP7c3e: Economy and Government diagnostic candidates match Dart', () {
    final axesJson = readJson('assets/data/twelve_axes.json');
    final triadsJson = readJson('assets/data/six_triangles.json');
    axesJson['questions'] = [
      ...axesJson['questions'] as List,
      ...readJson('assets/data/twelve_axes_extra.json')['questions'] as List,
    ];
    triadsJson['questions'] = [
      ...triadsJson['questions'] as List,
      ...readJson('assets/data/six_triangles_extra.json')['questions'] as List,
    ];
    final axes = TwelveAxesData.fromJson(axesJson);
    final triads = SixTrianglesData.fromJson(triadsJson);
    final bank = <UnifiedQuestion>[
      for (final q in axes.questions) UnifiedQuestion.bipolar(q),
      for (final q in triads.questions) UnifiedQuestion.triad(q),
    ];
    final ledger = readJson(
      'tool/curation/ep7c3e_guild_economy_government_triads.json',
    );
    final decisions = (ledger['decisions'] as Map).cast<String, Object?>();
    expect(bank, hasLength(1104));
    expect(decisions, hasLength(168));
    final reviewed = bank.where((q) => decisions.containsKey(q.uid)).toList();
    expect(reviewed, hasLength(168));
    expect(reviewed.map((q) => q.uid).toSet(), decisions.keys.toSet());
    for (final q in reviewed) {
      final d = (decisions[q.uid] as Map).cast<String, Object?>();
      expect(q.text, d['statement']);
      expect(q.sixQuestion!.category, d['category']);
      expect(q.sixQuestion!.subcategory, d['subcategory']);
    }
    // Independently reconstructed exact integer sums: selected item count,
    // selected quarter-weight, full quarter-weight, signed raw numerator.
    const panels = <bool, Map<int, List<List<int>>>>{
      false: {
        0: [[10, 50, 150, -3], [8, 41, 152, -48], [13, 77, 152, -94]],
        4: [[13, 73, 154, 36], [19, 109, 152, -85], [10, 53, 152, -39]],
      },
      true: {
        0: [[8, 40, 150, -5], [7, 37, 152, -52], [10, 58, 152, -75]],
        4: [[7, 40, 154, 61], [14, 79, 152, -93], [4, 20, 152, -6]],
      },
    };
    for (final panel in panels.entries) {
      final withoutAuthor = panel.key;
      final answers = <String, int?>{};
      for (final q in reviewed) {
        final d = (decisions[q.uid] as Map).cast<String, Object?>();
        final answer = d['candidateAnswer'] as int?;
        if (answer == null) continue;
        if (withoutAuthor && d['scope'] == 'author_specific') continue;
        expect(answer, isNot(0));
        answers[q.uid] = answer;
      }
      final selected = bank.where((q) => answers.containsKey(q.uid)).toList();
      expect(selected, hasLength(withoutAuthor ? 50 : 73));
      final partial = EspectroScoringEngine.evaluate(
        axesData: axes,
        trianglesData: triads,
        suite: TestSuite.espectroIntegrated,
        questions: selected,
        rawAnswersByUid: answers,
      );
      final full = EspectroScoringEngine.evaluate(
        axesData: axes,
        trianglesData: triads,
        suite: TestSuite.espectroIntegrated,
        questions: bank,
        rawAnswersByUid: answers,
      );
      expect(full.quality.totalPresented, 1104);
      expect(full.quality.totalAnswered, selected.length);
      expect(full.quality.totalSkipped, 1104 - selected.length);
      expect(full.quality.neutralResponseRate, 0.0);
      expect(partial.quality.totalSkipped, 0);
      for (final t in full.triads) {
        final expected = panel.value[t.categoryId];
        if (expected == null) {
          expect(t.answeredCount, 0);
          continue;
        }
        final p = partial.triads.singleWhere((x) => x.categoryId == t.categoryId);
        final scores = <double>[
          for (final r in expected) r[3] / (2 * r[1]),
        ];
        final support = scores.map((s) => (1 + s) / 2).toList();
        final total = support.reduce((a, b) => a + b);
        expect(t.answeredCount, expected.fold<int>(0, (n, r) => n + r[0]));
        expect(t.presentedCount, 84);
        expect(t.engagement, closeTo(total / 3, 1e-12));
        expect(p.engagement, closeTo(t.engagement, 1e-12));
        for (var v = 0; v < 3; v++) {
          expect(t.vertexScores[v], closeTo(scores[v], 1e-12));
          expect(t.vertexCoverage[v], closeTo(expected[v][1] / expected[v][2], 1e-12));
          expect(t.composition[v], closeTo(support[v] / total, 1e-12));
          expect(p.composition[v], closeTo(t.composition[v], 1e-12));
        }
      }
    }
  });
}
