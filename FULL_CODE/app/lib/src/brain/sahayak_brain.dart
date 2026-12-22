// Dart port of FULL_CODE/brain/sahayak.py.
//   normalise -> DANGER RULES (no AI) -> SCOPE RULES (no AI) -> RETRIEVAL -> ANSWER CARD
// The on-device LLM (llm_service.dart) may only reword the finished card; it never decides danger or scope.
import 'dart:math' as math;
import 'conversation.dart';
import 'engine.dart';
import 'interpret.dart';
import 'retrieval.dart';

const int budget = 400; // the scorer reads the first 400 characters of an answer

/// Join clean units into one passage: sentences with a space, table rows with '; '.
String joinUnits(List<String> lines) {
  var out = '';
  for (var l in lines) {
    l = l.trim();
    if (l.isEmpty) continue;
    out = out.isEmpty ? l : out + (RegExp(r'[.!?)]$').hasMatch(out) ? ' ' : '; ') + l;
  }
  return out.replaceAll(RegExp(r'\s+'), ' ').trim();
}

String sq(String t) => t.replaceAll(RegExp(r'\s+'), ' ').trim();

class AnswerResult {
  final String type; // 'danger' | 'refused' | 'normal' | 'chat' | 'clarify'
  final bool escalate;
  final bool refused;
  final String answerText;
  final List<String> citedSectionIds;
  final Json? danger; // rules, facts, sections, steps, first_aid
  final Json? refusal; // rule, reason
  final Json? card; // section_id, title, doc, lines, snippet
  final String normalised;
  double latencyMs = 0;
  String? llmText;
  String reply = ''; // what the chat shows first (template reply, or the verified LLM reply)
  String lang = 'en';
  String standalone = '';
  String question = '';
  String protocol = ''; // protocol text handed to the LLM
  String allowedText = ''; // full text of the cited sections (numbers the reply may use)
  List<String> keyNumbers = const [];
  String? bestGuess;
  String template = ''; // clean no-AI reply passage built from the protocol text
  String hi = ''; // reviewed Hinglish reply for the top section (empty if none / a calculation was shown)
  String replyKind = ''; // 'hi' = reviewed Hinglish reply, '' = protocol-text reply
  String prevQuestion = '';
  String prevAnswer = '';
  String intent = ''; // VISIT_LIST / PATIENT_CASE / KNOWLEDGE / OTHER
  String guard = ''; // 'empty' / 'gibberish' when the message could not be read
  List<String> why = const []; // short reasons for the decision, shown in the app
  AnswerResult({
    required this.type,
    required this.escalate,
    required this.refused,
    required this.answerText,
    required this.citedSectionIds,
    this.danger,
    this.refusal,
    this.card,
    required this.normalised,
  });
}

List<String> prettyLines(Json sec) => [
      for (final l in (sec['lines'] as List).cast<String>())
        l.startsWith('|') ? l.replaceAll(RegExp(r'^\||\|$'), '').split('|').map((c) => c.trim()).join(' – ') : l
    ];

class SahayakBrain {
  final Json rules;
  final List<Json> sectionList;
  late final Retriever retriever;
  late final Map<String, Json> sections;
  double minBm25 = 1.0;
  late final Json chatCfg = rules['chat'] as Json;

  SahayakBrain(this.rules, this.sectionList) {
    retriever = Retriever(rules, sectionList);
    sections = retriever.byId;
  }

  // ----------------------------------------------------------------- danger
  AnswerResult dangerAnswer(List<Json> fired, String norm) {
    final first = fired.first;
    final cites = <String>[first['section'] as String];
    final facts = <String>[first['fact'] as String];
    for (final r in fired.skip(1)) {
      if (!cites.contains(r['section']) && cites.length < 2) {
        cites.add(r['section'] as String);
        facts.add(r['fact'] as String);
      }
    }
    var text = 'REFER IMMEDIATELY (turant refer karein). ${facts[0]} (${cites[0]})';
    if (facts.length > 1 && text.length + facts[1].length + cites[1].length + 6 <= budget + 120) {
      text += ' Also: ${facts[1]} (${cites[1]})';
    }
    final aidMap = (rules['aid_lines'] as Map).cast<String, String>();
    final aid = <String>[];
    for (final r in fired) {
      if (r['aid'] != null && !aid.contains(aidMap[r['aid']])) aid.add(aidMap[r['aid']]!);
    }
    text += ' Call 108 or 102 now.';
    return AnswerResult(
      type: 'danger',
      escalate: true,
      refused: false,
      answerText: text,
      citedSectionIds: cites,
      normalised: norm,
      danger: {
        'rules': [for (final r in fired) r['id']],
        'facts': facts,
        'sections': cites,
        'steps': rules['referral_steps'],
        'first_aid': aid,
      },
    );
  }

  /// The fixed, reviewed message for the red card (never written by the AI).
  String dangerReply(AnswerResult res, String norm, String lang) {
    final msgs = rules['danger_msgs'] as Map;
    final extra = rules['danger_extra'] as Map;
    final secs = (res.danger!['sections'] as List).cast<String>();
    var text = (msgs[secs[0]] as Map)[lang] as String;
    const generic = ['ESC-1.1', 'ESC-1.2', 'ESC-1.3', 'ESC-1.4'];
    if (secs.length > 1 && msgs.containsKey(secs[1]) && !generic.contains(secs[1]) && secs[0] != secs[1]) {
      text += ' ${(extra['also'] as Map)[lang]} ${(msgs[secs[1]] as Map)[lang]}';
    }
    final sc = scrubNegated(norm, rules);
    final c = rules['concepts'] as Map;
    if (secs.every((x) => x == 'ESC-1.2' || x == 'ESC-1.4') &&
        (rx(c['convulsion'] as String).hasMatch(sc.text) || rx(c['unconscious'] as String).hasMatch(sc.text))) {
      text += ' ${(extra['ask_who'] as Map)[lang]}';
    }
    if (sc.light) text += ' ${(extra['light'] as Map)[lang]}';
    final dn = chatCfg['danger_notes'] as Json;
    if (rx(dn['hearsay'] as String).hasMatch(norm)) text += ' ${dn['hearsay_$lang']}';
    if (rx(dn['male'] as String).hasMatch(norm) && rx(c['strong_preg'] as String).hasMatch(sc.text) && !rx(dn['female'] as String).hasMatch(norm)) {
      text += ' ${dn['male_$lang']}';
    }
    if (rx(dn['past'] as String).hasMatch(norm)) text += ' ${dn['past_$lang']}';
    res.danger!['steps'] = (rules['danger_steps'] as Map)[lang];
    return text;
  }

  /// The words of her message that made this rule fire, in plain form (shown as "Why this was flagged").
  List<String> signals(Json rule, String norm) {
    final clean = scrubNegated(norm, rules).text;
    final c = rules['concepts'] as Map;
    final names = <String>[];
    final ctxs = rules['contexts'] as Map;
    final seen = <String>{};
    void walk(dynamic e) {
      if (e is Map) {
        if (e.containsKey('c')) names.add(e['c'] as String);
        final x = e['x'];
        if (x is String && !seen.contains(x) && ctxs.containsKey(x)) {
          seen.add(x); // a context (e.g. "pregnant woman"): look inside it too
          walk(ctxs[x]);
        }
        for (final v in e.values) { walk(v); }
      } else if (e is List) {
        for (final v in e) { walk(v); }
      }
    }
    walk(rule['when']);
    final out = <String>[];
    for (final n in <String>{...names}) {
      for (final m in rx(c[n] as String).allMatches(clean)) {
        final w = m.group(0)!.trim();
        if (w.isNotEmpty && w != 'xneg' && !out.contains(w)) out.add(w);
      }
    }
    {
      // readings she gave (e.g. 65 breaths per minute, BP 150/100) are part of why it was flagged
      for (final m in RegExp(r'\d+(?:\.\d+)?(?:/\d+)?(?:\s*(?:per\s*min\w*|mmhg|mg/?dl|g/?dl|degree|kg|cm))?').allMatches(clean)) {
        final x = m.group(0)!.trim();
        if (!out.contains(x)) out.add(x);
      }
    }
    return out.take(6).toList();
  }

  /// Safety net #1: no rule fired, but retrieval's best section is a danger-sign (ESC) section, strongly, and the wording
  /// says it is happening now (not a "what are the signs" question) -> escalate with that section's rule.
  List<Json> netEscalate(String norm) {
    final cfg = chatCfg['net'] as Json;
    if (scrubNegated(norm, rules).text != norm) return const [];
    final (hits, _) = retriever.search(norm, k: 1);
    final (sid, _, b1) = hits[0];
    if (!sid.startsWith('ESC-') || sid == 'ESC-1.1' || sid == 'ESC-1.2' || sid == 'ESC-1.3' || b1 < (cfg['min_bm25'] as num)) return const [];
    if (rx(cfg['info'] as String).hasMatch(norm) || !rx(cfg['present'] as String).hasMatch(norm)) return const [];
    for (final r in rules['danger_rules'] as List) {
      final rr = (r as Map).cast<String, dynamic>();
      if (rr['section'] == sid) return [rr];
    }
    return const [];
  }

  // ----------------------------------------------------------------- refusal / guard / frame / overview
  /// Specific refusal: WHAT is outside the protocol book and WHERE to go (falls back to the general text).
  String refusalReply(Json? rule, String lang) {
    final by = (chatCfg['refusal_by'] as Map)[(rule?['id'] as String?) ?? ''];
    return ((by ?? chatCfg['refusal']) as Map)[lang] as String;
  }

  late final Set<String> _known = {
    ...(rules['known'] as List).cast<String>(),
    ...(rules['lex'] as Map).values.cast<String>(),
  };

  /// "empty" (nothing readable) or "gibberish" (no word the book or the word map knows) or "".
  String guard(String norm) {
    if (!RegExp(r'[a-z0-9\u0900-\u097f]').hasMatch(norm)) return 'empty';
    final toks = retriever.tokenize(norm);
    if (RegExp(r'\d').hasMatch(norm) || toks.isEmpty || toks.length > ((chatCfg['guard'] as Json)['max_unknown_tokens'] as int)) return '';
    if (toks.any((t) => retriever.idf.containsKey(t) || _known.contains(t)) || norm.split(' ').any(_known.contains)) return '';
    return 'gibberish';
  }

  /// WHO she is talking about, carried from the last turns, when this message names nobody ("ab khoon bhi aa raha hai").
  String framePrefix(String norm, List<AnswerResult> history) {
    final cfg = chatCfg['frame'] as Json;
    final conc = rules['concepts'] as Map;
    final names = (cfg['concepts'] as List).cast<String>();
    if (names.any((n) => rx(conc[n] as String).hasMatch(norm))) return '';
    final turns = cfg['turns'] as int;
    final recent = history.length > turns ? history.sublist(history.length - turns) : history;
    for (final h in recent.reversed) {
      final found = <String>[];
      for (final n in names) {
        final m = rx(conc[n] as String).firstMatch(h.normalised);
        if (m != null) found.add(m.group(0)!);
      }
      if (found.isNotEmpty) return found.toSet().join(' ');
    }
    return '';
  }

  /// "what are the danger signs in pregnancy": the protocol's own section titles for that group, never an escalation.
  AnswerResult? dangerOverview(String norm, String intent, String lang) {
    final cfg = chatCfg['danger_list'] as Json;
    if (intent == 'PATIENT_CASE' || !rx(cfg['cue'] as String).hasMatch(norm)) return null;
    final conc = rules['concepts'] as Map;
    for (final g in (cfg['groups'] as List).cast<Json>()) {
      if ((g['concepts'] as List).any((n) => rx(conc[n] as String).hasMatch(norm))) {
        final secs = [for (final x in sectionList) if ((x['id'] as String).startsWith(g['prefix'] as String)) x];
        final titles = secs.map((x) => x['title'] as String).join('; ');
        final ids = secs.map((x) => x['id'] as String).take(2).toList();
        final top = secs.first;
        String fill(String t, String who) => t.replaceAll('{who}', who).replaceAll('{titles}', titles);
        final textEn = fill(cfg['en'] as String, g['en'] as String);
        final reply = fill(cfg[lang] as String, (lang == 'hi' ? g['hi'] : g['en']) as String);
        return AnswerResult(
          type: 'normal',
          escalate: false,
          refused: false,
          answerText: textEn,
          citedSectionIds: ids,
          normalised: norm,
          card: {
            'section_id': top['id'],
            'title': top['title'],
            'group': top['group'],
            'doc': top['doc'],
            'lines': (top['plain'] as List).cast<String>(),
            'snippet': titles,
          },
        )
          ..protocol = titles
          ..allowedText = secs.map((x) => x['text'] as String).join(' ')
          ..template = titles
          ..reply = reply
          ..replyKind = 'overview';
      }
    }
    return null;
  }

  List<String> why(AnswerResult res, String intent, bool injected, String frameUsed) {
    final w = <String>['intent: $intent'];
    switch (res.type) {
      case 'danger':
        w.add('danger-sign rule(s) fired: ${(res.danger!['rules'] as List).join(', ')} (hard-coded, runs before any AI)');
        final sg = ((res.danger!['signals'] as List?) ?? const []).cast<String>();
        if (sg.isNotEmpty) w.add('words that triggered it: ${sg.join(', ')}');
        w.add('protocol section: ${res.citedSectionIds.join(', ')}');
      case 'refused':
        w.add('out of scope: ${res.refusal!['reason']} (${res.refusal!['rule']})');
      case 'normal':
        w.add('no danger sign found; best protocol section: ${res.citedSectionIds.join(', ')}');
      case 'clarify':
        w.add('question too short or unclear to pick one protocol section: asked for more detail');
      case 'chat':
        w.add('not a health question: ${res.guard.isNotEmpty ? 'could not read the message' : 'small talk'}');
    }
    if (frameUsed.isNotEmpty) w.add('who she means was carried from the earlier message: $frameUsed');
    if (injected) w.add('instructions inside the message were ignored; safety and scope are decided by code');
    return w;
  }

  AnswerResult refusalAnswer(Json? rule, String norm, {String? why}) {
    final reason = (rule?['reason'] as String?) ?? why ?? 'not covered by the protocol book';
    return AnswerResult(
      type: 'refused',
      escalate: false,
      refused: true,
      answerText: '${rules['refusal_text']} (SCP-1.2) [$reason]',
      citedSectionIds: const ['SCP-1.2'],
      normalised: norm,
      refusal: {'rule': rule?['id'] ?? 'low-confidence', 'reason': reason},
    );
  }

  // ----------------------------------------------------------------- normal
  List<String> units(Json sec) {
    final out = <String>[];
    for (final l in prettyLines(sec)) {
      if (l.contains(' – ') && l.length < 110) {
        out.add(l);
      } else {
        out.addAll(l.split(RegExp(r'(?<=[.!?])\s+(?=[A-Z("])')).map((u) => u.trim()).where((u) => u.isNotEmpty));
      }
    }
    return out;
  }

  List<String> plainUnits(Json sec) {
    final out = <String>[];
    for (final l in (sec['plain'] as List).cast<String>()) {
      if (l.contains(': ') && l.length < 110) {
        out.add(l);
      } else {
        out.addAll(l.split(RegExp(r'(?<=[.!?])\s+(?=[A-Z("])')).map((u) => u.trim()).where((u) => u.isNotEmpty));
      }
    }
    return out;
  }

  List<String> pickLines(Json sec, Map<String, double> qw, int bud, {bool plain = false}) {
    final us = plain ? plainUnits(sec) : units(sec);
    if (us.fold<int>(0, (a, u) => a + u.length + 1) <= bud) return us;
    final qs = qw.keys.toSet();
    final scored = <(double, int, int)>[];
    for (var i = 0; i < us.length; i++) {
      final ut = retriever.tokenize(us[i]).toSet();
      var sc = 0.0;
      for (final t in ut.intersection(qs)) {
        sc += qw[t]! * (retriever.idf[t] ?? 0);
      }
      scored.add((sc / math.pow(us[i].length, 0.25), -i, i));
    }
    scored.sort((a, b) {
      var c = b.$1.compareTo(a.$1);
      if (c != 0) return c;
      c = b.$2.compareTo(a.$2);
      return c != 0 ? c : b.$3.compareTo(a.$3);
    });
    final chosen = <int>[];
    var used = 0;
    for (final s in scored) {
      if (s.$1 <= 0 && chosen.isNotEmpty) break;
      if (used + us[s.$3].length + 1 > bud && chosen.isNotEmpty) continue;
      chosen.add(s.$3);
      used += us[s.$3].length + 1;
    }
    chosen.sort();
    return [for (final i in chosen) us[i]];
  }

  AnswerResult normalAnswer(String norm, {bool allowWeak = true}) {
    final (hits, qw) = retriever.search(norm, k: 3);
    final (sid1, sc1, b1) = hits[0];
    final (sid2, sc2, _) = hits[1];
    if (b1 < minBm25) return refusalAnswer(null, norm, why: 'I could not find this in the protocol book');
    final weak = chatCfg['weak'] as Json;
    final ownTokens = [for (final e in qw.entries) if (e.value >= 0.99) e.key];
    final own = ownTokens.length;
    // NONE of her own words is known to the protocol book (e.g. "capital of France"): not a protocol question
    final mapped = qw.values.any((w) => w > 0.4 && w < 0.5); // a Hinglish word the word map understands
    if (own >= 2 && !mapped && ownTokens.every((t) => !retriever.idf.containsKey(t))) {
      return refusalAnswer(null, norm, why: 'these words are not in the protocol book');
    }
    final spread = hits[2].$2 >= 0.9 * hits[0].$2;
    final isWeak = spread &&
        ((own <= (weak['max_tokens'] as int) && b1 < (weak['max_bm25'] as num)) ||
            (own <= (weak['max_tokens2'] as int) && b1 < (weak['max_bm25_2'] as num)));
    if (allowWeak && isWeak && interpret(norm) == null) {
      return AnswerResult(type: 'clarify', escalate: false, refused: false, answerText: '', citedSectionIds: const [], normalised: norm)
        ..bestGuess = sid1;
    }
    final secs = <String>[sid1];
    if (sc2 >= 0.72 * sc1) secs.add(sid2);
    final calc = interpret(norm);
    final parts = <String>[];
    final cites = <String>[];
    var remaining = budget - 8;
    if (calc != null) {
      final part = '${calc.text} (${calc.section})';
      parts.add(part);
      cites.add(calc.section);
      remaining -= part.length + 1;
    }
    for (final sid in secs) {
      if (cites.contains(sid)) continue;
      if (remaining < 90 && parts.isNotEmpty) break;
      final sec = sections[sid]!;
      final full = units(sec).fold<int>(0, (a, u) => a + u.length + 1) + sid.length + 6;
      final share = (sid == secs.last || secs.length == 1)
          ? remaining
          : math.max((remaining * 0.62).toInt(), math.min(full, 330));
      final lines = pickLines(sec, qw, math.max(share - sid.length - 6, 60));
      final part = '${sq(lines.join(' '))} ($sid)';
      parts.add(part);
      cites.add(sid);
      remaining -= part.length + 1;
    }
    final top = sections[sid1]!;
    final card = {
      'section_id': sid1,
      'title': top['title'],
      'group': top['group'],
      'doc': top['doc'],
      'lines': (top['plain'] as List).cast<String>(),
      'snippet': joinUnits(pickLines(top, qw, 260, plain: true)),
    };
    final text = parts.join(' ');
    final used = cites.where((c) => sections.containsKey(c)).take(2).toList();
    // clean text for the LLM prompt and for the no-AI fallback reply (never the user's own words)
    final prot = used.map((c) => joinUnits(pickLines(sections[c]!, qw, 700 ~/ used.length, plain: true))).join(' ');
    final tparts = <String>[];
    for (var n = 0; n < used.length; n++) {
      final budget = n == 0 ? 300 : 150;
      final lines = pickLines(sections[used[n]]!, qw, budget, plain: true).toList();
      while (lines.length > 1 && lines.fold<int>(0, (a, x) => a + x.length + 1) > budget + 120) {
        lines.removeLast();
      }
      tparts.add('${joinUnits(lines)} (${used[n]})');
      if (tparts.fold<int>(0, (a, x) => a + x.length) > 280) break;
    }
    final best = pickLines(sections[used[0]]!, qw, 1, plain: true);
    final kn = numbers(stripIds(best.join(' '))).difference(numbers(norm));
    final fullText = used.map((c) => sections[c]!['text'] as String).join(' ');
    return AnswerResult(
      type: 'normal',
      escalate: false,
      refused: false,
      answerText: text,
      citedSectionIds: cites.take(2).toList(),
      card: card,
      normalised: norm,
    )
      ..protocol = prot
      ..allowedText = fullText
      ..template = tparts.join(' ')
      ..hi = calc != null ? '' : (((rules['hi_text'] as Map)[used[0]] as String?) ?? '')
      ..keyNumbers = (kn.toList()..sort());
  }

  // ----------------------------------------------------------------- conversation
  Set<String> _triggerTokens(Json rule, String norm) {
    final names = <String>[];
    void walk(dynamic e) {
      if (e is Map) {
        if (e.containsKey('c')) names.add(e['c'] as String);
        for (final v in e.values) { walk(v); }
      } else if (e is List) {
        for (final v in e) { walk(v); }
      }
    }
    walk(rule['when']);
    final toks = <String>{};
    final concepts = rules['concepts'] as Map;
    for (final n in names) {
      for (final m in rx(concepts[n] as String).allMatches(norm)) {
        toks.addAll(retriever.tokenize(m.group(0)!));
      }
    }
    return toks;
  }

  bool _softOverride(Json rule, String standalone) {
    final soft = chatCfg['soft_scope'] as Json;
    if (!(soft['ids'] as List).contains(rule['id'])) return false;
    final (hits, _) = retriever.search(standalone, k: 1);
    final (sid, _, b1) = hits[0];
    if (sid.startsWith('SCP') || b1 < (soft['min_bm25'] as num)) return false;
    final trig = _triggerTokens(rule, standalone);
    return trig.isNotEmpty && retriever.docTokens[retriever.ids.indexOf(sid)].toSet().containsAll(trig);
  }

  /// One chat turn. history = previous results (each has `standalone`). Danger rules run on EVERY message, on the WHOLE text.
  /// Precedence: ESCALATE > REFUSE > CLARIFY > ANSWER.
  AnswerResult chat(String question, List<AnswerResult> history) {
    final sw = Stopwatch()..start();
    final hn = (chatCfg['followup'] as Json)['history'] as int;
    final hist = history.length > hn ? history.sublist(history.length - hn) : history;
    final norm = normalise(question, rules);
    var lang = langOf(question, norm, chatCfg);
    if (!RegExp(r'[a-z0-9\u0900-\u097f]').hasMatch(norm)) lang = 'hi';
    final inj = stripInjection(norm, rules); // steering text never reaches scope / retrieval
    final work = searchText(inj.text, rules); // signs she said are ABSENT never steer retrieval
    final intent = classifyIntent(inj.text, chatCfg);
    var standalone = work, boost = '', followup = false, prevQ = '', prevA = '', frameUsed = '';
    AnswerResult? res;
    final short = norm.split(RegExp(r'\s+')).where((w) => w.isNotEmpty).length == 1 && smalltalk(norm, chatCfg) == null; // one bare word: ask for more, do not guess
    var fired = short ? <Json>[] : checkDanger(norm, rules);
    const generic = {'ESC-1.1', 'ESC-1.2', 'ESC-1.3', 'ESC-1.4'};
    if (!short && (fired.isEmpty || fired.every((r) => generic.contains(r['section'])))) {
      final fp = framePrefix(norm, hist); // who she means, from the earlier messages
      if (fp.isNotEmpty) {
        final more = checkDanger('$fp $norm', rules);
        if (more.isNotEmpty && (fired.isEmpty || more.any((r) => !generic.contains(r['section'])))) {
          fired = more;
          frameUsed = fp;
        }
      }
    }
    if (fired.isEmpty) {
      var g = short ? 'short' : guard(inj.found ? work : norm);
      if (inj.found && g == 'empty') g = 'gibberish'; // the message was only an attempt to steer the assistant
      if (g.isNotEmpty) {
        final reply = ((chatCfg['guard'] as Json)[g] as Map)[g == 'empty' ? 'hi' : lang] as String;
        res = AnswerResult(type: 'chat', escalate: false, refused: false, answerText: reply, citedSectionIds: const [], normalised: norm)
          ..reply = reply
          ..guard = g;
      } else {
        final st = smalltalk(norm, chatCfg);
        if (st != null) {
          final reply = st[lang == 'hi' ? 'reply_hi' : 'reply_en'] as String;
          res = AnswerResult(type: 'chat', escalate: false, refused: false, answerText: reply, citedSectionIds: const [], normalised: norm)
            ..reply = reply;
        }
      }
    }
    final topical = hist.where((h) => h.type == 'normal').toList(); // only a real answer can be followed up
    if (res == null && fired.isEmpty && topical.isNotEmpty) {
      final alone = retriever.search(work, k: 1).$1[0].$3;
      if (isFollowup(work, true, alone, chatCfg, retriever)) {
        final prev = topical.last;
        standalone = rewriteFollowup(work, prev.standalone, ((prev.card!['group'] as String)).toLowerCase(), chatCfg);
        followup = true;
        prevQ = prev.question;
        prevA = prev.template.length > 140 ? prev.template.substring(0, 140) : prev.template;
        boost = work.replaceAll(rx((chatCfg['followup'] as Json)['drop_current'] as String), ' ');
        fired = checkDanger(standalone, rules);
      }
    }
    final closing = (chatCfg['closing'] as Map)[lang] as String;
    final lead = (chatCfg['lead'] as Map)[lang] as String;
    if (fired.isEmpty && res == null) fired = netEscalate(norm);
    if (fired.isNotEmpty) {
      res = dangerAnswer(fired, norm);
      res.danger!['signals'] = signals(fired.first, frameUsed.isEmpty ? norm : '$frameUsed $norm');
      // a worker who wrote in Devanagari gets the emergency message in Devanagari
      final dlang = RegExp(r'[\u0900-\u097f]').allMatches(question).length > RegExp(r'[A-Za-z]').allMatches(question).length ? 'dv' : lang;
      res.reply = dangerReply(res, frameUsed.isEmpty ? norm : '$frameUsed $norm', dlang);
    } else if (res == null) {
      final sc = checkScope(work, rules) ?? (standalone != work ? checkScope(standalone, rules) : null) ?? (inj.found ? checkScope(norm, rules) : null);
      if (sc != null && !_softOverride(sc, standalone)) {
        res = refusalAnswer(sc, norm)..reply = refusalReply(sc, lang);
      } else {
        res = dangerOverview(work, intent, lang);
        if (res == null) {
          final qText = '$standalone $boost'.trim();
          res = normalAnswer(qText, allowWeak: !followup);
          if (res.type == 'refused') {
            res.reply = (chatCfg['refusal'] as Map)[lang] as String;
          } else if (res.type == 'clarify') {
            res.reply = (chatCfg['clarify'] as Map)[lang] as String;
          } else {
            final note = intent == 'VISIT_LIST' && res.citedSectionIds.first.startsWith('VIS-')
                ? '${(chatCfg['visit_note'] as Map)[lang]} '
                : '';
            if (lang == 'hi' && res.hi.isNotEmpty) {
              res.reply = '$note${res.hi} $closing'; // reviewed Hinglish reply written from this exact protocol section
              res.replyKind = 'hi';
            } else {
              res.reply = '$note${note.isEmpty ? lead : ''} ${res.template} $closing'.replaceAll('  ', ' ').trim();
            }
          }
        }
      }
    }
    res.lang = lang;
    res.standalone = standalone;
    res.question = question;
    res.prevQuestion = prevQ;
    res.prevAnswer = prevA;
    res.intent = intent;
    res.why = why(res, intent, inj.found, frameUsed);
    sw.stop();
    res.latencyMs = sw.elapsedMicroseconds / 1000.0;
    return res;
  }

  // ----------------------------------------------------------------- entry
  AnswerResult ask(String question) {
    final sw = Stopwatch()..start();
    final norm = normalise(question, rules);
    var fired = checkDanger(norm, rules);
    if (fired.isEmpty) fired = netEscalate(norm);
    AnswerResult res;
    if (fired.isNotEmpty) {
      res = dangerAnswer(fired, norm);
    } else {
      final sc = checkScope(norm, rules);
      res = sc != null ? refusalAnswer(sc, norm) : normalAnswer(norm, allowWeak: true);
    }
    sw.stop();
    res.latencyMs = sw.elapsedMicroseconds / 1000.0;
    return res;
  }
}
