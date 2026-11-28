import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:politico/data/models.dart';
import 'package:politico/domain/engine/scoring_engine.dart';
import 'package:politico/domain/models/political_models.dart';

Map<String, Object?> readJson(String path) =>
    (jsonDecode(File(path).readAsStringSync()) as Map).cast<String, Object?>();

void main() {
  test('EP7c3c: full-bank endpoint bounds reproduce the actual engine', () {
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
    final questions = <UnifiedQuestion>[
      for (final q in axes.questions) UnifiedQuestion.bipolar(q),
      for (final q in triads.questions) UnifiedQuestion.triad(q),
    ];
    expect(questions, hasLength(1104));
    final ledger = readJson('tool/curation/ep7c3c_guild_directional_review.json');
    final decisions = ledger['decisions'] as Map;
    final panels = ledger['expectedBounds'] as Map;
    for (final panel in ['core', 'convergence']) {
      final expected = panels[panel] as Map;
      // Complete hypothetical responses check mathematical endpoints only.
      for (var corner = 0; corner < 8; corner++) {
        final answers = <String, int?>{};
        for (final q in questions) {
          final decision = decisions[q.uid] as Map?;
          final scope = decision?['scope'];
          final int? direction = scope == 'core' ||
                  (panel == 'convergence' && scope == 'convergence')
              ? decision!['direction'] as int
              : null;
          final bool upper = q.axisQuestion != null
              ? (corner & 1) != 0
              : (corner & (1 << q.sixQuestion!.subcategory)) != 0;
          final lo = direction == 1 ? 1 : -2;
          final hi = direction == -1 ? -1 : 2;
          answers[q.uid] = (upper == (q.polaritySign == 1)) ? hi : lo;
        }
        final result = EspectroScoringEngine.evaluate(
          axesData: axes,
          trianglesData: triads,
          suite: TestSuite.espectroIntegrated,
          questions: questions,
          rawAnswersByUid: answers,
        );
        expect(result.axes, hasLength(12));
        expect(result.triads, hasLength(6));
        double endpoint(String key, bool upper) {
          final row = expected[key] as Map;
          final numerator =
              row[upper ? 'maxNumerator' : 'minNumerator'] as num;
          return numerator / (2 * (row['weight4'] as num));
        }

        for (final a in result.axes) {
          expect(a.coverage, closeTo(1, 1e-10));
          expect(a.score, closeTo(endpoint('axis:' + a.axisId, (corner & 1) != 0), 1e-10));
        }
        for (final t in result.triads) {
          final support = <double>[];
          for (var v = 0; v < 3; v++) {
            final key = 'triad:' + t.categoryId.toString() + ':' + v.toString();
            final score = endpoint(key, (corner & (1 << v)) != 0);
            expect(t.vertexScores[v], closeTo(score, 1e-10));
            support.add((score + 1) / 2);
          }
          final total = support.reduce((a, b) => a + b);
          expect(t.engagement, closeTo(total / 3, 1e-10));
          for (var v = 0; v < 3; v++) {
            expect(t.composition[v], closeTo(total <= 1e-9 ? 1 / 3 : support[v] / total, 1e-10));
          }
        }
      }
    }
  });
}
