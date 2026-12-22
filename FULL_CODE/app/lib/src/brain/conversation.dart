// Dart port of FULL_CODE/brain/conversation.py: small talk, language, follow-up rewriting,
// reply verification and the LLM prompt. Nothing here decides danger or scope.
import 'engine.dart';
import 'retrieval.dart';

final _deva = RegExp(r'[ऀ-ॿ]');
final _cjk = RegExp(r'[一-鿿぀-ヿ가-힯]');
final _num = RegExp(r'\d+(?:\.\d+)?');
final _id = RegExp(r'\b[A-Z]{2,4}-\d+\.\d+\b');

bool isHinglish(String raw, String norm, Json chat) =>
    _deva.hasMatch(raw) || rx(chat['hinglish_markers'] as String).hasMatch(norm);

String langOf(String raw, String norm, Json chat) => isHinglish(raw, norm, chat) ? 'hi' : 'en';

Json? smalltalk(String norm, Json chat) {
  if (norm.split(' ').length > 7) return null;
  for (final s in (chat['smalltalk'] as List).cast<Json>()) {
    if (rx(s['pattern'] as String).hasMatch(norm)) return s;
  }
  return null;
}

int? ordinalOf(String norm, Json f) {
  final m = rx(f['ordinal_digit'] as String).firstMatch(norm);
  if (m != null) return int.parse(m.group(1)!);
  for (final p in (f['ordinal_words'] as List)) {
    if (rx(p[0] as String).hasMatch(norm)) return p[1] as int;
  }
  return null;
}

String? _swapOrdinal(String prev, int n, Json f) {
  final suf = (f['suffix'] as Map)['$n'] as String;
  final d = rx(f['ordinal_digit'] as String);
  if (d.hasMatch(prev)) return prev.replaceFirst(d, suf);
  for (final p in (f['ordinal_words'] as List)) {
    final r = rx(p[0] as String);
    if (r.hasMatch(prev)) return prev.replaceFirst(r, suf);
  }
  return null;
}

/// History is used only for a short or dependent message; a full new question stands alone.
bool isFollowup(String norm, bool hasHistory, double aloneBm25, Json chat, Retriever r) {
  if (!hasHistory) return false;
  final f = chat['followup'] as Json;
  final n = r.tokenize(norm).length;
  if (n <= (f['marker_max_tokens'] as int) &&
      (rx(f['marker_start'] as String).hasMatch(norm) ||
          (rx(f['marker_anaphora'] as String).hasMatch(norm) && aloneBm25 < (f['own_topic_bm25'] as num)))) {
    return true;
  }
  return n <= (f['short_max_tokens'] as int) && aloneBm25 < (f['short_max_bm25'] as num);
}

String _ws(String s) => s.replaceAll(RegExp(r'\s+'), ' ').trim();

/// ONE standalone question: the follow-up plus the previous topic. An ordinal swaps into a short earlier question
/// ("aur 4th?" -> "4th anc kab hota hai"); otherwise the previous section GROUP title is the topic (never the old question).
String rewriteFollowup(String norm, String prevStandalone, String prevTitle, Json chat) {
  final f = chat['followup'] as Json;
  final n = ordinalOf(norm, f);
  if (n != null && prevStandalone.split(' ').length <= (f['swap_max_tokens'] as int)) {
    final swapped = _swapOrdinal(prevStandalone, n, f);
    if (swapped != null) return swapped;
  }
  final cur = norm.replaceAll(rx(f['drop_current'] as String), ' ');
  return _ws('$cur $prevTitle');
}

Set<String> numbers(String t) => _num.allMatches(t).map((m) => m.group(0)!).toSet();
Set<String> idsIn(String t) => _id.allMatches(t).map((m) => m.group(0)!).toSet();
String stripIds(String t) => t.replaceAll(_id, ' ');

/// Removes literal "\n", markdown and other junk the small model emits.
String cleanReply(String t) {
  t = t.replaceAll(r'\n', ' ').replaceAll(r'\t', ' ').replaceAll(r'\r', ' ').replaceAll(r'\', ' ');
  t = t.replaceAll(RegExp(r'[*#_`>|]+'), ' ').replaceAll(RegExp(r'<[^>]{0,20}>'), ' ');
  return _ws(t);
}

/// Loops, junk and wrong-script output.
bool looksBroken(String t) {
  if (t.contains(r'\') || _cjk.hasMatch(t)) return true;
  if (RegExp(r'(\S{1,4})\1{5,}').hasMatch(t)) return true;
  if (t.split(RegExp(r'\s+')).any((w) => w.length > 40)) return true;
  var letters = 0;
  for (final c in t.runes) {
    final s = String.fromCharCode(c);
    if (RegExp(r'\p{L}', unicode: true).hasMatch(s)) letters++;
  }
  if (t.isNotEmpty && letters / t.length < 0.6) return true;
  final w = t.toLowerCase().split(RegExp(r'\s+'));
  final counts = <String, int>{};
  for (var i = 0; i + 2 < w.length; i++) {
    final g = w.sublist(i, i + 3).join(' ');
    counts[g] = (counts[g] ?? 0) + 1;
    if (counts[g]! > 2) return true;
  }
  return false;
}

List<String> _words(String t) => RegExp(r'[a-z0-9\u0900-\u097f]+').allMatches(t.toLowerCase()).map((m) => m.group(0)!).toList();

Set<String> _ngrams(List<String> w, int n) => {for (var i = 0; i + n <= w.length; i++) w.sublist(i, i + n).join(' ')};

/// The reply repeats the worker's own words instead of answering.
bool echoes(String text, String question, {int n = 4}) {
  final q = _words(question), r = _words(text);
  if (q.length >= n && _ngrams(q, n).intersection(_ngrams(r, n)).isNotEmpty) return true;
  final qs = q.toSet();
  return r.isNotEmpty && q.length >= 6 && r.where(qs.contains).length / r.length > 0.6;
}

Set<String> _content(String t, Retriever r) =>
    r.tokenize(t.replaceAll('-', ' ').replaceAll('/', ' ')).where((w) => w.length >= 3 && int.tryParse(w) == null).toSet();

/// The reply contains a run of n words copied from a worked example that is neither in the protocol text nor in the question.
bool copiesExample(String text, String protocolText, String question, List examples, int n) {
  final r = _ngrams(_words(text), n);
  final ok = {..._ngrams(_words(protocolText), n), ..._ngrams(_words(question), n)};
  for (final e in examples) {
    final ex = _ngrams(_words((e as Map)['answer'] as String), n);
    if (r.intersection(ex).difference(ok).isNotEmpty) return true;
  }
  return false;
}

/// True only if the written reply is safe to show instead of the template answer.
bool verifyReply(String text, String allowedText, String question, Set<String> keyNumbers, List<String> citedIds, Json llm, Retriever r,
    {String lang = 'en'}) {
  if (text.length < (llm['min_reply_chars'] as int) || text.length > (llm['max_reply_chars'] as int) || looksBroken(text)) return false;
  if (_deva.hasMatch(text)) return false; // we asked for Roman letters; Devanagari output was gibberish
  if (RegExp(r'[.!?]').allMatches(text).isEmpty) return false; // not even one complete sentence
  if (echoes(text, question)) return false; // parrots the question
  if (_content(text, r).intersection(_content(allowedText, r)).length < (llm['min_grounded_words'] as int)) return false;
  final allowed = {...numbers(allowedText), ...numbers(question)};
  final got = numbers(text);
  if (!allowed.containsAll(got)) return false; // a number that is not in the protocol text
  if (keyNumbers.isNotEmpty && got.intersection(keyNumbers).isEmpty) return false; // dropped the key number
  if (!citedIds.toSet().containsAll(idsIn(text))) return false;
  // safety net #2: the AI must never reassure on a danger-sign topic ("common", "normal", "monitor", "wait")
  final rs = rx(llm['reassure'] as String);
  if (rs.hasMatch(text) && (citedIds.any((c) => c.startsWith('ESC')) || !rs.hasMatch('$allowedText $question'))) return false;
  // language: Hinglish question -> Hinglish reply (and not the other way round)
  final hits = rx(llm['hi_words'] as String).allMatches(text).length;
  if (lang == 'hi' && hits < 2) return false;
  if (lang == 'en' && hits >= 4) return false;
  if (copiesExample(text, allowedText, question, llm['examples'] as List, llm['copy_ngram'] as int)) return false;
  return true;
}

/// (system prompt, user message). The system prompt carries the style rules + 3 worked examples;
/// history = short (question, answer) pairs, used for follow-ups only.
(String, String) llmMessages(Json chat, String question, List<(String, String)> history, String protocol, String lang) {
  final L = chat['llm'] as Json;
  final shots = [
    for (var i = 0; i < (L['examples'] as List).length; i++)
      '\n\nExample ${i + 1}\nPROTOCOL TEXT: ${(L['examples'][i] as Map)['protocol']}\nQuestion: ${(L['examples'][i] as Map)['question']}\nAnswer: ${(L['examples'][i] as Map)['answer']}'
  ].join();
  final system = (L['system'] as String) + shots;
  final earlier = history.map((h) => 'Earlier she asked: ${h.$1}\nYou answered: ${h.$2}\n').join();
  final prot = protocol.length > (L['max_protocol_chars'] as int) ? protocol.substring(0, L['max_protocol_chars'] as int) : protocol;
  return (system, '${earlier}PROTOCOL TEXT: $prot\nQuestion: $question\nAnswer:');
}

// ------------------------------------------------------------------ intent
/// VISIT_LIST / PATIENT_CASE / KNOWLEDGE / OTHER from linguistic cues only (deterministic, explainable).
String classifyIntent(String norm, Json chat) {
  final cfg = chat['intent'] as Json;
  if (rx(cfg['visit'] as String).hasMatch(norm)) return 'VISIT_LIST';
  if (rx(cfg['patient'] as String).hasMatch(norm)) return 'PATIENT_CASE';
  if (rx(cfg['knowledge'] as String).hasMatch(norm)) return 'KNOWLEDGE';
  return 'OTHER';
}
