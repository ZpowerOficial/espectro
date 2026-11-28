import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:politico/data/app_data.dart';
import 'package:politico/domain/models/study_models.dart';
import 'package:politico/domain/models/study_sources.dart';
import 'package:politico/domain/models/study_relations.dart';
import 'package:politico/ui/features/atlas/study_taxonomy.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  late AppData data;
  late StudyCatalog catalog;

  setUpAll(() async {
    data = await AppData.load();
    catalog = StudyCatalog(data);
  });

  group('Parliamentary Profiles and Nominal Roll-Call Audit', () {
    test('extended personalities contain 1404 documentary profiles without inferred positions', () {
      final extJson = jsonDecode(File('assets/data/personalities_extended.json').readAsStringSync()) as Map<String, dynamic>;
      final entries = (extJson['entries'] as List<dynamic>).cast<Map<String, dynamic>>();
      final parliamentarians = entries.where((e) {
        final category = e['category'] as String? ?? '';
        return category.contains('Parlamentar');
      }).toList();

      expect(parliamentarians.length, 1404);

      for (final p in parliamentarians) {
        expect(p['id'], isNotEmpty);
        expect(p['name'], contains('('));
        expect(p['origin'], startsWith('Brasil'));
        expect(p['spectrumId'], isNull);
        expect(p['quote'], isNull);
        expect(p['triangles'], isEmpty);

        final basis = p['editorialBasis'] as Map<String, dynamic>;
        expect(basis['evidenceTier'], 'tier2_institutional_record');
        expect(basis['dossierShard'], matches(RegExp(r'^shard_[0-9]{2}$')));

        final sourceUrls = (basis['sourceUrls'] as List<dynamic>).cast<String>();
        expect(sourceUrls, isNotEmpty);
        for (final url in sourceUrls) {
          expect(
            url.contains('camara.leg.br') || url.contains('senado.leg.br'),
            isTrue,
            reason: 'URL must point to official legislative portal: $url',
          );
        }

        // Missing coordinates are absent, never replaced by 0.0.
        final axes = (p['axes'] as Map<String, dynamic>).cast<String, num>();
        expect(axes, isEmpty);
        expect(basis['nativeMatchingEligible'], isFalse);
      }
    });

    test('documentary records remain searchable and cannot be compared', () async {
      final records = catalog.subjects.where(
        (s) => s.entry?.editorialBasis?.evidenceTier == 'tier2_institutional_record',
      ).toList();
      expect(records, hasLength(1404));
      final reference = catalog.subjects.firstWhere((s) => s.kind == 'current');
      for (final s in records) {
        expect(catalog.find(s.key), isNotNull);
        expect(s.coveredDimensions, 0);
        expect(s.spectrumId, isNull);
        expect(spectrumOf(s), isNull);
        expect(catalog.compare(s, reference), isNull);
        expect(relationsForStudy(s.key), isEmpty);
        final basis = s.entry!.editorialBasis!;
        final evidence = await data.loadDossierEvidence(
          s.key,
          shard: basis.dossierShard!,
          allowedSourceUrls: basis.sourceUrls,
        );
        expect(evidence, isEmpty);
      }
      final sample = records.firstWhere((s) => s.ideas.any(
        (text) => text.contains('Registro nominal:'),
      ));
      expect(sample.ideas.any((text) => text.contains('sessão ')), isTrue);
      expect(catalog.relatedForProfile(sample), isEmpty);
      final pending = records.where((s) => s.subtitle.contains('identidade em revisão'));
      expect(pending, hasLength(71));
      for (final s in pending) {
        expect(s.ideas.any((text) => text.contains('Registro nominal:')), isFalse);
      }
    });

    test('study sources include official legislative portals for Chamber and Senate', () {
      final camaraPortal = studySources.where((s) => s.url.contains('dadosabertos.camara.leg.br')).toList();
      expect(camaraPortal, isNotEmpty);
      expect(camaraPortal.first.title, contains('Câmara dos Deputados'));

      final senadoPortal = studySources.where((s) => s.url.contains('legis.senado.leg.br')).toList();
      expect(senadoPortal, isNotEmpty);
      expect(senadoPortal.first.title, contains('Senado Federal'));

      final bolsonaroProfile = studySources.where((s) => s.url == 'https://www.camara.leg.br/deputados/74847').toList();
      expect(bolsonaroProfile, isNotEmpty);
      expect(bolsonaroProfile.first.keys, contains('personality:jair_bolsonaro'));

      final gilsonProfile = studySources.where((s) => s.url == 'https://www.camara.leg.br/deputados/204365').toList();
      expect(gilsonProfile, isNotEmpty);
      expect(gilsonProfile.first.keys, contains('personality:gilson_marques'));
    });

    test('core politicians with legislative mandates link to official roll call records', () {
      final bolsonaro = catalog.find('personality:jair_bolsonaro')!;
      expect(bolsonaro.entry!.editorialBasis!.sourceUrls, contains('https://www.camara.leg.br/deputados/74847'));
      expect(bolsonaro.entry!.editorialBasis!.scope, contains('votações nominais'));

      final gilson = catalog.find('personality:gilson_marques')!;
      expect(gilson.entry!.editorialBasis!.sourceUrls, contains('https://www.camara.leg.br/deputados/204365'));
      expect(gilson.entry!.editorialBasis!.scope, contains('votações nominais'));
    });
  });
}
