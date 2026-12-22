import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart' show rootBundle;
import 'package:shared_preferences/shared_preferences.dart';
import '../brain/sahayak_brain.dart';
import 'llm_service.dart';
import 'sync_queue.dart';
import 'visit_store.dart';
import 'voice_service.dart';

class ChatTurn {
  final String question;
  final AnswerResult result;
  String? llmText; // streamed reword (optional)
  bool llmRunning = false;
  bool llmRejected = false;
  bool usedAi = false; // true ONLY when the on-device LLM actually produced the shown reply
  bool aiAttempted = false;
  double? totalMs; // rules + retrieval + (LLM, if used)
  double? llmMs;
  String? referralId; // queue id of the referral created for this answer (danger only)
  String? decision; // the ASHA's decision on a referral: referred | already | disagree
  String? feedback; // helpful | not_helpful
  VisitAnswer? visit; // rows from the visit-list engine when the question was about visits
  String protocol = ''; // protocol version this answer was built from

  /// What the chat bubble shows: the LLM reply (streaming or final), else the template reply. Null while waiting.
  String? get shown => llmRunning ? llmText : (llmText ?? result.reply);
  ChatTurn(this.question, this.result);
}

class AppState extends ChangeNotifier {
  late final SahayakBrain brain;
  late final SyncQueue queue;
  late final VisitStore visits;
  final LlmService llm = LlmService();
  final VoiceService voice = VoiceService();
  final List<ChatTurn> chat = [];
  final List<double> latenciesMs = []; // measured end to end (rules + retrieval [+ LLM])
  final List<double> llmLatenciesMs = [];
  bool aiReplies = false; // AI-written replies are an opt-in experiment (the 0.5B model can state wrong facts)
  late SharedPreferences _prefs;
  int llmPercent = 0;
  String protocolVersion = '';

  /// A short fingerprint of the nine protocol documents (FNV-1a over the section texts). Stamped on every answer and every synced event.
  static String fingerprint(List<Map<String, dynamic>> secs) {
    var h = 0x811c9dc5;
    for (final b in utf8.encode(secs.map((s) => s['text'] as String).join('\n'))) {
      h = ((h ^ b) * 0x01000193) & 0xffffffff;
    }
    return 'P-${h.toRadixString(16).padLeft(8, '0')}';
  }

  String get draft => _prefs.getString('draft') ?? '';
  void setDraft(String t) => _prefs.setString('draft', t);

  double? get p90Ms {
    if (latenciesMs.isEmpty) return null;
    final s = [...latenciesMs]..sort();
    return s[((s.length - 1) * 0.9).round()];
  }


  /// Loads rules, protocol sections and the visit list (all bundled; no network). Fast.
  Future<void> loadCore() async {
    final rules = jsonDecode(await rootBundle.loadString('assets/data/rules.json')) as Map<String, dynamic>;
    final secs = (jsonDecode(await rootBundle.loadString('assets/data/sections.json')) as List).cast<Map<String, dynamic>>();
    brain = SahayakBrain(rules, secs);
    final prefs = await SharedPreferences.getInstance();
    _prefs = prefs;
    aiReplies = prefs.getBool('ai_replies') ?? false;
    queue = SyncQueue(prefs);
    protocolVersion = fingerprint(secs);
    queue.protocol = protocolVersion;
    final v = jsonDecode(await rootBundle.loadString('assets/data/visit_list.json')) as Map<String, dynamic>;
    visits = VisitStore(
      v['today'] as String,
      (v['ashas'] as List).cast<Map<String, dynamic>>(),
      [for (final i in (v['items'] as List)) VisitItem(i as Map<String, dynamic>)],
      prefs,
      queue,
    );
    restoreChat();
  }

  /// Rebuilds the chat after Android killed the app: the saved questions are replayed through the (deterministic) brain.
  void restoreChat() {
    final saved = _prefs.getStringList('chat_q') ?? const [];
    for (final q in saved) {
      final res = brain.chat(q, [for (final t in chat) t.result]);
      final turn = ChatTurn(q, res)..protocol = protocolVersion;
      turn.totalMs = res.latencyMs;
      if (res.type != 'danger') turn.visit = visits.answerChat(q, visitIntent: res.intent == 'VISIT_LIST');
      chat.add(turn);
    }
  }

  /// Offline referral slip: who, what was found, which protocol section, where to go. Shown, copied or sent through the sync queue.
  String referralSlip(AnswerResult r, String q) {
    final d = r.danger!;
    final secs = (d['sections'] as List).cast<String>();
    final sig = ((d['signals'] as List?) ?? const []).cast<String>();
    final steps = (d['steps'] as List).cast<String>();
    final t = DateTime.now();
    String two(int n) => n.toString().padLeft(2, '0');
    return [
      'REFERRAL SLIP (Sahayak, made offline)',
      'Time: ${t.year}-${two(t.month)}-${two(t.day)} ${two(t.hour)}:${two(t.minute)}',
      'ASHA: ${visits.ashaName} (${visits.ashaId}), ${visits.villages}',
      'Patient / description (as typed): "$q"',
      'Signs found: ${sig.isEmpty ? '-' : sig.join(', ')}',
      'Protocol: ${[for (final x in secs) '$x ${brain.sections[x]?['title'] ?? ''}'].join(' | ')} (version $protocolVersion)',
      'Do now: ${steps.isEmpty ? '' : steps.first}',
      'Go to: nearest PHC / CHC / FRU or Chandrapuri District Hospital (newborn: SNCU, complicated severe malnutrition: NRC).',
      'Note: this is advice to a trained worker made from the protocol, not a diagnosis. The Medical Officer decides treatment.',
    ].join('\n');
  }

  /// Human in the loop: the ASHA marks what she did. Logged as a NEW event (never silently dropped), synced like any other.
  Future<void> referralDecision(ChatTurn t, String decision, {String reason = ''}) async {
    t.decision = decision;
    final label = {'referred': 'Referred', 'already': 'Already referred', 'disagree': 'I disagree'}[decision] ?? decision;
    await queue.add('referral_action', 'Referral decision: $label',
        'Referral ${t.referralId ?? '-'} (${t.result.citedSectionIds.join(', ')}) for "${t.question}": $label${reason.isEmpty ? '' : ' – reason: $reason'}',
        refId: t.referralId);
    notifyListeners();
  }

  Future<void> giveFeedback(ChatTurn t, bool helpful) async {
    t.feedback = helpful ? 'helpful' : 'not_helpful';
    await queue.add('feedback', helpful ? 'Feedback: helpful' : 'Feedback: not helpful',
        '${t.result.citedSectionIds.join(', ')} for "${t.question}" (protocol $protocolVersion)');
    notifyListeners();
  }

  /// Slow part: copy the bundled model out of the APK (first launch only) and load it. Falls back to lite mode.
  Future<void> loadBrainModel() async {
    await llm.init(onProgress: (p) {
      llmPercent = p;
      notifyListeners();
    });
    voice.init(); // do not wait for voice
    notifyListeners();
  }

  double? get medianLlmMs {
    if (llmLatenciesMs.isEmpty) return null;
    final s = [...llmLatenciesMs]..sort();
    return s[s.length ~/ 2];
  }

  double? get medianMs {
    if (latenciesMs.isEmpty) return null;
    final s = [...latenciesMs]..sort();
    return s[s.length ~/ 2];
  }

  Future<void> setAiReplies(bool v) async {
    aiReplies = v;
    await _prefs.setBool('ai_replies', v);
    notifyListeners();
  }

  /// Clears the conversation memory.
  void newChat() {
    chat.clear();
    _prefs.setStringList('chat_q', const []);
    notifyListeners();
  }

  /// Danger and scope run first with no AI (on every message, follow-ups included). For an in-scope answer the on-device
  /// LLM then writes the reply from the retrieved protocol text; if it is unavailable or fails the checks, the template
  /// reply is shown. The last 3 exchanges are kept as memory for follow-up questions.
  Future<void> ask(String q) async {
    q = q.trim();
    if (q.isEmpty) return;
    final res = brain.chat(q, [for (final t in chat) t.result]);
    final turn = ChatTurn(q, res)..protocol = protocolVersion;
    chat.add(turn);
    await _prefs.setStringList('chat_q', [for (final t in chat) t.question]);
    if (res.type == 'danger') {
      turn.referralId = await queue.add('referral', 'Referral: ${res.citedSectionIds.join(', ')}', referralSlip(res, q));
    } else {
      turn.visit = visits.answerChat(q, visitIntent: res.intent == 'VISIT_LIST');
    }
    final sw = Stopwatch()..start();
    notifyListeners();
    if (res.type == 'normal' && res.replyKind != 'overview' && aiReplies && llm.ready) {
      turn.aiAttempted = true;
      turn.llmRunning = true;
      notifyListeners();
      final t0 = sw.elapsedMicroseconds;
      final text = await llm.reply(res, brain.chatCfg, brain.retriever, (partial) {
        turn.llmText = partial;
        notifyListeners();
      });
      turn.llmMs = (sw.elapsedMicroseconds - t0) / 1000.0;
      llmLatenciesMs.add(turn.llmMs!);
      turn.llmRunning = false;
      turn.llmText = text; // null -> the clean protocol reply is shown
      turn.usedAi = text != null;
      turn.llmRejected = text == null;
    }
    sw.stop();
    turn.totalMs = res.latencyMs + sw.elapsedMicroseconds / 1000.0;
    latenciesMs.add(turn.totalMs!);
    print('SAHAYAK_REPLY|${res.type}|${res.citedSectionIds.join(",")}|ai=${turn.usedAi}|${turn.totalMs?.toStringAsFixed(0)}ms|${turn.shown ?? ''}');
    notifyListeners();
  }
}
