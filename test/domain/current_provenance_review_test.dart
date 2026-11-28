import 'package:flutter_test/flutter_test.dart';
import 'package:politico/data/app_data.dart';
import 'package:politico/domain/models/study_models.dart';
import 'package:politico/domain/models/political_models.dart';
import 'package:politico/domain/engine/compatibility_engine.dart';
import 'package:politico/domain/engine/atlas_and_nolan_engine.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('EP7c1 retains legacy data with explicit pending review', () async {
    final data = await AppData.load();
    final catalog = data.catalog;
    final bank = <String, UnifiedQuestion>{
      for (final q in data.twelveAxes.questions)
        'axis:${q.id}': UnifiedQuestion.bipolar(q),
      for (final q in data.sixTriangles.questions)
        'tri:${q.id}': UnifiedQuestion.triad(q),
    };
    final usedUids = <String>{};
    expect(bank, hasLength(1104));
    expect(catalog.currents, hasLength(289));
    expect(catalog.hasPendingCoordinateReview, isTrue);
    var pending = 0;
    var primary = 0;
    var reconstructed = 0;
    var inferred = 0;
    var gaps = 0;
    for (final current in catalog.currents) {
      final basis = current.editorialBasis!;
      expect(basis.coordinateReviewPending, isTrue, reason: current.id);
      expect(basis.empiricallyValidated, isFalse);
      if (current.id == 'socialismo_guildista') {
        expect(basis.nativeMatchingEligible, isTrue);
        expect(basis.hasDoctrinalInference, isTrue);
        expect(current.axes.keys.toSet(), {
          'estrutura', 'representacao', 'poder', 'diplomacia',
          'intervencao', 'economia', 'controle',
        });
        expect(current.triangles.keys.toSet(), {0, 3, 4, 5});
        expect(current.axes['representacao']!.mu, closeTo(-81 / 122, 1e-12));
        expect(current.axes['economia']!.mu, closeTo(-62 / 89, 1e-12));
        expect(current.axes['poder']!.mu, closeTo(0.58, 1e-12));
        expect(basis.dimensionEvidence, hasLength(18));
        for (final entry in basis.dimensionEvidence.entries) {
          final evidence = entry.value;
          final key = entry.key.split(':');
          final active = key.first == 'axis'
              ? current.axes.containsKey(key.last)
              : current.triangles.containsKey(int.parse(key.last));
          expect(evidence.hasDocumentedBasis, active);
          expect(evidence.sourceUrls, isNotEmpty);
          if (active) {
            expect(evidence.reconstructedAnswers, isNotEmpty);
            for (final answer in evidence.reconstructedAnswers) {
              expect(usedUids.add(answer.questionUid), isTrue);
              final question = bank[answer.questionUid]!;
              final dimension = question.axisQuestion != null
                  ? 'axis:${question.axisQuestion!.axisId}'
                  : 'triad:${question.sixQuestion!.category}';
              expect(dimension, entry.key);
              expect(answer.statement, question.text);
              expect(answer.answer, isIn([-2, -1, 1, 2]));
              expect(answer.rationale, contains('Fontes:'));
              expect(answer.rationale, contains('Alternativas de intensidade:'));
            }
            expect(evidence.isDoctrinalInference, isTrue);
            expect(evidence.rationale, contains('Inferência editorial'));
            inferred++;
          } else {
            expect(evidence.status, 'insufficient');
            expect(evidence.reconstructedAnswers, isEmpty);
            gaps++;
          }
        }
        expect(basis.dimensionEvidence.values.expand((e) => e.reconstructedAnswers).length, 239);
        continue;
      }
      expect(basis.nativeMatchingEligible, isTrue);
      expect(current.axes, hasLength(12));
      expect(current.triangles, hasLength(6));
      expect(basis.dimensionEvidence, hasLength(18));
      for (final evidence in basis.dimensionEvidence.values) {
        if (evidence.status == 'unreviewed') {
          pending++;
          expect(evidence.sourceUrls, isEmpty);
          expect(evidence.hasDocumentedBasis, isFalse);
        } else if (evidence.hasPrimarySupport) {
          primary++;
        } else if (evidence.isReconstructed) {
          reconstructed++;
        } else {
          fail('Unexpected evidence: ${current.id}: ${evidence.status}');
        }
      }
    }
    expect(pending, 5015);
    expect(usedUids, hasLength(239));
    expect(inferred, 11);
    expect(gaps, 7);
    expect(primary, 131);
    expect(reconstructed, 38);
  });

  test('Guild inference uses the same active values in Atlas and ranking', () async {
    final data = await AppData.load();
    final catalog = StudyCatalog(data);
    final guild = catalog.find('current:socialismo_guildista')!;
    final other = catalog.subjects.firstWhere(
      (s) => s.current != null && s.key != guild.key && s.coveredDimensions == 18,
    );
    final current = guild.current!;
    expect(guild.coveredDimensions, 11);
    expect(guild.displayAxes, guild.axes);
    expect(guild.displayTriangles, guild.triangles);
    final comparison = catalog.compare(guild, other)!;
    expect(comparison.sharedAxes, 7);
    expect(comparison.sharedTriads, 4);
    expect(comparison.coverage, closeTo(11 / 18, 1e-10));
    expect(comparison.supportsRanking, isTrue);
    expect(catalog.compare(other, guild)!.similarity, comparison.similarity);
    expect(catalog.related(other, limit: 3000).any((m) => m.subject.key == guild.key), isTrue);
    expect(EspectroNolanEngine.fromCurrent(current), isNull);

    List<BipolarDimensionScore> axesFor(double missing, {bool reverse = false}) => [
      for (final axis in data.twelveAxes.axes)
        BipolarDimensionScore(
          axisId: axis.id,
          label: axis.label,
          leftPole: axis.leftPole,
          rightPole: axis.rightPole,
          score: current.axes.containsKey(axis.id)
              ? current.axes[axis.id]!.mu * (reverse ? -1 : 1)
              : missing,
          standardError: 0.08,
          coverage: 1.0,
          answeredCount: 10,
          presentedCount: 10,
          tensionScore: 0.0,
        ),
    ];
    final triads = [
      for (final t in data.sixTriangles.categories)
        TriadDimensionScore(
          categoryId: t.id,
          label: t.label,
          vertices: t.subcategories,
          vertexScores: const [0, 0, 0],
          vertexSupport: const [.5, .5, .5],
          composition: current.triangles[t.id]?.mu ?? const [.2, .3, .5],
          engagement: .5,
          standardError: .08,
          coverage: 1.0,
          answeredCount: 12,
          presentedCount: 12,
          classification: 'Synthetic regression',
        ),
    ];
    CurrentCompatibility? rank(List<BipolarDimensionScore> axes, List<TriadDimensionScore> t) =>
        EspectroCompatibilityEngine.evaluate(catalog: data.catalog, axes: axes, triads: t)
            .ranked.where((m) => m.current.id == current.id).firstOrNull;
    final aligned = rank(axesFor(1), triads)!;
    final alteredGaps = rank(axesFor(-1), triads)!;
    expect(aligned.compatibilityPercent, closeTo(100, .01));
    expect(alteredGaps.compatibilityPercent, aligned.compatibilityPercent);
    expect(aligned.details, hasLength(11));
    expect(rank(axesFor(0, reverse: true), triads)!.compatibilityPercent,
        lessThan(aligned.compatibilityPercent));
    expect(rank(axesFor(0), const []), isNull);
    final manual = EspectroAtlasEngine.compareWithCurrent(
      current: current, userAxes: axesFor(0), userTriads: triads,
    );
    expect(manual.compatibilityPercent, closeTo(100, .01));
    expect(manual.nolanTarget, isNull);
    expect(manual.axisDeltas, hasLength(7));
    expect(manual.triadDeltas, hasLength(4));
  });
}
