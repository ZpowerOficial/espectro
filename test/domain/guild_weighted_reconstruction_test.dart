import 'dart:convert';
import 'dart:io';
import 'dart:math' as math;

import 'package:flutter_test/flutter_test.dart';
import 'package:politico/data/models.dart';
import 'package:politico/domain/engine/scoring_engine.dart';
import 'package:politico/domain/models/political_models.dart';

Map<String, Object?> readJson(String path) =>
    (jsonDecode(File(path).readAsStringSync()) as Map).cast<String, Object?>();

void main() {
  test('EP7c3d: weighted reconstruction matches Espectro, no missing answers imputed', () {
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
    final ledger = readJson('tool/curation/ep7c3d_guild_weighted_reconstruction.json');
    final decisions = ledger['decisions'] as Map;
    final expected = ledger['expected'] as Map;
    final selected = bank.where((q) => decisions.containsKey(q.uid)).toList();
    expect(bank, hasLength(1104));
    expect(selected, hasLength(239));
    expect(selected.map((q) => q.uid).toSet(), decisions.keys.toSet());
    for (final q in selected) {
      expect(q.text, (decisions[q.uid] as Map)['statement']);
    }
    final answers = <String, int?>{
      for (final q in selected) q.uid: (decisions[q.uid] as Map)['answer'] as int,
    };
    final partial = EspectroScoringEngine.evaluate(
      axesData: axes, trianglesData: triads, suite: TestSuite.espectroIntegrated,
      questions: selected, rawAnswersByUid: answers,
    );
    final fullBank = EspectroScoringEngine.evaluate(
      axesData: axes, trianglesData: triads, suite: TestSuite.espectroIntegrated,
      questions: bank, rawAnswersByUid: answers,
    );
    expect(partial.quality.totalPresented, 239);
    expect(partial.quality.totalAnswered, 239);
    expect(partial.quality.totalSkipped, 0);
    expect(fullBank.quality.totalPresented, 1104);
    expect(fullBank.quality.totalAnswered, 239);
    expect(fullBank.quality.totalSkipped, 865);
    expect(fullBank.quality.neutralResponseRate, 0.0);
    final expectedAxes = expected['axes'] as Map;
    final expectedTriangles = expected['triangles'] as Map;
    final coverage = expected['coverage'] as Map;
    final sensitivities = expected['sensitivity'] as Map;
    final rawCatalog = readJson('assets/data/ideological_currents.json');
    final profile = (rawCatalog['currents'] as List).cast<Map<String, dynamic>>().singleWhere(
      (p) => p['id'] == 'socialismo_guildista',
    );
    final profileAxes = profile['axes'] as Map;
    final profileTriads = profile['triangles'] as Map;
    expect(profileAxes.keys.toSet(), expectedAxes.keys.toSet());
    expect(profileTriads.keys.toSet(), expectedTriangles.keys.toSet());
    for (final a in partial.axes) {
      final id = a.axisId;
      final full = fullBank.axes.singleWhere((x) => x.axisId == id);
      if (!expectedAxes.containsKey(id)) {
        expect(a.answeredCount, 0);
        expect(full.answeredCount, 0);
        continue;
      }
      final c = coverage['axis:' + id] as Map;
      expect(a.score, closeTo((expectedAxes[id] as num).toDouble(), 1e-12));
      expect(a.score, closeTo(((profileAxes[id] as Map)['mu'] as num).toDouble(), 1e-12));
      expect(full.score, closeTo(a.score, 1e-12));
      expect(full.answeredCount, c['selected']);
      expect(full.presentedCount, c['bankItems']);
      expect(full.coverage, closeTo((c['weightFraction'] as num).toDouble(), 1e-12));
    }
    for (final t in partial.triads) {
      final id = t.categoryId.toString();
      final full = fullBank.triads.singleWhere((x) => x.categoryId == t.categoryId);
      if (!expectedTriangles.containsKey(id)) {
        expect(t.answeredCount, 0);
        expect(full.answeredCount, 0);
        continue;
      }
      expect(full.answeredCount, t.answeredCount);
      expect(full.presentedCount, 84);
      // A numerical composition on a subset is not a determinate full-bank
      // personal result. The production engine must keep that distinction.
      if (full.coverage < 0.5) {
        expect(full.classification, 'Dados insuficientes');
      }
      final p = expectedTriangles[id] as List;
      final active = (profileTriads[id] as Map)['mu'] as List;
      final v = (expected['vertexScores'] as Map)[id] as List;
      expect(t.engagement, closeTo(((expected['triadEngagement'] as Map)[id] as num).toDouble(), 1e-12));
      for (var i = 0; i < 3; i++) {
        final c = coverage['triad:' + id + ':' + i.toString()] as Map;
        expect(t.composition[i], closeTo((p[i] as num).toDouble(), 1e-12));
        expect(t.composition[i], closeTo((active[i] as num).toDouble(), 1e-12));
        expect(full.composition[i], closeTo(t.composition[i], 1e-12));
        expect(t.vertexScores[i], closeTo((v[i] as num).toDouble(), 1e-12));
        expect(full.vertexCoverage[i], closeTo((c['weightFraction'] as num).toDouble(), 1e-12));
      }
    }

    // All eight conditional intensity corners, computed by the real scorer.
    final triadCorners = <String, List<List<double>>>{};
    for (var corner = 0; corner < 8; corner++) {
      final scenario = <String, int?>{};
      for (final q in selected) {
        final alt = ((decisions[q.uid] as Map)['plausible'] as List).cast<int>();
        final upper = q.axisQuestion != null
            ? (corner & 1) != 0
            : (corner & (1 << q.sixQuestion!.subcategory)) != 0;
        scenario[q.uid] = upper == (q.polaritySign == 1) ? alt.last : alt.first;
      }
      final result = EspectroScoringEngine.evaluate(
        axesData: axes, trianglesData: triads, suite: TestSuite.espectroIntegrated,
        questions: selected, rawAnswersByUid: scenario,
      );
      for (final a in result.axes) {
        if (!expectedAxes.containsKey(a.axisId)) continue;
        final interval = sensitivities['axis:' + a.axisId] as List;
        expect(a.score, closeTo((interval[corner & 1] as num).toDouble(), 1e-12));
      }
      for (final t in result.triads) {
        final id = t.categoryId.toString();
        if (!expectedTriangles.containsKey(id)) continue;
        (triadCorners[id] ??= []).add(t.composition);
      }
    }
    for (final e in triadCorners.entries) {
      final expectedIntervals = sensitivities['triad:' + e.key] as List;
      for (var v = 0; v < 3; v++) {
        final values = e.value.map((p) => p[v]);
        final interval = expectedIntervals[v] as List;
        expect(values.reduce(math.min), closeTo((interval[0] as num).toDouble(), 1e-12));
        expect(values.reduce(math.max), closeTo((interval[1] as num).toDouble(), 1e-12));
      }
    }
  });
}
