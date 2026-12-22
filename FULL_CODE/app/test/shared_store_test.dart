import 'package:flutter_test/flutter_test.dart';
import 'package:sahayak_app/shared_store/models.dart';
import 'package:sahayak_app/shared_store/shared_store.dart';
import 'helpers.dart';

void main() {
  test('seed + mirror: engine items appear for Admin, demo patients are flagged', () async {
    final s = await makeStore();
    expect(s.ashas.length, 2);
    expect(s.demoPatients.map((p) => p.id), ['P1', 'P3']);
    expect(s.statsFor('A1').pending, 2);
    expect(s.visitsOfAsha('A1').every((v) => v.source == VisitSource.existing), isTrue);
  });

  test('a) patient requests a visit -> ASHA list, Admin count, patient status', () async {
    final s = await makeStore();
    final before = s.statsFor('A1');
    var notified = 0;
    s.addListener(() => notified++);
    await s.requestVisit('P1');
    expect(notified, 1);
    expect(s.requestedVisitsFor('A1').length, 1); // shows in the ASHA visit list
    expect(s.requestedVisitsFor('A1').first.source, VisitSource.patientRequest);
    expect(s.statsFor('A1').pending, before.pending + 1); // Admin pending +1
    expect(s.statsFor('A1').openRequests, before.openRequests + 1);
    final r = s.requestsOfPatient('P1').first;
    expect(r.kind, RequestKind.requestVisit);
    expect(r.open, isTrue); // patient sees "Requested, waiting"
    expect(s.latestVisit('P1')!.isPending, isTrue);
    expect(s.alerts.any((a) => a.text.contains('Hemlata')), isTrue);
  });

  test('b) ASHA marks visited -> request done, patient sees time, Admin counts move', () async {
    final s = await makeStore();
    await s.requestVisit('P1');
    final id = s.requestedVisitsFor('A1').first.id;
    final before = s.statsFor('A1');
    await s.markVisited(id);
    final after = s.statsFor('A1');
    expect(after.visited, before.visited + 1);
    expect(after.pending, before.pending - 1);
    expect(after.lastActivity, isNotNull);
    expect(s.requestsOfPatient('P1').first.open, isFalse);
    expect(s.latestVisit('P1')!.visitedAt, isNotNull);
    expect(s.requestedVisitsFor('A1'), isEmpty);
  });

  test('b) the existing visit-list item (mirrored) can be marked visited too', () async {
    final s = await makeStore();
    await s.markVisited('P2|BP');
    expect(s.statsFor('A1').visited, 1);
    expect(s.statsFor('A1').pending, 1);
  });

  test('c) patient says visited: confirmed tick, and a mismatch while the ASHA has not marked', () async {
    final s = await makeStore();
    await s.requestVisit('P1');
    await s.reportVisited('P1');
    var st = s.statsFor('A1');
    expect(st.patientConfirmed, 1);
    expect(st.mismatches, 1);
    expect(s.alerts.any((a) => a.mismatch), isTrue);
    expect(s.latestVisit('P1')!.patientConfirmed, isTrue);
    // the ASHA then marks it: the mismatch goes away, the confirmed tick stays
    await s.markVisited(s.latestVisit('P1')!.id);
    st = s.statsFor('A1');
    expect(st.mismatches, 0);
    expect(st.patientConfirmed, 1);
    expect(s.alerts.any((a) => a.mismatch), isFalse);
  });

  test('c) if the ASHA already marked it, the patient confirmation is simply a tick (no mismatch)', () async {
    final s = await makeStore();
    await s.requestVisit('P1');
    await s.markVisited(s.latestVisit('P1')!.id);
    await s.reportVisited('P1');
    expect(s.statsFor('A1').mismatches, 0);
    expect(s.statsFor('A1').patientConfirmed, 1);
  });

  test('d) Admin message reaches the ASHA unread, newest first; opening marks read for Admin', () async {
    final s = await makeStore();
    await s.sendAdminMessage('A1', 'First');
    await s.sendAdminMessage('A1', 'Second');
    expect(s.unreadCount('A1'), 2);
    expect(s.unreadCount('A2'), 0); // only that ASHA
    expect(s.messagesFor('A1').first.text, 'Second');
    await s.markMessagesRead('A1');
    expect(s.unreadCount('A1'), 0);
    expect(s.messagesFor('A1').every((m) => m.readAt != null), isTrue);
  });

  test('e) mirroring is read-only and idempotent: running it twice adds nothing', () async {
    final s = await makeStore();
    final n = s.visitsOfAsha('A1').length;
    await s.markVisited('P1|ANC');
    await s.mirrorExistingVisits(s.ashas, [], const [
      ExistingVisitItem(key: 'P1|ANC', memberId: 'P1', name: 'x', village: 'x', ashaId: 'A1', label: 'ANC', done: false),
    ]);
    expect(s.visitsOfAsha('A1').length, n);
    expect(s.statsFor('A1').visited, 1); // not reset to pending
  });

  test('persistence: after a restart the data is still there', () async {
    final repo = MemoryRepo();
    final s = await makeStore(repo);
    await s.requestVisit('P1');
    await s.reportVisited('P1');
    await s.sendAdminMessage('A1', 'Hello');
    await s.selectPatient('P3');
    final s2 = SharedStore(repo, clock: fakeClock); // a new process
    await s2.load();
    expect(s2.ashas.length, 2);
    expect(s2.statsFor('A1').pending, 3);
    expect(s2.statsFor('A1').mismatches, 1);
    expect(s2.requestsOfPatient('P1').length, 2);
    expect(s2.messagesFor('A1').single.text, 'Hello');
    expect(s2.unreadCount('A1'), 1);
    expect(s2.currentPatientId, 'P3');
    expect(s2.seeded, isTrue);
  });
}
