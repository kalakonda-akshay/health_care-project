// ONE store behind every role screen (Patient, ASHA, Admin). Screens only read from here and rebuild when it notifies.
// Every change goes through a method below: update state -> persist -> notifyListeners().
import 'package:flutter/foundation.dart';
import 'models.dart';
import 'shared_store_repository.dart';

class SharedStore extends ChangeNotifier {
  static SharedStore? _instance;
  static SharedStore? get maybeInstance => _instance;
  static SharedStore get instance => _instance!;
  static set instance(SharedStore s) => _instance = s;

  /// Creates the singleton and loads what was saved.
  static Future<SharedStore> init(SharedStoreRepository repo, {DateTime Function()? clock}) async {
    final s = SharedStore(repo, clock: clock);
    await s.load();
    _instance = s;
    return s;
  }

  final SharedStoreRepository _repo;
  final DateTime Function() _now;
  SharedStore(this._repo, {DateTime Function()? clock}) : _now = clock ?? DateTime.now;

  final Map<String, Asha> _ashas = {};
  final Map<String, Patient> _patients = {};
  final Map<String, Visit> _visits = {};
  final List<PatientRequest> _requests = [];
  final List<AdminMessage> _messages = [];
  int _seq = 0;
  bool seeded = false;
  String? currentPatientId;

  // ------------------------------------------------------------------ reading (screens use only these)
  List<Asha> get ashas => _ashas.values.toList();
  List<Patient> get demoPatients => _patients.values.where((p) => p.demo).toList();
  Asha? asha(String id) => _ashas[id];
  Patient? patient(String id) => _patients[id];
  Asha? ashaOfPatient(String patientId) {
    final p = _patients[patientId];
    return p == null ? null : _ashas[p.ashaId];
  }

  List<Visit> visitsOfPatient(String patientId) => _visits.values.where((v) => v.patientId == patientId).toList();

  /// Newest activity first, so "latest visit" is the one touched last.
  Visit? latestVisit(String patientId) {
    final l = visitsOfPatient(patientId);
    if (l.isEmpty) return null;
    l.sort((a, b) {
      final c = a.activityAt.compareTo(b.activityAt);
      return c != 0 ? c : a.seq.compareTo(b.seq);
    });
    return l.last;
  }

  List<PatientRequest> requestsOfPatient(String patientId) =>
      _requests.where((r) => r.patientId == patientId).toList().reversed.toList(); // newest first

  /// Every visit of one ASHA: patient requests first, then pending, then visited (newest first inside each).
  List<Visit> visitsOfAsha(String ashaId) {
    final l = _visits.values.where((v) => v.ashaId == ashaId).toList();
    int rank(Visit v) => v.isPending ? (v.source == VisitSource.patientRequest ? 0 : 1) : 2;
    l.sort((a, b) {
      final c = rank(a).compareTo(rank(b));
      if (c != 0) return c;
      final t = b.activityAt.compareTo(a.activityAt);
      return t != 0 ? t : b.seq.compareTo(a.seq);
    });
    return l;
  }

  /// Visits the patients asked for and the ASHA has not done yet (shown inside the ASHA visit list).
  List<Visit> requestedVisitsFor(String ashaId) =>
      visitsOfAsha(ashaId).where((v) => v.isPending && v.source == VisitSource.patientRequest).toList();

  bool isMismatch(Visit v) => v.patientConfirmed && v.isPending;

  AshaStats statsFor(String ashaId) {
    var visited = 0, pending = 0, confirmed = 0, mismatches = 0;
    DateTime? last;
    for (final v in _visits.values.where((v) => v.ashaId == ashaId)) {
      if (v.isPending) {
        pending++;
      } else {
        visited++;
        if (v.visitedAt != null && (last == null || v.visitedAt!.isAfter(last))) last = v.visitedAt;
      }
      if (v.patientConfirmed) confirmed++;
      if (isMismatch(v)) mismatches++;
    }
    final open = _requests.where((r) => r.ashaId == ashaId && r.kind == RequestKind.requestVisit && r.open).length;
    return AshaStats(visited, pending, open, confirmed, mismatches, last);
  }

  /// New patient requests and mismatches, newest first (aggregates only, no conversations).
  List<AlertItem> get alerts {
    final out = <AlertItem>[];
    for (final r in _requests) {
      final p = _patients[r.patientId];
      final a = _ashas[r.ashaId];
      if (p == null) continue;
      if (r.kind == RequestKind.requestVisit && r.open) {
        out.add(AlertItem(r.ashaId, '${p.name} asked ${a?.name ?? 'the ASHA'} for a visit', r.createdAt));
      }
      if (r.kind == RequestKind.reportVisited && r.open) {
        final v = r.visitId == null ? null : _visits[r.visitId];
        if (v != null && isMismatch(v)) {
          out.add(AlertItem(r.ashaId, 'Patient says visited, ASHA has not marked: ${p.name} (${a?.name ?? ''})', r.createdAt, mismatch: true));
        }
      }
    }
    out.sort((a, b) => b.at.compareTo(a.at));
    return out;
  }

  List<AdminMessage> messagesFor(String ashaId) =>
      _messages.where((m) => m.ashaId == ashaId).toList()..sort((a, b) => b.createdAt.compareTo(a.createdAt));
  int unreadCount(String ashaId) => _messages.where((m) => m.ashaId == ashaId && m.unread).length;

  // ------------------------------------------------------------------ changing (each = update -> persist -> notify)
  Future<void> selectPatient(String patientId) async {
    currentPatientId = patientId;
    await _commit();
  }

  /// (a) Patient taps "Request ASHA visit".
  Future<void> requestVisit(String patientId) async {
    final p = _patients[patientId];
    if (p == null) return;
    final now = _now();
    final seq = ++_seq;
    final visit = Visit(
        id: 'req-${now.microsecondsSinceEpoch}-$seq',
        patientId: patientId,
        ashaId: p.ashaId,
        source: VisitSource.patientRequest,
        createdAt: now,
        seq: seq,
        label: 'Visit requested by patient');
    _visits[visit.id] = visit;
    _requests.add(PatientRequest(
        id: 'pr-${now.microsecondsSinceEpoch}-$seq',
        patientId: patientId,
        ashaId: p.ashaId,
        kind: RequestKind.requestVisit,
        createdAt: now,
        visitId: visit.id));
    await _commit();
  }

  /// (c) Patient taps "ASHA has visited me".
  Future<void> reportVisited(String patientId) async {
    final p = _patients[patientId];
    if (p == null) return;
    final now = _now();
    final seq = ++_seq;
    final latest = latestVisit(patientId);
    latest?.patientConfirmed = true;
    final done = latest != null && !latest.isPending; // the ASHA already marked it: nothing is waiting
    _requests.add(PatientRequest(
        id: 'pr-${now.microsecondsSinceEpoch}-$seq',
        patientId: patientId,
        ashaId: p.ashaId,
        kind: RequestKind.reportVisited,
        createdAt: now,
        visitId: latest?.id,
        open: !done,
        doneAt: done ? now : null));
    await _commit();
  }

  /// (b) The ASHA marks a visit visited (the existing action calls this too).
  Future<void> markVisited(String visitId) async {
    final v = _visits[visitId];
    if (v == null || !v.isPending) return;
    final now = _now();
    v.status = VisitStatus.visited;
    v.visitedAt = now;
    for (final r in _requests.where((r) => r.patientId == v.patientId && r.open)) {
      r.open = false;
      r.doneAt = now;
    }
    await _commit();
  }

  Future<void> sendAdminMessage(String ashaId, String text) async {
    final t = text.trim();
    if (t.isEmpty || !_ashas.containsKey(ashaId)) return;
    final now = _now();
    _messages.add(AdminMessage(id: 'msg-${now.microsecondsSinceEpoch}-${++_seq}', ashaId: ashaId, text: t, createdAt: now));
    await _commit();
  }

  Future<void> markMessagesRead(String ashaId) async {
    final now = _now();
    var any = false;
    for (final m in _messages.where((m) => m.ashaId == ashaId && m.unread)) {
      m.readAt = now;
      any = true;
    }
    if (any) await _commit();
  }

  /// Read-only copy of the rule engine's visit list, so Admin can see it. Never changes the engine; only adds what is missing.
  Future<void> mirrorExistingVisits(List<Asha> ashas, List<Patient> patients, List<ExistingVisitItem> items) async {
    var changed = false;
    for (final a in ashas) {
      if (!_ashas.containsKey(a.id)) {
        _ashas[a.id] = a;
        changed = true;
      }
    }
    for (final p in patients) {
      if (!_patients.containsKey(p.id)) {
        _patients[p.id] = p;
        changed = true;
      }
    }
    for (final it in items) {
      if (_visits.containsKey(it.key)) continue;
      _visits[it.key] = Visit(
          id: it.key,
          patientId: it.memberId,
          ashaId: it.ashaId,
          source: VisitSource.existing,
          createdAt: DateTime.fromMillisecondsSinceEpoch(0), // older than anything created in the app
          seq: ++_seq,
          label: it.label,
          status: it.done ? VisitStatus.visited : VisitStatus.pending);
      changed = true;
    }
    if (changed) await _commit();
  }

  /// First run only: mark the given patients as the demo patients (shown as "Demo data").
  Future<void> seedDemo(List<String> demoPatientIds) async {
    if (seeded) return;
    for (final id in demoPatientIds) {
      final p = _patients[id];
      if (p != null) _patients[id] = Patient(p.id, p.name, p.village, p.ashaId, demo: true);
    }
    seeded = true;
    currentPatientId ??= demoPatientIds.isEmpty ? null : demoPatientIds.first;
    await _commit();
  }

  // ------------------------------------------------------------------ storage
  Future<void> _commit() async {
    await _repo.save(_toJson());
    notifyListeners();
  }

  Future<void> load() async {
    final j = await _repo.load();
    if (j == null) return;
    _ashas
      ..clear()
      ..addEntries((j['ashas'] as List).map((e) => Asha.fromJson(e as Map<String, dynamic>)).map((a) => MapEntry(a.id, a)));
    _patients
      ..clear()
      ..addEntries((j['patients'] as List).map((e) => Patient.fromJson(e as Map<String, dynamic>)).map((p) => MapEntry(p.id, p)));
    _visits
      ..clear()
      ..addEntries((j['visits'] as List).map((e) => Visit.fromJson(e as Map<String, dynamic>)).map((v) => MapEntry(v.id, v)));
    _requests
      ..clear()
      ..addAll((j['requests'] as List).map((e) => PatientRequest.fromJson(e as Map<String, dynamic>)));
    _messages
      ..clear()
      ..addAll((j['messages'] as List).map((e) => AdminMessage.fromJson(e as Map<String, dynamic>)));
    _seq = (j['seq'] ?? 0) as int;
    seeded = (j['seeded'] ?? false) as bool;
    currentPatientId = j['currentPatientId'] as String?;
    notifyListeners();
  }

  Map<String, dynamic> _toJson() => {
        'ashas': _ashas.values.map((a) => a.toJson()).toList(),
        'patients': _patients.values.map((p) => p.toJson()).toList(),
        'visits': _visits.values.map((v) => v.toJson()).toList(),
        'requests': _requests.map((r) => r.toJson()).toList(),
        'messages': _messages.map((m) => m.toJson()).toList(),
        'seq': _seq,
        'seeded': seeded,
        'currentPatientId': currentPatientId,
      };
}
