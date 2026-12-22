// Local sync queue: referrals, referral decisions, feedback and visit updates wait here until a connection exists.
// APPEND-ONLY: every event has a unique id and a timestamp and is never edited or overwritten (only its delivery status moves
// queued -> retry -> sent), so a retry can never create a duplicate and two workers' offline records never overwrite each other.
// Sync is SIMULATED (this prototype has no server): "Sync now" marks the items as sent, with retry + backoff when the
// "bad network" switch is on.
import 'dart:convert';
import 'dart:math' as math;
import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';

class QueueItem {
  final String id, kind, title, detail, createdAt, protocol;
  final String? refId; // the event this one is about (e.g. the referral a decision belongs to)
  String status; // queued | retry | sent
  String? sentAt;
  int attempts;
  String? nextRetryAt;
  QueueItem(this.id, this.kind, this.title, this.detail, this.createdAt,
      {this.status = 'queued', this.sentAt, this.refId, this.protocol = '', this.attempts = 0, this.nextRetryAt});
  Map<String, dynamic> toJson() => {
        'id': id, 'kind': kind, 'title': title, 'detail': detail, 'createdAt': createdAt, 'status': status, 'sentAt': sentAt,
        'refId': refId, 'protocol': protocol, 'attempts': attempts, 'nextRetryAt': nextRetryAt,
      };
  factory QueueItem.fromJson(Map<String, dynamic> j) => QueueItem(j['id'], j['kind'], j['title'], j['detail'], j['createdAt'],
      status: j['status'] ?? 'queued', sentAt: j['sentAt'], refId: j['refId'], protocol: j['protocol'] ?? '',
      attempts: j['attempts'] ?? 0, nextRetryAt: j['nextRetryAt']);
}

class SyncQueue extends ChangeNotifier {
  static const _key = 'sync_queue_v1';
  final SharedPreferences _prefs;
  final List<QueueItem> items = [];
  final Set<String> _ids = {};
  bool flaky = false; // demo switch: the first two delivery attempts of every item fail
  String protocol = ''; // protocol version stamped on every new event
  final math.Random _rnd = math.Random();

  SyncQueue(this._prefs) {
    final raw = _prefs.getString(_key);
    if (raw != null) {
      for (final e in (jsonDecode(raw) as List)) {
        final it = QueueItem.fromJson(e as Map<String, dynamic>);
        if (_ids.add(it.id)) items.add(it);
      }
    }
  }
  void setFlaky(bool v) {
    flaky = v;
    notifyListeners();
  }

  int get pending => items.where((i) => i.status != 'sent').length;

  Future<void> _save() => _prefs.setString(_key, jsonEncode(items.map((e) => e.toJson()).toList()));

  String _newId() => '${DateTime.now().microsecondsSinceEpoch.toRadixString(36)}-${_rnd.nextInt(1 << 32).toRadixString(36)}';

  /// Appends one event and returns its id. An id that already exists is ignored (idempotent).
  Future<String> add(String kind, String title, String detail, {String? refId, String? id}) async {
    final eid = id ?? _newId();
    if (!_ids.add(eid)) return eid;
    items.insert(0, QueueItem(eid, kind, title, detail, DateTime.now().toIso8601String(), refId: refId, protocol: protocol));
    notifyListeners();
    await _save();
    return eid;
  }

  /// Simulated sync: delivers every item whose retry time has come. With the bad-network switch on, the first two attempts
  /// of each item fail and are retried later (5 s, then 10 s ...), so a partial upload resumes where it stopped.
  Future<int> syncNow() async {
    var n = 0;
    final now = DateTime.now();
    for (final i in items.reversed) {
      if (i.status == 'sent') continue;
      if (i.nextRetryAt != null && DateTime.parse(i.nextRetryAt!).isAfter(now)) continue;
      i.attempts++;
      if (flaky && i.attempts <= 2) {
        i.status = 'retry';
        i.nextRetryAt = now.add(Duration(seconds: 5 * (1 << (i.attempts - 1)))).toIso8601String();
      } else {
        i.status = 'sent';
        i.sentAt = now.toIso8601String();
        i.nextRetryAt = null;
        n++;
      }
    }
    notifyListeners();
    await _save();
    return n;
  }
}
