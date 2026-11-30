import 'package:flutter_test/flutter_test.dart';
import 'package:politico/data/app_data.dart';
import 'package:politico/domain/models/atlas_models.dart';
import 'package:politico/domain/models/study_models.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('lazy catalog keeps ordered subjects and qualified/raw lookup semantics',
      () async {
    final data = await AppData.load();
    final catalog = StudyCatalog(data);

    // Home path: currents and named highlights before full enumeration.
    final currents = catalog.currentSubjects;
    final highlight = catalog.find('personality:hannah_arendt');
    expect(highlight, isNotNull);
    expect(currents.map((s) => s.key),
        data.catalog.currents.map((c) => 'current:${c.id}'));

    final expectedKeys = [
      ...data.catalog.currents.map((c) => 'current:${c.id}'),
      for (final kind in AtlasKind.values)
        ...data.atlas.entriesFor(kind).map((e) => '${e.kind.name}:${e.id}'),
    ];
    final rawKeys = <String, String>{
      for (final c in data.catalog.currents) c.id: 'current:${c.id}',
      for (final kind in AtlasKind.values)
        for (final e in data.atlas.entriesFor(kind))
          e.id: '${e.kind.name}:${e.id}',
    };
    expect(catalog.subjects.map((s) => s.key), expectedKeys);
    expect(identical(highlight, catalog.find('personality:hannah_arendt')),
        isTrue);
    expect(identical(highlight,
        catalog.subjects.firstWhere((s) => s.key == highlight!.key)), isTrue);
    for (final subject in catalog.subjects) {
      expect(identical(subject, catalog.find(subject.key)), isTrue);
    }
    for (final entry in rawKeys.entries) {
      final key = expectedKeys.contains(entry.key) ? entry.key : entry.value;
      expect(catalog.find(entry.key)?.key, key);
    }
    expect(catalog.find('missing:__test__'), isNull);
    final second = StudyCatalog(data);
    expect(identical(second.subjects, catalog.subjects), isTrue);
    expect(identical(second.currentSubjects, currents), isTrue);

    // Lazy wrapping must not modify the underlying coordinates.
    for (final kind in AtlasKind.values) {
      for (final entry in data.atlas.entriesFor(kind)) {
        final actual = catalog.find('${entry.kind.name}:${entry.id}')!;
        expect(actual.axes, entry.axes);
        expect(actual.triangles, entry.triangles);
      }
    }
  });
}
