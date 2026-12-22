// UI-layer adapter between the existing visit list (VisitStore, built by the rule engine) and SharedStore.
// It only READS the engine's rows; it never changes the engine, its ordering or its logic.
import 'package:shared_preferences/shared_preferences.dart';
import '../shared_store/models.dart';
import '../shared_store/shared_store.dart';
import '../shared_store/shared_store_repository.dart';
import '../src/services/visit_store.dart';

/// Called once at start: loads saved data, mirrors the visit list, and seeds the demo patients on first run.
Future<void> bootstrapSharedStore(VisitStore vs) async {
  final prefs = await SharedPreferences.getInstance();
  final store = await SharedStore.init(LocalSharedStore(prefs));
  final ashas = <Asha>[
    for (final a in vs.ashas) Asha(a['asha_id'] as String, a['name'] as String, (a['villages'] as List).join(', ')),
  ];
  final patients = <String, Patient>{};
  final items = <ExistingVisitItem>[];
  for (final v in vs.all) {
    patients.putIfAbsent(v.memberId, () => Patient(v.memberId, v.name, v.village, v.ashaId));
    items.add(ExistingVisitItem(
        key: v.key, memberId: v.memberId, name: v.name, village: v.village, ashaId: v.ashaId, label: v.item, done: vs.done.contains(v.key)));
  }
  await store.mirrorExistingVisits(ashas, patients.values.toList(), items);
  if (!store.seeded) {
    // 8 demo patients: up to 3 from each of the first three ASHAs (3 + 3 + 2).
    final picks = <String>[];
    final take = [3, 3, 2];
    for (var i = 0; i < ashas.length && i < take.length; i++) {
      picks.addAll(patients.values.where((p) => p.ashaId == ashas[i].id).take(take[i]).map((p) => p.id));
    }
    await store.seedDemo(picks);
  }
}

/// The existing "mark visited" action calls this in addition to what it does today.
void shareVisitDone(VisitItem v) => SharedStore.maybeInstance?.markVisited(v.key);
