// Plain data models for the role dashboards. Every role screen reads these from SharedStore; nothing is kept in widget state.
class Asha {
  final String id, name, village;
  const Asha(this.id, this.name, this.village);
  Map<String, dynamic> toJson() => {'id': id, 'name': name, 'village': village};
  factory Asha.fromJson(Map<String, dynamic> j) => Asha(j['id'] as String, j['name'] as String, j['village'] as String);
}

class Patient {
  final String id, name, village, ashaId;
  final bool demo; // one of the seeded demo patients (the Patient role can pick only these)
  const Patient(this.id, this.name, this.village, this.ashaId, {this.demo = false});
  Map<String, dynamic> toJson() => {'id': id, 'name': name, 'village': village, 'ashaId': ashaId, 'demo': demo};
  factory Patient.fromJson(Map<String, dynamic> j) =>
      Patient(j['id'] as String, j['name'] as String, j['village'] as String, j['ashaId'] as String, demo: (j['demo'] ?? false) as bool);
}

enum VisitStatus { pending, visited }

enum VisitSource { existing, patientRequest }

class Visit {
  final String id, patientId, ashaId;
  final VisitSource source;
  final DateTime createdAt;
  final int seq; // creation order, breaks ties when two visits share a time
  final String label; // what the visit is for (the engine's item, or "Patient requested visit")
  VisitStatus status;
  DateTime? visitedAt;
  bool patientConfirmed;
  Visit({
    required this.id,
    required this.patientId,
    required this.ashaId,
    required this.source,
    required this.createdAt,
    required this.seq,
    this.label = '',
    this.status = VisitStatus.pending,
    this.visitedAt,
    this.patientConfirmed = false,
  });
  DateTime get activityAt => visitedAt ?? createdAt;
  bool get isPending => status == VisitStatus.pending;
  Map<String, dynamic> toJson() => {
        'id': id,
        'patientId': patientId,
        'ashaId': ashaId,
        'source': source == VisitSource.existing ? 'existing' : 'patient_request',
        'createdAt': createdAt.millisecondsSinceEpoch,
        'seq': seq,
        'label': label,
        'status': isPending ? 'pending' : 'visited',
        'visitedAt': visitedAt?.millisecondsSinceEpoch,
        'patientConfirmed': patientConfirmed,
      };
  factory Visit.fromJson(Map<String, dynamic> j) => Visit(
        id: j['id'] as String,
        patientId: j['patientId'] as String,
        ashaId: j['ashaId'] as String,
        source: j['source'] == 'patient_request' ? VisitSource.patientRequest : VisitSource.existing,
        createdAt: DateTime.fromMillisecondsSinceEpoch(j['createdAt'] as int),
        seq: j['seq'] as int,
        label: (j['label'] ?? '') as String,
        status: j['status'] == 'visited' ? VisitStatus.visited : VisitStatus.pending,
        visitedAt: j['visitedAt'] == null ? null : DateTime.fromMillisecondsSinceEpoch(j['visitedAt'] as int),
        patientConfirmed: (j['patientConfirmed'] ?? false) as bool,
      );
}

enum RequestKind { requestVisit, reportVisited }

class PatientRequest {
  final String id, patientId, ashaId;
  final RequestKind kind;
  final DateTime createdAt;
  final String? visitId; // the visit this request created or confirmed
  bool open;
  DateTime? doneAt;
  PatientRequest({
    required this.id,
    required this.patientId,
    required this.ashaId,
    required this.kind,
    required this.createdAt,
    this.visitId,
    this.open = true,
    this.doneAt,
  });
  Map<String, dynamic> toJson() => {
        'id': id,
        'patientId': patientId,
        'ashaId': ashaId,
        'kind': kind == RequestKind.requestVisit ? 'request_visit' : 'report_visited',
        'createdAt': createdAt.millisecondsSinceEpoch,
        'visitId': visitId,
        'status': open ? 'open' : 'done',
        'doneAt': doneAt?.millisecondsSinceEpoch,
      };
  factory PatientRequest.fromJson(Map<String, dynamic> j) => PatientRequest(
        id: j['id'] as String,
        patientId: j['patientId'] as String,
        ashaId: j['ashaId'] as String,
        kind: j['kind'] == 'report_visited' ? RequestKind.reportVisited : RequestKind.requestVisit,
        createdAt: DateTime.fromMillisecondsSinceEpoch(j['createdAt'] as int),
        visitId: j['visitId'] as String?,
        open: j['status'] != 'done',
        doneAt: j['doneAt'] == null ? null : DateTime.fromMillisecondsSinceEpoch(j['doneAt'] as int),
      );
}

class AdminMessage {
  final String id, ashaId, text;
  final DateTime createdAt;
  DateTime? readAt;
  AdminMessage({required this.id, required this.ashaId, required this.text, required this.createdAt, this.readAt});
  bool get unread => readAt == null;
  Map<String, dynamic> toJson() =>
      {'id': id, 'ashaId': ashaId, 'text': text, 'createdAt': createdAt.millisecondsSinceEpoch, 'readAt': readAt?.millisecondsSinceEpoch};
  factory AdminMessage.fromJson(Map<String, dynamic> j) => AdminMessage(
        id: j['id'] as String,
        ashaId: j['ashaId'] as String,
        text: j['text'] as String,
        createdAt: DateTime.fromMillisecondsSinceEpoch(j['createdAt'] as int),
        readAt: j['readAt'] == null ? null : DateTime.fromMillisecondsSinceEpoch(j['readAt'] as int),
      );
}

/// One row of the visit list as the rule engine produced it, handed to SharedStore.mirrorExistingVisits (read-only copy).
class ExistingVisitItem {
  final String key, memberId, name, village, ashaId, label;
  final bool done;
  const ExistingVisitItem({
    required this.key,
    required this.memberId,
    required this.name,
    required this.village,
    required this.ashaId,
    required this.label,
    required this.done,
  });
}

/// Counts shown for one ASHA on the Admin screen.
class AshaStats {
  final int visited, pending, openRequests, patientConfirmed, mismatches;
  final DateTime? lastActivity;
  const AshaStats(this.visited, this.pending, this.openRequests, this.patientConfirmed, this.mismatches, this.lastActivity);
}

class AlertItem {
  final String ashaId, text;
  final DateTime at;
  final bool mismatch;
  const AlertItem(this.ashaId, this.text, this.at, {this.mismatch = false});
}
