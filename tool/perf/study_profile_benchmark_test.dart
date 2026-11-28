import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:politico/data/app_data.dart';
import 'package:politico/domain/models/study_models.dart';

// The profile screen shows the global closest result, three per catalog kind,
// and the three lowest-ranked currents. Use the same projection in both runs.
List<StudyMatch> _profileMatches(StudyCatalog catalog, StudySubject subject) =>
    catalog.relatedForProfile(subject);

Map<String, Object?> _snapshot(StudyMatch match) {
  final affinity = match.twelveAxesAffinity;
  return <String, Object?>{
    'key': match.subject.key,
    'similarity': match.similarity,
    'sharedAxes': match.sharedAxes,
    'sharedTriads': match.sharedTriads,
    'coverage': match.coverage,
    'similarities': match.similarities,
    'differences': match.differences,
    'affinity': affinity == null ? null : <String, Object?>{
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
  test('EP4: profile navigation and exact shortlist snapshot', () async {
    final data = await AppData.load();
    final catalog = StudyCatalog(data);
    final profiles = <StudySubject>[
      ...catalog.subjects.where((s) => s.isCanonicalSubject && s.isCompleteProfile).take(6),
      ...catalog.subjects.where((s) => !s.isCanonicalSubject && s.isCompleteProfile).take(6),
    ];
    expect(profiles, hasLength(12));
    // Native VM measurements, not release or browser measurements. No personal data.
    final rssBefore = ProcessInfo.currentRss;
    int pass() {
      final timer = Stopwatch()..start();
      for (final profile in profiles) {
        final matches = _profileMatches(catalog, profile);
        expect(matches, isNotEmpty, reason: profile.key);
        expect(matches.length, lessThanOrEqualTo(22));
        // The UI reads affinity for the visible suggestions.
        for (final match in matches) {
          final affinity = match.twelveAxesAffinity;
          if (affinity != null) {
            expect(affinity.percent, inInclusiveRange(0.0, 100.0));
          }
        }
      }
      timer.stop();
      return timer.elapsedMicroseconds;
    }

    final coldUs = pass();
    final rssCold = ProcessInfo.currentRss;
    final warmUs = pass();
    final rssWarm = ProcessInfo.currentRss;
    stdout.writeln(
      'EP4 profiles=${profiles.length} subjects=${catalog.subjects.length} '
      'cold_us=$coldUs warm_us=$warmUs rss_before_bytes=$rssBefore '
      'rss_after_cold_bytes=$rssCold rss_after_warm_bytes=$rssWarm',
    );
    final output = File('build/espectro_perf/study_profile_snapshot.jsonl');
    await output.parent.create(recursive: true);
    final sink = output.openWrite();
    try {
      for (final profile in profiles) {
        final selected = _profileMatches(catalog, profile);
        for (final match in selected) {
          sink.writeln(jsonEncode(<String, Object?>{
            'source': profile.key,
            ..._snapshot(match),
          }));
        }
      }
    } finally {
      await sink.close();
    }
    stdout.writeln('EP4 snapshot=${output.path}');
  }, timeout: const Timeout(Duration(minutes: 10)));
}
