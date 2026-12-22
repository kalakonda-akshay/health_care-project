// Dart port of FULL_CODE/brain/retrieval.py (BM25 + Hinglish query expansion + document priors).
// The laptop pipeline can add multilingual-e5 embeddings on top; the phone keeps this light version.
import 'dart:math' as math;
import 'engine.dart';

String stem(String w) {
  if (w.length > 4 && w.endsWith('ies')) return '${w.substring(0, w.length - 3)}y';
  if (w.length > 3 && w.endsWith('s') && !w.endsWith('ss')) return w.substring(0, w.length - 1);
  return w;
}

class Retriever {
  final Json rules;
  final List<Json> sections;
  final Set<String> stop;
  late final List<String> ids;
  late final Map<String, Json> byId;
  late final List<List<String>> docTokens;
  late final List<Map<String, int>> tf;
  late final Map<String, double> idf;
  late final double avgdl;
  static const double expWeight = 0.45;
  // only real visit-list questions may land on VIS sections ("follow up", "due", "today" alone are ordinary words)
  static final RegExp visWords = rx(
      r'\b(?:visit\s*list|due\s*list|list|overdue|priority|high\s*risk\s*member|due\s*(?:today|this\s*week)|aaj\s*(?:kiske|kis\s*ke|kaun)|kiske\s*ghar|kis\s*kis\s*ke\s*ghar|ghar\s*jan?a\s*hai|visit\s*kab)\b|\b(?:kis\s*ko|kisko|kiska|kiski|kiske|kaun|kaun\s*kaun|who|whom)\b.{0,25}\b(?:visit|jana|jaana|ghar|due|overdue|pending)\b|\b(?:visit|due|overdue)\b.{0,25}\b(?:kisko|kiska|kiske|kaun|who)\b');
  static final RegExp refRx = RegExp(r'\b[A-Z]{2,4}-\d+\.\d+\b');

  Retriever(this.rules, this.sections) : stop = {for (final w in rules['stopwords'] as List) w as String} {
    ids = [for (final s in sections) s['id'] as String];
    byId = {for (final s in sections) s['id'] as String: s};
    docTokens = [
      for (final s in sections) tokenize('${s['title']} ${s['title']} ${s['text']} ${s['group']}')
    ];
    final n = sections.length;
    final df = <String, int>{};
    for (final toks in docTokens) {
      for (final t in toks.toSet()) {
        df[t] = (df[t] ?? 0) + 1;
      }
    }
    idf = {for (final e in df.entries) e.key: math.log(1 + (n - e.value + 0.5) / (e.value + 0.5))};
    avgdl = docTokens.fold<int>(0, (a, t) => a + t.length) / n;
    tf = [
      for (final toks in docTokens)
        (() {
          final d = <String, int>{};
          for (final t in toks) {
            d[t] = (d[t] ?? 0) + 1;
          }
          return d;
        })()
    ];
  }

  List<String> tokenize(String text) {
    final out = <String>[];
    for (final m in RegExp(r'[a-z0-9]+(?:\.[0-9]+)?').allMatches(text.toLowerCase())) {
      final t = m.group(0)!;
      if (!stop.contains(t)) out.add(stem(t));
    }
    return out;
  }

  /// token -> weight (own words 1.0, numbers that are only an age/duration 0.35, expansion words 0.45)
  Map<String, double> queryWeights(String norm) {
    final own = tokenize(norm.replaceAll('-', ' ').replaceAll('/', ' '));
    final extra = <String>[];
    for (final e in rules['expansions'] as List) {
      if (rx(e[0] as String).hasMatch(norm)) extra.add(e[1] as String);
    }
    final aged = {
      for (final m in RegExp(r'(\d+(?:\.\d+)?)\s*(?:saal|mahine|mahina|din|hafte|hafta|years?|months?|days?|weeks?|ghante)\b').allMatches(norm))
        m.group(1)!
    };
    final w = <String, double>{};
    for (final t in own) {
      w[t] = (w[t] ?? 0) + (aged.contains(t) ? 0.35 : 1.0);
    }
    for (final t in tokenize(extra.join(' '))) {
      if (!w.containsKey(t)) w[t] = expWeight;
    }
    return w;
  }

  List<double> bm25(Map<String, double> qw, {double k1 = 1.2, double b = 0.75}) {
    final scores = List<double>.filled(sections.length, 0);
    for (var i = 0; i < tf.length; i++) {
      final dl = docTokens[i].length;
      var s = 0.0;
      qw.forEach((t, wt) {
        final f = tf[i][t];
        if (f == null) return;
        s += wt * (idf[t] ?? 0) * (f * (k1 + 1)) / (f + k1 * (1 - b + b * dl / avgdl));
      });
      scores[i] = s;
    }
    return scores;
  }

  List<double> prior(String norm) {
    final vis = visWords.hasMatch(norm);
    return [
      for (final s in sections)
        (s['doc'] == 'VIS' && !vis) ? 0.55 : (s['doc'] == 'ESC' ? 0.8 : (s['doc'] == 'SCP' ? 0.6 : 1.0))
    ];
  }

  /// ranked (id, score, rawBm25), plus the query weights
  (List<(String, double, double)>, Map<String, double>) search(String norm, {int k = 3}) {
    final qw = queryWeights(norm);
    final b = bm25(qw);
    final bmax = b.reduce(math.max) > 0 ? b.reduce(math.max) : 1.0;
    final pr = prior(norm);
    final score = [for (var i = 0; i < b.length; i++) (b[i] / bmax) * pr[i]];
    // a visit-list rule that points at a content section ("NCD-2.1: ..."): use that section
    var top = 0;
    for (var i = 1; i < score.length; i++) {
      if (score[i] > score[top]) top = i;
    }
    if (sections[top]['doc'] == 'VIS' && !visWords.hasMatch(norm)) {
      for (final m in refRx.allMatches(sections[top]['text'] as String)) {
        final j = ids.indexOf(m.group(0)!);
        if (j >= 0 && sections[j]['doc'] != 'VIS') score[j] = math.max(score[j], score[top] * 1.01);
      }
    }
    final order = List<int>.generate(score.length, (i) => i)
      ..sort((a, c) {
        final d = score[c].compareTo(score[a]);
        return d != 0 ? d : a.compareTo(c);
      });
    return ([for (final i in order.take(k)) (ids[i], score[i], b[i])], qw);
  }
}
