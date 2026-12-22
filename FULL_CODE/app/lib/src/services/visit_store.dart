// Today's visit list (built by the rule engine in brain/visit_list.py, bundled as an asset).
import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'sync_queue.dart';

/// The visit list answering a question in the chat. Names, dates and counts come straight from the rule engine's rows (no AI).
class VisitAnswer {
  final String title;
  final List<String> rows;
  final String note;
  VisitAnswer(this.title, this.rows, this.note);
}

class VisitItem {
  final Map<String, dynamic> j;
  VisitItem(this.j);
  String get memberId => j['member_id'];
  String get name => j['name'];
  String get age => j['age'];
  String get village => j['village'];
  String get ashaId => j['asha_id'];
  String get item => j['item'];
  int get priority => j['priority'];
  String get status => j['status'];
  String get dueDate => j['due_date'];
  String get reason => j['reason'];
  String get risk => (j['risk'] ?? '') as String;
  String get key => '$memberId|$item';
}

class VisitStore extends ChangeNotifier {
  final String today;
  final List<Map<String, dynamic>> ashas;
  final List<VisitItem> all;
  final SharedPreferences _prefs;
  final SyncQueue _queue;
  final Set<String> done = {};
  String ashaId; // current ASHA

  VisitStore(this.today, this.ashas, this.all, this._prefs, this._queue)
      : ashaId = _prefs.getString('asha_id') ?? (ashas.first['asha_id'] as String) {
    done.addAll(_prefs.getStringList('visits_done') ?? const []);
  }

  Map<String, dynamic> get asha => ashas.firstWhere((a) => a['asha_id'] == ashaId, orElse: () => ashas.first);
  String get ashaName => asha['name'] as String;
  String get villages => (asha['villages'] as List).join(', ');

  void setAsha(String id) {
    ashaId = id;
    _prefs.setString('asha_id', id);
    notifyListeners();
  }

  List<VisitItem> forAsha() => all.where((v) => v.ashaId == ashaId && !done.contains(v.key)).toList();
  List<VisitItem> get allOpen => all.where((v) => !done.contains(v.key)).toList();

  Map<int, int> counts() {
    final m = {1: 0, 2: 0, 3: 0};
    for (final v in forAsha()) {
      m[v.priority] = m[v.priority]! + 1;
    }
    return m;
  }

  List<VisitItem> topFirst([int n = 3]) {
    final l = forAsha();
    l.sort((a, b) {
      final c = a.priority.compareTo(b.priority);
      return c != 0 ? c : a.dueDate.compareTo(b.dueDate);
    });
    return l.take(n).toList();
  }

  Future<void> markDone(VisitItem v) async {
    done.add(v.key);
    await _prefs.setStringList('visits_done', done.toList());
    await _queue.add('visit_update', 'Visit done: ${v.name}', '${v.item} (${v.village}) – ${v.reason}');
    notifyListeners();
  }

  // ----------------------------------------------------------------- the visit list inside the chat
  static const _itemWords = {'anc': 'anc', 'bp': 'bp', 'sugar': 'sugar', 'muac': 'muac', 'dpt': 'dpt', 'opv': 'opv', 'mr': 'mr', 'td': 'td', 'penta': 'penta', 'hrp': 'hrp'};

  String _group(List<VisitItem> l) => l.isEmpty ? '' : l.first.village;

  /// Answers "who is due / overdue", "<village> mein kaun", "<name> ka agla ANC" from the engine's rows. Null when it is not a visit question.
  VisitAnswer? answerChat(String question, {required bool visitIntent}) {
    final s = question.toLowerCase();
    // 1. a member named in the question: her next items
    final byMember = <String, List<VisitItem>>{};
    for (final v in all) {
      byMember.putIfAbsent(v.memberId, () => []).add(v);
    }
    String? hit;
    for (final e in byMember.entries) {
      final toks = e.value.first.name.toLowerCase().split(' ').where((t) => t.length >= 3).toList();
      if (toks.length >= 2 && toks.every((t) => RegExp('\\b${RegExp.escape(t)}\\b').hasMatch(s))) {
        hit = e.key;
        break;
      }
    }
    if (hit == null) {
      final firsts = <String, List<String>>{};
      for (final e in byMember.entries) {
        final f = e.value.first.name.toLowerCase().split(' ').first;
        if (f.length >= 4) firsts.putIfAbsent(f, () => []).add(e.key);
      }
      for (final e in firsts.entries) {
        if (e.value.length == 1 && RegExp('\\b${RegExp.escape(e.key)}\\b').hasMatch(s)) {
          hit = e.value.first;
          break;
        }
      }
    }
    if (hit != null) {
      var items = byMember[hit]!.where((v) => !done.contains(v.key)).toList()..sort((a, b) => a.dueDate.compareTo(b.dueDate));
      final want = [for (final w in _itemWords.entries) if (RegExp('\\b${w.key}\\b').hasMatch(s)) w.value];
      final f = want.isEmpty ? items : items.where((v) => want.any((w) => v.item.toLowerCase().contains(w))).toList();
      if (f.isNotEmpty) items = f;
      final m = byMember[hit]!.first;
      return VisitAnswer('${m.name} · ${m.age} · ${m.village}', [
        for (final v in items.take(6)) '${v.item} · ${v.status.replaceAll('_', ' ')} · due ${v.dueDate}\n   ${v.reason}${v.risk.isEmpty ? '' : ' (${v.risk})'}',
        if (items.isEmpty) 'No open items for this member in today\'s list.',
      ], 'Rows come from the visit-list rule engine (VIS), not from AI.');
    }
    if (!visitIntent) return null;
    // 2. a list: whose list, which village, which status
    final villages = {for (final a in ashas) for (final x in (a['villages'] as List)) (x as String).toLowerCase(): x};
    final vill = [for (final e in villages.entries) if (s.contains(e.key)) e.value];
    final all_ = RegExp(r'\b(?:sab|sabhi|poora|puri|all|block|everyone|har)\b').hasMatch(s);
    var rows = vill.isNotEmpty || all_ ? allOpen : forAsha();
    if (vill.isNotEmpty) rows = rows.where((v) => vill.contains(v.village)).toList();
    var label = 'open items';
    if (RegExp(r'overdue|late|pichhle|chhut|baki|baaki|pending').hasMatch(s)) {
      rows = rows.where((v) => v.status == 'overdue').toList();
      label = 'overdue';
    } else if (RegExp(r'this week|is hafte|hafte|week|saptah').hasMatch(s)) {
      rows = rows.where((v) => v.status == 'due_this_week').toList();
      label = 'due this week';
    } else if (RegExp(r'\b(?:aaj|today|due today|abhi)\b').hasMatch(s)) {
      rows = rows.where((v) => v.status == 'due_today').toList();
      label = 'due today';
    }
    rows.sort((a, b) {
      final c = a.priority.compareTo(b.priority);
      return c != 0 ? c : a.dueDate.compareTo(b.dueDate);
    });
    // one household = one visit
    final byHh = <String, List<VisitItem>>{};
    for (final v in rows) {
      byHh.putIfAbsent(v.j['household_id'] as String, () => []).add(v);
    }
    final hh = byHh.values.toList()..sort((a, b) => a.map((v) => v.priority).reduce((x, y) => x < y ? x : y).compareTo(b.map((v) => v.priority).reduce((x, y) => x < y ? x : y)));
    final who = vill.isNotEmpty ? vill.join(', ') : (all_ ? 'all ASHAs' : ashaName);
    return VisitAnswer('$who · $label: ${hh.length} household visit(s), ${rows.length} item(s) (today ${today})', [
      for (final g in hh.take(8))
        'Priority ${g.map((v) => v.priority).reduce((x, y) => x < y ? x : y)} · ${_group(g)} · ${g.map((v) => v.name).toSet().join(', ')}\n   ${g.map((v) => '${v.item} (${v.status.replaceAll('_', ' ')})').join(', ')}',
      if (hh.length > 8) '… and ${hh.length - 8} more household(s): open the Visits tab for the full list.',
      if (hh.isEmpty) 'Nothing in this list.',
    ], 'Names, dates and counts come from the visit-list rule engine (VIS), not from AI. Priority 1 first; one household is one visit.');
  }
}
