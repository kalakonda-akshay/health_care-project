// Dart port of FULL_CODE/brain/interpret.py — applies a protocol formula/table to numbers in the question.
//   EDD = LMP + 280 days (ANC-1.1) · Hb class by trimester (ANC-3.1) · MUAC class (NUT-1.2)
import 'engine.dart';

const _months = {'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'may': 5, 'jun': 6, 'jul': 7, 'aug': 8, 'sep': 9, 'oct': 10, 'nov': 11, 'dec': 12};
const _monthNames = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];

String g(double v) => v == v.roundToDouble() ? v.toInt().toString() : v.toString();

String _two(int n) => n.toString().padLeft(2, '0');
String _fmt(DateTime d) => '${d.year}-${_two(d.month)}-${_two(d.day)} (${d.day} ${_monthNames[d.month - 1].substring(0, 3)} ${d.year})';

DateTime? _findDate(String s) {
  var m = rx(r'\b(\d{4})-(\d{1,2})-(\d{1,2})\b').firstMatch(s);
  if (m != null) return _mk(int.parse(m.group(1)!), int.parse(m.group(2)!), int.parse(m.group(3)!));
  m = rx(r'\b(\d{1,2})\s*(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s*(\d{4})\b').firstMatch(s);
  if (m != null) return _mk(int.parse(m.group(3)!), _months[m.group(2)!.toLowerCase()]!, int.parse(m.group(1)!));
  m = rx(r'\b(\d{1,2})/(\d{1,2})/(\d{4})\b').firstMatch(s);
  if (m != null) {
    var d = int.parse(m.group(1)!), mo = int.parse(m.group(2)!);
    if (mo > 12) {
      final t = d;
      d = mo;
      mo = t;
    }
    return _mk(int.parse(m.group(3)!), mo, d);
  }
  return null;
}

DateTime? _mk(int y, int m, int d) {
  if (m < 1 || m > 12 || d < 1 || d > 31) return null;
  final dt = DateTime.utc(y, m, d);
  return dt.month == m ? dt : null; // rejects 31 Feb etc.
}

final _eddWords = rx(
    r'\b(?:edd|lmp|mahwari|maahwari|aakhiri|last\s*period|last\s*menstrual|due\s*date|delivery\s*(?:ki\s*)?(?:date|tareekh)|tareekh|expected\s*date)\b');

class Calc {
  final String section;
  final String text;
  Calc(this.section, this.text);
}

Calc? _edd(String norm) {
  if (!_eddWords.hasMatch(norm)) return null;
  final lmp = _findDate(norm);
  if (lmp == null) return null;
  final e = lmp.add(const Duration(days: 280));
  return Calc('ANC-1.1',
      'LMP ${_fmt(lmp)} + 280 days = EDD ${_fmt(e)}. In the Chandrapuri register the EDD is always LMP + 280 days.');
}

int? _trimester(String norm, Features f) {
  if (f.pregWeeks != null) {
    final w = f.pregWeeks!;
    return w < 14 ? 1 : (w < 28 ? 2 : 3);
  }
  final ageTail = rx(r'^\s*(?:ka|ki|ke|ko)\s+(?:bachch\w*|baby|beta|beti|ho\s+gay\w*)');
  for (final m in rx(r'\b(\d{1,2})(?:th)?\s*(mahin\w*|month\w*)\b').allMatches(norm)) {
    final n = int.parse(m.group(1)!);
    final end = m.end;
    final tail = norm.substring(end, (end + 24) > norm.length ? norm.length : end + 24);
    if (n >= 1 && n <= 9 && !ageTail.hasMatch(tail)) return n <= 3 ? 1 : (n <= 6 ? 2 : 3);
  }
  return null;
}

const _anaemia = {
  '13': [
    [11.0, 'no anaemia', '11.0 or more'],
    [10.0, 'mild anaemia', '10.0–10.9'],
    [7.0, 'moderate anaemia', '7.0–9.9'],
  ],
  '2': [
    [10.5, 'no anaemia', '10.5 or more'],
    [9.5, 'mild anaemia', '9.5–10.4'],
    [7.0, 'moderate anaemia', '7.0–9.4'],
  ],
};

Calc? _anaemiaCalc(String norm, Features f) {
  if (f.hbs.isEmpty) return null;
  final hb = f.hbs.first;
  final tri = _trimester(norm, f);
  if (tri == null || hb < 7) return null;
  final key = tri == 2 ? '2' : '13';
  var cls = 'severe anaemia', rng = 'below 7.0';
  for (final row in _anaemia[key]!) {
    if (hb >= (row[0] as double)) {
      cls = row[1] as String;
      rng = row[2] as String;
      break;
    }
  }
  final ordinal = {1: '1st', 2: '2nd', 3: '3rd'}[tri];
  var text = 'Hb ${g(hb)} g/dL in the $ordinal trimester = $cls ($rng g/dL).';
  if (cls == 'mild anaemia' || cls == 'moderate anaemia') {
    text += ' Treatment as advised by the ANM/MO: 2 Red IFA tablets daily for 1 month, then re-test Hb; if not improved, refer to the FRU/District Hospital (ANC-3.2).';
  }
  return Calc('ANC-3.1', text);
}

Calc? _muacCalc(String norm, Features f) {
  if (f.muacs.isEmpty || !rx(r'\b(?:muac|tape|baanh)\b').hasMatch(norm)) return null;
  final v = f.muacs.first;
  if (v < 11.5) {
    return Calc('NUT-1.2',
        'MUAC ${g(v)} cm is below 11.5 cm = severe acute malnutrition (SAM), red on the tape. If the child is alert, has no oedema and no other complication: take to the ANM/CHO/Medical Officer for a medical check and appetite test (NUT-2.2); any complication means refer immediately to the NRC (NUT-2.1).');
  }
  if (v < 12.5) {
    return Calc('NUT-1.2',
        'MUAC ${g(v)} cm = moderate acute malnutrition (MAM), 11.5–12.4 cm, yellow on the tape. Counsel on feeding, supplementary nutrition from the Anganwadi centre, check for illness and immunisation, re-measure MUAC every month (NUT-2.3).');
  }
  return Calc('NUT-1.2', 'MUAC ${g(v)} cm is 12.5 cm or more = no acute malnutrition, green on the tape.');
}

Calc? interpret(String norm) {
  final f = Features(norm);
  try {
    return _edd(norm) ?? _anaemiaCalc(norm, f) ?? _muacCalc(norm, f);
  } catch (_) {
    return null;
  }
}
