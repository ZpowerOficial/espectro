import 'dart:typed_data';

import 'package:flutter/services.dart' show CachingAssetBundle, rootBundle;
import 'package:flutter_test/flutter_test.dart';
import 'package:politico/data/app_data.dart';
import 'package:politico/domain/models/study_editorial_basis.dart';

class _RecordingBundle extends CachingAssetBundle {
  final Map<String, List<bool>> stringRequests = <String, List<bool>>{};
  final Map<String, int> byteReads = <String, int>{};
  String? failNext;
  String? corruptNext;

  @override
  Future<String> loadString(String key, {bool cache = true}) {
    stringRequests.putIfAbsent(key, () => <bool>[]).add(cache);
    return super.loadString(key, cache: cache);
  }

  @override
  Future<ByteData> load(String key) async {
    byteReads.update(key, (count) => count + 1, ifAbsent: () => 1);
    if (key == failNext) {
      failNext = null;
      throw StateError('Simulated missing asset: $key');
    }
    if (key == corruptNext) {
      corruptNext = null;
      // An opening brace alone is invalid JSON.
      return ByteData.sublistView(Uint8List.fromList(<int>[123]));
    }
    return rootBundle.load(key);
  }
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test(
    'catalog avoids raw string cache; dossier reads are shared and retryable',
    () async {
      final bundle = _RecordingBundle();
      final data = await AppData.load(bundle: bundle);
      expect(data.totalQuestionCount, 1104);
      expect(data.atlas.totalEntries, greaterThan(2000));
      expect(bundle.stringRequests.keys, containsAll(<String>[
        'assets/data/twelve_axes.json',
        'assets/data/six_triangles.json',
        'assets/data/ideological_currents.json',
        'assets/data/personalities_extended.json',
        'assets/data/study_relations_extended.json',
      ]));
      expect(
        bundle.stringRequests.values.expand((flags) => flags),
        everyElement(isFalse),
      );
      expect(
        bundle.stringRequests.keys.where(
          (key) => key.startsWith('assets/data/dossiers/'),
        ),
        isEmpty,
      );

      final sample = data.atlas.personalities.firstWhere(
        (entry) =>
            entry.editorialBasis?.evidenceTier == 'tier3_preliminary_curation' &&
            entry.editorialBasis?.dossierShard != null,
      );
      final basis = sample.editorialBasis!;
      final shard = basis.dossierShard!;
      final shardKey = 'assets/data/dossiers/$shard.json';

      Future<Map<String, StudyDimensionEvidence>> loadEvidence() =>
          data.loadDossierEvidence(
            'personality:${sample.id}',
            shard: shard,
            allowedSourceUrls: basis.sourceUrls,
          );

      // Missing optional shard: preserve the empty result, then retry.
      bundle.failNext = shardKey;
      expect(await loadEvidence(), isEmpty);
      expect(bundle.byteReads[shardKey], 1);

      // A corrupt shard still fails loudly, and its failed future is not cached.
      bundle.corruptNext = shardKey;
      await expectLater(loadEvidence(), throwsFormatException);
      expect(bundle.byteReads[shardKey], 2);

      // Two requests for the same shard must share a single successful read.
      final results = await Future.wait([
        loadEvidence(),
        loadEvidence(),
      ]);
      expect(bundle.byteReads[shardKey], 3);
      for (final result in results) {
        expect(result, hasLength(sample.axes.length + sample.triangles.length));
        expect(result.values.every((e) => e.status == 'unreviewed'), isTrue);
        expect(result.values.every((e) => !e.hasDocumentedBasis), isTrue);
      }
      expect(results[0].keys, orderedEquals(results[1].keys));

      // The parsed shard remains available without another asset load.
      expect((await loadEvidence()).keys, orderedEquals(results[0].keys));
      expect(bundle.byteReads[shardKey], 3);
      expect(bundle.stringRequests[shardKey], <bool>[false, false, false]);

      // Evidence validation must not be bypassed on a cache hit.
      await expectLater(
        data.loadDossierEvidence(
          'personality:${sample.id}',
          shard: shard,
          allowedSourceUrls: const <String>[],
        ),
        throwsFormatException,
      );
      expect(bundle.byteReads[shardKey], 3);
    },
  );
}
