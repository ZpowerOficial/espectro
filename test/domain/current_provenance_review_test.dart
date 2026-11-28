import 'package:flutter_test/flutter_test.dart';
import 'package:politico/data/app_data.dart';
import 'package:politico/domain/models/study_models.dart';
import 'package:politico/domain/models/political_models.dart';
import 'package:politico/domain/engine/compatibility_engine.dart';
import 'package:politico/domain/engine/atlas_and_nolan_engine.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('EP7c1 retains legacy data with explicit pending review', () async {
    final catalog = (await AppData.load()).catalog;
    expect(catalog.currents, hasLength(289));
    expect(catalog.hasPendingCoordinateReview, isTrue);
    var pending = 0;
    var primary = 0;
    var reconstructed = 0;
    var qualitative = 0;
    var gaps = 0;
    for (final current in catalog.currents) {
      final basis = current.editorialBasis!;
      expect(basis.coordinateReviewPending, isTrue, reason: current.id);
      expect(basis.empiricallyValidated, isFalse);
      if (current.id == 'socialismo_guildista') {
        expect(basis.nativeMatchingEligible, isFalse);
        expect(current.axes, isEmpty);
        expect(current.triangles, isEmpty);
        expect(basis.dimensionEvidence, hasLength(18));
        for (final evidence in basis.dimensionEvidence.values) {
          expect(evidence.hasDocumentedBasis, isFalse);
          expect(evidence.sourceUrls, isNotEmpty);
          expect(evidence.reconstructedAnswers, isEmpty);
          if (evidence.isQualitativeReview) {
            qualitative++;
          } else {
            expect(evidence.status, 'insufficient');
            gaps++;
          }
        }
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
    expect(qualitative, 16);
    expect(gaps, 2);
    expect(primary, 131);
    expect(reconstructed, 38);
  });

  test('Guild socialism has no numerical ranking or Nolan pin', () async {
    final data = await AppData.load();
    final catalog = StudyCatalog(data);
    final guild = catalog.find('current:socialismo_guildista')!;
    final other = catalog.subjects.firstWhere(
      (s) => s.current != null && s.key != guild.key && s.coveredDimensions >= 8,
    );
    expect(guild.coveredDimensions, 0);
    expect(catalog.compare(guild, other), isNull);
    expect(catalog.compare(other, guild), isNull);
    expect(catalog.related(guild), isEmpty);
    expect(catalog.related(other, limit: 3000).any((m) => m.subject.key == guild.key), isFalse);
    expect(EspectroNolanEngine.fromCurrent(guild.current!), isNull);
    final axes = <BipolarDimensionScore>[
      for (final axis in data.twelveAxes.axes)
        BipolarDimensionScore(
          axisId: axis.id,
          label: axis.label,
          leftPole: axis.leftPole,
          rightPole: axis.rightPole,
          score: 0.25,
          standardError: 0.08,
          coverage: 1.0,
          answeredCount: 10,
          presentedCount: 10,
          tensionScore: 0.0,
        ),
    ];
    final report = EspectroCompatibilityEngine.evaluate(
      catalog: data.catalog,
      axes: axes,
      triads: const [],
    );
    expect(report.ranked, isNotEmpty);
    expect(report.ranked.any((m) => m.current.id == guild.current!.id), isFalse);
    final comparison = EspectroAtlasEngine.compareWithCurrent(
      current: guild.current!,
      userAxes: axes,
      userTriads: const [],
    );
    expect(comparison.compatibilityPercent, isNull);
    expect(comparison.nolanTarget, isNull);
    expect(comparison.axisDeltas, isEmpty);
  });
}
