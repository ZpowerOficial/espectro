import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:politico/data/app_data.dart';
import 'package:politico/domain/models/atlas_models.dart';
import 'package:politico/domain/models/political_models.dart';
import 'package:politico/domain/models/study_editorial_basis.dart';
import 'package:politico/domain/models/study_models.dart';

Map<String, Object?> _evidenceProjection(StudyDimensionEvidence value) =>
    <String, Object?>{
      'status': value.status,
      'locator': value.locator,
      'rationale': value.rationale,
      'sourceUrls': value.sourceUrls,
      'reconstructedAnswers': <Object?>[
        for (final answer in value.reconstructedAnswers)
          <String, Object?>{
            'questionUid': answer.questionUid,
            'statement': answer.statement,
            'answer': answer.answer,
            'rationale': answer.rationale,
          },
      ],
    };

Map<String, Object?>? _basisProjection(StudyEditorialBasis? value) {
  if (value == null) {
    return null;
  }
  return <String, Object?>{
    'reviewedAt': value.reviewedAt,
    'scope': value.scope,
    'coordinateMethod': value.coordinateMethod,
    'limitations': value.limitations,
    'sourceUrls': value.sourceUrls,
    'empiricallyValidated': value.empiricallyValidated,
    'sourceTitles': value.sourceTitles,
    'nativeMatchingEligible': value.nativeMatchingEligible,
    'classificationNote': value.classificationNote,
    'sourceMetadata': value.sourceMetadata,
    'evidenceTier': value.evidenceTier,
    'dossierShard': value.dossierShard,
    'dimensionEvidence': <String, Object?>{
      for (final entry in value.dimensionEvidence.entries)
        entry.key: _evidenceProjection(entry.value),
    },
  };
}

Map<String, Object?> _currentProjection(IdeologicalCurrent value) =>
    <String, Object?>{
      'id': value.id,
      'name': value.name,
      'family': value.family,
      'summary': value.summary,
      'keyIdeas': value.keyIdeas,
      'spectrumId': value.spectrumId,
      'editorialBasis': _basisProjection(value.editorialBasis),
      'axes': <String, Object?>{
        for (final entry in value.axes.entries)
          entry.key: <String, Object?>{
            'mu': entry.value.mu,
            'sigma': entry.value.sigma,
            'relevance': entry.value.relevance,
            'note': entry.value.note,
          },
      },
      'triangles': <String, Object?>{
        for (final entry in value.triangles.entries)
          entry.key.toString(): <String, Object?>{
            'mu': entry.value.mu,
            'sigma': entry.value.sigma,
            'relevance': entry.value.relevance,
            'note': entry.value.note,
          },
      },
    };

Map<String, Object?> _entryProjection(AtlasEntry value) => <String, Object?>{
  'id': value.id,
  'kind': value.kind.name,
  'name': value.name,
  'subtitle': value.subtitle,
  'category': value.category,
  'era': value.era,
  'origin': value.origin,
  'summary': value.summary,
  'highlights': value.highlights,
  'quote': value.quote,
  'axes': value.axes,
  'triangles': <String, Object?>{
    for (final entry in value.triangles.entries)
      entry.key.toString(): entry.value,
  },
  'spectrumId': value.spectrumId,
  'editorialBasis': _basisProjection(value.editorialBasis),
  'coordinateNotes': value.coordinateNotes,
  'compositionNotes': <String, Object?>{
    for (final entry in value.compositionNotes.entries)
      entry.key.toString(): entry.value,
  },
  'photoUrl': value.photoUrl,
};

Map<String, Object?> _subjectProjection(StudySubject value) =>
    <String, Object?>{
      'key': value.key,
      'name': value.name,
      'kind': value.kind,
      'kindLabel': value.kindLabel,
      'subtitle': value.subtitle,
      'summary': value.summary,
      'family': value.family,
      'spectrumId': value.spectrumId,
      'axes': value.axes,
      'triangles': <String, Object?>{
        for (final entry in value.triangles.entries)
          entry.key.toString(): entry.value,
      },
      'ideas': value.ideas,
      'photoUrl': value.photoUrl,
    };

Object? _ordered(Object? value) {
  if (value is Map<String, Object?>) {
    final keys = value.keys.toList()..sort();
    return <String, Object?>{for (final key in keys) key: _ordered(value[key])};
  }
  if (value is List<Object?>) {
    return value.map(_ordered).toList();
  }
  return value;
}

String _signature(Object? value) {
  var hash = 0x811c9dc5;
  for (final byte in utf8.encode(jsonEncode(_ordered(value)))) {
    hash = ((hash ^ byte) * 0x01000193) & 0xffffffff;
  }
  return hash.toRadixString(16).padLeft(8, '0');
}

Map<String, Object?> _snapshot(AppData data, StudyCatalog catalog) {
  final relatedKeys = <String>[
    'personality:bell_hooks',
    'personality:david_lloyd_george',
    'personality:fernando_dueire_pe',
    'personality:iza_arruda_pe',
    'personality:laozi',
    'personality:matheus_noronha_ce',
    'personality:pedro_westphalen_rs',
    'personality:sheridan_rr',
    'current:sarvodaya',
    'country:venezuela_chavez',
    'party:social_democratic_workers_russia',
    'book:a_politica_aristoteles',
  ];
  final related = <String, Object?>{};
  for (final key in relatedKeys) {
    final subject = catalog.find(key);
    if (subject == null) {
      throw StateError('Missing sample subject: $key');
    }
    related[key] = <Object?>[
      for (final match in catalog.related(
        subject,
        limit: catalog.subjects.length,
      ))
        <String, Object?>{
          'key': match.subject.key,
          'similarity': match.similarity,
          'sharedAxes': match.sharedAxes,
          'sharedTriads': match.sharedTriads,
          'coverage': match.coverage,
          'similarities': match.similarities,
          'differences': match.differences,
          'affinity': match.twelveAxesAffinity == null
              ? null
              : <String, Object?>{
                  'percent': match.twelveAxesAffinity!.percent,
                  'rawPercent': match.twelveAxesAffinity!.rawPercent,
                  'axisSimilarity': match.twelveAxesAffinity!.axisSimilarity,
                  'directionSimilarity':
                      match.twelveAxesAffinity!.directionSimilarity,
                  'magnitudeSimilarity':
                      match.twelveAxesAffinity!.magnitudeSimilarity,
                  'outlierSimilarity':
                      match.twelveAxesAffinity!.outlierSimilarity,
                  'sharedAxes': match.twelveAxesAffinity!.sharedAxes,
                  'coverage': match.twelveAxesAffinity!.coverage,
                  'maxDifferenceAxis':
                      match.twelveAxesAffinity!.maxDifferenceAxis,
                  'maxDifference': match.twelveAxesAffinity!.maxDifference,
                },
        },
    ];
  }
  return <String, Object?>{
    'questions': <String, Object?>{
      'total': data.totalQuestionCount,
      'uids': data.questionByUid.keys.toList()..sort(),
    },
    'currents': data.catalog.currents.map(_currentProjection).toList(),
    'atlas': <String, Object?>{
      for (final kind in AtlasKind.values)
        kind.name: data.atlas.entriesFor(kind).map(_entryProjection).toList(),
    },
    'portraits': <String, Object?>{
      for (final entry in data.portraits.entries)
        entry.key: entry.value.assetPath,
    },
    'subjects': catalog.subjects.map(_subjectProjection).toList(),
    'families': catalog.families,
    'search': <String, Object?>{
      for (final query in <String>[
        'platao',
        'socialismo democratico',
        'ancap',
        'EUA',
        'liberdade individual',
      ])
        query: catalog.search(query).map((subject) => subject.key).toList(),
    },
    'related': related,
  };
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('EP5D: AppData JSON and Pack model hydration are equivalent', () async {
    final mode = Platform.environment['EP5D_MODE'] ?? 'json';
    if (mode != 'json' && mode != 'pack') {
      throw StateError('EP5D_MODE must be json or pack, got $mode');
    }
    final before = ProcessInfo.currentRss;
    final loadWatch = Stopwatch()..start();
    final AppData data = mode == 'pack'
        ? await AppData.load(
            catalogPack: File('build/espectro_perf/ep5/catalog.epack')
                .readAsBytesSync(),
          )
        : await AppData.load();
    loadWatch.stop();
    final afterLoad = ProcessInfo.currentRss;

    final catalogWatch = Stopwatch()..start();
    final studyCatalog = StudyCatalog(data);
    catalogWatch.stop();
    final afterCatalog = ProcessInfo.currentRss;

    final rankingWatch = Stopwatch()..start();
    final snapshot = _snapshot(data, studyCatalog);
    rankingWatch.stop();
    final afterRanking = ProcessInfo.currentRss;

    final atlasEntries = data.atlas.totalEntries;
    final result = <String, Object?>{
      'mode': mode,
      'load_ms': loadWatch.elapsedMicroseconds / 1000,
      'study_catalog_ms': catalogWatch.elapsedMicroseconds / 1000,
      'ranking_snapshot_ms': rankingWatch.elapsedMicroseconds / 1000,
      'questions': data.totalQuestionCount,
      'currents': data.catalog.currents.length,
      'atlas_entries': atlasEntries,
      'subjects': studyCatalog.subjects.length,
      'rss_before_bytes': before,
      'rss_after_load_bytes': afterLoad,
      'rss_after_catalog_bytes': afterCatalog,
      'rss_after_ranking_bytes': afterRanking,
      'signature': _signature(snapshot),
    };
    // Keep the complete snapshot live through signature calculation, then
    // emit only the compact report to avoid polluting the benchmark output.
    stdout.writeln('EP5D RESULT ${jsonEncode(result)}');
    expect(data.totalQuestionCount, 1104);
    expect(data.atlas.totalEntries, greaterThan(2500));
    expect(data.catalog.currents, isNotEmpty);
    expect(studyCatalog.subjects.length, greaterThan(2500));
  });
}
