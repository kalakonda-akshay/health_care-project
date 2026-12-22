import 'package:sahayak_app/shared_store/models.dart';
import 'package:sahayak_app/shared_store/shared_store.dart';
import 'package:sahayak_app/shared_store/shared_store_repository.dart';

/// In-memory repository: also proves a backend can be swapped in by implementing the same interface.
class MemoryRepo implements SharedStoreRepository {
  Map<String, dynamic>? data;
  @override
  Future<Map<String, dynamic>?> load() async => data == null ? null : Map<String, dynamic>.from(data!);
  @override
  Future<void> save(Map<String, dynamic> d) async => data = Map<String, dynamic>.from(d);
}

int _tick = 0;
DateTime fakeClock() => DateTime(2026, 12, 19, 10, 0).add(Duration(minutes: _tick++));

/// 2 ASHAs, 3 patients (2 demo), and a few engine-style visits.
Future<SharedStore> makeStore([MemoryRepo? repo]) async {
  final s = SharedStore(repo ?? MemoryRepo(), clock: fakeClock);
  await s.mirrorExistingVisits(
    const [Asha('A1', 'Sunaina Devi', 'Amrapur'), Asha('A2', 'Kalavati Kumari', 'Belwadi')],
    const [Patient('P1', 'Hemlata Manjhi', 'Amrapur', 'A1'), Patient('P2', 'Jamuna Kushwaha', 'Amrapur', 'A1'), Patient('P3', 'Rekha Devi', 'Belwadi', 'A2')],
    const [
      ExistingVisitItem(key: 'P1|ANC', memberId: 'P1', name: 'Hemlata Manjhi', village: 'Amrapur', ashaId: 'A1', label: 'ANC', done: false),
      ExistingVisitItem(key: 'P2|BP', memberId: 'P2', name: 'Jamuna Kushwaha', village: 'Amrapur', ashaId: 'A1', label: 'BP', done: false),
      ExistingVisitItem(key: 'P3|MUAC', memberId: 'P3', name: 'Rekha Devi', village: 'Belwadi', ashaId: 'A2', label: 'MUAC', done: false),
    ],
  );
  await s.seedDemo(['P1', 'P3']);
  return s;
}
