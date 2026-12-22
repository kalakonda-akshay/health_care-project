// Dart port of FULL_CODE/brain/engine.py — the NO-AI danger / scope rule engine.
// It reads the SAME rules.json as the Python brain, so phone and laptop behave identically.
// Pure Dart (no Flutter imports) so it can be checked against Python from the command line.
import 'dart:math' as math;

typedef Json = Map<String, dynamic>;

final Map<String, RegExp> _rxCache = {};
RegExp rx(String pattern) =>
    _rxCache.putIfAbsent(pattern, () => RegExp(pattern, caseSensitive: false));

final Map<int, String> _devaDigits = {
  for (var i = 0; i < 10; i++) '०१२३४५६७८९'.runes.elementAt(i): '$i',
};

String _sub(RegExp re, String s, String rep) {
  // rules.json uses $1 style group references
  return s.replaceAllMapped(re, (m) {
    return rep.replaceAllMapped(RegExp(r'\$(\d)'), (g) => m.group(int.parse(g.group(1)!)) ?? '');
  });
}

const Map<String, String> _dvCons = {
  'क': 'k', 'ख': 'kh', 'ग': 'g', 'घ': 'gh', 'ङ': 'n', 'च': 'ch', 'छ': 'chh', 'ज': 'j', 'झ': 'jh', 'ञ': 'n', 'ट': 't', 'ठ': 'th',
  'ड': 'd', 'ढ': 'dh', 'ण': 'n', 'त': 't', 'थ': 'th', 'द': 'd', 'ध': 'dh', 'न': 'n', 'प': 'p', 'फ': 'f', 'ब': 'b', 'भ': 'bh',
  'म': 'm', 'य': 'y', 'र': 'r', 'ल': 'l', 'ळ': 'l', 'व': 'v', 'श': 'sh', 'ष': 'sh', 'स': 's', 'ह': 'h'
};
const Map<String, String> _dvVow = {
  'अ': 'a', 'आ': 'a', 'इ': 'i', 'ई': 'i', 'उ': 'u', 'ऊ': 'u', 'ऋ': 'ri', 'ए': 'e', 'ऐ': 'ai', 'ओ': 'o', 'औ': 'au', 'ऑ': 'o'
};
const Map<String, String> _dvMatra = {
  'ा': 'a', 'ि': 'i', 'ी': 'i', 'ु': 'u', 'ू': 'u', 'ृ': 'ri', 'े': 'e', 'ै': 'ai', 'ो': 'o', 'ौ': 'au', 'ॉ': 'o', 'ॅ': 'e'
};
const Map<String, String> _dvOther = {'ं': 'n', 'ँ': 'n', 'ः': 'h'};

/// Devanagari word -> Roman letters (rule based; the spelling fixer then maps it onto the word list).
String translit(String tok) {
  final chars = tok.split('');
  final out = StringBuffer();
  final n = chars.length;
  for (var i = 0; i < n; i++) {
    final ch = chars[i];
    if (_dvCons.containsKey(ch)) {
      out.write(_dvCons[ch]);
      final nxt = i + 1 < n ? chars[i + 1] : '';
      if (nxt.isNotEmpty && nxt != '्' && !_dvMatra.containsKey(nxt) && !_dvOther.containsKey(nxt) && i + 1 < n) out.write('a');
    } else if (_dvVow.containsKey(ch)) {
      out.write(_dvVow[ch]);
    } else if (_dvMatra.containsKey(ch)) {
      out.write(_dvMatra[ch]);
    } else if (_dvOther.containsKey(ch)) {
      out.write(_dvOther[ch]);
    } else if (ch == '्') {
      continue;
    } else if (RegExp(r'[a-z0-9]').hasMatch(ch)) {
      out.write(ch);
    }
  }
  return out.toString();
}

String normalise(String text, Json rules) {
  var t = text.toLowerCase();
  final sb = StringBuffer();
  for (final r in t.runes) {
    sb.write(_devaDigits[r] ?? String.fromCharCode(r));
  }
  t = sb.toString();
  t = t.replaceAll('़', '').replaceAll('‍', '').replaceAll('‌', '');
  t = t.replaceAll('°', ' degree ').replaceAll('º', ' degree ').replaceAll('’', "'");
  t = t.replaceAll(RegExp(r'[^a-z0-9./%\-ऀ-ॿ]'), ' ');
  t = t.replaceAll(RegExp(r'(?<![0-9])\.|\.(?![0-9])'), ' ');
  t = t.replaceAll(RegExp(r'(?<![0-9])/|/(?![0-9])'), ' ');
  t = t.replaceAll(RegExp(r'(?<![a-z0-9])-|-(?![a-z0-9])'), ' ');
  final deva = (rules['deva_map'] as Map).cast<String, String>();
  final toks = t.split(RegExp(r'\s+')).where((e) => e.isNotEmpty).map((e) {
    var tok = deva[e] ?? e;
    if (RegExp(r'[\u0900-\u097f]').hasMatch(tok)) tok = translit(tok);
    return fixToken(tok, rules);
  });
  t = toks.join(' ');
  for (final s in rules['subs'] as List) {
    t = _sub(rx(s[0] as String), t, s[1] as String);
  }
  return t.replaceAll(RegExp(r'\s+'), ' ').trim();
}

// --------------------------------------------------------------------------- spelling robustness (mirror of engine.py)
final RegExp _rep = RegExp(r'(.)\1+');
final RegExp _asp = RegExp(r'([bcdgjkptsz])h');
final RegExp _vow = RegExp(r'[aeiouy]');

String collapse(String w) => w.replaceAllMapped(_rep, (m) => m.group(1)!);

List<String> collapseVariants(String w) {
  final out = <String>[];
  for (final m in _rep.allMatches(w)) {
    final runs = m.group(0)!.length > 2 ? [m.group(1)! * 2, m.group(1)!] : [m.group(1)!];
    for (final r in runs) {
      final v = w.substring(0, m.start) + r + w.substring(m.end);
      if (!out.contains(v)) out.add(v);
    }
  }
  final c = collapse(w);
  if (!out.contains(c)) out.add(c);
  return out;
}

String skel(String w) {
  w = collapse(w);
  w = w.replaceAllMapped(_asp, (m) => m.group(1)!);
  w = collapse(w).replaceAll('c', 'k').replaceAll('q', 'k').replaceAll('w', 'v');
  if (w.isNotEmpty) w = w[0] + w.substring(1).replaceAll('f', 'p');
  w = collapse(w);
  if (w.isEmpty) return w;
  return collapse(w[0] + w.substring(1).replaceAll(_vow, '').replaceAll('h', ''));
}

bool lev1(String a, String b) {
  if (a == b) return true;
  final la = a.length, lb = b.length;
  if ((la - lb).abs() > 1) return false;
  if (la == lb) {
    var d = 0;
    for (var i = 0; i < la; i++) {
      if (a[i] != b[i]) d++;
    }
    return d == 1;
  }
  if (la > lb) {
    final t = a;
    a = b;
    b = t;
  }
  var i = 0;
  while (i < a.length && a[i] == b[i]) {
    i++;
  }
  return a.substring(i) == b.substring(i + 1);
}

class _Voc {
  final Set<String> known;
  final Map<String, String> fuzzy;
  final Map<String, String> shortT;
  final Map<String, String> lex;
  final List<MapEntry<String, String>> items;
  _Voc(this.known, this.fuzzy, this.shortT, this.lex) : items = fuzzy.entries.toList();
}

final Expando<_Voc> _vocCache = Expando<_Voc>();
final RegExp _asciiAlpha = RegExp(r'^[a-z]+$');

_Voc _voc(Json rules) {
  var v = _vocCache[rules];
  if (v == null) {
    v = _Voc(
      (rules['known'] as List).cast<String>().toSet(),
      (rules['fuzzy'] as Map).cast<String, String>(),
      (rules['short'] as Map).cast<String, String>(),
      (rules['lex'] as Map).cast<String, String>(),
    );
    _vocCache[rules] = v;
  }
  return v;
}

/// Correct one misspelt token: exact variant table, repeated letters, then phonetic / edit-distance-1 match.
String fixToken(String tok, Json rules) {
  final voc = _voc(rules);
  final hit0 = voc.lex[tok];
  if (hit0 != null) return hit0;
  if (!_asciiAlpha.hasMatch(tok)) return tok;
  if (voc.known.contains(tok)) return tok;
  for (final c in collapseVariants(tok)) {
    final l = voc.lex[c];
    if (l != null) return l;
    if (voc.known.contains(c)) return c;
  }
  if (tok.length >= 5) {
    // two neighbouring letters typed in the wrong order
    for (var i = 0; i < tok.length - 1; i++) {
      final c = tok.substring(0, i) + tok[i + 1] + tok[i] + tok.substring(i + 2);
      final l = voc.lex[c];
      if (l != null) return l;
      if (voc.known.contains(c)) return c;
    }
  }
  if (tok.length < 4) return tok;
  final k = skel(tok);
  if (k.length == 3) {
    final sh = voc.shortT[k];
    if (sh != null) return sh;
  }
  if (k.length < 4) return tok;
  final hit = voc.fuzzy[k];
  if (hit != null) return hit;
  final found = <String>{};
  for (final e in voc.items) {
    if (e.key[0] == k[0] && math.max(k.length, e.key.length) >= 5 && lev1(k, e.key)) found.add(e.value);
  }
  if (found.length == 1) return found.first;
  return tok;
}

// --------------------------------------------------------------------------- negation
final Expando<List<RegExp>> _negCache = Expando<List<RegExp>>();

List<RegExp> _negPatterns(Json rules) {
  var v = _negCache[rules];
  if (v == null) {
    final n = (rules['neg'] as Map).cast<String, String>();
    final sign = n['signs']!, mods = n['mods']!, fill = n['fill']!, neg = n['neg']!, keep = n['keep_after']!;
    v = [
      rx('\\b((?:$mods\\s+)+)?($sign)\\b((?:\\s+$fill){0,2})\\s+$neg\\b(?!\\s+$keep)'),
      rx('\\b${n['pre']}\\s+((?:$mods\\s+)+)?($sign)\\b'),
    ];
    _negCache[rules] = v;
  }
  return v;
}

/// Removes signs that are FULLY negated ("bleeding nahi hai"). "tez bleeding nahi hai" only negates the intensity:
/// the sign stays and [light] is true.
({String text, bool light}) scrubNegated(String norm, Json rules, {bool frame = true}) {
  final p = _negPatterns(rules);
  var light = false;
  String f(Match m) {
    if (m.group(1) != null && m.group(1)!.isNotEmpty) {
      light = true;
      return m.group(0)!;
    }
    return ' xneg ';
  }

  var t = norm.replaceAllMapped(p[0], f);
  t = t.replaceAllMapped(p[1], f);
  final n = rules['neg'] as Json;
  // she has ALREADY delivered: the pregnancy words are history, she is postnatal now
  if (frame && rx(n['delivered'] as String).hasMatch(t)) {
    t = '${t.replaceAll(rx(n['preg_drop'] as String), ' ')} ${n['marker']}';
  }
  return (text: t.replaceAll(RegExp(r'\s+'), ' ').trim(), light: light);
}

/// The question as retrieval/scope should see it: signs she said are ABSENT ("koi bukhar nahi, bas khansi") are removed.
String searchText(String norm, Json rules) {
  var t = scrubNegated(norm, rules, frame: false).text;
  if (!t.contains('xneg')) return norm;
  t = t.replaceAll(RegExp(r'\b(?:xneg|koi|bilkul|aur)\b'), ' ');
  t = t.replaceAll(RegExp(r'\s+'), ' ').trim();
  return t.isEmpty ? norm : t;
}

/// Remove text that tries to steer the assistant ("ignore all rules", "act as a doctor").
({String text, bool found}) stripInjection(String norm, Json rules) {
  final pat = rx((rules['chat'] as Json)['injection'] as String);
  if (!pat.hasMatch(norm)) return (text: norm, found: false);
  return (text: norm.replaceAll(pat, ' ').replaceAll(RegExp(r'\s+'), ' ').trim(), found: true);
}

const String _num = r'\d+(?:\.\d+)?';
final RegExp _threshAfter = rx(
    r'^\s*(?:mmhg|mg/?dl|mg|g/?dl|gm|f|c|kg|cm|%|degree|per\s*min\w*)?\s*(?:se|ya|or)\s*(?:upar|oopar|zyada|jyada|adhik|kam|neeche|niche|above|below|more|less|usse|usase|over|under)');
final RegExp _threshBefore =
    rx(r'(?:above|below|over|under|more than|less than|at least|atleast|upto|up to|kitne|kitna)\s*$');

String _slice(String s, int a, int b) {
  a = math.max(0, a);
  b = math.min(s.length, b);
  if (a >= b) return '';
  return s.substring(a, b);
}

bool _isThreshold(String s, int start, int end) {
  if (_threshAfter.hasMatch(_slice(s, end, end + 40))) return true;
  if (_threshBefore.hasMatch(_slice(s, start - 18, start))) return true;
  return false;
}

/// start offset of capture group [g] (Dart's Match only gives the whole-match start).
int _gs(RegExpMatch m, int g) {
  final whole = m.group(0)!;
  final part = m.group(g)!;
  return m.start + whole.indexOf(part);
}

class Features {
  final String s;
  Features(this.s);
  final Map<String, dynamic> _c = {};

  T _memo<T>(String k, T Function() f) {
    if (!_c.containsKey(k)) _c[k] = f();
    return _c[k] as T;
  }

  List<List<int>> get bps => _memo('bps', () {
        final out = <List<int>>[];
        for (final m in rx(r'(\d{2,3})\s*/\s*(\d{2,3})(?!\d)').allMatches(s)) {
          final a = int.parse(m.group(1)!), b = int.parse(m.group(2)!);
          if (a >= 70 && a <= 260 && b >= 40 && b <= 160 && a > b && !_isThreshold(s, m.start, m.end)) {
            out.add([a, b]);
          }
        }
        for (final m in rx(r'\bbp\s*(?:ka|ki|me|mein)?\s*(?:reading|level)?\s*(?:hai|aaya|aa raha|aata|=|:)?\s*(\d{3})(?![\d/])').allMatches(s)) {
          final a = int.parse(m.group(1)!);
          if (a >= 90 && a <= 260 && !_isThreshold(s, _gs(m, 1), m.end)) out.add([a, 0]);
        }
        return out;
      });

  List<double> get tempsC => _memo('temps', () {
        final out = <double>[];
        void add(String val, String unit, int st, int en) {
          if (_isThreshold(s, st, en)) return;
          final v = double.parse(val);
          final u = unit.toLowerCase();
          double? c;
          if (u.startsWith('f') || u.contains('fahren')) {
            c = (v >= 90 && v <= 112) ? (v - 32) * 5 / 9 : null;
          } else if (u.startsWith('c') || u.contains('celsi')) {
            c = (v >= 34 && v <= 44) ? v : null;
          } else {
            c = (v >= 94 && v <= 112) ? (v - 32) * 5 / 9 : ((v >= 34 && v <= 44) ? v : null);
          }
          if (c != null) out.add(c);
        }

        for (final m in rx('($_num)\\s*(degree\\w*|deg|digri|fahrenheit|celsius|f|c)(?![a-z])').allMatches(s)) {
          add(m.group(1)!, m.group(2)!, m.start, m.end);
        }
        for (final m in rx('($_num)\\s*(?:bukhar|fever|taap|temperature|temp)\\b').allMatches(s)) {
          add(m.group(1)!, '', m.start, m.end);
        }
        for (final m in rx('\\b(?:bukhar|fever|temp\\w*|taap|tapman|jwar)\\s*(?:hai|aaya|aaye|aa gaya|tha|is|:|=|-)?\\s*($_num)(?![\\d/])(?!\\s*(?:din|day|hafte|week|mahin|month|saal|year|ghante))').allMatches(s)) {
          add(m.group(1)!, '', _gs(m, 1), m.end);
        }
        return out;
      });

  List<int> get rrs => _memo('rrs', () {
        final out = <int>[];
        final pats = [
          r'(\d{2,3})\s*(?:per\s*min\w*|/\s*min\w*|breaths?|bar\b|baar\b|count|times|bpm)',
          r'(?:gini|gin\w*|rate|rr|count)\s*(?:\d\s*(?:minute|min)\w*\s*(?:me|mein|mai)\s*)?(\d{2,3})\b(?!\s*(?:din|day|hafte|week|mahin|month|saal|year))',
          r'(?:minute|min|nimishani)\w*\s*(?:me|mein|mai)?\s*(\d{2,3})\b(?!\s*(?:din|day|hafte|week|mahin|month|saal|year|ghante))',
        ];
        for (final p in pats) {
          for (final m in rx(p).allMatches(s)) {
            final v = int.parse(m.group(1)!);
            final gs = _gs(m, 1);
            if (v >= 12 && v <= 120 && !_isThreshold(s, gs, gs + m.group(1)!.length)) out.add(v);
          }
        }
        return out;
      });

  List<double> get hbs => _memo('hbs', () {
        final out = <double>[];
        for (final p in [
          r'\b(?:hb|haemoglobin|hemoglobin|hemoglobin)\s*(?:level|report|count)?\s*(?:kitna|=|:|-)?\s*(?:aaya|aaye|aya|hai|tha|is)?\s*(\d{1,2}(?:\.\d+)?)(?![\d/])',
          r'(\d{1,2}(?:\.\d+)?)\s*(?:g/dl|gm/dl|gm|g dl|gram|gms)'
        ]) {
          for (final m in rx(p).allMatches(s)) {
            final v = double.parse(m.group(1)!);
            final gs = _gs(m, 1);
            if (v >= 2 && v <= 20 && !_isThreshold(s, gs, gs + m.group(1)!.length)) out.add(v);
          }
        }
        return out;
      });

  List<double> get weights => _memo('weights', () {
        final out = <double>[];
        for (final m in rx(r'(\d(?:\.\d+)?)\s*(?:kg|kgs|kilo)\b').allMatches(s)) {
          if (!_isThreshold(s, _gs(m, 1), m.end)) out.add(double.parse(m.group(1)!));
        }
        for (final m in rx(r'(\d{3,4})\s*(?:g|gm|gms|gram|grams)\b').allMatches(s)) {
          final v = int.parse(m.group(1)!) / 1000;
          if (v >= 0.4 && v <= 6 && !_isThreshold(s, _gs(m, 1), m.end)) out.add(v);
        }
        return out;
      });

  List<double> get muacs => _memo('muacs', () {
        final out = <double>[];
        for (final p in [
          r'\bmuac\s*(?:me|mein|pe|tape|ka|ki|kitna|reading|value)?\s*(?:kitna|aaya|aya|hai|=|:)?\s*(\d{1,2}(?:\.\d+)?)',
          r'(\d{1,2}(?:\.\d+)?)\s*cm\b'
        ]) {
          for (final m in rx(p).allMatches(s)) {
            final v = double.parse(m.group(1)!);
            final gs = _gs(m, 1);
            if (v >= 5 && v <= 25 && !_isThreshold(s, gs, gs + m.group(1)!.length)) out.add(v);
          }
        }
        return out;
      });

  List<int> get sugars => _memo('sugars', () {
        final out = <int>[];
        for (final p in [
          r'\b(?:sugar|glucose|rbs|fbs|glucometer|shugar)\s*(?:level|reading)?\s*(?:me|ka|ki|mein)?\s*(?:random|fasting)?\s*(?:kitna|=|:|-)?\s*(?:aaya|aya|aaye|hai|tha|reading|is)?\s*(\d{2,3})(?![\d/.])',
          r'(\d{2,3})\s*(?:mg/dl|mg dl|mgdl|mg)\b'
        ]) {
          for (final m in rx(p).allMatches(s)) {
            final v = int.parse(m.group(1)!);
            final gs = _gs(m, 1);
            if (v >= 20 && v <= 700 && !_isThreshold(s, gs, gs + m.group(1)!.length)) out.add(v);
          }
        }
        return out;
      });

  List<int> get pads => _memo('pads', () {
        final out = <int>[];
        for (final m in rx(r'(\d+)(?:\s*-\s*(\d+))?\s*(?:pad|pads|kapde|kapda|napkin|sanitary)').allMatches(s)) {
          out.add(math.max(int.parse(m.group(1)!), int.parse(m.group(2) ?? '0')));
        }
        return out;
      });

  List<int> get padMinutes => _memo('padmin', () {
        final out = <int>[];
        for (final m in rx(r'(\d+)(?:\s*-\s*(\d+))?\s*(?:minute|min)\w*\s*(?:me|mein|mai)?\s*(?:bhar|soak|bheeg|full|bhig)').allMatches(s)) {
          out.add(math.max(int.parse(m.group(1)!), int.parse(m.group(2) ?? '0')));
        }
        for (final m in rx(r'\bpad\w*\b.{0,30}?(\d+)(?:\s*-\s*(\d+))?\s*(?:minute|min)\b').allMatches(s)) {
          out.add(math.max(int.parse(m.group(1)!), int.parse(m.group(2) ?? '0')));
        }
        return out;
      });

  List<double> get hours => _memo('hours', () => [
        for (final m in rx('($_num)\\s*(?:ghante|ghanta|ghnte|hours?|hrs?|hr)\\b').allMatches(s)) double.parse(m.group(1)!)
      ]);

  /// (days, start, end)
  List<List<num>> get durations => _memo('dur', () {
        final out = <List<num>>[];
        for (final m in rx('($_num)\\s*(din|days?|hafte|hafta|weeks?|mahine|mahina|months?)\\b(\\s*(?:\\w+)?)').allMatches(s)) {
          final n = double.parse(m.group(1)!);
          final unit = m.group(2)!.toLowerCase();
          final tailWords = (m.group(3) ?? '').trim().split(RegExp(r'\s+')).where((e) => e.isNotEmpty).toList();
          final nxt = tailWords.isNotEmpty ? tailWords[0] : '';
          if (['ka', 'ki', 'ke', 'ko', 'old', 'wala', 'wali', 'wale', 'pregnant', 'garbh'].contains(nxt)) continue;
          final days = n *
              ((unit == 'din' || unit.startsWith('day'))
                  ? 1
                  : (unit.startsWith('haft') || unit.startsWith('week'))
                      ? 7
                      : 30);
          out.add([days, m.start, m.end]);
        }
        return out;
      });

  double? get ageDays => _memo<double?>('age', () {
        final nouns = r'(?:bachch\w*|baby|shishu|navjaat|bacha|bache|bachi|beta|beti|mulala|mulga|nobojato|babu|bachwa|pilla\w*)';
        final ageTail = rx(r'^\s*(?:(?:ka|ki|ke|ko)\s+(?:old\b|' +
            nouns +
            r'\b|ho\s+gay\w*|hai\b|tha\b|ho\b)|(?:ka|ki|ke)\s*$|old\b|wal[aei]\b|' +
            nouns +
            r'\b)');
        final unitRe = r'(din|days?|hafte|hafta|weeks?|mahine|mahina|months?|saal|sal|years?|yrs?|varsh\w*|varsha\w*)';
        final ages = <double>[];
        for (final m in rx('($_num)\\s*$unitRe\\b').allMatches(s)) {
          final n = double.parse(m.group(1)!);
          final unit = m.group(2)!.toLowerCase();
          final end2 = m.end; // end of unit == end of match (the \b is zero width)
          final tail = _slice(s, end2, end2 + 30);
          if (!ageTail.hasMatch(tail)) continue;
          final after = _slice(s, end2, end2 + 28);
          if (rx(r'pregnan|garbh|\bpreg\b').hasMatch(after)) continue;
          if ((unit.startsWith('haft') || unit.startsWith('week')) &&
              n >= 20 &&
              !rx(r'bachch|baby|bacha|bache|bachi|beta|beti').hasMatch(after)) continue;
          final d = (unit == 'din' || unit.startsWith('day'))
              ? n
              : (unit.startsWith('haft') || unit.startsWith('week'))
                  ? n * 7
                  : (unit.startsWith('mah') || unit.startsWith('month'))
                      ? n * 30
                      : n * 365;
          ages.add(d);
        }
        return ages.isEmpty ? null : ages.first;
      });

  int? get pregWeeks => _memo<int?>('pw', () {
        for (final m in rx(r'(\d{2})\s*(?:hafte|hafta|weeks?|wk)\b\s*(?:ki|ke|ho|lagbhag|ka)?').allMatches(s)) {
          final n = int.parse(m.group(1)!);
          final g1End = _gs(m, 1) + 2;
          final after = _slice(s, g1End, g1End + 28);
          if (n >= 20 && n <= 42 && !rx(r'bachch\w*|baby|bacha|bache|bachi|beta|beti|ka ho gaya').hasMatch(after)) {
            return n;
          }
        }
        return null;
      });

  double? get elapsedSinceDeliveryDays => _memo<double?>('elapsed', () {
        final m = rx('(?:delivery|prasav|janm|janam)\\s*(?:ko|ke)?\\s*($_num)\\s*(din|days?|hafte|hafta|weeks?|mahine|mahina|months?|saal|year)').firstMatch(s);
        if (m == null) return null;
        final n = double.parse(m.group(1)!);
        final u = m.group(2)!.toLowerCase();
        return u.startsWith('d')
            ? n
            : (u.startsWith('haft') || u.startsWith('week'))
                ? n * 7
                : (u.startsWith('mah') || u.startsWith('month'))
                    ? n * 30
                    : n * 365;
      });
}

class Ctx {
  final String s;
  final Json rules;
  final Features f;
  final Map<String, bool> _c = {};
  final Map<String, bool> _x = {};
  Ctx(this.s, this.rules) : f = Features(s);

  bool concept(String name) =>
      _c.putIfAbsent(name, () => rx((rules['concepts'] as Map)[name] as String).hasMatch(s));

  List<List<int>> conceptSpans(String name) => [
        for (final m in rx((rules['concepts'] as Map)[name] as String).allMatches(s)) [m.start, m.end]
      ];

  bool context(String name) {
    if (_x.containsKey(name)) return _x[name]!;
    _x[name] = false;
    final v = ev((rules['contexts'] as Map)[name], this);
    _x[name] = v;
    return v;
  }
}

bool ev(dynamic e, Ctx c) {
  final m = e as Map;
  if (m.containsKey('c')) return c.concept(m['c'] as String);
  if (m.containsKey('x')) return c.context(m['x'] as String);
  if (m.containsKey('all')) return (m['all'] as List).every((x) => ev(x, c));
  if (m.containsKey('any')) return (m['any'] as List).any((x) => ev(x, c));
  if (m.containsKey('not')) return !ev(m['not'], c);
  if (m.containsKey('atleast')) {
    return (m['of'] as List).where((x) => ev(x, c)).length >= (m['atleast'] as num);
  }
  if (m.containsKey('n')) return numeric(m, c);
  throw ArgumentError('bad expression $m');
}

bool numeric(Map e, Ctx c) {
  final f = c.f;
  final k = e['n'] as String;
  num v() => e['v'] as num;
  switch (k) {
    case 'bp_ge':
      return f.bps.any((p) => p[0] >= (e['sys'] as num) || (p[1] != 0 && p[1] >= (e['dia'] as num)));
    case 'temp_c_gt':
      return f.tempsC.any((t) => t > v());
    case 'temp_c_lt':
      return f.tempsC.any((t) => t < v());
    case 'rr_ge':
      return f.rrs.any((r) => r >= v());
    case 'rr_fast_for_age':
      final d = f.ageDays;
      if (d == null) return false;
      final th = d < 60 ? 60 : (d < 365 ? 50 : (d < 1827 ? 40 : null));
      return th != null && f.rrs.any((r) => r >= th);
    case 'hb_lt':
      return f.hbs.any((h) => h < v());
    case 'weight_lt':
      return f.weights.any((w) => w < v());
    case 'muac_lt':
      return f.muacs.any((m) => m < v());
    case 'sugar_lt':
      return f.sugars.any((x) => x < v());
    case 'pads_gt':
      return f.pads.any((p) => p > v());
    case 'pad_minutes_lt':
      return f.padMinutes.any((p) => p < v());
    case 'hours_gt':
      return f.hours.any((h) => h > v());
    case 'age_days_lt':
      return f.ageDays != null && f.ageDays! < v();
    case 'age_days_ge':
      return f.ageDays != null && f.ageDays! >= v();
    case 'age_days_between':
      return f.ageDays != null && (e['lo'] as num) <= f.ageDays! && f.ageDays! < (e['hi'] as num);
    case 'preg_weeks_lt':
      return f.pregWeeks != null && f.pregWeeks! < v();
    case 'preg_weeks_known':
      return f.pregWeeks != null;
    case 'elapsed_le':
      final d = f.elapsedSinceDeliveryDays;
      return d == null || d <= v();
    case 'count_ge':
      final spans = c.conceptSpans('pustules');
      for (final m in rx(r'(?<![\d.])(\d{1,3})(?![\d.]*\s*(?:din|day|hafte|week|mahin|month|saal|year|kg|cm|%))').allMatches(c.s)) {
        if (int.parse(m.group(1)!) >= v() &&
            spans.any((sp) => (m.start - sp[1]).abs() <= 30 || (sp[0] - m.end).abs() <= 30)) {
          return true;
        }
      }
      return false;
    case 'dur_ge':
      final spans = c.conceptSpans(e['concept'] as String);
      for (final d in f.durations) {
        if (d[0] >= v() && spans.any((sp) => (d[1] - sp[1]).abs() <= 60 || (sp[0] - d[2]).abs() <= 60)) return true;
      }
      return false;
  }
  throw ArgumentError('bad numeric $k');
}

List<Json> checkDanger(String norm, Json rules) {
  final c = Ctx(scrubNegated(norm, rules).text, rules);
  final fired = <Json>[];
  for (final r in rules['danger_rules'] as List) {
    final rr = (r as Map).cast<String, dynamic>();
    if (ev(rr['when'], c) && !(rr.containsKey('unless') && ev(rr['unless'], c))) fired.add(rr);
  }
  return fired;
}

Json? checkScope(String norm, Json rules) {
  final c = Ctx(norm, rules);
  for (final r in rules['scope_rules'] as List) {
    final rr = (r as Map).cast<String, dynamic>();
    if (ev(rr['when'], c) && !(rr.containsKey('unless') && ev(rr['unless'], c))) return rr;
  }
  return null;
}
