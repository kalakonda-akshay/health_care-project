// On-device LLM (Qwen2.5-0.5B-Instruct, flutter_gemma / MediaPipe LiteRT), bundled in the APK.
// It WRITES the chat reply from the retrieved protocol text only, and streams it word by word.
// The reply is kept only if conversation.verifyReply passes (no new numbers, key number kept, no junk or loops);
// otherwise the caller shows the template reply. It never decides danger or scope.
// Lite mode: if the model is missing or fails to load, `ready` stays false and the template reply is used.
import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:flutter_gemma/flutter_gemma.dart';
import '../brain/conversation.dart';
import '../brain/engine.dart';
import '../brain/retrieval.dart';
import '../brain/sahayak_brain.dart';

const kModelAsset = 'assets/model/Qwen2.5-0.5B-Instruct_multi-prefill-seq_q8_ekv1280.task';
const kModelName = 'Qwen2.5-0.5B-Instruct (q8, LiteRT .task)';

class LlmService extends ChangeNotifier {
  bool ready = false;
  String status = 'not started';
  String? error;
  int modelBytes = 0;
  int rejected = 0; // replies thrown away by the safety checks (template shown instead)
  int accepted = 0;
  InferenceModel? _model;

  /// First launch: copies the bundled .task out of the APK to app storage once; later launches just load it.
  Future<void> init({void Function(int percent)? onProgress}) async {
    try {
      status = 'preparing';
      await FlutterGemma.initialize();
      final b = FlutterGemma.installModel(modelType: ModelType.qwen).fromAsset(kModelAsset);
      await b.withProgress((p) => onProgress?.call(p)).install();
      _model = await FlutterGemma.getActiveModel(maxTokens: 1280, preferredBackend: PreferredBackend.cpu);
      ready = true;
      status = 'ready';
      modelBytes = await _findModelSize();
    } catch (e) {
      ready = false;
      status = 'lite mode (model not loaded)';
      error = '$e';
    }
    notifyListeners();
  }

  Future<int> _findModelSize() async {
    try {
      var best = 0;
      final root = Directory.systemTemp.parent; // app data root
      if (!root.existsSync()) return 0;
      for (final f in root.listSync(recursive: true, followLinks: false)) {
        if (f is File && f.path.endsWith('.task')) {
          final l = f.lengthSync();
          if (l > best) best = l;
        }
      }
      return best;
    } catch (_) {
      return 0;
    }
  }

  /// Writes the chat reply. Streams cleaned partial text through [onPartial]; returns the verified final text, or null
  /// when the model failed or the safety checks rejected it (caller then shows the template reply).
  Future<String?> reply(AnswerResult res, Json chatCfg, Retriever retriever, void Function(String) onPartial) async {
    if (!ready || _model == null) return null;
    final L = chatCfg['llm'] as Json;
    final maxChars = L['max_reply_chars'] as int;
    final hist = res.prevQuestion.isEmpty ? <(String, String)>[] : [(res.prevQuestion, res.prevAnswer)];
    final (system, user) = llmMessages(chatCfg, res.question, hist, res.protocol, res.lang);
    InferenceChat? chat;
    var raw = '';
    var aborted = false;
    try {
      chat = await _model!.createChat(systemInstruction: system, temperature: 0.2, randomSeed: 7);
      await chat.addQueryChunk(Message.text(text: user, isUser: true));
      await for (final r in chat.generateChatResponseAsync()) {
        if (r is! TextResponse) continue;
        raw += r.token;
        // stop at the first sign of junk: literal \n, wrong script, loops, or a runaway length
        if (RegExp(r'\\n').allMatches(raw).length > 1 || raw.length > maxChars + 150 || looksBroken(cleanReply(raw)) && cleanReply(raw).length > 40) {
          aborted = true;
          break;
        }
        onPartial(cleanReply(raw));
      }
      if (aborted) {
        try {
          await chat.stopGeneration();
        } catch (_) {}
      }
    } catch (e) {
      error = '$e';
      aborted = true;
    } finally {
      try {
        await chat?.close();
      } catch (_) {}
    }
    final text = cleanReply(raw);
    final ok = !aborted && verifyReply(text, res.allowedText, res.question, res.keyNumbers.toSet(), res.citedSectionIds, L, retriever, lang: res.lang);
    print('SAHAYAK_LLM ok=$ok aborted=$aborted raw=${raw.length > 400 ? raw.substring(0, 400) : raw}');
    if (ok) {
      accepted++;
    } else {
      rejected++;
    }
    notifyListeners();
    return ok ? text : null;
  }
}
